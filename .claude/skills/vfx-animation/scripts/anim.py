"""Phân tích part nào phải động nhờ shader đổi texture, bằng kỹ thuật nào, rồi ghi vào trang chung.

  python anim.py init   INPUT_DIR anim.json    nháp từ dạng 3D, kiểu texture, họ nét và thời gian sống
  python anim.py check  INPUT_DIR anim.json    báo lỗi và chỗ đáng ngờ
  python anim.py render INPUT_DIR anim.json    ghi bước Animation vào INPUT_DIR/.output/vfx-pipeline-visualization.html, có mẫu chạy thử
  python anim.py plan   INPUT_DIR anim.json    lấy bản đang có trong trang ra để sửa tiếp

Để anim.json trong thư mục tạm, ngoài .output. Chỉ cần thư viện chuẩn của Python.
"""
import base64, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "vfx-pipeline-visualization" / "scripts"))
try:
    from book import desk, respace
except ImportError:
    sys.exit("Thiếu skill vfx-pipeline-visualization nằm cạnh vfx-animation: mọi skill VFX ghi chung vào trang của nó.")

TECH = json.loads((ROOT / "vfx-animation" / "assets" / "techniques.json").read_text(encoding="utf-8"))
FORMS = json.loads((ROOT / "vfx-3d" / "assets" / "forms.json").read_text(encoding="utf-8"))["forms"]
NOISE = ("cloud", "cell", "vein", "streak", "bubble", "blob", "pixel", "zigzag", "ink", "fire", "ridge", "bands", "shard", "crack", "wisp")
FAMILY = ("erosion", "flipbook", "gradient", "simple", "trail", "energy", "toon", "solid", "wind", "water", "splash")
BODY = ("vortex", "tube", "cone", "dome", "wall", "helix", "disc", "ring")   # mặt ôm kín: vân chạy tới đâu cũng không lộ mép
WHOLE = ("vortex", "tube", "cone", "dome", "wall")                          # thân: quay một tấm là nhìn ra nón sơn
SLOTS = ("main", "erode", "mask", "warp", "foam", "clip")
SOFT = {"plume", "haze", "swirl"}                          # họ khối mà đường bao phải đổi trong lúc sống


def rush(b, p, fps=30):
    """(quãng đường một khung ÷ bề ngang của nó, ảnh nào) khi vật rời chạy nhanh hơn nửa bề ngang mỗi khung"""
    clock = (b.space() or {}).get("clock")
    if not clock or len(clock) < 2:
        return None
    t = dict((int(q[0]), q[1]) for q in clock if float(q[0]).is_integer())
    boxes, top = {q["id"]: q["boxes"] for q in b.need("bbox")["tracks"]}, None
    for k, _ in p.get("members") or []:
        B = boxes.get(k) or []
        for i in range(len(B) - 1):
            if B[i] and B[i + 1] and i in t and i + 1 in t and 0 < t[i + 1] - t[i] <= .1:
                (x, y, w, h), (X, Y, W, H) = B[i][:4], B[i + 1][:4]
                if max(w / W, W / w, h / H, H / h) > 2:                    # đang nở, tâm hộp dời không phải là bay
                    continue
                v = float(((X + W / 2 - x - w / 2) ** 2 + (Y + H / 2 - y - h / 2) ** 2) ** .5) / ((t[i + 1] - t[i]) * fps) / max(1, min(w, h, W, H))
                if v > .5 and (top is None or v > top[0]):
                    top = (v, i + 1)
    return top


def seconds(b, p):
    """Thời gian thấy được và đời một hạt của từng part, đọc từ mô phỏng của bước 3D"""
    s = b.space()
    out = {}
    if not s or not s.get("items"):
        return out
    k = s.get("clock")

    def sec(t):
        if not isinstance(k, list):
            return t
        for (a, x), (c, y) in zip(k, k[1:]):
            if t <= c:
                return x + (y - x) * (t - a) / ((c - a) or 1)
        return k[-1][1]

    for a in respace(s, None, p)["items"]:
        t0, t1 = sec(a["q"][0][0]), sec(a["q"][-1][0])
        o = out.setdefault(a["p"], [t0, t1, []])
        o[0], o[1] = min(o[0], t0), max(o[1], t1)
        o[2].append(t1 - t0)
    return {i: (round(a, 2), round(z, 2), round(sorted(v)[len(v) // 2], 2), len(v)) for i, (a, z, v) in out.items()}


def draft(b):
    p = b.need("parts")
    late = b.stale()
    of = lambda k: {q["id"]: q for q in (b.get(k) or {}).get("parts", [])} if not late.get(k, {}).get("hard") else {}
    d3, tx = of("d3"), of("texture")
    if not d3 or not tx:
        print("Chưa có", " và ".join(n for n, v in (("bước 3D (vfx-3d)", d3), ("bước Texture (vfx-texture)", tx)) if not v) + ": nháp chỉ dựa vào chữ, sẽ kém sát hơn.")
    fam = {i: f["kind"] for f in (b.get("bbox") or {}).get("families") or [] for i in f["ids"]}
    time, out = seconds(b, p), []
    for q in p["parts"]:
        i = q["id"]
        F, T = d3.get(i, {}), tx.get(i, {})
        if T.get("need") == "shared":
            T = {**tx.get(T.get("share"), {}), "need": "shared"}
        form, kind = F.get("form", "sprite"), FORMS.get(F.get("form"), {}).get("kind", "facing")
        kinds = [fam[m] for m, _ in q["members"] if m in fam]
        stroke = max(set(kinds), key=kinds.count) if kinds else ""
        t0, t1, life, n = time.get(i, (0, 1, 1, 1))
        if F.get("place") != "particles":
            life = max(life, t1 - t0)
        text = " ".join(str(q.get(k) or "") for k in ("name", "motion", "texture")).lower()
        e = {"id": i, "tech": [], "noise": "", "family": "", "life": max(.05, round(life, 2)), "loop": False, "body": "", "why": "", "confidence": "medium", "note": ""}
        shape, need = T.get("shape", ""), T.get("need", "draw")
        long = life > 1.2
        if q.get("carrier") == "warp":                                        # vùng méo tàng hình: chỉ nhiễu dời ảnh nền chạy theo giờ
            e.update(tech=[{"id": "none"}], family="simple")
        elif kind == "none" or kind == "model":
            e.update(tech=[{"id": "wipe", "dir": "v+", "curve": [[0, 0], [1, 1]]}] if re.search(r"mọc|lan|đóng băng", text) else [{"id": "none"}], family="solid")
        elif stroke in ("bolt", "thread", "fork", "bend") or shape == "bolt":
            e.update(tech=[{"id": "flicker", "fps": 15}], family="energy" if form == "strip" else "simple")
        elif need == "shader":
            e.update(tech=[{"id": "none"}], family="simple", loop=long)
        elif form in ("ring", "ground", "arc", "wall", "disc") and re.search(r"nứt|lan|mọc|hiện|vẽ ra|rune", text):
            e.update(tech=[{"id": "wipe", "dir": "u+" if form == "arc" else "v+", "curve": [[0, 0], [.4, 1], [1, 1]]}], noise="vein", family="erosion")
        elif form in ("tube", "strip", "helix", "trail", "dome"):
            e.update(tech=[{"id": "pan", "slot": "main", "dir": "u+", "speed": 1.0}, {"id": "warp", "amount": .15}] if long else [{"id": "sweep", "dir": "u+", "from": -1, "to": 1, "curve": [[0, 0], [1, 1]]}], noise="streak", family="energy", loop=long)
        elif form in ("ring", "ground", "arc", "wall"):
            e.update(tech=[{"id": "sweep", "dir": "v+", "from": -.7, "to": .7, "curve": [[0, 0], [.5, .85], [1, 1]]}, {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [.4, 1], [1, 0]]}], noise="cloud", family="erosion")
        elif stroke == "spray" or shape == "splash":
            e.update(tech=[{"id": "warp", "amount": .08}, {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [.35, 1], [1, 0]]}], noise="bubble", family="erosion", vary={"life": [.1, .3], "speed": [.6, 1.5], "size": [.4, 1.6], "shape": ""})
        elif shape == "plume" or stroke == "plume":
            e.update(tech=[{"id": "flow", "amount": .15, "swirl": True}, {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [.45, 1], [1, 0]]}], noise="cloud", family="gradient", stages=[], vary={"life": [1, 2], "speed": [.6, 1.4], "size": [.6, 1.4], "shape": ""})
        elif shape == "blob" or T.get("style") == "soft":
            e.update(tech=[{"id": "flow", "amount": .3}, {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [.3, 1], [1, 0]]}], noise="cloud", family="gradient")
        else:
            e.update(tech=[{"id": "none"}], family="gradient" if need != "stock" else "erosion")
        out.append(e)
        when = f"{t0:5.2f}–{t1:4.2f} s, hạt {life:4.2f} s × {n:<3}" if i in time else "chưa có đường bay ở bước 3D  "
        print(f"{i:10} {q['name'][:30]:30} {FORMS.get(form, {}).get('name', '')[:28]:28} {when} {', '.join(TECH[t['id']]['name'] for t in e['tech'])}")
    print("Đây là nháp. Nhìn từng part và trả lời bốn câu trong references/choose-technique.md rồi viết why, how, body.")
    return {"title": p["title"], "notes": "", "parts": out}


def masked(w, t):
    """Vân trượt trong một hình đứng yên: hai lớp trở lên, lệch tốc, cùng chiều. speed là mét mỗi giây dọc đường."""
    L, num = t.get("layers"), lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if not (isinstance(L, list) and 2 <= len(L) <= 4 and all(isinstance(q, dict) and str(q.get("name", "")).strip() and str(q.get("look", "")).strip() and num(q.get("speed")) and q["speed"] for q in L)):
        return [f"{w}: cần layers, 2 tới 4 lớp vân {{name, speed, look}}; speed là mét mỗi giây dọc đường. Một lớp trôi một mình thì nhìn ra tấm ảnh trượt"]
    v = [q["speed"] for q in L]
    if min(v) * max(v) < 0:
        return [f"{w}: có lớp vân chạy ngược dòng"]
    v = sorted(abs(x) for x in v)
    return [] if v[-1] / v[0] >= 1.25 else [f"{w}: các lớp vân gần bằng tốc độ, nhìn ra một ảnh. Nhanh nhất từ 1,3 lần chậm nhất"]


def strata(w, t, F):
    """Các tầng vân của một thân: cùng chiều, khác tốc độ, tầng ngoài mảnh và nhanh."""
    L, num = t.get("layers"), lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if not (isinstance(L, list) and 2 <= len(L) <= 5 and all(isinstance(q, dict) and str(q.get("name", "")).strip() and num(q.get("speed")) and q["speed"] for q in L)):
        return [f"{w}: cần layers, 2 tới 5 tầng từ trong ra ngoài, mỗi tầng {{name, speed, look}}; speed là số lần tốc độ gió hoặc UV mỗi giây"]
    out = [f"{w}: tầng không có mục {k}" for q in L for k in sorted(set(q) - {"name", "speed", "climb", "lift", "look", "cover", "texture"})]
    v = [q["speed"] for q in L]
    if min(v) * max(v) < 0:
        return out + [f"{w}: có tầng chạy ngược chiều. Trong một thân mọi lọn đi cùng chiều gió"]
    v = [abs(x) for x in v]
    if max(v) / min(v) < 1.6:
        out.append(f"{w}: nhanh nhất chỉ gấp {max(v) / min(v):.2f} lần chậm nhất, mắt đọc ra một tấm. Từ 1,6 lần")
    for p, q, a, c in zip(L, L[1:], v, v[1:]):
        if .85 < c / a < 1.18:
            out.append(f"{w}: {p['name']} và {q['name']} gần bằng tốc độ, không thấy trượt qua nhau. Chênh từ 20%")
    for n in (2, 3):
        if any(abs(c / a - n) < .04 for a, c in zip(v, v[1:])):
            out.append(f"{w}: hai tầng chênh đúng {n} lần thì cứ vài nhịp lại trùng hình, thấy lặp. Lấy số lẻ như 1,45")
    if F and FORMS.get(F.get("form"), {}).get("kind") == "facing" and F.get("form") not in ("strip", "trail"):
        out.append(f"{w}: trượt tầng trên tấm quay về camera thì mép đứng mà ruột trôi, nhìn ra tấm kính. Chỉ dùng cho mặt ôm kín: {', '.join(BODY)}")
    if any(not str(q.get("look", "")).strip() for q in L):
        out.append(f"{w}: mỗi tầng cần look: lọn to hay mảnh, tối hay sáng, hở bao nhiêu")
    return out


LIFE = ("unit", "texture", "stages", "build", "measured", "pieces", "moves", "strips")
TURN = ("move", "shift", "dissolve", "mask", "tone")


FRAMES = {"flipbook", "vectors", "morph"}                                          # hình đổi theo ô vẽ sẵn: đắt, cứng, chỉ dùng khi hết cách
EDGE = {"dissolve", "warp", "wipe", "drain"}                                       # một hình đứng yên mà mép vẫn đổi


def evolve(i, q, base, old):
    """đời của một mảnh: hạt là gì, hình trong ô là gì, mỗi mốc tuổi thì dời, trôi, thủng, bị mask cắt, nhạt ở đâu"""
    e, bad = q["evolve"], []
    if not isinstance(e, dict):
        return [f"{i}: evolve là một nhóm {{unit, texture, stages, build}}"]
    bad += [f"{i}, evolve: không có mục {k}" for k in sorted(set(e) - set(LIFE))]
    for k, w in (("unit", "một hạt là gì (một mảng bọt, một lọn khói), cả part có mấy hạt"), ("texture", "hình trong ô là gì: sợi mảnh nhất, lỗ, màng trong hay đặc, mép")):
        if not str(e.get(k) or "").strip():
            bad.append(f"{i}, evolve: chưa viết {k}: {w}")
    S = e.get("stages")
    if not (isinstance(S, list) and len(S) >= 3 and all(isinstance(s, dict) and isinstance(s.get("age"), (int, float)) and str(s.get("look") or "").strip() for s in S) and all(y["age"] > x["age"] for x, y in zip(S, S[1:]))):
        bad.append(f"{i}, evolve: stages cần ít nhất ba mốc {{age 0–1 tăng dần, look, {', '.join(TURN)}}}: sinh, giữa, tan")
    else:
        for s in S:
            bad += [f"{i}, evolve, mốc {s['age']:g}: không có mục {k}" for k in sorted(set(s) - {"age", "look", "frame", *TURN})]
            if not any(str(s.get(k) or "").strip() for k in TURN):
                bad.append(f"{i}, evolve, mốc {s['age']:g}: chỉ tả dáng, chưa nói cái gì đổi. Ghi ít nhất một trong {', '.join(TURN)}")
        if len({str(s["look"]).strip().lower() for s in S}) < len(S):
            bad.append(f"{i}, evolve: hai mốc cùng một dáng")
        for k, w in (("shift", "chỗ nào trôi, về đâu"), ("dissolve", "chỗ nào mất trước")):
            if not any(str(s.get(k) or "").strip() for s in S):
                bad.append(f"{i}, evolve: cả đời không mốc nào nói {k} ({w}). Không có thật thì ghi \"không\"")
    B = e.get("build")
    if not (isinstance(B, dict) and all(str(B.get(k) or "").strip() for k in ("shift", "dissolve", "mask"))):
        bad.append(f"{i}, evolve: build cần đủ shift, dissolve, mask: shader làm từng việc bằng kênh nào, nhiễu nào. Không dùng thì ghi \"không\"")
    ids, m = {t.get("id") for t in q.get("tech") or [] if isinstance(t, dict)}, e.get("measured") or {}
    if m.get("blink", 0) > .04:
        bad.append(f"{i}, evolve: mảng mất rồi hiện lại ở {100 * m['blink']:.0f}% số bước nên số đo không dùng được. Xóa measured, pieces, moves, viết lại bằng mắt")
    if m.get("kept", 0) >= .4 and "flipbook" in ids and not q.get("note"):
        bad.append(f"{i}: đo trên ref thấy {100 * m['kept']:.0f}% bước vẫn là hình cũ (dời, uốn, mòn) mà chọn vẽ hình mới mỗi khung. Giữ một hình, uốn bằng warp hoặc flow, mòn bằng dissolve")
    for s in e.get("strips") or []:
        for a, z in (("src", "img"), ("reel", "roll")):
            f = base / str(s.get(a) or "")
            if s.get(a) and f.is_file():
                s[z] = f"data:image/{'webp' if f.suffix == '.webp' else 'png'};base64,{base64.b64encode(f.read_bytes()).decode()}"
            elif not s.get(z) and (i, s.get("piece")) in old and old[i, s["piece"]].get(z):
                s[z] = old[i, s["piece"]][z]
    return bad


def alive(b, part):
    """part có mảng sống qua hai ảnh liền nhau của một chuỗi ảnh đủ dày thì đọc được nó đổi thế nào"""
    box = b.get("bbox") or {}
    if len(box.get("files") or []) < 8:
        return 0
    T = {t["id"]: t["boxes"] for t in box["tracks"]}
    return sum(any(x and y for x, y in zip(T[m], T[m][1:])) for m, _ in part.get("members") or [] if m in T)


def audit(b, plan, base):
    p, bad, doubt = b.need("parts"), [], []
    old = {(q["id"], s.get("piece")): s for q in (b.get("animation") or {}).get("parts", []) for s in (q.get("evolve") or {}).get("strips") or []}
    d3 = {q["id"]: q for q in (b.get("d3") or {}).get("parts", [])}
    tx = {q["id"]: q for q in (b.get("texture") or {}).get("parts", [])}
    fam = {i: f["kind"] for f in (b.get("bbox") or {}).get("families") or [] for i in f["ids"]}
    part = {q["id"]: q for q in p["parts"]}
    bent = {q["image"] for q in (b.need("post").get("frames") or []) if q["state"] == "tranh" or q["state"] == "go" and any(x["kind"] in ("shock", "chroma") for x in q["fx"])}      # ảnh bị hiệu ứng màn hình bẻ: hình đổi ở đó không phải hạt đổi
    for q in plan["parts"]:
        hit = sorted({n for s in (q.get("evolve") or {}).get("strips") or [] for n in s.get("frames") or [] if n in bent})
        if hit:
            doubt.append(f"{q['id']}: băng hình có ảnh {', '.join(map(str, hit))} bị hiệu ứng màn hình bẻ méo. Hình đổi ở đó rồi lành lại là màn hình, không phải hạt")
    keep = {"id", "tech", "noise", "noiseScale", "family", "life", "loop", "body", "why", "confidence", "note", "like", "shape", "stages", "vary", "evolve", "crisp", "whyFrames"}
    homes = {f["id"]: f for f in p.get("families", [])}
    swarm = {i: v[3] for i, v in seconds(b, p).items()}
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    curve = lambda c: isinstance(c, list) and len(c) > 1 and all(isinstance(x, list) and len(x) == 2 and all(map(num, x)) for x in c) and all(y[0] > x[0] for x, y in zip(c, c[1:]))
    for q in plan["parts"]:
        i, T = q["id"], q.get("tech")
        bad += [f"{i}: không có mục {k}" for k in sorted(set(q) - keep)]
        if not isinstance(T, list) or not T:
            bad.append(f"{i}: tech là danh sách, ít nhất một mục (none nếu texture đứng yên)")
            continue
        if not str(q.get("why", "")).strip():
            bad.append(f"{i}: chưa viết why")
        if not (num(q.get("life")) and q["life"] > 0):
            bad.append(f"{i}: life là số giây lớn hơn 0")
        if q.get("noise") and q["noise"] not in NOISE:
            bad.append(f"{i}: noise là một trong {', '.join(NOISE)}, hoặc bỏ trống")
        if q.get("family") and q["family"] not in FAMILY:
            bad.append(f"{i}: family là một trong {', '.join(FAMILY)}")
        if q.get("confidence", "medium") not in ("high", "medium", "low"):
            bad.append(f"{i}: confidence là high, medium hoặc low")
        ids = [t.get("id") for t in T]
        if q.get("evolve") is not None:
            bad += evolve(i, q, base, old)
        elif FRAMES & set(ids) and alive(b, part.get(i, {})):
            doubt.append(f"{i}: hình tự đổi trong lúc sống và ref là chuỗi ảnh liền nhau, mà chưa có evolve. Chạy `python life.py read INPUT_DIR anim.json --part {i}`, nhìn băng hình rồi viết unit, texture, stages, build")
        if "spray" in {homes[k]["kind"] for k in part.get(i, {}).get("family") or [] if k in homes} and not (EDGE | FRAMES) & set(ids):
            bad.append(f"{i}: mảng nước văng, bọt xé ra trong lúc bay nên mép phải mòn và uốn (dissolve, warp). Chỉ co, xoay, mờ thì đọc ra giấy vụn")
        if FRAMES & set(ids):                                                    # vẽ theo khung là lựa chọn cuối: phải nói đã thử gì
            if len(str(q.get("whyFrames") or "").strip()) < 30:
                bad.append(f"{i}: {', '.join(sorted(FRAMES & set(ids)))} là vẽ theo khung, lựa chọn cuối. Thử một hình vẽ với dissolve, warp, flow, ramp, hoặc nhiều hạt của 3–4 hình lệch giờ trước (references/choose-technique.md, Thang kỹ thuật). Vẫn thiếu thì ghi whyFrames: đã thử gì, còn thiếu gì")
            for t in T:
                g = t.get("grid")
                if t.get("id") in ("flipbook", "vectors") and isinstance(g, list) and len(g) == 2 and all(map(num, g)):
                    one = t.get("frames") or g[0] * g[1]
                    if one > 16:
                        bad.append(f"{i}, {t['id']}: {one:.0f} ô một dáng là chép video chứ không phải vẽ. Tối đa 16 ô, thường 4–8. Sheet nhiều dáng thì ghi frames là số ô của một dáng")
        for t in T:
            w = f"{i}, {t.get('id')}"
            if t.get("id") not in TECH:
                bad.append(f"{w}: kỹ thuật là một trong {', '.join(TECH)}")
                continue
            bad += [f"{w}: không có mục {k}" for k in sorted(set(t) - {"id", "how", "slot", "dir", "speed", "from", "to", "curve", "amount", "grid", "frames", "fps", "hard", "order", "set", "layers", "swirl"})]
            if t["id"] != "none" and not str(t.get("how", "")).strip():
                bad.append(f"{w}: chưa viết how (nhìn vào thấy gì)")
            if t.get("dir") and t["dir"] not in ("u+", "u-", "v+", "v-"):
                bad.append(f"{w}: dir là u+, u-, v+ hoặc v-")
            if t.get("order") and (t["id"] != "wipe" or t["order"] not in ("centre", "steps")):
                bad.append(f"{w}: order chỉ dùng cho wipe, là centre (từ tâm ra) hoặc steps (từng khúc một)")
            if t.get("slot") and t["slot"] not in SLOTS:
                bad.append(f"{w}: slot là một trong {', '.join(SLOTS)}")
            if t.get("curve") is not None and not curve(t["curve"]):
                bad.append(f"{w}: curve là [[tuổi 0–1 tăng dần, giá trị], …]")
            if t["id"] == "pan" and not (num(t.get("speed")) and t["speed"]):
                bad.append(f"{w}: cần speed, UV mỗi giây")
            if t["id"] == "strata":
                bad += strata(w, t, d3.get(i) or {})
            elif t["id"] == "masked":
                bad += masked(w, t)
            elif t.get("layers"):
                bad.append(f"{w}: layers chỉ dùng cho strata và masked")
            if t["id"] in ("sweep", "dissolve", "wipe", "drain", "morph") and not t.get("curve"):
                bad.append(f"{w}: cần curve theo tuổi hạt")
            if t["id"] in ("flipbook", "vectors") and not (isinstance(t.get("grid"), list) and len(t["grid"]) == 2):
                bad.append(f"{w}: cần grid [ngang, dọc]")
        kinds = {homes[k]["kind"] for k in part.get(i, {}).get("family") or [] if k in homes}
        if kinds & SOFT:
            g = q.get("stages")
            if not (isinstance(g, list) and len(g) >= 3 and all(isinstance(x, list) and len(x) == 2 and num(x[0]) and str(x[1]).strip() for x in g) and all(y[0] > x[0] for x, y in zip(g, g[1:]))):
                bad.append(f"{i}: khói, hơi, xoáy cần stages: ít nhất ba mốc [tuổi 0–1, dáng ngoài lúc đó], dáng sau khác dáng trước")
            elif len({str(x[1]).strip().lower() for x in g}) < len(g):
                bad.append(f"{i}: stages lặp lại cùng một dáng, vậy là hình đứng yên trôi đi")
            if "plume" in kinds and not (FRAMES | EDGE) & set(ids) and not any(t.get("id") == "flow" and t.get("swirl") for t in T):
                bad.append(f"{i}: luồng khói mà viền đứng yên thì từ xa là một con dấu trôi. Cho viền cuộn (flow có swirl), khoét (dissolve) hoặc uốn (warp)")
        many = max(swarm.get(i, 1), (d3.get(i) or {}).get("count", 1) or 1)
        one = (tx.get((tx.get(i) or {}).get("share") or i) or {}).get("made") == "noise"      # hình do nhiễu trong mask: một thân, không phải bầy hạt
        if many >= 6 and (d3.get(i) or {}).get("place") == "particles" or kinds & SOFT and not one:
            v = q.get("vary")
            lo = 1.7 if kinds & SOFT else 1.25
            span = lambda k: isinstance((v or {}).get(k), list) and len(v[k]) == 2 and all(map(num, v[k])) and 0 < v[k][0] <= v[k][1]
            if not isinstance(v, dict) or not all(span(k) for k in ("life", "speed", "size")):
                bad.append(f"{i}: {many} bản thì cần vary: life (giây), speed, size (hệ số), mỗi cái [nhỏ nhất, lớn nhất]")
            else:
                same = [n for k, n in (("life", "thời gian sống"), ("speed", "tốc độ"), ("size", "cỡ")) if v[k][1] / v[k][0] < lo]
                if len(same) > (0 if kinds & SOFT else 1):
                    bad.append(f"{i}: {', '.join(same)} chênh dưới {lo:g} lần, cả đám đi như một")
            if kinds & SOFT and not str((v or {}).get("shape", "")).strip():
                bad.append(f"{i}: vary.shape: mỗi bản lấy dáng nào, lật ra sao, cuộn chiều nào, bắt đầu ở khung nào")
        for t in T:
            if t.get("id") in ("flow", "warp") and num(t.get("amount")) and t["amount"] < (.12 if t["id"] == "flow" else .05):
                bad.append(f"{i}: {t['id']} {t['amount']:g} thì mắt không thấy. Từ {.12 if t['id'] == 'flow' else .05:g} ô trở lên, hoặc bỏ")
        if "none" in ids and len(ids) > 1:
            bad.append(f"{i}: none không đi cùng kỹ thuật khác")
    if bad:
        return bad, [], None
    count, warm = {}, 0
    winds = {c["id"]: c["strata"] for c in (b.space() or {}).get("components", []) if c.get("strata")}
    inside = {q["id"] for q in plan["parts"] for m in plan["parts"] if any(t["id"] == "strata" for t in m["tech"]) and d3.get(q["id"], {}).get("anchor") == d3.get(m["id"], {}).get("anchor") and part[q["id"]]["group"] == part[m["id"]]["group"]}   # part nằm cùng thân với một part đã chia tầng thì chính nó là một tầng
    for q in plan["parts"]:                                                   # chỗ nào chạy texture thì đẹp, chỗ nào thì xấu
        i, ids, F, T = q["id"], {t["id"] for t in q["tech"]}, d3.get(q["id"], {}), tx.get(q["id"], {})
        kind, form = FORMS.get(F.get("form"), {}).get("kind"), F.get("form")
        s = next((t for t in q["tech"] if t["id"] == "strata"), None)
        if form in WHOLE and q["life"] > 1.2 and part[i].get("hero") and not s and not q.get("note") and i not in inside:
            bad.append(f"{i}: thân {FORMS[form]['name'].lower()} sống {q['life']:g} s mà vân chạy một tốc độ, nhìn ra nón sơn quay. Dùng strata: nền chậm, lọn lớn vừa, sợi mảnh nhanh. Có lý do giữ một tầng thì ghi note")
        if part[i].get("hero") and form in ("strip", "arc") and re.search(r"nước|năng lượng|lửa|gió", part[i]["name"].lower()) and not ids & {"masked", "strata", "pan", "sweep", "flow"}:
            doubt.append(f"{i}: dải chính mà trong lòng không có gì chảy, nhìn ra tấm dán. Thường cần masked, kèm drain để đuôi rút dần")
        if s and kind == "mesh" and T.get("wrap") == "clamp" and form in WHOLE:
            doubt.append(f"{i}: các tầng cuộn mãi mà ô để Clamp, chạy hết ô là mất hình")
        w = winds.get(part[i]["group"])
        if s and form == "vortex" and w and F.get("anchor") and len(s["layers"]) == len(w) and any(abs(abs(a["speed"]) / r[2] - 1) > .12 for a, r in zip(s["layers"], w)):
            doubt.append(f"{i}: tốc độ các tầng {[a['speed'] for a in s['layers']]} khác bước 3D {[r[2] for r in w]}. Lực ở Motion là gốc, sửa cho khớp hoặc nói vì sao")
        if "pan" in ids and kind == "facing" and form not in ("strip", "trail") and any(t["id"] == "pan" and (t.get("slot") or "main") == "main" for t in q["tech"]):
            doubt.append(f"{i}: cuộn cả hình trên tấm quay về camera: mép đứng mà ruột trôi. Đổi flow, hoặc chỉ cuộn ô nhiễu")
        if ids & {"pan", "strata"} and kind == "model":
            doubt.append(f"{i}: vân trôi trên vật rắn, đá thành thạch. Để yên, cho ánh sáng quét qua ở ô mask")
        if "pan" in ids and (T.get("shape") in ("plate", "crack") or form == "ground") and any(t["id"] == "pan" and (t.get("slot") or "main") == "main" for t in q["tech"]):
            doubt.append(f"{i}: hình nằm sàn mà trôi cả tấm thì như thảm kéo đi. Giữ hình đứng yên, chỉ cho ánh chạy trong khe (pan ở ô mask)")
    if bad:
        return bad, [], None
    for q in plan["parts"]:
        i = q["id"]
        ids = [t["id"] for t in q["tech"]]
        F, T = d3.get(i, {}), tx.get(i, {})
        if T.get("need") == "shared":
            T = {**tx.get(T.get("share"), {}), **{k: v for k, v in T.items() if v and k != "id"}}
        kind = FORMS.get(F.get("form"), {}).get("kind")
        cells = (T.get("grid") or [1, 1])[0] * (T.get("grid") or [1, 1])[1]
        for k in ids:
            count[k] = count.get(k, 0) + 1
        warm += "warp" in ids or "flow" in ids
        dash = rush(b, part.get(i, {}))
        if dash and "smear" not in ids and not str(q.get("crisp") or "").strip():
            bad.append(f"{i}: ở ảnh {dash[1]} nó đi {dash[0]:.1f} lần bề ngang của mình trong một khung. Vẽ sắc nguyên dáng thì gắt hơn ref: thêm kỹ thuật smear, hoặc ghi crisp nói vì sao trên ref nó vẫn sắc")
        if len(ids) > 3:
            doubt.append(f"{i}: {len(ids)} kỹ thuật chồng nhau. Bỏ bớt tới khi tắt cái nào cũng thấy thiếu")
        if {"dissolve", "warp", "flow"} & set(ids) and not q.get("noise"):
            doubt.append(f"{i}: tan, méo, cuộn đều cần nhiễu mà chưa chọn noise")
        for t in q["tech"]:
            if t["id"] == "pan" and t.get("slot", "main") == "main" and T.get("wrap", "repeat") == "clamp":
                doubt.append(f"{i}: cuộn đều ô main mà bước Texture ghi Clamp: chạy hết ô là mất hình. Đổi wrap, cuộn ô nhiễu, hoặc dùng sweep")
            if t["id"] == "pan" and abs(t["speed"]) > 3:
                doubt.append(f"{i}: cuộn {t['speed']} UV mỗi giây. Thư viện thường 0,2–1, trên 3 thì mắt chỉ thấy rung")
            if t["id"] == "sweep" and kind == "facing" and F.get("form") not in ("strip", "trail"):
                doubt.append(f"{i}: quét UV trên tấm quay về camera. Thư viện chỉ 2% làm vậy, thường kéo cỡ hoặc độ dài là đủ")
            if t["id"] == "flipbook" and cells > 1 and (T.get("sheet") or T.get("grid")) != t["grid"]:
                doubt.append(f"{i}: sheet {t['grid']} không khớp lưới {T.get('sheet') or T['grid']} ở bước Texture")
            if t["id"] == "flipbook" and t.get("fps") and not 8 <= t["fps"] <= 30:
                doubt.append(f"{i}: {t['fps']} hình mỗi giây. Thư viện chạy 10–23, giữa là 15")
            if t["id"] == "flicker" and T and T.get("need") in ("draw", "shared") and cells < 3:
                doubt.append(f"{i}: nháy dáng cần 3–6 ô khác dáng, bước Texture mới có {cells}")
            if t["id"] == "ramp" and T and len(T.get("ramp") or []) < 3:
                doubt.append(f"{i}: đổi màu theo tuổi nhưng bước Texture chưa có dải màu từ 3 mốc")
        kinds = {fam[m] for m, _ in part[i]["members"] if m in fam}
        if kinds & {"bolt", "fork", "thread"} and "flicker" not in ids:
            doubt.append(f"{i}: có họ tia điện mà không nháy dáng. Sét đứng yên một hình trông như dây")
        if kind == "mesh" and ids == ["none"] and q["life"] > .4:
            doubt.append(f"{i}: mesh nằm yên {q['life']} s mà texture không đổi. 75% mesh trong thư viện có quét hoặc tan")
        for t in q["tech"]:                                                   # phần curve đang đổi kéo dài bao lâu
            c = t.get("curve") or []
            run = [x[0] for x, y in zip(c, c[1:]) if x[1] != y[1]] + [y[0] for x, y in zip(c, c[1:]) if x[1] != y[1]]
            slow = (max(run) - min(run)) * q["life"] if run else 0
            if slow > 2.5 and not q.get("loop"):
                doubt.append(f"{i}: {TECH[t['id']]['name'].lower()} kéo dài {slow:.1f} s, mắt không thấy nó chạy. Dồn vào 0,2–1 s đầu hoặc cuối đời, hoặc ghi loop")
    n = len(plan["parts"])
    print("Tổng:", ", ".join(f"{TECH[k]['name']} {v}" for k, v in sorted(count.items(), key=lambda x: -x[1])))
    print("Thư viện: 47% lớp để texture đứng yên; tan 33%, quét 20%, méo 5% trong họ Erosion; mesh quét 42%, tấm phẳng 2%.")
    twin = {}
    for q in plan["parts"]:
        r = part[q["id"]]
        if {homes[k]["kind"] for k in r.get("family") or [] if k in homes} & SOFT:
            twin.setdefault((r["group"], json.dumps([[t.get(k) for k in ("id", "amount", "speed", "curve", "fps")] for t in q["tech"]]), q.get("noise")), []).append(q["id"])
    for (g, *_), v in twin.items():
        if len(v) > 1:
            doubt.append(f"{', '.join(v)} đứng cạnh nhau ở nhóm {g} mà động y hệt nhau: cùng kỹ thuật, cùng curve, cùng nhiễu. Đổi tốc độ, chiều cuộn, mốc rách của một bên")
    drawn = [q["id"] for q in plan["parts"] if FRAMES & {t["id"] for t in q["tech"]}]
    if len(drawn) > max(1, .2 * n):
        doubt.append(f"{len(drawn)} trên {n} part vẽ theo khung ({', '.join(drawn)}). Quá một phần năm: đang chép ref thay vì dựng. Tách lớp tiếp rồi dùng nhiễu, thời gian, nhiều hạt lệch giờ")
    worn = [q["id"] for q in plan["parts"] if (s := {t["id"] for t in q["tech"]}) and s <= {"dissolve", "warp", "flow"}]
    if n > 6 and len(worn) > .5 * n:
        doubt.append(f"{len(worn)} trên {n} part chỉ dựa vào nhiễu ({', '.join(worn)}): lớp nào cũng tan lỗ chỗ như nhau. Hỏi thứ gì làm nó đổi rồi lấy món khác: curve, lực, UV, mask, ảnh thứ tự, dải màu (vfx-creator/references/layers.md, Bộ đồ nghề)")
    if n > 6 and warm > .5 * n:
        doubt.append(f"{warm} trên {n} part đều méo hoặc cuộn: cả effect sôi như nhau, không còn chỗ nghỉ mắt")
    if n > 6 and not count.get("none"):
        doubt.append("part nào cũng cần shader đổi texture. Trong thư viện gần một nửa đứng yên, soát lại hạt nhỏ và lóe")
    mine = {q["id"]: q for q in plan["parts"]}
    for a, s, k, level in p.get("links") or []:                                        # part dùng lại: cùng kỹ thuật, khác giờ
        x, y = (sorted(t["id"] for t in mine.get(i, {}).get("tech") or []) for i in (a, s))
        if level in ("component", "part") and x != y:
            doubt.append(f"{a}: bước Part ghi {k}, dùng lại {s}, mà kỹ thuật khác nhau ({', '.join(x) or 'đứng yên'} và {', '.join(y) or 'đứng yên'}). Cùng một nguồn thì tan, chảy như nhau, chỉ lệch giờ và nhiễu")
    return bad, doubt, {"title": plan.get("title") or p["title"], "notes": plan.get("notes", ""), "parts": plan["parts"]}


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    desk(__doc__, "animation", draft, audit)
