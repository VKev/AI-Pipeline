"""So bản dựng với bản phân tích và với ref, từng khối một.

  python likeness.py plan    effect.json INPUT_DIR                 số đếm, biên độ, nhịp sinh: phân tích nói một đằng, dựng một nẻo thì báo
  python likeness.py regions effect.json INPUT_DIR                 ghi khung `regions` vào effect.json từ các part hero (ảnh nào, hộp nào)
  python likeness.py sheet   effect.json RA.html INPUT_DIR SO.png  mỗi vùng một hàng: ref | bản dựng | hình ref | hình dựng, kèm số đo
  python likeness.py layers  effect.json RA.html INPUT_DIR SO.png --only VÙNG   mỗi vùng một hàng: ref | từng lớp của vùng chụp riêng | cả vùng

`regions` trong effect.json: {"id", "name", "ref": ảnh từ 1, "box": [x, y, w, h], "parts": [...], "same": "giống ở đâu", "off": "còn khác ở đâu", "ok": true|false}
publish từ chối khi một vùng chưa chấm. Vùng ok false hiện trên trang là "chưa đạt", không được giấu trong note.
"""
import argparse, base64, io, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import Book, layers_of

SOFT = ("plume", "haze", "swirl")
MASS = ("plume", "swirl", "crystal", "hang", "plate", "shell", "prop")


def pct(v, k):
    v = sorted(v)
    return v[min(len(v) - 1, int(k * len(v)))] if v else 0


def points(L):
    """hạt của một lớp: giờ sinh, đời, tốc độ đầu, cỡ (dải thì tính cả bề dày), ô vẽ"""
    out = []
    for p in (L.get("emit") or {}).get("points") or []:
        K, v = p.get("track") or [], None
        if len(K) > 1:
            (a, x), (b, y) = K[0], K[1]
            v = sum((i - j) ** 2 for i, j in zip(x, y)) ** .5 / max(b - a, 1e-3)
        out.append(((L.get("delay") or 0) + (p.get("delay") or 0), p.get("life") or L.get("life") or 0, v, (abs(p.get("len") or 0) * abs(p.get("wid") or 1)) ** .5 if p.get("path") else p.get("size") or p.get("len") or L.get("size") or 0, p.get("frame", 0)))
    return out


def families(b):
    return {f["id"]: f for f in (b.get("bbox") or {}).get("families") or []}


def plan(spec, folder):
    b = Book(folder)
    fam, parts = families(b), b.need("parts")["parts"]
    anim = {q["id"]: q for q in (b.get("animation") or {}).get("parts", [])}
    tex = {q["id"]: q for q in (b.get("texture") or {}).get("parts", [])}
    bad, seen, crowd = [], [], []
    for q in parts:
        mine = layers_of(q["id"], spec["layers"])
        if not mine:
            continue
        F = next((fam[k] for k in q.get("family") or [] if k in fam and fam[k]["kind"] in MASS + ("haze", "dust")), None)
        pts = [p for L in mine for p in points(L)]
        kind = F["kind"] if F else ""
        if kind in MASS and F.get("count") and pts and kind not in ("shell", "plate", "prop"):
            peak = max(sum(a <= t < a + l for a, l, *_ in pts) for t in {a + 1e-6 for a, *_ in pts})
            seen.append(f"{q['id']} {F['count']} trong ref → {peak} cùng lúc")
            if peak > 2.5 * F["count"] and not any(str(L.get("rhythm") or "").strip() for L in mine):
                bad.append(f"{q['id']} {q['name']}: ref đếm được {F['count']}, bản dựng có lúc {peak}. Bớt lại, hoặc ghi rhythm nói cách thêm mà vẫn giữ cụm và khoảng trống")
        if q.get("hero") and tex.get(q["id"], {}).get("need") == "draw":
            own = {(L.get("tex") or {}).get("main") for L in mine}
            if not any(str(k or "").startswith(q["id"].lower()) for k in own):
                bad.append(f"{q['id']} {q['name']}: hình chính phải có texture riêng, đang dùng {', '.join(sorted(map(str, own)))}")
        for x in anim.get(q["id"], {}).get("tech", []):
            k = x["id"]
            if k in ("flow", "warp") and x.get("amount"):
                got = max((((L.get("params") or {}).get(k) or [0])[0] for L in mine), default=0)
                if got < .6 * x["amount"]:
                    bad.append(f"{q['id']}: {k} dựng {got:g} mà bước Animation ghi {x['amount']:g}. Lấy đúng số, hoặc sửa lại bước đó")
            if k in ("flipbook", "morph") and not any(L.get("morph") or any(p.get("path2") for p in (L.get("emit") or {}).get("points") or [] if isinstance(p, dict)) or (L.get("frame") and not {"pick", "hold"} & set(L["frame"])) for L in mine):
                bad.append(f"{q['id']}: bước Animation ghi {k} mà không lớp nào đổi khung, đường bao đứng yên")
        if kind in SOFT and len(pts) >= 5:
            life, spd, size = [p[1] for p in pts], [p[2] for p in pts if p[2]], [p[3] for p in pts]
            ring = all(L.get("lay") for L in mine)      # vẽ lại cùng một vòng quanh một tâm: cỡ do vật ở giữa quyết định, đổi ở đời, tốc độ, bề dày
            for name, v in (("đời", life), ("tốc độ", spd), *([] if ring else [("cỡ", size)])):
                if len(v) > 4 and pct(v, .9) / max(pct(v, .1), 1e-6) < 1.6:
                    bad.append(f"{q['id']} {q['name']}: {name} gần như nhau ({pct(v, .1):.2f}–{pct(v, .9):.2f}), cả đám đi như một. Chênh từ 1,6 lần")
            t = sorted(p[0] for p in pts)
            gap = [y - x for x, y in zip(t, t[1:]) if y > x]
            if len(gap) > 6:
                m = sum(gap) / len(gap)
                cv = (sum((g - m) ** 2 for g in gap) / len(gap)) ** .5 / m
                if cv < .55:
                    bad.append(f"{q['id']} {q['name']}: sinh cách nhau gần đều (lệch {cv:.0%}), đọc ra băng chuyền. Sinh theo cơn")
            crowd.append((q["id"], len({p[4] for p in pts}), len(pts)))
    known = {q["id"] for q in parts}
    extra = [L["id"] for L in spec["layers"] if L["id"] not in known and not any(L["id"] in [x["id"] for x in layers_of(k, spec["layers"])] for k in known)]
    if extra:
        bad.append("Lớp không thuộc part nào: " + ", ".join(extra) + ". Thêm part ở bước Part rồi mới dựng")
    quiet = [L["id"] for L in spec["layers"] if L.get("note") or L.get("turnNote")]
    if len(quiet) > .2 * len(spec["layers"]):
        print(f"XEM LẠI {len(quiet)}/{len(spec['layers'])} lớp dùng note, turnNote để qua luật: {', '.join(quiet)}. Lời giải thích không làm hình đẹp lên: nhìn lại từng lớp")
    print("Số đếm:", "; ".join(seen) or "không có họ khối nào")
    if crowd:
        print("Khói:", "; ".join(f"{i} {n} dáng cho {m} hạt" for i, n, m in crowd))
    return bad


def regions(spec, folder):
    b = Book(folder)
    p = b.need("parts")
    old = {r["id"]: r for r in spec.get("regions") or []}
    for q in p["parts"]:
        if not q.get("hero") or q["id"] in old or any(q["id"] in r.get("parts", []) for r in old.values()):
            continue
        k = max(range(len(q["union"])), key=lambda k: (q["union"][k] or [0, 0, 0, 0])[2] * (q["union"][k] or [0, 0, 0, 0])[3])
        if q["union"][k]:
            old[q["id"]] = {"id": q["id"], "name": q["name"], "ref": k + 1, "box": [int(v) for v in q["union"][k][:4]], "parts": [q["id"]], "same": "", "off": "", "ok": False}
    return list(old.values())


def ungraded(spec):
    """lý do chưa đưa lên trang được"""
    if not spec.get("refs"):
        return []
    R = spec.get("regions") or []
    if not R:
        return ["chưa so từng vùng với ref: chạy likeness.py regions rồi likeness.py sheet, nhìn và chấm"]
    return [f"vùng {r['id']} {r.get('name', '')}: chưa ghi same, off, ok" for r in R if not (str(r.get("same", "")).strip() and str(r.get("off", "")).strip() and isinstance(r.get("ok"), bool))]


def sheet(spec, page, folder, out, only=None):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    from page import Browser
    b = Book(folder)
    refs = [Image.open(io.BytesIO(base64.b64decode(q["src"].split(",", 1)[1]))).convert("RGB") for q in b.need("bbox")["images"]]
    W, H = refs[0].size
    rows, S = [], 380
    br = Browser(page)
    A = lambda im: np.asarray(im, np.float32)
    try:
        for r in spec.get("regions") or []:
            if only and r["id"] not in only:
                continue
            x, y, w, h = r["box"]
            t = spec["refs"][r["ref"] - 1]["t"]
            snap = lambda show: Image.open(io.BytesIO(base64.b64decode(br.p.evaluate("([t,on,w,h])=>{lab.resize(w,h);lab.draw(t,{cam:S.cameras.game||Object.values(S.cameras)[0],bg:'stage',person:true,show:on?undefined:()=>false});return $lab.toDataURL('image/png')}", [t, show, W, H]).split(",")[1]))).convert("RGB").crop((x, y, x + w, y + h))
            ref, got, bare = refs[r["ref"] - 1].crop((x, y, x + w, y + h)), snap(True), snap(False)
            low = refs[r.get("base", 0)].crop((x, y, x + w, y + h)) if r.get("base", 1 if r["ref"] > 1 else None) is not None and r["ref"] > 1 else None
            soft = lambda im: im.filter(ImageFilter.GaussianBlur(max(1.2, min(w, h) / 90)))
            line = lambda im: A(im.convert("L")) - A(im.convert("L").filter(ImageFilter.GaussianBlur(max(2, min(w, h) / 40))))
            m1 = np.abs(A(soft(ref)) - A(soft(low))).max(-1) > 22 if low is not None else line(ref) > 5
            m2 = np.abs(A(soft(got)) - A(soft(bare))).max(-1) > 22
            share = lambda m: float(m.mean())
            iou = float((m1 & m2).sum() / max(1, (m1 | m2).sum()))
            e1, e2 = float(np.abs(line(ref)).mean()), float(np.abs(line(got)).mean())
            say = f"phủ {share(m1):.0%} / {share(m2):.0%}, trùng hình {iou:.0%}, nét {e1:.1f} / {e2:.1f}, sáng {A(ref).mean():.0f} / {A(got).mean():.0f}"
            r["measured"] = say
            k = S / max(w, h)
            fit = lambda im: im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
            rows.append((r, say, [fit(ref), fit(got), fit(Image.fromarray(np.uint8(np.clip(line(ref) * 5 + 90, 0, 255)))).convert("RGB"), fit(Image.fromarray(np.uint8(np.clip(line(got) * 5 + 90, 0, 255)))).convert("RGB")]))
            print(f"{r['id']:8} {r.get('name', '')[:34]:34} ref / dựng: {say}")
    finally:
        br.close()
    if not rows:
        sys.exit("chưa có regions để so")
    im = Image.new("RGB", (4 * (S + 6), sum(q[2][0].height + 24 for q in rows)), (30, 34, 40))
    g, y = ImageDraw.Draw(im), 0
    for r, say, cells in rows:
        g.text((6, y + 5), f"{r['id']} ref {r['ref']} | dung | net ref | net dung", fill=(255, 226, 130))
        for j, c in enumerate(cells):
            im.paste(c, (j * (S + 6), y + 22))
        y += cells[0].height + 24
    im.save(out)
    print(out, im.size)


def layers(spec, page, folder, out, only=None):
    """tách từng lớp của một vùng: nét lệch chỗ, thiếu đoạn, méo vì dải quá rộng chỉ lộ ra khi đứng một mình"""
    from PIL import Image, ImageDraw
    from page import Browser
    refs = [Image.open(io.BytesIO(base64.b64decode(q["src"].split(",", 1)[1]))).convert("RGB") for q in Book(folder).need("bbox")["images"]]
    W, H = refs[0].size
    rows, S = [], 360
    br = Browser(page)
    try:
        for r in spec.get("regions") or []:
            if only and r["id"] not in only:
                continue
            x, y, w, h = r["box"]
            t = spec["refs"][r["ref"] - 1]["t"]
            ids = [L["id"] for q in r["parts"] for L in layers_of(q, spec["layers"])]
            k = S / max(w, h)
            fit = lambda im: im.crop((x, y, x + w, y + h)).resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
            snap = lambda i: Image.open(io.BytesIO(base64.b64decode(br.p.evaluate("([t,i,w,h])=>{lab.resize(w,h);lab.draw(t,{cam:S.cameras.game||Object.values(S.cameras)[0],bg:'stage',person:true,show:i?(q=>q===i):undefined});return $lab.toDataURL('image/png')}", [t, i, W, H]).split(",")[1]))).convert("RGB")
            rows.append((r["id"], ["ref"] + ids + ["ca vung"], [fit(refs[r["ref"] - 1])] + [fit(snap(i)) for i in ids + [None]]))
    finally:
        br.close()
    if not rows:
        sys.exit("chưa có regions để tách")
    im = Image.new("RGB", (max(sum(c.width + 6 for c in q[2]) for q in rows), sum(q[2][0].height + 24 for q in rows)), (30, 34, 40))
    g, y = ImageDraw.Draw(im), 0
    for name, tags, cells in rows:
        x = 0
        for tag, c in zip(tags, cells):
            g.text((x + 4, y + 5), f"{name} {tag}", fill=(255, 226, 130))
            im.paste(c, (x, y + 22))
            x += c.width + 6
        y += cells[0].height + 24
    im.save(out)
    print(out, im.size)


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("plan", "regions", "sheet", "layers"))
    ap.add_argument("src")
    ap.add_argument("rest", nargs="+")
    ap.add_argument("--only", help="chỉ các vùng này, cách nhau dấu phẩy")
    a = ap.parse_args()
    f = Path(a.src)
    spec = json.loads(f.read_text(encoding="utf-8"))
    if a.cmd == "plan":
        bad = plan(spec, a.rest[0])
        for t in bad:
            print("LỆCH", t)
        sys.exit(1 if bad else 0)
    if a.cmd == "regions":
        spec["regions"] = regions(spec, a.rest[0])
        print(f"{len(spec['regions'])} vùng. Vùng nào hộp lệch thì sửa tay, thêm vùng cho chỗ mắt nhìn vào mà chưa có part hero")
    elif a.cmd == "layers":
        return layers(spec, a.rest[0], a.rest[1], a.rest[2], a.only.split(",") if a.only else None)
    else:
        sheet(spec, a.rest[0], a.rest[1], a.rest[2], a.only.split(",") if a.only else None)
    f.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
