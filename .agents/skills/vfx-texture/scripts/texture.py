"""Phân tích chỗ nào cần texture, kiểu gì, hình gì, và chỗ nào để shader lo, rồi ghi vào trang chung.

  python texture.py init   INPUT_DIR texture.json    nháp: đo mép, bậc xám, dải màu của từng part trên ảnh ref
  python texture.py look   INPUT_DIR soi.png [--part A,B]   tờ soi: ref phóng to | bỏ màu | ba bậc xám | mép. Nhìn tờ này trước khi quyết
  python texture.py check  INPUT_DIR texture.json    báo lỗi và chỗ đáng ngờ
  python texture.py render INPUT_DIR texture.json    ghi bước Texture vào INPUT_DIR/.output/vfx-pipeline-visualization.html
  python texture.py compare INPUT_DIR texture.json so.png [--part A,B]   ref cạnh ảnh nháp đã tô màu, mỗi part một hàng
  python texture.py plan   INPUT_DIR texture.json    lấy bản đang có trong trang ra để sửa tiếp
  python texture.py grey   MAU.png XAM.png           đổi texture màu thành xám + alpha, in ra dải màu để shader tô lại

Để texture.json và ảnh nháp trong thư mục tạm, ngoài .output. Cần Pillow, numpy.
"""
import base64, io, json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "vfx-pipeline-visualization" / "scripts"))
import grey as shades
from grey import LUMA
try:
    from book import Book, desk, stop
except ImportError:
    sys.exit("Thiếu skill vfx-pipeline-visualization nằm cạnh vfx-texture: mọi skill VFX ghi chung vào trang của nó.")

WORDS = json.loads((ROOT / "vfx-texture" / "assets" / "styles.json").read_text(encoding="utf-8"))
NEEDS, STYLES, SHAPES, SHADER, WRAPS, SOURCES, MADE = (WORDS[k] for k in ("needs", "styles", "shapes", "shader", "wraps", "sources", "made"))
FORMS = json.loads((ROOT / "vfx-3d" / "assets" / "forms.json").read_text(encoding="utf-8"))["forms"]
# chữ trong mô tả part gợi ý hình của ô. Xét từ trên xuống, chỉ để nháp
SHAPE = [("splash", r"bọt|nước văng|văng|tóe|foam|splash|spray"), ("plume", r"luồng (khói|hơi)|wisp|plume"), ("plate", r"tấm băng|tấm sương"), ("crack", r"nứt|crack"), ("web", r"mạng|gân|web"), ("bolt", r"sét|tia điện|bolt|lightning"), ("glyph", r"rune|ký hiệu|chữ phép|hoa văn|glyph"), ("shard", r"mảnh|thoi|tinh thể|băng nhọn|lá băng|shard"),
         ("swirl", r"xoáy|cuộn tròn|swirl"), ("star", r"lóe|sao|flash|star"), ("arc", r"\bcung\b|crescent|chém"), ("ring", r"vòng|ring"), ("wave", r"lụa|sóng|silk"), ("streak", r"gai|kim|vạch|vệt|đốm|spark|tia"),
         ("strip", r"dải|sợi|ribbon|thân tia|lõi"), ("disc", r"quầng|glow|loang"), ("blob", r"khói|sương|bụi|lửa|mây|hơi|cụm")]
KIND = {"bolt": ("line", "bolt"), "bend": ("line", "bolt"), "thread": ("line", "bolt"), "fork": ("line", "bolt"), "thorn": ("brush", "streak"), "ray": ("brush", "petal"), "silk": ("brush", "wave"), "spindle": ("brush", "streak"), "mark": ("ornament", "glyph"), "spray": ("flat", "splash")}


def pictures(b):
    out = []
    for q in b.need("bbox")["images"]:
        out.append(np.asarray(Image.open(io.BytesIO(base64.b64decode(q["src"].split(",", 1)[1]))).convert("RGB"), np.float32))
    return out


def region(part, tracks):
    """Ảnh và hộp để soi một part: ảnh lúc nó rõ nhất, hộp thành phần to nhất, vì hộp gộp của nhiều hạt rời toàn là nền."""
    best = None
    want = (part.get("clock") or [1, 1, 1])[1] - 1
    for i, at in part["members"]:
        for k in at:
            v = tracks[i]["boxes"][k]
            if v:
                s = v[2] * v[3] / (1 + abs(k - want))
                if best is None or s > best[0]:
                    best = (s, k, v[:4])
    if best is None:
        k = next((k for k, v in enumerate(part.get("union") or []) if v), None)
        return (k, [int(x) for x in part["union"][k][:4]]) if k is not None else (None, None)
    return best[1], best[2]


def crop(im, box, pad=0):
    x, y, w, h = (int(round(v)) for v in box)
    return im[max(0, y - pad):y + h + pad, max(0, x - pad):x + w + pad]


def measure(c):
    """Mép sắc tới đâu, có mấy sắc màu, dải màu theo độ sáng. Đo trên ảnh gốc, không phóng."""
    L = c @ LUMA
    k = np.pad(L, 1, mode="edge")
    k = (k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:] + 4 * k[1:-1, 1:-1]) / 8
    gy, gx = np.gradient(k) if min(k.shape) > 2 else (k * 0, k * 0)
    g = np.hypot(gx, gy)
    lo, hi = np.percentile(L, 25), np.percentile(L, 99)
    m = L > lo + .18 * (hi - lo) if hi - lo > 8 else np.ones_like(L, bool)
    p, l = c[m], L[m]
    cuts = np.quantile(l, [0, .08, .3, .55, .8, .97, 1])
    ramp = []
    for i, u in enumerate((0, .25, .5, .75, 1)):
        q = p[(l >= cuts[i]) & (l <= cuts[i + 2])]
        ramp.append([u, "#%02x%02x%02x" % tuple(int(v) for v in np.median(q if len(q) else p, 0))])
    mx, mn = p.max(1), p.min(1)
    s = (mx - mn) > 40
    hue = 0.
    if s.sum() > 30:
        q = p[s]
        a = np.arctan2(math.sqrt(3) * (q[:, 1] - q[:, 2]), 2 * q[:, 0] - q[:, 1] - q[:, 2])
        r = min(1., math.hypot(float(np.cos(a).mean()), float(np.sin(a).mean())))
        hue = math.degrees(math.sqrt(max(0., -2 * math.log(max(r, 1e-4)))))
    return dict(edge=float(np.percentile(g, 97)), hard=float((g > 11).mean()), span=float(hi - lo), hue=hue, ramp=ramp)


HARD = {"cel", "flat", "line"}                                        # kiểu nét mà mọi mép đều sắc
MAKER = {"texture": "vẽ mềm trong ô", "blur": "shader nhòe", "halo": "quầng của shader", "layer": "một lớp mềm riêng", "motion": "nhòe theo hướng chạy"}


def soft(c):
    """bề rộng mép 10–90% trên ref, tính bằng điểm ảnh của tệp. None khi không đủ mép để đo"""
    sys.path.insert(0, str(ROOT / "vfx-creator" / "scripts"))
    try:
        from alike import edge
    except ImportError:
        return None
    return edge(c)


def text_of(q):
    return " ".join(str(q.get(k) or "") for k in ("name", "texture", "shape", "style")).lower()


def reused(p):
    """bước Part ghi part nào là bản dùng lại của part nào: {part: (nguồn gốc, mã, giống ở đâu)}, chỉ tính mức có chung hình vẽ"""
    near = {a: (s, k) for a, s, k, level in p.get("links") or [] if level in ("component", "part", "drawing")}
    same, out = {r["id"]: r.get("same", "") for r in p.get("reuse") or []}, {}
    for a, (s, k) in near.items():
        seen = {a}
        while s in near and s not in seen:
            seen.add(s)
            s = near[s][0]
        if s != a:
            out[a] = (s, k, same.get(k, ""))
    return out


def draft(b):
    p, bb = b.need("parts", "bbox")
    pics, tracks = pictures(b), {t["id"]: t for t in bb["tracks"]}
    fam = {i: f for f in bb.get("families") or [] for i in f["ids"]}
    form = {q["id"]: q for q in (b.get("d3") or {}).get("parts", [])} if not b.stale().get("d3", {}).get("hard") else {}
    out, first, twin = [], {}, reused(p)
    for q in p["parts"]:
        k, box = region(q, tracks)
        m = measure(crop(pics[k], box)) if box else None
        kinds = [fam[i]["kind"] for i, _ in q["members"] if i in fam]
        kind = max(set(kinds), key=kinds.count) if kinds else None
        own = tuple(sorted({fam[i]["id"] for i, _ in q["members"] if i in fam}))
        s = (q.get("surface") or [""])[0]
        F = form.get(q["id"], {})
        fk = FORMS.get(F.get("form"), {}).get("kind")
        text = text_of(q)
        word = next((x for x, r in SHAPE if re.search(r, text)), None)
        known = kind in KIND and not (kind == "mark" and word)
        shape = KIND[kind][1] if known else word or "blob"
        style = KIND[kind][0] if known else "ornament" if shape == "glyph" else "line" if shape in ("bolt", "crack", "web") else "soft" if shape == "blob" and (not m or m["hard"] < .05) else "brush"
        if fk == "none" or q.get("carrier") == "warp":                     # vùng méo tàng hình: độ dời đến từ nhiễu trong material, không có hình nào để vẽ
            need = "none"
        elif s == "shader" or s != "painted" and m and m["edge"] < 6 and box and min(box[2:]) > 20:
            need = "shader"
        elif s == "mesh" or fk == "model" and s != "painted":
            need = "none"
        elif s == "noise":
            need = "stock"
        else:
            need = "draw"
        e = {"id": q["id"], "need": need}
        if need == "draw" and q["id"] in twin:
            e.update(need="shared", share=twin[q["id"]][0], same=twin[q["id"]][2])
        elif need == "draw" and own and own in first:
            e.update(need="shared", share=first[own])
        elif need == "draw" and own:
            first[own] = q["id"]
        a, c = F.get("size") or [1, 1]
        name = F.get("form")
        if e["need"] in ("draw", "stock"):
            big = 512 if box and max(box[2:]) > 110 else 256
            asp = min(8, max(1, a / max(c, 1e-6))) if name in ("strip", "trail", "tube", "cone", "helix", "streak", "spike") else 1
            long, short = big, max(64, int(round(big / asp / 32)) * 32)
            e.update(style="tile" if need == "stock" and shape not in ("blob", "disc") else "soft" if need == "stock" else style, shape=shape, outline="", stroke="",
                     tones=[[v, ""] for v in STYLES[style if need == "draw" else "tile"]["tones"]], source="kho" if need == "stock" else "paint",
                     cell=[short, long] if name in ("streak", "spike", "upright") else [long, short], grid=[2, 2] if F.get("count", 1) >= 6 and need == "draw" else [1, 1],
                     wrap="repeat-u" if name in ("tube", "cone", "ring", "helix") or name in ("strip", "trail") and (F.get("count", 1) < 6 or need == "stock") else "clamp", flow={"strip": "u+", "trail": "u+", "tube": "u+", "cone": "v+", "helix": "u+", "ring": "v+", "ground": "v+", "streak": "v+", "spike": "v+", "upright": "v+"}.get(name, "none"),
                     pivot="bottom" if name in ("spike", "upright") else "left" if name == "strip" else "center")
        if box:
            e["ref"] = {"image": k + 1, "box": [int(v) for v in box]}
        if m and e["need"] != "none":
            e["ramp"] = m["ramp"]
        wide = soft(crop(pics[k], box, 6)) if box and min(box[2:]) >= 30 else None
        if wide and wide >= 3.5 and e["need"] in ("draw", "stock"):
            e["soft"] = {"px": round(wide, 1), "by": ""}
            if e.get("style") in HARD:
                e["style"] = "soft"
        e.update(shader=[["colour", ""]] if e["need"] != "none" else [], why="", confidence="medium", note="")
        out.append(e)
        print(f"{q['id']:10} {q['name'][:30]:30} {NEEDS[e['need']][0][:26]:26} {e.get('style', ''):9} {e.get('shape', ''):7}" + (f" mép {m['edge']:4.0f}/px, sắc {m['hard']:4.0%}, lệch sắc {m['hue']:3.0f}°" + (" << hai họ màu" if m["hue"] > 45 else "") if m else ""))
    print("Đây là nháp từ số đo và chữ. Mở tờ soi (lệnh look), trả lời ba câu trong references/need.md, rồi viết why, outline, stroke, shader.")
    return {"title": p["title"], "notes": "", "parts": out}


def look(a):
    b = Book(a.folder)
    p, bb = b.need("parts", "bbox")
    pics, tracks = pictures(b), {t["id"]: t for t in bb["tracks"]}
    want = set(a.part.split(",")) if a.part else None
    plan = {q["id"]: q for q in (b.get("texture") or {}).get("parts", [])}
    rows, W, H = [], 330, 190
    for q in p["parts"]:
        if want and q["id"] not in want:
            continue
        r = plan.get(q["id"], {}).get("ref")
        k, box = (r["image"] - 1, r["box"]) if r else region(q, tracks)
        if box is None:
            continue
        c = crop(pics[k], box, max(3, int(min(box[2:]) * .12)))
        L = c @ LUMA
        z = np.clip((L - L.min()) / max(1, L.max() - L.min()), 0, 1)
        t = np.select([z < .3, z < .62], [40, 135], 245)
        gy, gx = np.gradient(L) if min(L.shape) > 2 else (L * 0, L * 0)
        e = np.clip(np.hypot(gx, gy) * 9, 0, 255)
        row = Image.new("RGB", (W * 4, H + 18), (24, 24, 24))
        for i, x in enumerate((c, np.repeat(L[..., None], 3, 2), np.repeat(t[..., None], 3, 2), np.repeat(e[..., None], 3, 2))):
            im = Image.fromarray(np.uint8(np.clip(x, 0, 255)))
            s = min((W - 6) / im.width, H / im.height)
            im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.NEAREST if i == 2 else Image.LANCZOS)
            row.paste(im, (i * W + (W - im.width) // 2, 18 + (H - im.height) // 2))
        ImageDraw.Draw(row).text((5, 3), f"{q['id']}  anh {k + 1}  {box[2]}x{box[3]} px   |   bo mau   |   3 bac   |   mep", fill=(255, 235, 120))
        rows.append(row)
    if not rows:
        stop("không có part nào khớp")
    out = Path(a.out)
    for n in range(0, len(rows), 7):
        page = rows[n:n + 7]
        im = Image.new("RGB", (W * 4, len(page) * (H + 22)), (10, 10, 10))
        for i, r in enumerate(page):
            im.paste(r, (0, i * (H + 22)))
        f = out if n == 0 else out.with_name(f"{out.stem}-{n // 7 + 1}{out.suffix}")
        im.save(f)
        print(f)


def gray_of(im):
    """lệch lớn nhất giữa ba kênh ở chỗ có hình"""
    a = np.asarray(im.convert("RGBA"), np.int16)
    m = a[..., 3] > 20
    return 0 if not m.any() else int(np.percentile(np.ptp(a[..., :3], axis=2)[m], 99))


def embed(path):
    im = Image.open(path)
    if gray_of(im) > 8:
        return None, f"{path.name} có màu (lệch kênh {gray_of(im)}). Đổi bằng lệnh grey, màu để shader tô"
    im = im.convert("LA") if im.mode in ("LA", "RGBA", "PA") or "transparency" in im.info else im.convert("L")
    im.thumbnail((768, 768), Image.LANCZOS)
    f = io.BytesIO()
    im.convert("RGBA" if im.mode == "LA" else "RGB").save(f, "WEBP", quality=88, method=4)
    return "data:image/webp;base64," + base64.b64encode(f.getvalue()).decode(), None


def turned(q, F):
    """Ảnh nháp của tấm quay về camera có mang sẵn chỗ cong, đuôi, phối cảnh không. Đo bằng vfx-3d/scripts/turn.py."""
    kind = F.get("form")
    if kind not in ("sprite", "plume", "upright", "strip", "trail") or q.get("shape") in ("star", "disc"):      # lóe chỉ sống vài khung, không kịp thấy nó quay theo
        return None
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-3d" / "scripts"))
    try:
        import turn
    except ImportError:
        return None
    src = Image.open(io.BytesIO(base64.b64decode(q["draft"].split(",", 1)[1])))
    share, why = turn.judge(src, tuple(q.get("grid") or [1, 1]), "stand" if kind in ("plume", "upright", "sprite") else kind)
    if share > turn.SHARE:
        return f"dạng 3D là tấm luôn quay về camera mà {share:.0%} số ô vẽ sẵn hướng nhìn ({'; '.join(why)}). Đổi góc là sai. Vẽ khối tròn cho tấm này, phần cong và đuôi vẽ thẳng thành tệp riêng để chạy trên dải"
    return None


def origin(i, q, film):
    """Hình lấy từ đâu: có video thì phải đo rồi mới khai, và mỗi ô chỉ một part. Cách làm: references/from-video.md"""
    m, z, bad = q.get("made"), q.get("noise"), []
    if m is not None and m not in MADE:
        return [f"{i}: made là một trong {', '.join(MADE)}"]
    if film and not m:
        bad.append(f"{i}: ref là video mà chưa ghi made. Chạy noisefit.py read: hình vẽ, hình mòn dần, vân trôi hay nhiễu")
    if m in ("pan", "noise") and not (isinstance(z, dict) and all(str(z.get(k, "")).strip() for k in ("tex", "mask", "clock", "look")) and pair2(z.get("scale")) and pair2(z.get("pan"))):
        bad.append(f"{i}: made là {m} thì cần noise {{tex, mask, scale: [u, v], pan: [u/s, v/s], clock: world hoặc age, look: tả đốm nhiễu}}. Lấy từ noisefit.py fit")
    if m == "erode" and not str(q.get("burn", "")).strip():
        bad.append(f"{i}: made là erode thì cần burn: bản đồ cháy và chỗ nào mất trước (warp.py đo khi ô có burn)")
    if film and q.get("source", "paint") == "paint" and not str(q.get("whyPaint", "")).strip():
        bad.append(f"{i}: có video mà vẫn tự vẽ. Cắt từ ref bằng warp.py, hoặc ghi whyPaint: vì sao không lấy được")
    if q.get("source") in ("warp", "lift") and not str(q.get("alone", "")).strip():
        bad.append(f"{i}: source là {q['source']} thì ghi alone: lấy ở khung nào, part nào đè lên lúc đó, bóc bằng gì")
    return bad


def pair2(v):
    return isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)


def audit(b, plan, base):
    p, bad, doubt = b.need("parts"), [], []
    twin = reused(p)
    part = {q["id"]: q for q in p["parts"]}
    form = {q["id"]: q for q in (b.get("d3") or {}).get("parts", [])}
    old = {q["id"]: q.get("draft") for q in (b.get("texture") or {}).get("parts", [])}
    N = len(p["files"])
    keep = {"id", "need", "style", "shape", "outline", "stroke", "tones", "source", "stock", "cell", "grid", "sheet", "wrap", "flow", "pivot", "ref", "ramp", "shader", "share", "same", "layers", "score", "soft", "why", "confidence", "note", "draft", "made", "alone", "noise", "burn", "whyPaint", "where"}
    film = N >= 12      # ref là chuỗi khung của video: đo được hình nào đổi, đổi kiểu gì
    homes = {f["id"]: f for f in p.get("families", [])}
    hexa = lambda c: isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c)
    by = {q["id"]: q for q in plan["parts"]}
    pair = lambda v: isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) and x > 0 for x in v)
    for q in plan["parts"]:
        i, n = q["id"], q.get("need")
        bad += [f"{i}: không có mục {k}" for k in sorted(set(q) - keep)]
        if n not in NEEDS:
            bad.append(f"{i}: need là một trong {', '.join(NEEDS)}")
            continue
        if not str(q.get("why", "")).strip():
            bad.append(f"{i}: chưa viết why")
        if n == "shared" and (q.get("share") not in by or by[q["share"]].get("need") not in ("draw", "stock")):
            bad.append(f"{i}: share phải là ID của một part có need draw hoặc stock")
        r0 = part.get(i, {})
        fams = [homes[k] for k in r0.get("family") or [] if k in homes]
        mass = next((f for f in fams if f["kind"] in RECIPE), None)
        if n == "shared" and (r0.get("hero") or mass):
            o = part.get(q.get("share"), {})
            if r0.get("hero") and twin.get(i, (0,))[0] != q.get("share") and not set(r0.get("family") or []) & set(o.get("family") or []):
                bad.append(f"{i}: hình chính không dùng chung texture với {q.get('share')} thuộc họ khác. Vẽ riêng (draw)")
            for k, w in (("outline", "dáng của chính nó, không chép của part kia"), ("same", "vì sao hai part cùng một đường bao, chỉ vào chỗ giống trên ref")):
                if not str(q.get(k, "")).strip():
                    bad.append(f"{i}: dùng chung texture cần {k} ({w}). Cùng chất liệu chưa phải cùng hình")
        if i in twin and n == "draw":
            bad.append(f"{i}: bước Part ghi {twin[i][1]}, cùng hình với {twin[i][0]}. Dùng shared, share {twin[i][0]}. Soi lại thấy khác hình thì bỏ mục đó ở bước Part")
        if n == "shared" and i not in twin and (p.get("reuse") or p.get("reuseNote")):
            doubt.append(f"{i}: dùng chung hình với {q.get('share')} mà bước Part chưa ghi dùng lại. Thêm vào reuse của vfx-parts, hoặc vẽ riêng")
        if n == "stock" and mass and mass["kind"] in ("plume", "swirl", "shell", "plate", "spray"):
            bad.append(f"{i}: họ {mass['name']} có dáng riêng trong ref, không lấy đám nhiễu trong kho. Vẽ (draw)")
        if n == "draw" and mass and len(q.get("layers") or []) < 3:
            bad.append(f"{i}: {mass['kind']} vẽ theo lớp, cần layers ít nhất ba mục [tên lớp, vẽ thế nào] từ sau ra trước. Gợi ý: {RECIPE[mass['kind']]}")
        if n == "draw" and r0.get("shapes") and pair(q.get("grid") or [1, 1]) and mass and mass["kind"] == "plume" and (q.get("grid") or [1, 1])[0] * (q.get("grid") or [1, 1])[1] < len(r0["shapes"]):
            bad.append(f"{i}: bước Part ghi {len(r0['shapes'])} dáng mà lưới chỉ có {q['grid'][0] * q['grid'][1]} ô")
        if n == "draw" and r0.get("hero") and not (q.get("draft") or old.get(i)):
            bad.append(f"{i}: hình chính phải có ảnh nháp (draft). Chữ không chốt được nét")
        if n == "draw" and r0.get("hero") and not (isinstance(q.get("score"), dict) and all(str(q["score"].get(k, "")).strip() for k in ("same", "off"))):
            bad.append(f"{i}: hình chính cần score {{same: giống ref ở đâu, off: còn khác ở đâu}}, viết sau khi xem tờ compare")
        w = q.get("where")
        if w is not None and not (isinstance(w, dict) and set(w) <= {"dense", "plain", "soft"} and all(str(v).strip() for v in w.values())):
            bad.append(f"{i}: where là {{dense: chỗ dày nét và nét gì, plain: mảng giản lược, soft: chỗ loang hoặc nhòe}}")
        elif n == "draw" and r0.get("hero") and not (w and w.get("dense") and w.get("plain")):
            bad.append(f"{i}: hình chính chưa ghi where {{dense, plain, soft}}: chi tiết dồn ở đâu, mảng nào cố ý để phẳng. Chạy detail.py read INPUT_DIR, nhìn ảnh ba màu rồi viết. Thiếu nó thì ô vẽ ra đều nét, trông nghèo hơn ref")
        if n in ("draw", "stock"):
            if q.get("style") not in STYLES:
                bad.append(f"{i}: style là một trong {', '.join(STYLES)}")
            if q.get("shape") not in SHAPES:
                bad.append(f"{i}: shape là một trong {', '.join(SHAPES)}")
            if not pair(q.get("cell")) or not pair(q.get("grid") or [1, 1]):
                bad.append(f"{i}: cell và grid là [ngang, dọc], số nguyên dương")
            if q.get("wrap", "clamp") not in WRAPS:
                bad.append(f"{i}: wrap là một trong {', '.join(WRAPS)}")
            elif pair(q.get("grid") or [1, 1]) and max(q.get("grid") or [1]) > 1 and q.get("wrap", "clamp") != "clamp":
                bad.append(f"{i}: sheet nhiều ô thì wrap phải là clamp, lặp sẽ lòi ô bên cạnh. Cần lặp thì để lưới 1 × 1")
        if n == "draw":
            for k, w in (("outline", "tả dáng ngoài, đầu, đuôi, chỗ dày chỗ mảnh"), ("stroke", "tả nét: mép nào sắc, trong nét có gì")):
                if not str(q.get(k, "")).strip():
                    bad.append(f"{i}: chưa viết {k} ({w})")
            T = q.get("tones") or []
            if not T or any(not (isinstance(t, list) and len(t) == 2 and 0 <= t[0] <= 255 and str(t[1]).strip()) for t in T):
                bad.append(f"{i}: tones là các cặp [độ xám 0–255, chỗ nào của hình]")
            if q.get("source", "paint") not in SOURCES:
                bad.append(f"{i}: source là một trong {', '.join(SOURCES)}")
            bad += origin(i, q, film)
        for s in q.get("shader") or []:
            if not (isinstance(s, list) and len(s) == 2 and s[0] in SHADER and str(s[1]).strip()):
                bad.append(f"{i}: shader là các cặp [việc, làm thế nào], việc là một trong {', '.join(SHADER)}")
                break
        if n == "shader" and not q.get("shader"):
            bad.append(f"{i}: chỉ cần shader thì phải ghi shader làm gì")
        R = q.get("ramp") or []
        if any(not (isinstance(r, list) and len(r) == 2 and isinstance(r[0], (int, float)) and hexa(r[1])) for r in R) or any(y[0] <= x[0] for x, y in zip(R, R[1:])):
            bad.append(f"{i}: ramp là [[vị trí 0–1 tăng dần, \"#rrggbb\"], …]")
        r = q.get("ref")
        if r is not None and not (isinstance(r, dict) and 1 <= r.get("image", 0) <= N and isinstance(r.get("box"), list) and len(r["box"]) == 4):
            bad.append(f"{i}: ref là {{\"image\": số ảnh từ 1, \"box\": [x, y, w, h]}}")
        if q.get("confidence", "medium") not in ("high", "medium", "low"):
            bad.append(f"{i}: confidence là high, medium hoặc low")
        d = q.get("draft")
        if d is None and old.get(i):
            q["draft"] = old[i]
        elif d and not str(d).startswith("data:"):
            f = (base / d).resolve()
            if not f.exists():
                bad.append(f"{i}: không thấy ảnh nháp {f}")
            else:
                q["draft"], why = embed(f)
                if why:
                    bad.append(f"{i}: {why}")
        if q.get("draft") and pair(q.get("grid") or [1, 1]) and mass and mass["kind"] in ("plume", "crystal", "hang", "spray"):
            top, where = twins(q["draft"], q.get("grid") or [1, 1])
            if top > .74:
                bad.append(f"{i}: {where} trùng dáng {top:.0%} (kể cả lật). Đặt cạnh nhau là lộ ra một con dấu, vẽ lại một ô")
            elif top > .64:
                print(f"{i}: hai ô giống nhau nhất là {where}, trùng {top:.0%}")
        if not q.get("draft"):
            q.pop("draft", None)
        elif n == "draw" and pair(q.get("grid") or [1, 1]) and (why := turned(q, form.get(i) or {})):
            bad.append(f"{i}: {why}")
    if bad:
        return bad, [], None
    pics, bb = pictures(b), b.need("bbox")
    tracks = {t["id"]: t for t in bb["tracks"]}
    for q in plan["parts"]:
        i, n, r = q["id"], q["need"], q.get("ref")
        k, box = (r["image"] - 1, r["box"]) if r else region(part[i], tracks)
        m = measure(crop(pics[k], box)) if box and min(box[2:]) > 2 else None
        F = form.get(i, {})
        wide = soft(crop(pics[k], box, 6)) if box and min(box[2:]) >= 30 else None
        if n in ("draw", "stock", "shared") and wide and wide >= 3.5:
            S, st = q.get("soft") or {}, q.get("style") or by.get(q.get("share"), {}).get("style")
            if S.get("by") not in MAKER or not isinstance(S.get("px"), (int, float)):
                bad.append(f"{i}: mép trên ref rộng {wide:.1f} px, không phải nét cắt cứng. Ghi soft {{px: {wide:.1f}, by: một trong {', '.join(MAKER)}}}: thứ gì làm ra độ mềm đó")
            elif st in HARD and S["by"] == "texture":
                bad.append(f"{i}: mép trên ref rộng {wide:.1f} px mà style là {st}. Đổi sang soft hoặc brush, hoặc giao độ mềm cho blur, layer, motion")
        if n == "shader" and m and m["edge"] > 26 and m["hard"] > .12 and min(box[2:]) > 24:
            doubt.append(f"{i}: để shader lo nhưng vùng ref có mép sắc ({m['edge']:.0f} mức mỗi px, {m['hard']:.0%} diện tích). Soi lại: đó là nét vẽ hay là thứ khác nằm đè lên")
        if n == "draw" and m and m["edge"] < 7 and min(box[2:]) > 24:
            doubt.append(f"{i}: khai vẽ texture nhưng vùng ref không có mép nào ({m['edge']:.0f} mức mỗi px). Loang trơn thì để shader")
        if n == "draw" and m and m["hue"] > 50:
            doubt.append(f"{i}: vùng ref có hai họ màu ở cùng độ sáng (lệch {m['hue']:.0f}°). Một dải màu không tả đủ: tách thành hai lớp xám, hoặc bỏ một họ")
        if n in ("draw", "stock") and F.get("size") and F["form"] in ("strip", "trail", "tube", "streak", "spike"):
            w, h = q["cell"]
            tex = max(w, h) / min(w, h)
            real = F["size"][0] / F["size"][1]
            if q.get("wrap", "clamp") == "clamp" and max(tex, 1) and not .6 < tex / max(real, 1) < 1.7:
                doubt.append(f"{i}: ô {w} × {h} (tỉ lệ {tex:.1f}) mà hiện lên {F['size'][0]:.2f} × {F['size'][1]:.2f} m (tỉ lệ {real:.1f}): bị kéo giãn. Đổi ô, hoặc cho lặp")
        if F.get("form") == "solid" and n == "draw":
            doubt.append(f"{i}: khối đặc mà vẫn vẽ texture. Chắc mặt khối cần nét, hay material là đủ")
    d = {i: q for i, q in by.items() if q["need"] == "draw"}
    alike = {}
    for i, q in d.items():
        alike.setdefault((q["style"], q["shape"], tuple(q["cell"])), []).append(i)
    for k, v in alike.items():
        if len(v) > 2:
            doubt.append(f"{', '.join(v)}: cùng kiểu {STYLES[k[0]]['name'].lower()}, cùng hình {SHAPES[k[1]].lower()}. Cùng họ nét thì dùng chung (need shared), khác họ thì outline phải khác nhau")
    if d and len(d) > 4 and len({q["style"] for q in d.values()}) == 1:
        doubt.append("mọi texture cùng một kiểu nét. Trong một effect thường có ít nhất hai: thân vẽ nét tay, khói mềm, tia nét sắc")
    n = {k: [i for i, q in by.items() if q["need"] == k] for k in NEEDS}
    print("Tổng:", ", ".join(f"{NEEDS[k][0]} {len(v)}" for k, v in n.items() if v), "| bản nháp", sum(bool(q.get("draft")) for q in by.values()))
    if d and not any(q.get("draft") for q in d.values()):
        print("Chưa có ảnh nháp nào: trang sẽ hiện hình phác. Muốn chốt nét thì vẽ vài ô xám cho part chính rồi ghi đường dẫn vào draft.")
    return bad, doubt, {"title": plan.get("title") or p["title"], "notes": plan.get("notes", ""), "parts": plan["parts"]}


RECIPE = {
    "spray": "mảng đặc ở lõi → màng trong giữa các gân → khe, lỗ dài theo chiều bay → cổ thắt sắp đứt và sợi mảnh bằng một điểm ảnh gốc → vụn ở đầu",
    "plume": "thân mờ dày ở gốc → màng thứ hai lệch hướng → mép sắc một bên → lỗ thủng và ngọn xé → bụi, bông tuyết hai cỡ",
    "swirl": "cánh lớn dày mỏng → khe tối giữa cánh → sợi theo sau → chỗ chập vào tâm",
    "shell": "lòng ô trong, sương ăn vào từ một phía → viền ô phồng ở chỗ giao → đường sáng hai bên viền → khe tối mảnh nằm giữa viền → bụi tuyết",
    "plate": "tấm sương đặc ở chân, loãng dần → gân lớn từ chân tỏa ra, gốc to → gân nhánh chẻ mảnh → vân hạt giữa gân → mép răng cưa vỡ vụn",
    "crystal": "mặt tối → mặt sáng → cạnh sáng mảnh → vết nứt trong → chân chìm vào tấm băng",
    "hang": "gốc liền một dải → thân dài ngắn chênh nhau → một cạnh sáng → mút kim",
}


def twins(src, grid):
    """hai ô giống dáng nhau nhất trong một lưới: đưa về cùng khung bao rồi so độ trùng, thử cả lật"""
    im = Image.open(io.BytesIO(base64.b64decode(src.split(",")[1]))).convert("RGBA")
    a = np.asarray(im, np.float32)[..., 3]
    w, h = im.width // grid[0], im.height // grid[1]
    cells = []
    for k in range(grid[0] * grid[1]):
        c = a[k // grid[0] * h:(k // grid[0] + 1) * h, k % grid[0] * w:(k % grid[0] + 1) * w]
        m = c > .3 * max(1, c.max())
        ys, xs = np.nonzero(m)
        if len(ys) > 30:
            cells.append((k + 1, np.asarray(Image.fromarray(m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).resize((72, 72))) > 0, (np.ptp(xs) + 1) / (np.ptp(ys) + 1)))
    best, where = 0., ""
    for n, (i, p, e) in enumerate(cells):
        for j, q, o in cells[n + 1:]:
            v = max((p & z).sum() / max(1, (p | z).sum()) for z in (q, q[:, ::-1], q[::-1], q[::-1, ::-1])) * min(e / o, o / e) ** .5   # tròn và dẹt không phải một con dấu
            if v > best:
                best, where = v, f"ô {i} và ô {j}"
    return float(best), where


def compare(a):
    """Tờ so: mỗi part một hàng, ref bên trái, ảnh nháp tô theo ramp bên phải, cùng chiều cao. Có --base thì trừ nền bằng ảnh không có effect."""
    from book import Book
    b, plan = Book(Path(a.folder)), json.loads(Path(a.plan).read_text(encoding="utf-8-sig"))
    pics, p = pictures(b), {q["id"]: q for q in b.need("parts")["parts"]}
    tracks, rows, H = {t["id"]: t for t in b.need("bbox")["tracks"]}, [], 300
    for q in plan["parts"]:
        if not q.get("draft") or a.part and q["id"] not in a.part.split(","):
            continue
        r = q.get("ref")
        k, box = (r["image"] - 1, r["box"]) if r else region(p[q["id"]], tracks)
        ref = Image.fromarray(np.uint8(crop(pics[k], box, 6)))
        src = q["draft"] if str(q["draft"]).startswith("data:") else embed((Path(a.plan).parent / q["draft"]).resolve())[0]
        im = np.asarray(Image.open(io.BytesIO(base64.b64decode(src.split(",")[1]))).convert("RGBA"), np.float32) / 255
        R = q.get("ramp") or [[0, "#24405a"], [1, "#ffffff"]]
        col = np.stack([np.interp(im[..., 0], [x for x, _ in R], [int(c[1 + 2 * j:3 + 2 * j], 16) for _, c in R]) for j in range(3)], -1)
        back = np.median(crop(pics[0], box, 6).reshape(-1, 3), 0)
        tint = Image.fromarray(np.uint8(col * im[..., 3:] + back * (1 - im[..., 3:])))
        fit = lambda z: z.resize((max(1, round(z.width * H / z.height)), H), Image.LANCZOS)
        rows.append((q["id"], p[q["id"]]["name"], fit(ref), fit(tint)))
    if not rows:
        stop("chưa part nào có draft để so")
    W = max(x.width + y.width for *_, x, y in rows) + 12
    out = Image.new("RGB", (W, len(rows) * (H + 20)), "#1a1d22")
    g = ImageDraw.Draw(out)
    for n, (i, name, x, y) in enumerate(rows):
        out.paste(x, (0, n * (H + 20) + 18)); out.paste(y, (x.width + 12, n * (H + 20) + 18))
        g.text((4, n * (H + 20) + 3), f"{i}   ref | nháp", fill="#ffe08a")
    out.save(a.out)
    print(a.out, out.size, "Che màu đi rồi hỏi từng hàng: cùng số mảng, cùng chỗ dày mỏng, cùng lỗ thủng, cùng mép sắc và mép mất không? Ghi vào score.")


def grey(a):
    """Xám = vị trí trên dải màu, alpha = chỗ có hình. In dải màu để tô lại và độ lệch sau khi tô."""
    im = np.asarray(Image.open(a.src).convert("RGBA"), np.float32) / 255
    try:
        t, pos, col, err = shades.split(im[..., :3], im[..., 3])
    except ValueError as e:
        stop(f"{a.src}: {e}")
    Image.fromarray(np.uint8(np.dstack([t, im[..., 3]]) * 255 + .5), "LA").save(a.out)
    print(a.out)
    print("Bước Texture:", json.dumps({"ramp": [[round(x, 2), h] for x, h in zip(pos, shades.hexes(col))]}))
    print("effect.json:", json.dumps({"ramp": shades.ramp(pos, col)}))
    print(f"Tô lại lệch trung bình {err:.0f}/255." + (" Texture gốc có hai sắc khác nhau ở cùng độ sáng, một dải màu không giữ được: tách thành hai lớp xám." if err > 16 else " Một dải màu là đủ."))


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    desk(__doc__, "texture", draft, audit, {
        "look": ([("folder", {}), ("out", {}), ("--part", {"help": "chỉ soi các part này, cách nhau dấu phẩy"})], look),
        "compare": ([("folder", {}), ("plan", {}), ("out", {}), ("--part", {"help": "chỉ so các part này, cách nhau dấu phẩy"})], compare),
        "grey": ([("src", {}), ("out", {})], grey)})
