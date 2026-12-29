"""So bản dựng với bản phân tích và với ref, từng khối một.

  python likeness.py plan    effect.json INPUT_DIR                 số đếm, biên độ, nhịp sinh: phân tích nói một đằng, dựng một nẻo thì báo
  python likeness.py regions effect.json INPUT_DIR                 ghi khung `regions` vào effect.json từ các part hero (ảnh nào, hộp nào)
  python likeness.py sheet   effect.json RA.html INPUT_DIR SO.png  mỗi vùng ba lúc (sinh, đỉnh, tan), mỗi lúc một hàng: ref | bản dựng | nét ref | nét dựng, kèm lời phán của máy
  python likeness.py frames  effect.json RA.html INPUT_DIR SO.png  cả khung hình ở MỌI ảnh ref: khung nào chưa giống, vì sao; tờ ảnh là tám khung tệ nhất
  python likeness.py sizes   effect.json RA.html INPUT_DIR            từng part đứng riêng: cỡ, chỗ, giờ trên màn hình so với hộp của bước Part. Chạy trước sheet: sai cỡ gấp rưỡi thì chấm hình là vô ích
  python likeness.py layers  effect.json RA.html INPUT_DIR SO.png --only VÙNG   mỗi vùng một hàng: ref | từng lớp của vùng chụp riêng | cả vùng

`regions` trong effect.json: {"id", "name", "ref": ảnh từ 1, "box": [x, y, w, h], "at": [các ảnh ref để đo, bỏ trống thì tự chọn ba lúc], "scatter": true khi là hạt rải,
"parts": [...], "same": "giống ở đâu", "off": "còn khác ở đâu", "ok": true|false}
Số đo và ngưỡng nằm ở alike.py. Người chấm chỉ được hạ điểm, không được nâng: máy đo TRƯỢT ở quá nửa số lúc thì ghi ok false, trang hiện "chưa đạt". Không nới ngưỡng để qua:
ngưỡng chỉ đổi khi chính ref đo với ref (hai khung kề nhau) cũng trượt, và phải ghi lý do cạnh số.
Riêng vùng nhiễu, hạt rải (`scatter`, hoặc mọi lớp của vùng cắt bằng params.noise) thì sai chỗ, lệch số đốm chỉ là NHẮC, vì hai lần chạy nhiễu không bao giờ trùng nhau.
publish từ chối khi: vùng chưa đo hoặc chưa chấm, bản dựng đổi sau lần đo, TRƯỢT mà ghi ok, `off` còn nói thiếu mà ghi ok, chưa chạy sizes, chưa chạy frames, chưa chạy feel.py power.
"""
import argparse, base64, csv, hashlib, io, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import Book, layers_of

SOFT = ("plume", "haze", "swirl")
MASS = ("plume", "swirl", "spray", "crystal", "hang", "plate", "shell", "prop")


def pct(v, k):
    v = sorted(v)
    return v[min(len(v) - 1, int(k * len(v)))] if v else 0


def gust_size(p):
    """cỡ của dải bám gió: cung quét nhân bán kính, rồi trung bình với bề rộng"""
    g = p["gust"]
    one = lambda v, k: v[k] if isinstance(v, list) and len(v) > k else 0
    r = one(g.get("r"), 0) if isinstance(g.get("r"), list) else g.get("r") or 1
    return (abs(one(g.get("a"), 1)) * .01745 * r * abs(p.get("wid") or .1)) ** .5


def points(L):
    """hạt của một lớp: giờ sinh, đời, tốc độ đầu, cỡ (dải thì tính cả bề dày), ô vẽ"""
    out = []
    for p in (L.get("emit") or {}).get("points") or []:
        K, v = p.get("track") or [], None
        if len(K) > 1:
            (a, x), (b, y) = K[0], K[1]
            v = sum((i - j) ** 2 for i, j in zip(x, y)) ** .5 / max(b - a, 1e-3)
        out.append(((L.get("delay") or 0) + (p.get("delay") or 0), p.get("life") or L.get("life") or 0, v, gust_size(p) if p.get("gust") else (abs(p.get("len") or 0) * abs(p.get("wid") or 1)) ** .5 if p.get("path") else p.get("size") or p.get("len") or L.get("size") or 0, p.get("frame", 0)))
    return out


def families(b):
    return {f["id"]: f for f in (b.get("bbox") or {}).get("families") or []}


def runs(L):
    """trong lòng dải có gì chảy không: sợi trượt, UV cuộn, hoặc nét tự chạy dọc đường"""
    P, go = L.get("params") or {}, lambda c: isinstance(c, list) and len({json.dumps(k[1]) for k in c if isinstance(k, list) and len(k) > 1}) > 1
    pan = [abs(v) for k in ("panWarpMain", "panErodeMask") for v in (P.get(k) or [])]
    pts = [q for q in (L.get("emit") or {}).get("points") or [] if isinstance(q, dict)]
    if (P.get("noise") or {}).get("clock") == "each" or any(abs(v) > .02 for v in [*((P.get("noise") or {}).get("pan") or []), *((P.get("noise") or {}).get("bendPan") or [])]):      # nhiễu cắt trong mask: ô nhiễu trôi, hoặc mỗi hạt một chỗ nhiễu và mức hạ dần
        return True
    if any({"gust", "track"} & set(q) for q in pts) or L.get("spinCurve") or isinstance(L.get("head"), list) and L["head"][-1][1] > 1.15:      # cả nét tự chạy hoặc tự quay
        return True
    return go(L.get("flowCurve")) or go(L.get("dpz")) or max(pan, default=0) > .05 or bool((L.get("shell") or {}).get("flow"))


def own_tex(src):
    """id các texture vẽ riêng cho effect này, đọc từ tex/index.csv cạnh effect.json"""
    f = Path(src).parent / "tex" / "index.csv"
    return {r["id"] for r in csv.DictReader(open(f, encoding="utf-8-sig"))} if f.exists() else set()


def plan(spec, folder, drawn=()):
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
            if not any(str(k or "").startswith(q["id"].lower()) or k in drawn for k in own):
                bad.append(f"{q['id']} {q['name']}: hình chính phải có texture riêng, đang dùng {', '.join(sorted(map(str, own)))}")
        band = [L for L in mine if L.get("mesh") == "path" and (L["life"] if isinstance(L.get("life"), (int, float)) else max(L.get("life") or [0])) >= .25]
        if q.get("hero") and band and not any(map(runs, mine)):
            bad.append(f"{q['id']} {q['name']}: dải chính mà lòng dải không có gì chảy (flowCurve, dpz, panWarpMain đều đứng yên), nhìn ra tấm dán. Tách ảnh hình khỏi ảnh vân: references/techniques.md, mục Mask chồng")
        for x in anim.get(q["id"], {}).get("tech", []):
            k = x["id"]
            if k == "masked" and not any(L.get("family") == "water" or runs(L) for L in mine):
                bad.append(f"{q['id']}: bước Animation ghi vân trượt trong mask mà bản dựng không có lớp nào trượt")
            if k == "drain" and not any(L.get("gone") or isinstance(L.get("tail"), list) or isinstance(L.get("head"), list) for L in mine):
                bad.append(f"{q['id']}: bước Animation ghi đuôi rút dần mà bản dựng tắt cả tấm một lúc")
            if k in ("flow", "warp") and x.get("amount"):
                got = max((((L.get("params") or {}).get(n) or [0])[0] for L in mine for n in ((k, "curl") if k == "warp" else (k,))), default=0)      # curl cũng là nhiễu đẩy UV
                if got < .6 * x["amount"]:
                    bad.append(f"{q['id']}: {k} dựng {got:g} mà bước Animation ghi {x['amount']:g}. Lấy đúng số, hoặc sửa lại bước đó")
            if k == "strata":
                run = sorted({round(abs(v), 3) for L in mine for v in [(L.get("shell") or {}).get("flow") or max(((L.get("params") or {}).get("panWarpMain") or [0]), key=abs)] if v})
                if len(run) < len(x["layers"]):
                    bad.append(f"{q['id']} {q['name']}: bước Animation ghi {len(x['layers'])} tầng lệch tốc mà bản dựng chỉ có {len(run)} tốc độ khác nhau ({', '.join(map(str, run)) or 'đứng yên'})")
            if k == "vectors" and not any((L.get("params") or {}).get("drift") for L in mine):
                bad.append(f"{q['id']}: bước Animation ghi trôi theo vector mà không lớp nào có params.drift. Trộn hai ô không có hướng trôi thì ra hai hình chồng nhau")
            sway = any(runs(L) or (L.get("params") or {}).get("curl") or (L.get("params") or {}).get("warp") or (L.get("params") or {}).get("flow") or isinstance(L.get("dpx"), (list, dict, str)) for L in mine)
            if k in ("flipbook", "morph", "vectors") and sway:                       # dựng bằng nhiễu và thời gian thay cho vẽ theo khung: tốt hơn, không phải lệch
                continue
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
    tie, mains = b.need("parts").get("links") or [], lambda i: {str((L.get("tex") or {}).get("main")) for L in layers_of(i, spec["layers"])} - {"None", "white"}
    for a, s, k, level in tie:
        x, y = mains(a), mains(s)
        if level in ("component", "part", "drawing") and x and y and not x & y:
            bad.append(f"{a}: bước Part ghi {k}, dùng lại hình của {s}, mà bản dựng vẽ hai texture ({', '.join(sorted(x))} và {', '.join(sorted(y))}). Dùng chung một nguồn, hoặc bỏ mục đó ở bước Part")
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


def seal(spec, base=None):
    """dấu của bản dựng: lớp, hậu kỳ, và cả nội dung texture, mesh vẽ riêng"""
    h = hashlib.sha1(json.dumps([spec.get(k) for k in ("layers", "groups", "lamp", "bloom", "fire", "lights", "post", "stage")], sort_keys=True).encode())
    if base:
        for f in sorted([*Path(base).glob("tex/*"), *Path(base).glob("mesh/*")]):
            if f.suffix in (".png", ".webp", ".obj"):
                h.update(f.name.encode() + hashlib.sha1(f.read_bytes()).digest())
    return h.hexdigest()[:12]


LACK = re.compile(r"(không|chưa) (dựng|vẽ|có|thấy)|thiếu|bỏ qua|mất hẳn", re.I)


PLACE = ("khớp hình", "đốm sáng", "nét nhỏ")


def loose(spec, r):
    """vùng không bao giờ trùng chỗ với ref: hạt rải, hoặc mọi lớp đều cắt bằng nhiễu"""
    mine = [L for q in r.get("parts") or [] for L in layers_of(q, spec["layers"])]
    return bool(r.get("scatter")) or bool(mine) and all((L.get("params") or {}).get("noise") for L in mine)


def hard(m, free=False):
    """lỗi đủ nặng để chặn chữ ok: trượt ở quá nửa số lúc đo. Vùng nhiễu, hạt rải (free) thì bỏ qua lỗi về chỗ và số đốm; hình vẽ sẵn thì không bỏ gì"""
    return [t for t in m.get("bad") or [] if not (free and t.startswith(PLACE)) and len(t.split(" ở ảnh ", 1)[-1].split(":", 1)[0].split(",")) * 2 > m.get("of", 1)]


def ungraded(spec, base=None):
    """lý do chưa đưa lên trang được"""
    if not spec.get("refs"):
        return []
    R, now, out = spec.get("regions") or [], seal(spec, base), []
    if not R:
        return ["chưa so từng vùng với ref: chạy likeness.py regions rồi likeness.py sheet, nhìn và chấm"]
    for r in R:
        w, m = f"vùng {r['id']} {r.get('name', '')}: ", r.get("machine") or {}
        if not (str(r.get("same", "")).strip() and str(r.get("off", "")).strip() and isinstance(r.get("ok"), bool)):
            out.append(w + "chưa ghi same, off, ok")
        if not m:
            out.append(w + "chưa đo bằng likeness.py sheet")
        elif m["seal"] != now:
            out.append(w + "bản dựng đã đổi sau lần đo, chạy lại likeness.py sheet")
        elif r.get("ok") and hard(m, loose(spec, r)):
            out.append(w + "ghi ok mà máy đo trượt (" + "; ".join(hard(m, loose(spec, r))) + "). Sửa hình ở bước đầu tiên sai, hoặc ghi ok false")
        if r.get("ok") and LACK.search(str(r.get("off"))):
            out.append(w + f"ghi ok mà off nói còn thiếu: “{r['off']}”. Dựng nốt, hoặc ghi ok false")
    Z = spec.get("sizes") or {}
    if Z.get("seal") != now:
        out.append("chưa so cỡ, chỗ, giờ từng part với phân tích trên bản dựng này: chạy likeness.py sizes")
    F = spec.get("frames_vs_ref") or {}
    if F.get("seal") != now:
        out.append("chưa so mọi khung ref với bản dựng này: likeness.py frames")
    if len(spec["refs"]) >= 4 and (spec.get("power") or {}).get("seal") != now:
        out.append("chưa đo tổng sáng, quầng, độ gắt theo thời gian của bản dựng này: feel.py power")
    return out


def whole(spec):
    """hai dòng máy ghi lên trang, người dựng không sửa được"""
    out, F, P, Z = [], spec.get("frames_vs_ref"), spec.get("power"), spec.get("sizes")
    if Z:
        out.append({"line": "Cỡ, chỗ, giờ từng part so với phân tích", "ok": len(Z["bad"]) <= .1 * Z["of"], "text": f"{Z['of'] - len(Z['bad'])}/{Z['of']} part khớp." + (" Lệch: " + "; ".join(Z["bad"][:12]) + ("…" if len(Z["bad"]) > 12 else "") + "." if Z["bad"] else "")})
    if F:
        out.append({"line": "Mọi khung so với ref", "ok": F["pass"] >= .8 * F["of"], "text": f"{F['pass']}/{F['of']} khung ref đạt." + (f" Hay trượt nhất: {F['why']}. Tệ nhất: {F['worst']}." if F["pass"] < F["of"] else "")})
    if P:
        out.append({"line": "Tổng sáng, quầng, độ gắt theo thời gian", "ok": not P["bad"], "text": P["say"] + (" Lệch: " + "; ".join(P["bad"]) + "." if P["bad"] else "")})
    return out


def moments(spec, r, union):
    """ba lúc của vùng: vừa sinh, đỉnh, đang tan. Chốt hình theo một khung sáng nhất là lý do hay gặp nhất khiến các khung khác sai"""
    if r.get("at"):
        return r["at"]
    on = [i + 1 for i in range(len(spec["refs"])) if any(u[i] for u in union)] if union else []
    if len(on) < 3:
        return [r["ref"]]
    return sorted({on[len(on) // 6], r["ref"], on[-1 - len(on) // 5]})


class Pair:
    """ref và bản dựng ở cùng giây, cùng camera"""
    def __init__(self, spec, page, folder, home=None):
        import numpy as np
        from PIL import Image
        from page import Browser
        self.spec, self.b, self.np = spec, Book(folder), np
        self.refs = [Image.open(io.BytesIO(base64.b64decode(q["src"].split(",", 1)[1]))).convert("RGB") for q in self.b.need("bbox")["images"]]
        self.size, self.br, self.kept = self.refs[0].size, Browser(page), {}
        n = len(self.refs)
        e = spec.get("empty")  # ảnh ref chưa có effect: nền thật; không có thì lấy trung vị các ảnh, dễ dính màu của effect
        self.base = np.asarray(self.refs[e - 1]) if e else np.median(np.stack([np.asarray(q) for q in self.refs[:: max(1, n // 12)]]), 0).astype(np.uint8)
        # video cắt cảnh: `shots[].plate` là ảnh nền sạch của từng đoạn, cạnh effect.json
        Z = [(q["time"], np.asarray(Image.open(Path(home) / q["plate"]).convert("RGB").resize(self.size))) for q in spec.get("shots") or [] if q.get("plate") and home]
        self.back = lambda i: min(Z, key=lambda z: max(z[0][0] - spec["refs"][i - 1]["t"], spec["refs"][i - 1]["t"] - z[0][1], 0))[1] if Z else self.base

    def got(self, t, on=True):
        from PIL import Image
        k = (round(t, 4) if on else None if not self.spec.get("shots") else (round(t, 4), 0))
        if k not in self.kept:
            d = self.br.p.evaluate("([t,on,w,h])=>{lab.resize(w,h);lab.draw(t,{cam:lab.view(S.cameras.game||Object.values(S.cameras)[0],t),bg:'stage',person:true,post:on?null:false,show:on?undefined:()=>false});return $lab.toDataURL('image/png')}", [t, on, *self.size])
            self.kept[k] = Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGB")
        return self.kept[k]

    def near(self, i):
        """khung ref kế bên nếu cách không quá 0,07 giây"""
        T = [q["t"] for q in self.spec["refs"]]
        k = min((j for j in range(len(T)) if j != i - 1), key=lambda j: abs(T[j] - T[i - 1]), default=None)
        return self.refs[k] if k is not None and abs(T[k] - T[i - 1]) <= .07 else None

    def judge(self, i, box, scatter=False, small=1):
        from alike import judge
        from PIL import Image
        x, y, w, h = box
        cut = lambda im: self.np.asarray((im if isinstance(im, Image.Image) else Image.fromarray(im)).crop((x, y, x + w, y + h)).resize((max(8, round(w * small)), max(8, round(h * small))), Image.BOX))
        t, n = self.spec["refs"][i - 1]["t"], self.near(i)
        return judge(cut(self.refs[i - 1]), cut(self.got(t)), cut(self.back(i)), cut(self.got(t, False)), cut(n) if n is not None else None, scatter, self.size[0] * small)


def sheet(spec, page, folder, out, only=None, base=None):
    from alike import NAME
    from PIL import Image, ImageDraw, ImageFilter
    P, S, rows = Pair(spec, page, folder, base), 380, []
    np, W = P.np, P.size[0]
    union = {q["id"]: q["union"] for q in P.b.need("parts")["parts"]}
    A = lambda im: np.asarray(im, np.float32)
    line = lambda im: A(im.convert("L")) - A(im.convert("L").filter(ImageFilter.GaussianBlur(4 * W / 1280)))
    try:
        for r in spec.get("regions") or []:
            if only and r["id"] not in only:
                continue
            say, bad, x, y, w, h = [], {}, *r["box"]
            for i in moments(spec, r, [union[k] for k in r["parts"] if k in union]):
                q = P.judge(i, r["box"], r.get("scatter", False))
                say.append(f"ảnh {i} {'đạt' if q['ok'] else 'TRƯỢT'}: {q['say']}")
                for c, why in q["bad"]:
                    bad.setdefault(c, (why, []))[1].append(i)
                k = S / max(w, h)
                fit = lambda im: im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
                a, c = (im.crop((x, y, x + w, y + h)) for im in (P.refs[i - 1], P.got(spec["refs"][i - 1]["t"])))
                rows.append((f"{r['id']} ref {i} {'dat' if q['ok'] else 'TRUOT'}", [fit(a), fit(c)] + [fit(Image.fromarray(np.uint8(np.clip(line(z) * 5 + 90, 0, 255)))).convert("RGB") for z in (a, c)]))
            r["measured"] = " | ".join(say)
            r["machine"] = {"seal": seal(spec, base), "ok": not bad, "of": len(say), "bad": [f"{NAME[c]} ở ảnh {', '.join(map(str, v))}: {why}" for c, (why, v) in bad.items()]}
            print(f"{'ĐẠT  ' if not bad else 'TRƯỢT' if hard(r['machine'], loose(spec, r)) else 'NHẮC '} {r['id']} {r.get('name', '')}\n    " + "\n    ".join(say) + "".join(f"\n    → {t}" for t in r["machine"]["bad"]))
    finally:
        P.br.close()
    if not rows:
        sys.exit("chưa có regions để so")
    im = Image.new("RGB", (4 * (S + 6), sum(q[1][0].height + 24 for q in rows)), (30, 34, 40))
    g, y = ImageDraw.Draw(im), 0
    for name, cells in rows:
        g.text((6, y + 5), name + " | dung | net ref | net dung", fill=(255, 226, 130))
        for j, c in enumerate(cells):
            im.paste(c, (j * (S + 6), y + 22))
        y += cells[0].height + 24
    im.save(out)
    print(out, im.size)


def frames(spec, page, folder, out, base=None):
    """cả khung hình ở mọi ảnh ref, trong hộp mà effect có mặt"""
    from collections import Counter
    from alike import NAME
    from PIL import Image, ImageDraw
    P, rows, why = Pair(spec, page, folder, base), [], Counter()
    np, (W, H) = P.np, P.size
    z = 640 / W
    try:
        for i in range(1, len(P.refs) + 1):
            a, c, bare = (np.asarray(im if isinstance(im, Image.Image) else Image.fromarray(im), np.float32) for im in (P.refs[i - 1], P.got(spec["refs"][i - 1]["t"]), P.back(i)))
            on = (np.abs(a - bare).max(-1) > 24) | (np.abs(c - np.asarray(P.got(spec["refs"][i - 1]["t"] if spec.get("shots") else 0, False), np.float32)).max(-1) > 24)
            if on.mean() < .002:                                     # khung chưa có gì hoặc đã tan hết
                continue
            ys, xs = np.where(on)
            (x0, x1), (y0, y1) = np.percentile(xs, [1, 99]), np.percentile(ys, [1, 99])
            box = [max(0, int(x0) - 20), max(0, int(y0) - 20)]
            box += [max(120, min(W, int(x1) + 20) - box[0]), max(120, min(H, int(y1) + 20) - box[1])]
            q = P.judge(i, box, small=z)
            why.update(c for c, _ in q["bad"])
            rows.append((len(q["bad"]), -q["num"]["shape"], i, box, q))
            print(f"ảnh {i:2d} {spec['refs'][i - 1]['t']:6.3f} s {'đạt  ' if q['ok'] else 'TRƯỢT'} {q['say']}" + (" → " + "; ".join(NAME[c] for c, _ in q["bad"]) if q["bad"] else ""))
        worst = sorted(rows, key=lambda q: q[:2], reverse=True)[:8]
        spec["frames_vs_ref"] = {"seal": seal(spec, base), "of": len(rows), "pass": sum(not q[0] for q in rows), "why": ", ".join(f"{NAME[c]} ({n} khung)" for c, n in why.most_common(3)), "worst": ", ".join(f"ảnh {q[2]}" for q in worst if q[0])}
        im = Image.new("RGB", (4 * 480 + 18, 2 * (2 * round(480 * H / W) + 26)), (30, 34, 40))
        g, h = ImageDraw.Draw(im), round(480 * H / W)
        for k, (_, _, i, _, q) in enumerate(worst):
            x, y = k % 4 * 486, k // 4 * (2 * h + 26)
            for j, c in enumerate((P.refs[i - 1], P.got(spec["refs"][i - 1]["t"]))):
                im.paste(c.resize((480, h), Image.LANCZOS), (x, y + 20 + j * h))
            g.text((x + 4, y + 4), f"ref {i} (tren) / dung (duoi)", fill=(255, 226, 130))
        im.save(out)
    finally:
        P.br.close()
    F = spec["frames_vs_ref"]
    print(f"{F['pass']}/{F['of']} khung đạt. Hay trượt: {F['why'] or 'không'}\n{out}")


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
            snap = lambda i: Image.open(io.BytesIO(base64.b64decode(br.p.evaluate("([t,i,w,h])=>{lab.resize(w,h);lab.draw(t,{cam:lab.view(S.cameras.game||Object.values(S.cameras)[0],t),bg:'stage',person:true,show:i?(q=>q===i):undefined});return $lab.toDataURL('image/png')}", [t, i, W, H]).split(",")[1]))).convert("RGB")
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


def sizes(spec, page, folder, base=None):
    """từng part đứng riêng trên màn hình, ở đúng camera và giây của ref, so với hộp mà bước Part đã khoanh.
    Hộp là số đo độc lập với bản dựng, nên bắt được thứ mắt hay bỏ qua: to gấp rưỡi, lệch chỗ, sinh sớm, tan muộn, mất hẳn."""
    import numpy as np
    from PIL import Image
    from page import Browser
    b = Book(folder); W, H = Image.open(io.BytesIO(base64.b64decode(b.need("bbox")["images"][0]["src"].split(",", 1)[1]))).size
    k = min(1, 640 / W); w, h, n, T = round(W * k), round(H * k), len(spec["refs"]), [q["t"] for q in spec["refs"]]
    br, blank, bad, of = Browser(page), {}, [], 0
    def snap(t, ids):
        d = br.p.evaluate("([t,ids,w,h])=>{lab.resize(w,h);lab.draw(t,{cam:lab.view(S.cameras.game||Object.values(S.cameras)[0],t),bg:'stage',person:false,post:false,show:q=>ids.includes(q)});return $lab.toDataURL('image/png')}", [t, ids, w, h])
        return np.asarray(Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGB")).astype(np.int16)
    def seen(i, ids):
        t = T[i]
        if i not in blank:
            blank[i] = snap(t, [])
        d = np.abs(snap(t, ids) - blank[i]).max(2)
        return d
    def box(d):
        """hộp của phần đọc ra là hình: quầng mờ quanh hình không tính"""
        top = np.percentile(d, 99.9)
        if d.max() < 24:
            return None
        y, x = np.nonzero(d > max(20, .38 * max(top, .6 * d.max())))
        if len(x) < 4:
            return None
        a, c, e, g = np.percentile(x, 1), np.percentile(x, 99), np.percentile(y, 1), np.percentile(y, 99)
        return [a / k, e / k, (c - a + 1) / k, (g - e + 1) / k]
    try:
        for q in b.need("parts")["parts"]:
            U = (q.get("union") or [])[:n]; ids = [L["id"] for L in layers_of(q["id"], spec["layers"])]
            on = [i for i, u in enumerate(U) if u]
            if not ids or not on:
                continue
            of += 1
            big = sorted(on, key=lambda i: -U[i][2] * U[i][3]); pick = sorted({big[0], big[len(big) // 3]})
            say, lost = [], 0
            for i in pick:
                g, u = box(seen(i, ids)), U[i]
                if g is None:
                    lost += 1
                    continue
                r = ((g[2] * g[3]) / max(1, u[2] * u[3])) ** .5; o = np.hypot(g[0] + g[2] / 2 - u[0] - u[2] / 2, g[1] + g[3] / 2 - u[1] - u[3] / 2)
                say.append((i, r, o, max(u[2], u[3], 24)))
            word = []
            if lost == len(pick):
                word.append(f"không thấy ở ảnh {', '.join(str(i + 1) for i in pick)}")
            if say:
                r = float(np.exp(np.median([np.log(max(x[1], .01)) for x in say]))); o = max(say, key=lambda x: x[2] / x[3])
                if not 1 / 1.5 <= r <= 1.5:
                    word.append(f"cỡ ×{r:.2f}")
                if o[2] > .5 * o[3] and o[2] > .02 * W:
                    word.append(f"lệch {o[2]:.0f} px ở ảnh {o[0] + 1}")
                # hai ảnh trước lúc sinh và sau lúc tan (cách không quá 0,2 s): phân tích nói không có mà bản dựng còn rõ
                full = max(1, np.percentile(seen(pick[0], ids), 99.9))
                for i, tag in ((on[0] - 2, "sinh sớm"), (on[-1] + 2, "tan muộn")):
                    j = on[0] if tag == "sinh sớm" else on[-1]
                    if 0 <= i < n and .05 <= abs(T[i] - T[j]) <= .2 and np.percentile(seen(i, ids), 99.9) > .5 * full:
                        word.append(f"{tag} (còn rõ ở ảnh {i + 1})")
            if word:
                bad.append(f"{q['id']} {', '.join(word)}")
    finally:
        br.close()
    spec["sizes"] = {"seal": seal(spec, base), "of": of, "bad": bad}
    for t in bad:
        print("LỆCH", t)
    print(f"{of - len(bad)}/{of} part khớp cỡ, chỗ, giờ với bước Part")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("plan", "regions", "sheet", "frames", "sizes", "layers"))
    ap.add_argument("src")
    ap.add_argument("rest", nargs="+")
    ap.add_argument("--only", help="chỉ các vùng này, cách nhau dấu phẩy")
    a = ap.parse_args()
    f = Path(a.src)
    spec = json.loads(f.read_text(encoding="utf-8"))
    if a.cmd == "plan":
        bad = plan(spec, a.rest[0], own_tex(f))
        for t in bad:
            print("LỆCH", t)
        sys.exit(1 if bad else 0)
    if a.cmd == "regions":
        spec["regions"] = regions(spec, a.rest[0])
        print(f"{len(spec['regions'])} vùng. Vùng nào hộp lệch thì sửa tay, thêm vùng cho chỗ mắt nhìn vào mà chưa có part hero")
    elif a.cmd == "layers":
        return layers(spec, a.rest[0], a.rest[1], a.rest[2], a.only.split(",") if a.only else None)
    elif a.cmd == "sizes":
        sizes(spec, a.rest[0], a.rest[1], f.parent)
    elif a.cmd == "frames":
        frames(spec, a.rest[0], a.rest[1], a.rest[2], f.parent)
    else:
        sheet(spec, a.rest[0], a.rest[1], a.rest[2], a.only.split(",") if a.only else None, f.parent)
    f.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
