"""Phân tích từng part nên là khối 3D, mesh, hay tấm quay về camera, rồi ghi vào trang chung.

  python shape.py init   INPUT_DIR 3d.json     nháp từ bước Part và Motion, kèm cỡ tính ra mét
  python shape.py check  INPUT_DIR 3d.json     báo lỗi và chỗ đáng ngờ
  python shape.py render INPUT_DIR 3d.json     ghi bước 3D vào INPUT_DIR/.output/vfx-pipeline-visualization.html
  python shape.py plan   INPUT_DIR 3d.json     lấy bản đang có trong trang ra để sửa tiếp

Để 3d.json trong thư mục tạm, ngoài .output. Chỉ cần thư viện chuẩn của Python.
"""
import json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "vfx-pipeline-visualization" / "scripts"))
try:
    from book import desk, respace, stop
except ImportError:
    sys.exit("Thiếu skill vfx-pipeline-visualization nằm cạnh vfx-3d: mọi skill VFX ghi chung vào trang của nó.")

WORDS = json.loads((ROOT / "vfx-3d" / "assets" / "forms.json").read_text(encoding="utf-8"))
FORMS, KINDS = WORDS["forms"], WORDS["kinds"]
VIEWS = ("0", "45", "90", "180", "top")
# chữ trong mô tả part gợi ý dạng nào. Xét từ trên xuống, chỉ để nháp
FACE = [("spike", r"gốc (ở|rộng|bám|chìm)|có chân|radial"), ("upright", r"trục đứng|đứng thẳng|upright"), ("strip", r"theo trục tia|dọc trục|dọc đường"), ("streak", r"kéo dài|stretch|hướng bay|vận tốc|velocity"), ("sprite", r"")]
LATTICE = [("solid", r"thoi|tinh thể|ít mặt|lăng trụ|khối đặc|vật rắn|\bđá\b|solid|rock|ice"), ("wall", r"vành loe|vành đứng|quanh chân"), ("arc", r"\bcung\b|\barc\b"), ("ring", r"vòng|vành|ring|torus"), ("helix", r"xoắn|helix|lốc"), ("tube", r"ống|\btrụ\b|\bnón\b|ôm thân|cylinder|tube|cone"), ("dome", r"cầu|vòm|dome|sphere"), ("ground", r"sàn|ground"), ("disc", r"")]
WAY = [(r"decal|nằm sàn|mặt sàn", [("ground", r"")]), (r"\btrail\b|vệt kéo|đuôi đạn", [("trail", r"")]), (r"ribbon|\bdải\b", [("strip", r"")]), (r"billboard|sprite|flipbook|quầng", FACE), (r"mesh|solid|khối|quad nằm", LATTICE), (r"", FACE)]


def guess(q):
    head, text = str(q.get("shape") or "").lower(), " ".join(str(q.get(k) or "") for k in ("shape", "form")).lower()
    pool = next(f for r, f in WAY if re.search(r, head))
    return next((f for f, r in pool if r and re.search(r, head)), None) or next(f for f, r in pool if re.search(r, text))


sub = lambda a, b: [x - y for x, y in zip(a, b)]
add = lambda a, b: [x + y for x, y in zip(a, b)]
mul = lambda a, k: [x * k for x in a]
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
size3 = lambda a: math.sqrt(dot(a, a))


def scene(b):
    p, m = b.need("parts", "motion")
    s = m.get("space")
    if not s or not s.get("items"):
        stop("bước motion chưa có phần 3D (camera, điểm gắn, đường bay). Chạy lại vfx-motion với mục space")
    return p, s


def anchor_of(s, part):
    return next((c["anchor"] for c in s["components"] if c["id"] == part["group"]), next(iter(s["anchors"])))


class Lens:
    """camera của bước Motion: mét ra pixel và ngược lại"""

    def __init__(self, s):
        c = s["camera"]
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
        return [abs(mid[1][0] - mid[0][0]), 0, 0, near[2], far[2]] if near and far and all(mid) else None

    def to(self, P):
        q, c = sub(P, self.c["pos"]), self.c
        d = dot(q, c["f"])
        return [self.w / 2 + self.F * dot(q, c["r"]) / d, self.h / 2 - self.F * dot(q, c["u"]) / d]


def peak_box(part):
    u = part.get("union") or []
    q = [i for i, b in enumerate(u) if b]
    if not q:
        return None, None
    want = (part.get("clock") or [1, 1, 1])[1] - 1
    i = min(q, key=lambda i: abs(i - want))
    return i, u[i]


def draft(b):
    p, s = scene(b)
    eye, items = Lens(s), respace(s, None, p)["items"]
    count = {}
    for a in items:
        count[a["p"]] = count.get(a["p"], 0) + 1
    out = []
    for q in p["parts"]:
        form = guess(q)
        a = anchor_of(s, q)
        A = s["anchors"][a]
        i, box = peak_box(q)
        d = eye.depth(A)
        P = eye.back(box[0] + box[2] / 2, box[1] + box[3] / 2, d) if box else A
        if form == "ground":
            P = [P[0], 0.0, P[2]]
        f = q.get("facts") or {}
        px = f.get("size") or (max(box[2:]) if box else 60)
        many = count.get(q["id"], 0) >= 4 and FORMS[form]["kind"] in ("facing", "model")
        if not many and box and len(q["members"]) <= 3:
            px = max(box[2:])
        long, ratio = px * d / eye.F, max(1.0, f.get("long") or 1)
        size = [long, long / ratio] if form in ("streak", "spike", "strip", "trail", "solid", "tube", "helix") else [long, long * (.18 if form in ("ring", "ground", "arc") else 1)]
        comp = next((c for c in s["components"] if c["id"] == q["group"]), {})
        far = comp.get("toward")
        e = {"id": q["id"], "form": form, "anchor": a, "offset": [round(x, 2) for x in sub(P, A)], "size": [round(max(.01, x), 3) for x in size]}
        if form in ("tube", "strip", "helix") and far:
            e["to"] = far
            if len(q["members"]) <= 3:
                e["size"][0] = round(size3(sub(s["anchors"][far], A)), 2)
        if comp.get("axis") and form not in ("ground", "wall", "upright", "sprite") and "to" not in e:
            e["axis"] = [round(x, 3) for x in comp["axis"]]
        e.update(place="particles" if many else "fixed", count=1 if not many else count[q["id"]], why="", turn="", uv="", confidence="medium")
        out.append(e)
        print(f"{q['id']:10} {q['name'][:34]:34} {FORMS[form]['name'][:30]:30} {e['size'][0]:.2f} × {e['size'][1]:.2f} m | {q.get('shape', '')} | {q.get('form', '')[:70]}")
    print("Bản nháp chỉ đọc chữ trong bước Part. Nhìn ref, trả lời sáu câu hỏi trong references/choose-form.md rồi viết why, turn cho từng part.")
    return {"title": p["title"], "notes": "", "parts": out}


def audit(b, plan, base):
    p, s = scene(b)
    eye, bad, doubt = Lens(s), [], []
    part = {q["id"]: q for q in p["parts"]}
    homes = {f["id"]: f for f in p.get("families", [])}
    keep = {"id", "form", "mesh", "orient", "anchor", "offset", "to", "toOffset", "axis", "size", "bend", "count", "spread", "place", "into", "arms", "foot", "views", "rhythm", "why", "turn", "uv", "confidence", "note"}
    vec = lambda v: isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v)
    for q in plan["parts"]:
        i, F = q["id"], FORMS.get(q.get("form"))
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
        for k in ("anchor", "to"):
            if q.get(k) is not None and q[k] not in s["anchors"]:
                bad.append(f"{i}: {k} {q[k]} không phải điểm gắn. Có: {', '.join(s['anchors'])}")
        for k in ("offset", "toOffset", "axis"):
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
            v = q.get("views") or {}
            lack = [k for k in VIEWS if not str(v.get(k, "")).strip()]
            if lack:
                bad.append(f"{i}: hình chính cần views, mỗi góc một câu thấy gì: thiếu {', '.join(lack)}")
            elif len({str(v[k]).strip().lower() for k in VIEWS}) < 4:
                bad.append(f"{i}: views chép lại một câu cho nhiều góc")
        for f in fams:
            if f["kind"] == "swirl" and q["form"] != "vortex" and r.get("hero"):
                bad.append(f"{i}: họ {f['name']} là xoáy đếm được {f['count']} cánh, dùng form vortex để giữ số cánh")
            if q["form"] == "vortex" and f["kind"] == "swirl" and q.get("arms") != f["count"]:
                bad.append(f"{i}: arms {q.get('arms')} khác số cánh trong ref là {f['count']}")
            n = q.get("count", 1)
            if f.get("count") and f["kind"] in ("hang", "crystal", "plume", "plate") and n > 2.5 * f["count"] and not str(q.get("rhythm", "")).strip():
                bad.append(f"{i}: ref có {f['count']} mà đặt {n}. Ghi rhythm: thêm ở phía nào, chỗ nào để trống, dài ngắn ra sao để mật độ nhìn từ góc nào cũng như ref")
        if F["kind"] != "none" and q["form"] == "ground" and not bad:
            n, box = peak_box(r)
            g = eye.floor(box) if box else None
            if g and (r.get("hero") or q.get("count", 1) == 1):
                A = s["anchors"][q["anchor"]]
                g = [g[0], g[3] - A[2], A[2] - g[4]]
                say = f"ref trải rộng {g[0]:.1f} m, vươn về camera {g[1]:.1f} m, ra sau {g[2]:.1f} m tính từ điểm gắn"
                v = q.get("foot")
                if not vec(v):
                    bad.append(f"{i}: tấm nằm sàn cần foot [rộng, về phía camera, ra sau]. Chiếu ngược hộp xuống sàn: {say}")
                elif abs(v[0] - g[0]) > .3 * g[0] or abs(v[1] - g[1]) > .3 * max(.5, g[1]):
                    bad.append(f"{i}: foot {v} lệch ref quá 30%. {say}. Sàn nhìn xiên nên bề sâu trong ảnh bị dẹt, đừng lấy tỉ lệ của hộp")
    if bad:
        return bad, [], None
    of = lambda q: FORMS[q["form"]]["kind"]
    for q in plan["parts"]:
        i, r, k = q["id"], part[q["id"]], of(q)
        if k == "none":
            continue
        text = " ".join(str(r.get(x) or "") for x in ("shape", "form", "name")).lower()
        a, c = q["size"]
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
        z = [eye.depth(add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0])) for q in live if part[q["id"]]["group"] == g and q.get("place", "fixed") == "fixed"]
        if len(z) > 4 and max(z) - min(z) < .02:
            doubt.append(f"nhóm {g}: {len(z)} part cùng một độ sâu, nhìn ngang chỉ còn một dải mỏng. Lệch offset theo trục nhìn")
    return bad, doubt, {"title": plan.get("title") or p["title"], "notes": plan.get("notes", ""), "parts": plan["parts"]}


if __name__ == "__main__":
    desk(__doc__, "d3", draft, audit)
