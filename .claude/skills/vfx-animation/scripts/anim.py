"""Phân tích part nào phải động nhờ shader đổi texture, bằng kỹ thuật nào, rồi ghi vào trang chung.

  python anim.py init   INPUT_DIR anim.json    nháp từ dạng 3D, kiểu texture, họ nét và thời gian sống
  python anim.py check  INPUT_DIR anim.json    báo lỗi và chỗ đáng ngờ
  python anim.py render INPUT_DIR anim.json    ghi bước Animation vào INPUT_DIR/.output/vfx-pipeline-visualization.html, có mẫu chạy thử
  python anim.py plan   INPUT_DIR anim.json    lấy bản đang có trong trang ra để sửa tiếp

Để anim.json trong thư mục tạm, ngoài .output. Chỉ cần thư viện chuẩn của Python.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "vfx-pipeline-visualization" / "scripts"))
try:
    from book import desk, respace
except ImportError:
    sys.exit("Thiếu skill vfx-pipeline-visualization nằm cạnh vfx-animation: mọi skill VFX ghi chung vào trang của nó.")

TECH = json.loads((ROOT / "vfx-animation" / "assets" / "techniques.json").read_text(encoding="utf-8"))
FORMS = json.loads((ROOT / "vfx-3d" / "assets" / "forms.json").read_text(encoding="utf-8"))["forms"]
NOISE = ("cloud", "cell", "vein", "streak", "bubble", "blob", "pixel", "zigzag")
FAMILY = ("erosion", "flipbook", "gradient", "simple", "trail", "energy", "toon", "solid")
SLOTS = ("main", "erode", "mask", "warp")
SOFT = {"plume", "haze", "swirl"}                          # họ khối mà đường bao phải đổi trong lúc sống


def seconds(b, p):
    """Thời gian thấy được và đời một hạt của từng part, đọc từ bước Motion"""
    s = (b.get("motion") or {}).get("space")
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
        if kind == "none" or kind == "model":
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
        elif shape == "plume" or stroke == "plume":
            e.update(tech=[{"id": "flipbook", "grid": T.get("grid") or [4, 4], "fps": 10}, {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [.55, 1], [1, 0]]}], noise="cloud", family="flipbook", stages=[], vary={"life": [1, 2], "speed": [.6, 1.4], "size": [.6, 1.4], "shape": ""})
        elif shape == "blob" or T.get("style") == "soft":
            e.update(tech=[{"id": "flow", "amount": .3}, {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [.3, 1], [1, 0]]}], noise="cloud", family="gradient")
        else:
            e.update(tech=[{"id": "none"}], family="gradient" if need != "stock" else "erosion")
        out.append(e)
        when = f"{t0:5.2f}–{t1:4.2f} s, hạt {life:4.2f} s × {n:<3}" if i in time else "chưa có đường bay ở Motion   "
        print(f"{i:10} {q['name'][:30]:30} {FORMS.get(form, {}).get('name', '')[:28]:28} {when} {', '.join(TECH[t['id']]['name'] for t in e['tech'])}")
    print("Đây là nháp. Nhìn từng part và trả lời bốn câu trong references/choose-technique.md rồi viết why, how, body.")
    return {"title": p["title"], "notes": "", "parts": out}


def audit(b, plan, base):
    p, bad, doubt = b.need("parts"), [], []
    d3 = {q["id"]: q for q in (b.get("d3") or {}).get("parts", [])}
    tx = {q["id"]: q for q in (b.get("texture") or {}).get("parts", [])}
    fam = {i: f["kind"] for f in (b.get("bbox") or {}).get("families") or [] for i in f["ids"]}
    part = {q["id"]: q for q in p["parts"]}
    keep = {"id", "tech", "noise", "noiseScale", "family", "life", "loop", "body", "why", "confidence", "note", "like", "shape", "stages", "vary"}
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
        for t in T:
            w = f"{i}, {t.get('id')}"
            if t.get("id") not in TECH:
                bad.append(f"{w}: kỹ thuật là một trong {', '.join(TECH)}")
                continue
            bad += [f"{w}: không có mục {k}" for k in sorted(set(t) - {"id", "how", "slot", "dir", "speed", "from", "to", "curve", "amount", "grid", "frames", "fps", "hard", "order", "set"})]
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
            if t["id"] in ("sweep", "dissolve", "wipe", "morph") and not t.get("curve"):
                bad.append(f"{w}: cần curve theo tuổi hạt")
            if t["id"] == "flipbook" and not (isinstance(t.get("grid"), list) and len(t["grid"]) == 2):
                bad.append(f"{w}: cần grid [ngang, dọc]")
        kinds = {homes[k]["kind"] for k in part.get(i, {}).get("family") or [] if k in homes}
        if kinds & SOFT:
            g = q.get("stages")
            if not (isinstance(g, list) and len(g) >= 3 and all(isinstance(x, list) and len(x) == 2 and num(x[0]) and str(x[1]).strip() for x in g) and all(y[0] > x[0] for x, y in zip(g, g[1:]))):
                bad.append(f"{i}: khói, hơi, xoáy cần stages: ít nhất ba mốc [tuổi 0–1, dáng ngoài lúc đó], dáng sau khác dáng trước")
            elif len({str(x[1]).strip().lower() for x in g}) < len(g):
                bad.append(f"{i}: stages lặp lại cùng một dáng, vậy là hình đứng yên trôi đi")
            if "plume" in kinds and not {"flipbook", "morph"} & set(ids):
                bad.append(f"{i}: luồng khói phải đổi đường bao: flipbook hoặc morph. flow, warp, dissolve chỉ khuấy bên trong và khoét mép, từ xa vẫn là một con dấu trôi")
        many = max(swarm.get(i, 1), (d3.get(i) or {}).get("count", 1) or 1)
        if many >= 6 and (d3.get(i) or {}).get("place") == "particles" or kinds & SOFT:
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
    if n > 6 and warm > .5 * n:
        doubt.append(f"{warm} trên {n} part đều méo hoặc cuộn: cả effect sôi như nhau, không còn chỗ nghỉ mắt")
    if n > 6 and not count.get("none"):
        doubt.append("part nào cũng cần shader đổi texture. Trong thư viện gần một nửa đứng yên, soát lại hạt nhỏ và lóe")
    return bad, doubt, {"title": plan.get("title") or p["title"], "notes": plan.get("notes", ""), "parts": plan["parts"]}


if __name__ == "__main__":
    desk(__doc__, "animation", draft, audit)
