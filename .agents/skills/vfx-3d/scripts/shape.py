"""Dựng effect trong không gian: chỗ đứng, lực và đường bay 3D, rồi mỗi part tồn tại bằng gì, UV ra sao, nhìn từ mọi góc thế nào.

  python shape.py init   INPUT_DIR 3d.json     nháp từ bước BBox, Part và Motion: space (camera, điểm gắn, lực, emitter) và parts (dạng, cỡ mét, UV)
  python shape.py check  INPUT_DIR 3d.json     mô phỏng, so với mũi tên 2D, soát dạng, UV và 60 góc nhìn, không ghi gì
  python shape.py render INPUT_DIR 3d.json     như check rồi ghi bước 3D vào INPUT_DIR/.output/vfx-pipeline-visualization.html
  python shape.py plan   INPUT_DIR 3d.json     lấy bản đang có trong trang ra để sửa tiếp
  python shape.py space  INPUT_DIR space.json  xuất riêng mô phỏng, theo mét, cho form3d.py của vfx-creator

Để 3d.json trong thư mục tạm, ngoài .output. Cần Pillow vì dùng chung mô-đun với vfx-motion.
"""
import json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "vfx-pipeline-visualization" / "scripts")]
try:
    from book import Book, desk, respace, stop
except ImportError:
    sys.exit("Thiếu skill vfx-pipeline-visualization nằm cạnh vfx-3d: mọi skill VFX ghi chung vào trang của nó.")
import around, room, seat, uvmap

WORDS = json.loads((ROOT / "vfx-3d" / "assets" / "forms.json").read_text(encoding="utf-8"))
FORMS, KINDS, BAKE, FACES, MAPS = (WORDS[k] for k in ("forms", "kinds", "bake", "faces", "maps"))
AXIAL = ("streak", "spike", "upright", "plume", "strip", "trail")   # quay về camera nhưng trục dài đã khóa vào hướng thật
SAFE = {"round", "axis"}
CURE = {"bend": "vẽ hình THẲNG rồi cho chạy trên band hoặc path uốn theo đường thật", "tail": "tách khối tròn (sprite) khỏi đuôi (band, streak chỉ theo hướng gió)",
        "view": "dùng ring, disc, ground: để camera tự làm dẹt", "wrap": "dùng band, vortex, tube, helix: nửa sau phải khuất thật", "contact": "chân nằm sàn thì ground hoặc band lean 0–25; dựng đứng tại chỗ thì upright"}
VIEWS = ("0", "45", "90", "180", "top", "low")
# dạng nào là vỏ thật thì phải có bằng chứng, vì ở một góc máy vỏ thật và tấm vẽ quay về camera ra đúng một hình
PROOF = {"angle": "ref có góc khác, ở đó nó vẫn tròn", "closed": "đường bao kín và gần như không đổi suốt đời nó", "far": "thấy nửa sau qua nửa trước, hai lớp vân trượt ngược chiều", "flow": "vân dồn lại và mảnh dần ở rìa, trôi cong theo mặt", "inside": "có vật hoặc người đứng trong nó, bị nửa trước che, nửa sau không che"}
# chữ trong mô tả part gợi ý dạng nào. Xét từ trên xuống, chỉ để nháp
FACE = [("spike", r"gốc (ở|rộng|bám|chìm)|có chân|radial"), ("upright", r"trục đứng|đứng thẳng|upright"), ("strip", r"theo trục tia|dọc trục|dọc đường"), ("streak", r"kéo dài|stretch|hướng bay|vận tốc|velocity"), ("sprite", r"")]
LATTICE = [("solid", r"thoi|tinh thể|ít mặt|lăng trụ|khối đặc|vật rắn|\bđá\b|solid|rock|ice"), ("wall", r"vành loe|vành đứng|quanh chân"), ("arc", r"\bcung\b|\barc\b"), ("ring", r"vòng|vành|ring|torus"), ("helix", r"xoắn|helix|lốc"), ("cone", r"\bnón\b|phễu|cone|frustum"), ("tube", r"ống|\btrụ\b|ôm thân|cylinder|tube"), ("card", r"rách|vỏ điện|lưới điện|chùm|tua tủa|torn"), ("dome", r"cầu|vòm|dome|sphere"), ("ground", r"sàn|ground"), ("disc", r"")]
WAY = [(r"decal|nằm sàn|mặt sàn", [("ground", r"")]), (r"\btrail\b|vệt kéo|đuôi đạn", [("trail", r"")]), (r"ribbon|\bdải\b", [("strip", r"")]), (r"billboard|sprite|flipbook|quầng|quay về (camera|mắt)", FACE), (r"mesh|solid|khối|quad nằm", LATTICE), (r"", FACE)]


def guess(q, far=None):
    """far: component này có lực đẩy tới một điểm khác, nên tấm hay mesh dài của nó nằm dọc đường đó"""
    head, text = str(q.get("shape") or "").lower(), " ".join(str(q.get(k) or "") for k in ("shape", "form")).lower()
    if q.get("carrier") == "light":
        return "screen" if re.search(r"đèn điểm|cả cảnh|cả khung", head) else "ground" if re.search(r"\bsàn\b|mặt đất|ground", head + " " + q["name"].lower()) else "sprite"
    if q.get("carrier") == "sheet" and far and re.search(r"ống|\btrụ\b|\bdải\b|\btia\b|dọc|beam", text + " " + q["name"].lower()):
        return "tube" if re.search(r"ống|\btrụ\b|vỏ", text) and not re.search(r"\bdải\b", text) else "strip"
    if re.search(r"ống kính|ngang màn hình|lens", head + " " + text + " " + q["name"].lower()): return "screen"
    pool = next(f for r, f in WAY if re.search(r, head))
    if pool is FACE and not re.search(WAY[3][0], head):                        # không ghi là tấm hay mesh: chữ chỉ hình khối thì tin chữ đó
        k = next((f for f, r in LATTICE if r and re.search(r, head)), None)
        if k: return k
    return next((f for f, r in pool if r and re.search(r, head)), None) or next(f for f, r in pool if re.search(r, text))


sub = lambda a, b: [x - y for x, y in zip(a, b)]
add = lambda a, b: [x + y for x, y in zip(a, b)]
mul = lambda a, k: [x * k for x in a]
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
size3 = lambda a: math.sqrt(dot(a, a))


def anchor_of(s, part):
    return next((c["anchor"] for c in s["components"] if c["id"] == part["group"]), next(iter(s["anchors"])))


class Lens:
    """camera của ref: mét ra pixel và ngược lại"""

    def __init__(self, s, shot=None):
        c = s["camera"]
        if shot:                                                              # phim nhiều cảnh quay: mỗi component nhìn bằng camera của cảnh nó diễn ra
            c = {**c, **next(q for q in c["shots"] if q["id"] == shot)}
        self.c, self.F, (self.w, self.h) = c, c["focal_px"], c["size"]

    def depth(self, P):
        return dot(sub(P, self.c["pos"]), self.c["f"])

    def back(self, x, y, d):
        c = self.c
        return add(c["pos"], add(mul(c["f"], d), add(mul(c["r"], (x - self.w / 2) / self.F * d), mul(c["u"], (self.h / 2 - y) / self.F * d))))

    def floor(self, box):
        """hộp trên ảnh chiếu ngược xuống sàn: rộng, -, -, z gần camera nhất, z xa nhất"""
        def hit(x, y):
            v = sub(self.back(x, y, 1), self.c["pos"])
            return add(self.c["pos"], mul(v, -self.c["pos"][1] / v[1])) if v[1] < -1e-4 else None
        x, y, w, h = box
        near, mid, far = hit(x + w / 2, y + h), (hit(x, y + h * .6), hit(x + w, y + h * .6)), hit(x + w / 2, y)
        if self.c.get("id") and near and far and all(mid):                    # camera quay ngang: "về phía camera" đo theo hướng nhìn, không theo z
            f = self.c["f"]; n = math.hypot(f[0], f[2]); z = lambda P: -(P[0] * f[0] + P[2] * f[2]) / n
            return [math.hypot(mid[1][0] - mid[0][0], mid[1][2] - mid[0][2]), 0, 0, z(near), z(far)]
        return [abs(mid[1][0] - mid[0][0]), 0, 0, near[2], far[2]] if near and far and all(mid) else None

    def to(self, P):
        q, c = sub(P, self.c["pos"]), self.c
        d = dot(q, c["f"])
        return [self.w / 2 + self.F * dot(q, c["r"]) / d, self.h / 2 - self.F * dot(q, c["u"]) / d]


def lens_of(s, group):
    """camera nhìn component này; phim một cảnh quay thì là camera chung"""
    return Lens(s, next((c.get("shot") for c in s["components"] if c["id"] == group), None))


def peak_box(part):
    u = part.get("union") or []
    q = [i for i, b in enumerate(u) if b]
    if not q:
        return None, None
    i = max(q, key=lambda i: max(u[i][2:]))                                   # ảnh nó to nhất: cổng d3 và room.play cùng lấy ảnh này làm mốc
    return i, u[i]


def rough(b, base):
    """space nháp dựng thử để lấy điểm gắn, camera, đường bay; chưa xét đúng sai"""
    data, _, _, plan, model, times = room.source(b)
    try:
        room.space.validate(data, {**plan, "space": base})
        return room.space.build(data, {**plan, "space": base}, model, times)
    except ValueError as e:
        stop(f"space nháp chưa dựng được: {e}")


def draft(b):
    p, m = b.need("parts", "motion")
    had = room.own(b.get("d3") or {}) if "--fresh" not in sys.argv else None
    base = had or room.draft(b)
    s = rough(b, json.loads(json.dumps(base)))
    laws = {q["id"]: q for q in (m.get("flat") or {}).get("laws", [])}
    items = respace(s, None, p)["items"]
    count = {}
    for a in items:
        count[a["p"]] = count.get(a["p"], 0) + 1
    out = []
    for q in p["parts"]:
        far = next((c.get("toward") for c in s["components"] if c["id"] == q["group"]), None)
        form = guess(q, far)
        eye = lens_of(s, q["group"])
        a = anchor_of(s, q)
        A = s["anchors"][a]
        i, box = peak_box(q)
        d = eye.depth(A)
        P = eye.back(box[0] + box[2] / 2, box[1] + box[3] / 2, d) if box else A
        if form == "ground":
            P = [P[0], 0.0, P[2]]
        elif box:                                                             # đứng ở điểm gắn hoặc trên trục của lực, không ở tâm hộp
            line = far and seat.unit(sub(s["anchors"][far], s["anchors"][anchor_of(s, q)]))
            P = add(A, seat.draft(eye.c, A, line, box, max(box[2:]) * d / eye.F))
        f = q.get("facts") or {}
        px = f.get("size") or (max(box[2:]) if box else 60)
        does = laws.get(q["id"], {}).get("does", [])
        if form == "sprite" and q.get("carrier") == "trail": form = "trail"
        many = ("fly" in does if does else count.get(q["id"], 0) >= 4) and FORMS[form]["kind"] in ("facing", "model")
        if not many and box and len(q["members"]) <= 3:
            px = max(box[2:])
        long, ratio = px * d / eye.F, max(1.0, f.get("long") or 1)
        size = [long, long / ratio] if form in ("streak", "spike", "strip", "trail", "solid", "tube", "cone", "helix", "cross", "flower") else [long, long * (.18 if form in ("ring", "ground", "arc") else 1)]
        if q.get("carrier") == "light" and form == "sprite" and box: size = [math.sqrt(box[2] * box[3]) * d / eye.F] * 2      # quầng sáng tròn từ mọi góc, hộp dẹt là vì tia hay sàn kéo nó
        comp = next((c for c in s["components"] if c["id"] == q["group"]), {})
        e = {"id": q["id"], "form": form, "anchor": a, "offset": [round(x, 2) for x in sub(P, A)], "size": [round(max(.01, x), 3) for x in size]}
        if form in ("tube", "cone", "strip", "helix") and far:
            e["to"] = far
            if len(q["members"]) <= 3 or q.get("carrier") == "sheet":
                e["size"] = [round(size3(sub(s["anchors"][far], A)), 2), round(across(b, q, eye, A, s["anchors"][far]), 3)]
                e["offset"] = [0, 0, 0]
        if comp.get("axis") and form not in ("ground", "wall", "upright", "sprite") and "to" not in e:
            e["axis"] = [round(x, 3) for x in comp["axis"]]
        e.update(place="particles" if many else "fixed", count=count.get(q["id"]) or 1 if many else q["copies"] if isinstance(q.get("copies"), int) else 1, why="", turn="", uv=uvmap.draft(form, FORMS[form], does), confidence="medium")
        if FORMS[form]["kind"] == "none": e.pop("uv")
        out.append(e)
        print(f"{q['id']:10} {q['name'][:34]:34} {FORMS[form]['name'][:30]:30} {e['size'][0]:.2f} × {e['size'][1]:.2f} m | {q.get('shape', '')} | {q.get('form', '')[:70]}")
    print("Dạng nháp chỉ đọc chữ trong bước Part. Soát space trước, rồi nhìn ref và làm theo bảng Bảy kiểu trong SKILL.md cho từng part.")
    return {"title": p["title"], "notes": "", "space": base, "parts": out}


def across(b, q, eye, A, B):
    """bề ngang (mét) của một tia nằm chéo, đọc từ các hộp đứng của nó: hộp của đoạn dài L, rộng W, nghiêng t là L·cos t + W·sin t và L·sin t + W·cos t"""
    (x0, y0), (x1, y1) = eye.to(A), eye.to(B)
    n = math.hypot(x1 - x0, y1 - y0) or 1
    c, s = abs(x1 - x0) / n, abs(y1 - y0) / n
    tr, W = {t["id"]: t["boxes"] for t in b.need("bbox")["tracks"]}, []
    for k, fr in q["members"]:
        for i in fr:
            if tr.get(k) and tr[k][i]:
                w, h = tr[k][i][2:4]
                v = (h * c - w * s) / (c * c - s * s) if abs(c - s) > .25 else min(w, h) / 2
                W.append(max(v, .15 * min(w, h)))
    W.sort()
    return max(.02, (W[len(W) // 2] if W else 20) * eye.depth(A) / eye.F)


def audit(b, plan, base):
    p, m = b.need("parts", "motion")
    if not isinstance(plan.get("space"), dict):
        return ["thiếu mục space (camera, điểm gắn, lực, component). Lấy bằng shape.py init, xem references/space.md"], [], None
    want = json.loads(json.dumps(plan["space"]))
    s, bad, doubt = room.simulate(b, want)
    if s is None:
        return bad, [], None
    laws = {q["id"]: q for q in (m.get("flat") or {}).get("laws", [])}
    part = {q["id"]: q for q in p["parts"]}
    homes = {f["id"]: f for f in p.get("families", [])}
    keep = {"id", "form", "mesh", "orient", "anchor", "offset", "to", "toOffset", "axis", "from", "sweep", "size", "bend", "count", "spread", "place", "into", "arms", "foot", "views", "rhythm", "why", "turn", "uv", "confidence", "note", "bake", "around", "lean", "curl", "stages", "proof", "fill", "thin", "against", "aside", "bias"}
    vec = lambda v: isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v)
    for q in plan["parts"]:
        i, F = q["id"], FORMS.get(q.get("form"))
        eye = lens_of(s, part[i]["group"]) if i in part else None
        bad += [f"{i}: không có mục {k}" for k in sorted(set(q) - keep)]
        if not F:
            bad.append(f"{i}: form {q.get('form')} không có. Chọn: {', '.join(FORMS)}")
            continue
        if not str(q.get("why", "")).strip():
            bad.append(f"{i}: chưa viết why")
        if q.get("confidence", "medium") not in ("high", "medium", "low"):
            bad.append(f"{i}: confidence là high, medium hoặc low")
        if F["kind"] == "none":
            if q["form"] == "painted" and q.get("into") not in part:
                bad.append(f"{i}: painted cần into là ID của part chứa nó")
            continue
        if not str(q.get("turn", "")).strip():
            bad.append(f"{i}: chưa viết turn (xoay camera 90° thì nhìn thấy gì)")
        x, y = uvmap.check(i, q, F, MAPS, laws.get(i, {}).get("does", ()), q.get("against", ""))
        bad += x; doubt += y
        k = q.get("bake")
        if F["kind"] == "facing":                                             # tấm quay về camera: xoay có làm sai hình không
            if not (isinstance(k, list) and k and all(x in BAKE for x in k)):
                bad.append(f"{i}: quay về camera thì cần bake, hình vẽ mang sẵn những gì: {', '.join(f'{x} ({v[0].lower()})' for x, v in BAKE.items())}")
            else:
                for x in k:
                    if x not in SAFE and not (x == "tail" and q["form"] in ("streak", "spike", "strip", "trail")) and not (x == "contact" and q["form"] in ("upright", "plume", "spike")):
                        bad.append(f"{i}: {BAKE[x][0].lower()} mà để {q['form']}. {BAKE[x][1]} Sửa: {CURE[x]}")
                if q["form"] == "sprite" and "axis" in k:
                    bad.append(f"{i}: hình có trục mà để sprite, trục đó xoay theo camera. Khóa vào hướng thật: streak, spike, upright, strip")
            r0 = q.get("around")
            if q["form"] in ("strip", "trail") and isinstance(r0, (int, float)) and r0 > 0 and q.get("size") and q["size"][1] > .15 * r0:
                bad.append(f"{i}: dải rộng {q['size'][1]:.2f} m ôm vòng bán kính {r0:.2f} m mà mặt quay về camera: nhìn từ trên hay từ sau nó tự lật như ruy băng. Dưới {.15 * r0:.2f} m mới coi là sợi, rộng hơn thì dùng band")
        elif k is not None and not (isinstance(k, list) and all(x in BAKE for x in k)):
            bad.append(f"{i}: bake là danh sách lấy trong {', '.join(BAKE)}")
        for k in ("lean", "curl"):
            v = q.get(k)
            if v is not None and not (isinstance(v, (int, float)) or isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)):
                bad.append(f"{i}: {k} là độ, hoặc [nhỏ nhất, lớn nhất]")
        if q["form"] == "band" and q.get("lean") is None:
            bad.append(f"{i}: band cần lean: 0 nằm phẳng như trên sàn, 90 dựng đứng, trên 90 là áp vào vách phễu; thêm curl là độ khum của mặt cắt")
        w = q.get("proof")
        if w is not None and not (isinstance(w, dict) and all(k in PROOF and str(v).strip() for k, v in w.items())):
            bad.append(f"{i}: proof là {{khóa: ảnh nào, thấy gì}}, khóa lấy trong: " + "; ".join(f"{k} ({v})" for k, v in PROOF.items()))
        elif q["form"] == "dome" and len(w or {}) < 2 and "angle" not in (w or {}):
            bad.append(f"{i}: dome là vỏ cầu thật mà chưa đủ bằng chứng. Ở một góc máy, vỏ cầu và tấm vẽ quay về camera ra cùng một hình. Ghi proof từ hai khóa trở lên (hoặc angle): " + "; ".join(f"{k} ({v})" for k, v in PROOF.items()) + ". Không đủ thì đổi sang card (cụm rách, gai, sét) hoặc bulge (quả sáng tròn)")
        for k in ("anchor", "to"):
            if q.get(k) is not None and q[k] not in s["anchors"]:
                bad.append(f"{i}: {k} {q[k]} không phải điểm gắn. Có: {', '.join(s['anchors'])}")
        if q.get("bias") is not None and not (isinstance(q["bias"], (int, float)) and abs(q["bias"]) <= 1):
            bad.append(f"{i}: bias là số mét kéo về phía mắt đang nhìn, từ -1 tới 1")
        for k in ("offset", "toOffset", "axis", "from"):
            if q.get(k) is not None and not vec(q[k]):
                bad.append(f"{i}: {k} phải là [x, y, z]")
        z = q.get("size")
        if not (isinstance(z, list) and len(z) == 2 and all(isinstance(x, (int, float)) and x > 0 for x in z)):
            bad.append(f"{i}: size là [{F['size']}] bằng mét, đều lớn hơn 0")
        if q.get("place", "fixed") not in ("fixed", "particles"):
            bad.append(f"{i}: place là fixed hoặc particles")
        if "anchor" not in q:
            bad.append(f"{i}: thiếu anchor")
        r = part[i]
        fams = [homes[k] for k in r.get("family") or [] if k in homes]
        if r.get("hero"):
            if r.get("stages") and not all(str((q.get("stages") or {}).get(k, "")).strip() for k in ("birth", "peak", "fade")):
                bad.append(f"{i}: hình chính cần stages {{birth, peak, fade}}: mỗi lúc khối này to cỡ nào, đường bao ra sao, có còn là cùng một khối không. Bước Part đã tả ba lúc, dạng 3D phải đúng ở cả ba")
            v = q.get("views") or {}
            lack = [k for k in VIEWS if not str(v.get(k, "")).strip()]
            if lack:
                bad.append(f"{i}: hình chính cần views, mỗi góc một câu thấy gì: thiếu {', '.join(lack)}")
            elif len({str(v[k]).strip().lower() for k in VIEWS}) < 4:
                bad.append(f"{i}: views chép lại một câu cho nhiều góc")
        for f in fams:
            if f["kind"] == "swirl" and q["form"] != "vortex" and r.get("hero") and not (r.get("carrier") in ("card", "sheet") and q.get("arms") == f["count"]):
                bad.append(f"{i}: họ {f['name']} là xoáy đếm được {f['count']} cánh, dùng form vortex để giữ số cánh. Cánh vẽ sẵn trên một mesh (carrier sheet) thì giữ dạng đó, ghi arms: {f['count']}")
            mates = [o.get("arms") or 0 for o in plan["parts"] if o.get("form") == "vortex" and f["id"] in (part.get(o["id"], {}).get("family") or []) and o.get("arms") != f["count"]]  # một họ chia ra vài part thì cộng cánh lại
            if q["form"] == "vortex" and f["kind"] == "swirl" and q.get("arms") != f["count"] and sum(mates) != f["count"]:
                bad.append(f"{i}: arms {q.get('arms')} khác số cánh trong ref là {f['count']}")
            n = q.get("count", 1)
            if f.get("count") and f["kind"] in ("hang", "crystal", "plume", "plate") and n > 2.5 * f["count"] and not str(q.get("rhythm", "")).strip():
                bad.append(f"{i}: ref có {f['count']} mà đặt {n}. Ghi rhythm: thêm ở phía nào, chỗ nào để trống, dài ngắn ra sao để mật độ nhìn từ góc nào cũng như ref")
        wet = [f for f in fams if f["kind"] == "spray"]
        got = len([m for m, _ in r.get("members") or [] if any(m in f["ids"] for f in wet)]) if wet and all("ids" in f for f in wet) else 0
        if got > 3 and r.get("carrier") not in ("card", "sheet", "cluster", "light") and q.get("count", 1) < .5 * got and not str(q.get("rhythm", "")).strip():
            bad.append(f"{i}: bước BBox theo dõi {got} mảng văng mà chỉ đặt {q.get('count', 1)} hạt. Một hạt là một mảng: gộp nhiều mảng vào một tấm thì chúng cùng trôi, cùng tan. Ghi count theo số mảng, hoặc rhythm vì sao bớt. Cả đám thật ra vẽ trên một tấm thì sửa carrier ở bước Part")
        if F["kind"] != "none" and q["form"] == "ground" and not bad:
            n, box = peak_box(r)
            g = eye.floor(box) if box else None
            if g and (r.get("hero") or q.get("count", 1) == 1):
                A = s["anchors"][q["anchor"]]
                z = -(A[0] * eye.c["f"][0] + A[2] * eye.c["f"][2]) / math.hypot(eye.c["f"][0], eye.c["f"][2]) if eye.c.get("id") else A[2]
                g = [g[0], g[3] - z, z - g[4]]
                say = f"ref trải rộng {g[0]:.1f} m, vươn về camera {g[1]:.1f} m, ra sau {g[2]:.1f} m tính từ điểm gắn"
                v = q.get("foot")
                if not vec(v):
                    bad.append(f"{i}: tấm nằm sàn cần foot [rộng, về phía camera, ra sau]. Chiếu ngược hộp xuống sàn: {say}")
                elif abs(v[0] - g[0]) > .3 * g[0] or abs(v[1] - g[1]) > .3 * max(.5, g[1]):
                    bad.append(f"{i}: foot {v} lệch ref quá 30%. {say}. Sàn nhìn xiên nên bề sâu trong ảnh bị dẹt, đừng lấy tỉ lệ của hộp")
    if any("space là" in x or "không có mục" in x or "size là" in x or "form " in x or "anchor" in x or "không phải điểm gắn" in x for x in bad):
        return bad, [], None                                                  # chưa đủ số để đi vòng quanh
    def axis_of(q):
        A = add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0])
        v = sub(add(s["anchors"][q["to"]], q.get("toOffset") or [0, 0, 0]), A) if q.get("to") else q.get("axis") or [0, 1, 0]
        return [x / (size3(v) or 1) for x in v] if size3(v) > 1e-6 else [0, 1, 0]
    def ends_of(q):
        A = add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0])
        return A, add(s["anchors"][q["to"]], q.get("toOffset") or [0, 0, 0]) if q.get("to") else add(A, mul(axis_of(q), max(q.get("size") or [0])))
    x, y = seat.scan(plan["parts"], plan["space"], s, p["parts"], lambda g: lens_of(s, g).c)
    bad += [w for _, w in x]; doubt += [w for _, w in y]
    x, y, tour = around.check(plan, part, axis_of, lambda g: mul(lens_of(s, g).c["f"], -1), ends_of)
    bad += x; doubt += y
    if bad:
        return bad, [], None
    of = lambda q: FORMS[q["form"]]["kind"]
    for q in plan["parts"]:
        i, r, k = q["id"], part[q["id"]], of(q)
        eye = lens_of(s, r["group"])
        if k == "none":
            continue
        text = " ".join(str(r.get(x) or "") for x in ("shape", "form", "name")).lower()
        a, c = q["size"]
        say = " ".join(str(q.get(x) or "") for x in ("why", "turn")).lower()
        if q["form"] in ("strip", "trail") and q.get("around") is None and re.search(r"quanh (trục|thân|chân|người)|quấn|\bôm\b", say):
            doubt.append(f"{i}: dải quấn quanh trục mà mặt quay về camera. Ghi around (bán kính vòng ôm, mét) để so với bề rộng, dải có bản thì đổi sang band")
        if k == "facing" and a * c > .5 and q.get("count", 1) < 3 and q["form"] == "sprite" and not re.search(r"quầng|lóe|sáng|glow|flash", text):
            doubt.append(f"{i}: một tấm to {a:.1f} × {c:.1f} m đứng một mình quay theo camera thì đi vòng quanh vẫn thấy đúng một mặt. Chia thành vài tấm nhỏ lệch nhau trong 3D")
        if q["form"] == "sprite" and re.search(r"vòng|ring", text):
            doubt.append(f"{i}: vòng mà để sprite. Nghiêng camera thì vòng nghiêng theo, không còn ôm trục")
        if q["form"] == "sprite" and max(a, c) / min(a, c) > 3.5:
            doubt.append(f"{i}: sprite dài gấp {max(a, c) / min(a, c):.1f} lần rộng. Hình có hướng thì khóa trục: streak, spike, upright hoặc strip")
        if k == "model" and "add" in str(r.get("blend", "")):
            doubt.append(f"{i}: khối đặc nhưng bước Part ghi blend cộng. Khối thật phải che được thứ phía sau")
        if q["form"] == "sprite" and any(homes.get(f, {}).get("kind") == "plume" for f in r.get("family") or []):
            doubt.append(f"{i}: luồng khói có gốc và ngọn mà để sprite tròn thì thành cục bông. Dùng plume")
        if q["form"] == "sprite" and re.search(r"quầng", text) and q.get("count", 1) > 1 and any(o["form"] in ("solid", "prop", "spike", "streak") and o.get("anchor") == q.get("anchor") and o["id"] != i and o.get("count", 1) == q.get("count", 1) for o in plan["parts"]):
            doubt.append(f"{i}: quầng tròn đi kèm vật dài thì xoay là thành đốm rời. Để shader viền của chính vật đó lo, hoặc kéo quầng theo trục vật")
        if q["form"] == "card" and q.get("count", 1) < 2:
            doubt.append(f"{i}: card chỉ có một tấm thì xoay không thấy xô lớp. Chia 2–3 tấm lệch sâu, hoặc ghi vào note vì sao một tấm là đủ")
        if q["form"] == "dome" and re.search(r"rách|thủng|mảnh|sét|điện|gai|torn|lightning", text):
            doubt.append(f"{i}: vỏ rách, vỏ điện mà dựng cầu thật thì xoay ra thành quả bóng nhăn, hình của góc ref bị kéo giãn ở hông. Thử card trước")
        if q["form"] == "dome" and re.search(r"khói|lửa|sương|smoke|fire", text):
            doubt.append(f"{i}: khói lửa trên vỏ cầu dễ ra bong bóng. Thử nhiều sprite lệch nhau")
        A = add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0])
        n, box = peak_box(r)
        if box and q.get("place", "fixed") == "fixed" and not q.get("to"):
            x, y = eye.to(A)
            dx = max(box[0] - x, 0, x - box[0] - box[2])
            dy = max(box[1] - y, 0, y - box[1] - box[3])
            if math.hypot(dx, dy) > max(24, .2 * max(box[2:])):
                doubt.append(f"{i}: đứng lệch vùng của nó ở ảnh {n + 1} {math.hypot(dx, dy):.0f} px")
        if box:
            px = max(a, c) * eye.F / max(.1, eye.depth(A))
            if q.get("place", "fixed") == "fixed" and q.get("count", 1) == 1 and not q.get("to") and not .3 < px / max(box[2:]) < 3:
                doubt.append(f"{i}: cỡ {max(a, c):.2f} m chiếu ra {px:.0f} px, trong ảnh là {max(box[2:]):.0f} px")
    live = [q for q in plan["parts"] if of(q) != "none"]
    n = {k: sum(of(q) == k for q in live) for k in ("model", "mesh", "facing")}
    print("Tổng:", ", ".join(f"{KINDS[k][0]} {v}" for k, v in n.items()), "| không hình riêng", len(plan["parts"]) - len(live))
    print("Thư viện 342 effect: sprite 30% số lớp, tấm có trục 18%, vòng 13%, mặt phẳng 10%, cung 8%, vỏ cầu 8%, ống 4%, dải 3%, vật rắn 2%.")
    if live and n["facing"] == len(live) and len(live) > 5:
        doubt.append("mọi part đều quay về camera: soát lại vòng, vết sàn, vỏ, mảnh rắn")
    if n["model"] > .3 * len(live):
        doubt.append(f"{n['model']} trên {len(live)} part là khối đặc. Trong thư viện chỉ 10% số effect có vật rắn, xem lại part nào chỉ cần tấm")
    for g in {q["group"] for q in p["parts"]}:
        eye = lens_of(s, g)
        for q in live:
            z = q.get("size") or [1, 1]
            if part[q["id"]]["group"] == g and part[q["id"]].get("carrier") == "light" and q["form"] in ("sprite", "bulge") and max(z) > 1.12 * min(z):
                doubt.append(f"{q['id']}: quầng sáng ghi {z[0]:.2f} × {z[1]:.2f} m. Hộp trên ảnh dẹt vì tia, sàn hoặc góc cúi kéo nó; quầng quay về camera thì tròn, lấy hai số bằng nhau")
    mine = {q["id"]: q.get("form") for q in plan["parts"]}
    for a, src, k, level in p.get("links") or []:                                        # part dùng lại: cùng mesh thì cùng dạng
        if level in ("component", "part", "mesh") and mine.get(a) != mine.get(src):
            doubt.append(f"{a}: bước Part ghi {k}, dùng lại {src}, mà dạng ở đây là {mine.get(a)} còn kia là {mine.get(src)}. Cho cùng dạng, hoặc hạ mức reuse xuống drawing")
    out = []
    for q in plan["parts"]:                                                                # tấm và mesh không bay: cỡ, chỗ dời, phần đã lộ theo từng ảnh
        L = laws.get(q["id"])
        if L and of(q) != "none" and q.get("place", "fixed") == "fixed":
            eye = lens_of(s, part[q["id"]]["group"])
            v = next((v for v in s.get("vectors") or [] if v["id"] == L["force"]), {})
            q = {**q, "play": room.play(part[q["id"]], L, eye.c, max(.3, eye.depth(add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0]))), v.get("dir"), q["form"] == "ground")}
        out.append(q)
    stay = {k for q in plan["parts"] if q.get("place", "fixed") == "fixed" for k, _ in part[q["id"]]["members"]}
    s["items"] = [it for it in s["items"] if it.get("emitter") or it.get("src") not in stay]           # nét vẽ trên tấm, trên mesh đã có tấm đó mang: chấm của chúng chỉ là hộp chiếu lên mặt phẳng của ref
    faces = {}
    for q in live: faces.setdefault(FORMS[q["form"]]["face"], []).append(q["id"])
    for k, v in faces.items(): print(f"{FACES[k][0]}: {' '.join(v)}")
    return bad, doubt, {"title": plan.get("title") or p["title"], "notes": plan.get("notes", ""), "space": s, "plan": {"space": plan["space"]}, "tour": tour, "parts": out}


def back(d):
    """dữ liệu trong trang → tệp để sửa tiếp"""
    return {"title": d["title"], "notes": d["notes"], **({"space": d["plan"]["space"]} if d.get("plan") else {}), "parts": [{k: v for k, v in q.items() if k != "play"} for q in d["parts"]]}


def export(a):
    b = Book(a.folder)
    s = b.space()
    if not s:
        stop("trang chưa có mô phỏng 3D")
    Path(a.file).write_text(json.dumps(s, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(a.file)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    desk(__doc__, "d3", draft, audit, {"space": ([("folder", {}), ("file", {})], export)}, back)
