"""Gom effect.json + texture, mesh, curve của skill thành một gói để trang HTML dùng."""
import base64, csv, hashlib, io, json, mimetypes, os, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SLOTS = ("main", "erode", "mask", "warp")


def table(name):
    with open(ASSETS / name / "index.csv", encoding="utf-8-sig", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def textures(base=None):
    """Kho của skill cộng với texture vẽ riêng cho effect: tex/index.csv cạnh effect.json. Trùng id thì bản vẽ riêng thắng."""
    out = {i: dict(r, path=ASSETS / r["file"]) for i, r in table("textures").items()}
    own = Path(base) / "tex" / "index.csv" if base is not None else None
    if own and own.exists():
        with open(own, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                out[r["id"]] = dict(r, path=own.parent / r["file"], own=True)
    return out


def meshes(base=None):
    """Kho mesh của skill cộng với mesh dựng riêng: mesh/*.obj cạnh effect.json. Trùng id thì mesh riêng thắng."""
    out = {i: dict(r, path=ASSETS / r["file"]) for i, r in table("meshes").items()}
    for f in sorted((Path(base) / "mesh").glob("*.obj")) if base is not None else []:
        v = [[float(x) for x in a.split()[1:4]] for a in f.read_text(encoding="utf-8").splitlines() if a.startswith("v ")]
        size = " x ".join(f"{max(c) - min(c):.2f}" for c in zip(*v))
        out[f.stem] = {"id": f.stem, "path": f, "own": True, "verts": len(v), "size_m": size, "u_axis": "", "v_axis": ""}
    return out


def uri(data, mime):
    return f"data:{mime};base64," + base64.b64encode(data).decode()


def image_uri(path, size=None, quality=None):
    """Ảnh nhúng: không mất dữ liệu khi quality trống, thu nhỏ khi có size. Ảnh nền và ảnh ref đã là WebP thì giữ nguyên byte."""
    from PIL import Image
    im = Image.open(path)
    if im.format == "WEBP" and not size:
        return uri(Path(path).read_bytes(), "image/webp")
    if size and max(im.size) > size:
        k = size / max(im.size)
        q = (round(im.width * k), round(im.height * k))
        # thu từng kênh riêng: thu cả khối RGBA thì Pillow nhân màu với alpha, chỗ gần trong suốt ra độ xám rác và lộ viền răng cưa khi trộn hai ô
        im = Image.merge(im.mode, [c.resize(q, Image.LANCZOS) for c in im.split()]) if im.mode in ("RGBA", "LA") else im.resize(q, Image.LANCZOS)
    im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
    key = Path(tempfile.gettempdir()) / "vfx-webp" / (hashlib.sha1(Path(path).read_bytes() + f"|{size}|{quality}|6".encode()).hexdigest() + ".webp")   # nén lại đúng ảnh cũ thì lấy bản đã nén
    if key.exists():
        return uri(key.read_bytes(), "image/webp")
    out = io.BytesIO()
    im.save(out, "WEBP", lossless=quality is None, quality=quality or 100, method=5, exact=True)
    try:
        key.parent.mkdir(exist_ok=True)
        tmp = key.with_suffix(f".{os.getpid()}.{id(out)}")
        tmp.write_bytes(out.getvalue())
        os.replace(tmp, key)
    except OSError:
        pass
    return uri(out.getvalue(), "image/webp")


def is_grey(path):
    """True khi ba kênh màu bằng nhau (lệch dưới 6/255)."""
    from PIL import Image, ImageChops
    r, g, b = Image.open(path).convert("RGB").resize((128, 128)).split()
    return max(ImageChops.difference(r, g).getextrema()[1], ImageChops.difference(g, b).getextrema()[1]) < 6


def is_flat(path):
    """True khi ảnh không dùng kênh alpha: độ phủ nằm ở chính độ xám."""
    from PIL import Image
    im = Image.open(path)
    return "A" not in im.getbands() or im.getchannel("A").getextrema()[0] > 250


def used(spec):
    tex, mesh = set(), set()
    for layer in spec["layers"]:
        tex |= {v for k, v in (layer.get("tex") or {}).items() if v and v != "white"}
        if layer["mesh"] not in ("quad", "ribbon", "path", "wind"):
            mesh.add(layer["mesh"])
    tex |= {q["tex"] for q in spec.get("post") or [] if q.get("tex")}                       # phim nhiễu rìa của hiệu ứng màn hình
    return sorted(tex), sorted(mesh)


def pack(spec, base):
    """base: thư mục chứa effect.json, ảnh trong stage và refs tính từ đây."""
    base = Path(base)
    tex, mesh = used(spec)
    T, M = textures(base), meshes(base)
    out = {"spec": spec, "curves": json.loads((ASSETS / "motion" / "curves.json").read_text(encoding="utf-8"))}
    side = lambda i: 2048 if T[i].get("own") or i.startswith("puff") else 1024 if i.startswith("real") else 512
    one = lambda i: image_uri(T[i]["path"], 512) if i.startswith("normal") else image_uri(T[i]["path"], side(i), None if i.endswith("-order") else 95 if T[i].get("own") else 92)   # ảnh thứ tự là số liệu: nén mất dữ liệu thì mép lan vỡ thành ô vuông
    with ThreadPoolExecutor(min(8, max(2, (os.cpu_count() or 4) // 2))) as ex:
        out["textures"] = dict(zip(tex, ex.map(one, tex)))
    out["meshes"] = {i: M[i]["path"].read_text(encoding="utf-8") for i in mesh}
    out["texinfo"] = {i: {**{k: T[i].get(k) or "" for k in ("grid", "frames", "wrap", "slots")}, "grey": is_grey(T[i]["path"]), "flat": is_flat(T[i]["path"]), **({"own": True, "foot": T[i].get("foot") or "", "even": T[i].get("even") or ""} if T[i].get("own") else {})} for i in tex}
    out["meshinfo"] = {i: {**{k: M[i][k] for k in ("verts", "size_m", "u_axis", "v_axis")}, **({"own": True} if M[i].get("own") else {})} for i in mesh}
    if (base / "tex" / "style.json").exists():
        out["style"] = (base / "tex" / "style.json").read_text(encoding="utf-8")
    stage = spec.get("stage") or {}
    if stage.get("plate"):
        out["plate"] = image_uri(base / stage["plate"], None, 92)
    if stage.get("standee"):
        out["standee"] = image_uri(base / stage["standee"]["file"], None, 95)
    if stage.get("actors"):
        out["actors"] = [[image_uri(base / f, None, 95) for f in a.get("files") or []] for a in stage["actors"]]
    if (base / "tex" / "paint.json").exists():
        out["paint"] = (base / "tex" / "paint.json").read_text(encoding="utf-8")
    out["refs"] = [image_uri(base / r["file"], None, 90) for r in spec.get("refs", [])]
    return out
