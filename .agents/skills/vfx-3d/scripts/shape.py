"""Builds the effect in space: places, forces and 3D flight paths, then what every part exists as, its UV, and how it looks from every angle.

  python shape.py init   INPUT_DIR 3d.json     draft from BBox, Part and Motion: space (camera, anchors, forces, solids, lights, emitters) and parts (geometry, metres, UV)
  python shape.py check  INPUT_DIR 3d.json     simulates, compares with the 2D arrows, checks geometry, UV, lamps and 60 angles. Writes nothing
  python shape.py render INPUT_DIR 3d.json     like check, then writes the 3D step into INPUT_DIR/.output/vfx-pipeline-visualization.html
  python shape.py plan   INPUT_DIR 3d.json     takes the plan out of the page to edit it
  python shape.py space  INPUT_DIR space.json  exports the simulation alone, in metres, for form3d.py of vfx-creator

Keep 3d.json in a scratch folder outside .output. Needs Pillow, shared with vfx-motion.
"""
import json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "vfx-pipeline-visualization" / "scripts")]
try:
    from book import Book, desk, respace, stop
except ImportError:
    sys.exit("error: the skill vfx-pipeline-visualization has to sit next to vfx-3d, all VFX skills write into its page.")
import around, lights, room, seat, uvmap

WORDS = json.loads((ROOT / "vfx-3d" / "assets" / "forms.json").read_text(encoding="utf-8"))
FORMS, KINDS, BAKE, FACES, MAPS = (WORDS[k] for k in ("forms", "kinds", "bake", "faces", "maps"))
AXIAL = ("streak", "spike", "upright", "plume", "strip", "trail")   # faces the camera, but its long axis is locked to a real direction
SAFE = {"round", "axis"}
CURE = {"bend": "draw it STRAIGHT and let it run on a band or a path that follows the real bend", "tail": "split the round mass (sprite) from its tail (band, or streak along the wind)",
        "view": "use ring, disc, ground: the camera does the flattening", "wrap": "use band, vortex, tube, helix: the far half has to be hidden for real", "contact": "a foot on the floor is ground or a band with lean 0–25; standing in place is upright"}
VIEWS = ("0", "45", "90", "180", "top", "low")
# a real shell needs evidence, because from one camera a shell and a painted card that faces it give the same picture
PROOF = {"angle": "the reference has another angle and it stays round there", "closed": "closed outline that hardly changes during its life", "far": "the far half shows through the near one, two textures slide against each other", "flow": "the texture gets dense and thin at the rim and curves with the surface", "inside": "a thing or a person stands inside, hidden by the near half and not by the far one"}
# words in the description of a part hint at a geometry. Read top to bottom, for the draft only
FACE = [("spike", r"gốc (ở|rộng|bám|chìm)|có chân|radial|root(ed)?\b"), ("upright", r"trục đứng|đứng thẳng|upright"), ("strip", r"theo trục tia|dọc trục|dọc đường|along the (axis|beam|path)"), ("streak", r"kéo dài|stretch|hướng bay|vận tốc|velocity"), ("sprite", r"")]
LATTICE = [("solid", r"thoi|tinh thể|ít mặt|lăng trụ|khối đặc|vật rắn|\bđá\b|solid|rock|\bice\b|crystal"), ("wall", r"vành loe|vành đứng|quanh chân|standing (rim|ring)"), ("arc", r"\bcung\b|\barc\b"), ("ring", r"vòng|vành|ring|torus"), ("helix", r"xoắn|helix|lốc|spiral|twist"), ("cone", r"\bnón\b|phễu|cone|frustum|funnel"), ("tube", r"ống|\btrụ\b|ôm thân|cylinder|tube"), ("card", r"rách|vỏ điện|lưới điện|chùm|tua tủa|torn|bunch|cluster"), ("dome", r"cầu|vòm|dome|sphere"), ("ground", r"sàn|ground|floor"), ("disc", r"")]
WAY = [(r"decal|nằm sàn|mặt sàn|flat on the floor", [("ground", r"")]), (r"\btrail\b|vệt kéo|đuôi đạn", [("trail", r"")]), (r"ribbon|\bdải\b|\bstrip\b", [("strip", r"")]), (r"billboard|sprite|flipbook|quầng|halo|quay về (camera|mắt)|faces the (camera|eye)|camera facing", FACE), (r"mesh|solid|khối|quad nằm|lying quad", LATTICE), (r"", FACE)]


def guess(q, far=None):
    """far: this component has a push towards another point, so its long card or mesh lies along that path"""
    head, text = str(q.get("shape") or "").lower(), " ".join(str(q.get(k) or "") for k in ("shape", "form")).lower()
    if q.get("carrier") == "screen" or (q.get("warp") or {}).get("as") == "spot": return "screen"
    if q.get("carrier") == "warp": return "sprite"
    kind = (q.get("light") or {}).get("kind")
    if kind: return "sprite" if kind == "glow" else "screen"                    # a lamp and the surface make it, see lights.py
    if q.get("carrier") == "light":                                            # pages made before the Part step said which light it is
        return "screen" if re.search(r"đèn điểm|cả cảnh|cả khung", head) else "ground" if re.search(r"\bsàn\b|mặt đất|ground", head + " " + q["name"].lower()) else "sprite"
    if q.get("carrier") == "sheet" and far and re.search(r"ống|\btrụ\b|\bdải\b|\btia\b|dọc|beam|tube|cylinder|strip|along", text + " " + q["name"].lower()):
        return "tube" if re.search(r"ống|\btrụ\b|vỏ|tube|cylinder|shell", text) and not re.search(r"\bdải\b|\bstrip\b", text) else "strip"
    if re.search(r"ống kính|ngang màn hình|lens", head + " " + text + " " + q["name"].lower()): return "screen"
    pool = next(f for r, f in WAY if re.search(r, head))
    if pool is FACE and not re.search(WAY[3][0], head):                        # neither card nor mesh is written: trust words that name a solid shape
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
    """camera of the reference: metres to pixels and back"""

    def __init__(self, s, shot=None):
        c = s["camera"]
        if shot:                                                              # a film with several shots: every component is seen by the camera of its shot
            c = {**c, **next(q for q in c["shots"] if q["id"] == shot)}
        self.c, self.F, (self.w, self.h) = c, c["focal_px"], c["size"]

    def depth(self, P):
        return dot(sub(P, self.c["pos"]), self.c["f"])

    def back(self, x, y, d):
        c = self.c
        return add(c["pos"], add(mul(c["f"], d), add(mul(c["r"], (x - self.w / 2) / self.F * d), mul(c["u"], (self.h / 2 - y) / self.F * d))))

    def floor(self, box):
        """box on the picture projected back to the floor: width, -, -, z nearest to the camera, z furthest"""
        def hit(x, y):
            v = sub(self.back(x, y, 1), self.c["pos"])
            return add(self.c["pos"], mul(v, -self.c["pos"][1] / v[1])) if v[1] < -1e-4 else None
        x, y, w, h = box
        near, mid, far = hit(x + w / 2, y + h), (hit(x, y + h * .6), hit(x + w, y + h * .6)), hit(x + w / 2, y)
        if self.c.get("id") and near and far and all(mid):                    # camera turned sideways: "towards the camera" follows its view, not z
            f = self.c["f"]; n = math.hypot(f[0], f[2]); z = lambda P: -(P[0] * f[0] + P[2] * f[2]) / n
            return [math.hypot(mid[1][0] - mid[0][0], mid[1][2] - mid[0][2]), 0, 0, z(near), z(far)]
        return [abs(mid[1][0] - mid[0][0]), 0, 0, near[2], far[2]] if near and far and all(mid) else None

    def to(self, P):
        q, c = sub(P, self.c["pos"]), self.c
        d = dot(q, c["f"])
        return [self.w / 2 + self.F * dot(q, c["r"]) / d, self.h / 2 - self.F * dot(q, c["u"]) / d]


def lens_of(s, group):
    """camera that sees this component; with a single shot it is the common camera"""
    return Lens(s, next((c.get("shot") for c in s["components"] if c["id"] == group), None))


def peak_box(part):
    u = part.get("union") or []
    q = [i for i, b in enumerate(u) if b]
    if not q:
        return None, None
    i = max(q, key=lambda i: max(u[i][2:]))                                   # picture where it is largest: the d3 gate and room.play use the same one
    return i, u[i]


def rough(b, base):
    """draft space built once to get anchors, camera and paths; right or wrong is not asked yet"""
    data, _, _, plan, model, times = room.source(b)
    try:
        room.space.validate(data, {**plan, "space": base})
        return room.space.build(data, {**plan, "space": base}, model, times)
    except ValueError as e:
        stop(f"the drafted space cannot be built: {e}")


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
        elif box:                                                             # stands at the anchor or on the axis of the force, not at the centre of its box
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
        if q.get("carrier") == "light" and form == "sprite" and box: size = [math.sqrt(box[2] * box[3]) * d / eye.F] * 2      # a halo is round from every angle, its box is flat because beam or floor stretched it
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
        if FORMS[form]["kind"] == "none": e = {k: v for k, v in e.items() if k in ("id", "form", "why", "confidence")}
        out.append(e)
        print(f"{q['id']:10} {q['name'][:34]:34} {form:8} {'no geometry' if 'size' not in e else f"{e['size'][0]:.2f} × {e['size'][1]:.2f} m"} | {q.get('shape', '')} | {q.get('form', '')[:70]}")
    print("The drafted geometry only reads the words of the Part step. Review space first, then look at the reference and go through the table Seven kinds of geometry in SKILL.md for every part.")
    lights.draft(p, (m.get("flat") or {}).get("bodies") or [], base, out)
    return {"title": p["title"], "notes": "", "space": base, "parts": out}


def across(b, q, eye, A, B):
    """width in metres of a slanted beam, read from its upright boxes: the box of a stretch L long, W wide, tilted by t is L·cos t + W·sin t by L·sin t + W·cos t"""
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


def unfit(r, form, kind):
    """light, warps and screen effects: which geometry contradicts what the Part step found? Empty when it fits"""
    k, w = (r.get("light") or {}).get("kind"), r.get("warp") or {}
    if r.get("carrier") == "screen" or w.get("as") == "spot":
        return "" if form == "screen" else "the Part step says this is an effect on the finished frame. form is screen, screen.py of vfx-parts runs it"
    if w.get("as") == "object":
        return "an invisible warp that is an object in the scene needs a real quad or mesh, its material shifts the background" if kind == "none" else ""
    if k == "mirror" and form != "screen":
        return "a mirrored image is made by the gloss of the surface and the lamp in space.lights. form is screen: painted on a card it is wrong from every other angle"
    if k == "cast" and form not in ("screen", "ground"):
        return "light cast on a surface is a lamp in space.lights (form screen), or on a flat floor a soft card that lies on it (ground)"
    if k == "glow" and kind == "none" and form != "painted":
        return "a halo at its source needs a camera facing card (sprite, bulge), or painted when the texture of its source or bloom does it"
    return ""


def audit(b, plan, base):
    p, m = b.need("parts", "motion")
    if not isinstance(plan.get("space"), dict):
        return ["space is missing (camera, anchors, forces, components). Get it with shape.py init, see references/space.md"], [], None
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
        bad += [f"{i}: unknown key {k}" for k in sorted(set(q) - keep)]
        if not F:
            bad.append(f"{i}: there is no form {q.get('form')}. Choose: {', '.join(FORMS)}")
            continue
        if not str(q.get("why", "")).strip():
            bad.append(f"{i}: why is missing")
        if q.get("confidence", "medium") not in ("high", "medium", "low"):
            bad.append(f"{i}: confidence is high, medium or low")
        if i in part and (say := unfit(part[i], q["form"], F["kind"])):
            bad.append(f"{i}: {say}")
        if F["kind"] == "none":
            if q["form"] == "painted" and q.get("into") not in part:
                bad.append(f"{i}: painted needs into, the ID of the part that holds it")
            continue
        if not str(q.get("turn", "")).strip():
            bad.append(f"{i}: turn is missing (what does the camera see after turning by 90°)")
        x, y = uvmap.check(i, q, F, MAPS, laws.get(i, {}).get("does", ()), q.get("against", ""))
        bad += x; doubt += y
        k = q.get("bake")
        if F["kind"] == "facing":                                             # card that faces the camera: does turning spoil the drawing?
            if not (isinstance(k, list) and k and all(x in BAKE for x in k)):
                bad.append(f"{i}: a camera facing card needs bake, what its drawing already carries: {', '.join(f'{x} ({v[2]})' for x, v in BAKE.items())}")
            else:
                for x in k:
                    if x not in SAFE and not (x == "tail" and q["form"] in ("streak", "spike", "strip", "trail")) and not (x == "contact" and q["form"] in ("upright", "plume", "spike")):
                        bad.append(f"{i}: the drawing carries {x} ({BAKE[x][2]}), but form is {q['form']}. Repair: {CURE[x]}")
                if q["form"] == "sprite" and "axis" in k:
                    bad.append(f"{i}: a drawing with an axis as sprite, the axis turns with the camera. Lock it to a real direction: streak, spike, upright, strip")
            r0 = q.get("around")
            if q["form"] in ("strip", "trail") and isinstance(r0, (int, float)) and r0 > 0 and q.get("size") and q["size"][1] > .15 * r0:
                bad.append(f"{i}: a strip {q['size'][1]:.2f} m wide round a radius of {r0:.2f} m that faces the camera: from the top or from behind it flips like a ribbon. Below {.15 * r0:.2f} m it is a thread, wider ones are band")
        elif k is not None and not (isinstance(k, list) and all(x in BAKE for x in k)):
            bad.append(f"{i}: bake is a list out of {', '.join(BAKE)}")
        for k in ("lean", "curl"):
            v = q.get(k)
            if v is not None and not (isinstance(v, (int, float)) or isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)):
                bad.append(f"{i}: {k} is degrees, or [least, most]")
        if q["form"] == "band" and q.get("lean") is None:
            bad.append(f"{i}: band needs lean: 0 lies flat like on the floor, 90 stands upright, above 90 leans on the wall of a funnel; add curl, how far its cross section is bent")
        w = q.get("proof")
        if w is not None and not (isinstance(w, dict) and all(k in PROOF and str(v).strip() for k, v in w.items())):
            bad.append(f"{i}: proof is {{key: which picture, what is seen}}, keys: " + "; ".join(f"{k} ({v})" for k, v in PROOF.items()))
        elif q["form"] == "dome" and len(w or {}) < 2 and "angle" not in (w or {}):
            bad.append(f"{i}: dome is a real shell and lacks evidence. From one camera a shell and a painted card give the same picture. Write proof with two keys or more (or angle): " + "; ".join(f"{k} ({v})" for k, v in PROOF.items()) + ". Not enough: change to card (torn bunch, spikes, lightning) or bulge (round bright ball)")
        for k in ("anchor", "to"):
            if q.get(k) is not None and q[k] not in s["anchors"]:
                bad.append(f"{i}: {k} {q[k]} is not an anchor. Known: {', '.join(s['anchors'])}")
        if q.get("bias") is not None and not (isinstance(q["bias"], (int, float)) and abs(q["bias"]) <= 1):
            bad.append(f"{i}: bias is metres towards the eye that looks, from -1 to 1")
        for k in ("offset", "toOffset", "axis", "from"):
            if q.get(k) is not None and not vec(q[k]):
                bad.append(f"{i}: {k} has to be [x, y, z]")
        z = q.get("size")
        if not (isinstance(z, list) and len(z) == 2 and all(isinstance(x, (int, float)) and x > 0 for x in z)):
            bad.append(f"{i}: size is [{F['dims']}] in metres, both above 0")
        if q.get("place", "fixed") not in ("fixed", "particles"):
            bad.append(f"{i}: place is fixed or particles")
        if "anchor" not in q:
            bad.append(f"{i}: anchor is missing")
        r = part[i]
        fams = [homes[k] for k in r.get("family") or [] if k in homes]
        if r.get("hero"):
            if r.get("stages") and not all(str((q.get("stages") or {}).get(k, "")).strip() for k in ("birth", "peak", "fade")):
                bad.append(f"{i}: a hero needs stages {{birth, peak, fade}}: how large is it, what is its outline, is it still the same body? The Part step describes three moments, the geometry has to be right in all of them")
            v = q.get("views") or {}
            lack = [k for k in VIEWS if not str(v.get(k, "")).strip()]
            if lack:
                bad.append(f"{i}: a hero needs views, one sentence per angle: {', '.join(lack)} missing")
            elif len({str(v[k]).strip().lower() for k in VIEWS}) < 4:
                bad.append(f"{i}: views repeats one sentence for several angles")
        for f in fams:
            if f["kind"] == "swirl" and q["form"] != "vortex" and r.get("hero") and not (r.get("carrier") in ("card", "sheet") and q.get("arms") == f["count"]):
                bad.append(f"{i}: family {f['name']} is a swirl with {f['count']} arms that can be counted, use form vortex to keep them. Arms painted on one mesh (carrier sheet) keep their form, write arms: {f['count']}")
            mates = [o.get("arms") or 0 for o in plan["parts"] if o.get("form") == "vortex" and f["id"] in (part.get(o["id"], {}).get("family") or []) and o.get("arms") != f["count"]]  # one family split over several parts: add up the arms
            if q["form"] == "vortex" and f["kind"] == "swirl" and q.get("arms") != f["count"] and sum(mates) != f["count"]:
                bad.append(f"{i}: arms {q.get('arms')}, the reference has {f['count']}")
            n = q.get("count", 1)
            if f.get("count") and f["kind"] in ("hang", "crystal", "plume", "plate") and n > 2.5 * f["count"] and not str(q.get("rhythm", "")).strip():
                bad.append(f"{i}: the reference has {f['count']}, here are {n}. Write rhythm: added on which side, what stays empty, how lengths vary, so that the density is right from every angle")
        wet = [f for f in fams if f["kind"] == "spray"]
        got = len([m for m, _ in r.get("members") or [] if any(m in f["ids"] for f in wet)]) if wet and all("ids" in f for f in wet) else 0
        if got > 3 and r.get("carrier") not in ("card", "sheet", "cluster", "light") and q.get("count", 1) < .5 * got and not str(q.get("rhythm", "")).strip():
            bad.append(f"{i}: the BBox step follows {got} thrown pieces, here are only {q.get('count', 1)} particles. One particle is one piece: several on one card drift and fade together. Set count to the pieces, or write rhythm, why fewer. If the whole crowd really is painted on one card, change carrier in the Part step")
        if F["kind"] != "none" and q["form"] == "ground" and not bad:
            n, box = peak_box(r)
            g = eye.floor(box) if box else None
            if g and (r.get("hero") or q.get("count", 1) == 1):
                A = s["anchors"][q["anchor"]]
                z = -(A[0] * eye.c["f"][0] + A[2] * eye.c["f"][2]) / math.hypot(eye.c["f"][0], eye.c["f"][2]) if eye.c.get("id") else A[2]
                g = [g[0], g[3] - z, z - g[4]]
                say = f"the reference is {g[0]:.1f} m wide, reaches {g[1]:.1f} m towards the camera and {g[2]:.1f} m back from the anchor"
                v = q.get("foot")
                if not vec(v):
                    bad.append(f"{i}: a card on the floor needs foot [width, towards the camera, back]. The box projected to the floor: {say}")
                elif abs(v[0] - g[0]) > .3 * g[0] or abs(v[1] - g[1]) > .3 * max(.5, g[1]):
                    bad.append(f"{i}: foot {v} is more than 30% off. {say}. The floor is seen at an angle and looks flatter than it is, do not use the ratio of the box")
    if any(w in x for x in bad for w in ("unknown key", "there is no form", "size is [", "is not an anchor", "anchor is missing", "has to be [x, y, z]")):
        return bad, [], None                                                  # not enough numbers to walk round it
    def axis_of(q):
        A = add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0])
        v = sub(add(s["anchors"][q["to"]], q.get("toOffset") or [0, 0, 0]), A) if q.get("to") else q.get("axis") or [0, 1, 0]
        return [x / (size3(v) or 1) for x in v] if size3(v) > 1e-6 else [0, 1, 0]
    def ends_of(q):
        A = add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0])
        return A, add(s["anchors"][q["to"]], q.get("toOffset") or [0, 0, 0]) if q.get("to") else add(A, mul(axis_of(q), max(q.get("size") or [0])))
    x, y = seat.scan(plan["parts"], plan["space"], s, p["parts"], lambda g: lens_of(s, g).c)
    bad += [w for _, w in x]; doubt += [w for _, w in y]
    clk = {k: t for k, t in s.get("clock") or []} if isinstance(s.get("clock"), list) else {}
    x, y = lights.check(plan["space"], p, s, lambda r: lens_of(s, r["group"]), peak_box, lambda n: clk.get(round(n) - 1, max(0, n - 1) / (s.get("fps") or 12)))
    bad += x; doubt += y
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
        if q["form"] in ("strip", "trail") and q.get("around") is None and re.search(r"quanh (trục|thân|chân|người)|quấn|\bôm\b|round (its|the|an?) (axis|body|feet|person)|wraps?\b|wound", say):
            doubt.append(f"{i}: a strip wound round an axis that faces the camera. Write around (radius it hugs, metres) to compare it with its width, a broad one is band")
        if k == "facing" and a * c > .5 and q.get("count", 1) < 3 and q["form"] == "sprite" and not re.search(r"quầng|lóe|sáng|glow|flash|halo", text):
            doubt.append(f"{i}: a single card of {a:.1f} × {c:.1f} m that follows the camera shows the same side all the way round. Split it into smaller cards at different depths")
        if q["form"] == "sprite" and re.search(r"vòng|ring", text):
            doubt.append(f"{i}: a ring as sprite. It tilts with the camera and no longer goes round its axis")
        if q["form"] == "sprite" and max(a, c) / min(a, c) > 3.5:
            doubt.append(f"{i}: a sprite {max(a, c) / min(a, c):.1f} times as long as wide. A drawing with a direction needs a locked axis: streak, spike, upright or strip")
        if k == "model" and "add" in str(r.get("blend", "")):
            doubt.append(f"{i}: solid, but the Part step blends it additively. A real solid hides what is behind it")
        if q["form"] == "sprite" and any(homes.get(f, {}).get("kind") == "plume" for f in r.get("family") or []):
            doubt.append(f"{i}: a plume with root and tip becomes a cotton ball as a round sprite. Use plume")
        if q["form"] == "sprite" and re.search(r"quầng|halo|glow", text) and q.get("count", 1) > 1 and any(o["form"] in ("solid", "prop", "spike", "streak") and o.get("anchor") == q.get("anchor") and o["id"] != i and o.get("count", 1) == q.get("count", 1) for o in plan["parts"]):
            doubt.append(f"{i}: a round halo on something long comes off as loose dots when turned. Let the rim shader of that thing do it, or stretch the halo along its axis")
        if q["form"] == "card" and q.get("count", 1) < 2:
            doubt.append(f"{i}: a single card shows no shift between layers when turned. Use 2–3 cards at different depths, or say in note why one is enough")
        if q["form"] == "dome" and re.search(r"rách|thủng|mảnh|sét|điện|gai|torn|lightning|electric|spikes", text):
            doubt.append(f"{i}: a torn or electric shell on a real sphere turns into a wrinkled ball, stretched at its sides. Try card first")
        if q["form"] == "dome" and re.search(r"khói|lửa|sương|smoke|fire|mist", text):
            doubt.append(f"{i}: smoke and fire on a sphere look like a bubble. Try many shifted sprites")
        A = add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0])
        n, box = peak_box(r)
        if box and q.get("place", "fixed") == "fixed" and not q.get("to"):
            x, y = eye.to(A)
            dx = max(box[0] - x, 0, x - box[0] - box[2])
            dy = max(box[1] - y, 0, y - box[1] - box[3])
            if math.hypot(dx, dy) > max(24, .2 * max(box[2:])):
                doubt.append(f"{i}: stands {math.hypot(dx, dy):.0f} px outside its area in picture {n + 1}")
        if box:
            px = max(a, c) * eye.F / max(.1, eye.depth(A))
            if q.get("place", "fixed") == "fixed" and q.get("count", 1) == 1 and not q.get("to") and not .3 < px / max(box[2:]) < 3:
                doubt.append(f"{i}: {max(a, c):.2f} m is {px:.0f} px on the picture, which shows {max(box[2:]):.0f} px")
    live = [q for q in plan["parts"] if of(q) != "none"]
    n = {k: sum(of(q) == k for q in live) for k in ("model", "mesh", "facing")}
    print("Total:", ", ".join(f"{k} {v}" for k, v in n.items()), "| no geometry of their own", len(plan["parts"]) - len(live))
    print("In a library of 342 effects: sprite 30% of the layers, axis locked cards 18%, rings 13%, flat planes 10%, arcs 8%, domes 8%, tubes 4%, strips 3%, solids 2%.")
    if live and n["facing"] == len(live) and len(live) > 5:
        doubt.append("every part faces the camera: look again at rings, marks on the floor, shells, solid pieces")
    if n["model"] > .3 * len(live):
        doubt.append(f"{n['model']} of {len(live)} parts are solids. Only 10% of the effects in the library have any, check which one a card could do")
    for g in {q["group"] for q in p["parts"]}:
        eye = lens_of(s, g)
        for q in live:
            z = q.get("size") or [1, 1]
            if part[q["id"]]["group"] == g and part[q["id"]].get("carrier") == "light" and q["form"] in ("sprite", "bulge") and max(z) > 1.12 * min(z):
                doubt.append(f"{q['id']}: a halo of {z[0]:.2f} × {z[1]:.2f} m. Its box is flat because of beam, floor or camera tilt; a halo that faces the camera is round, use two equal numbers")
    mine = {q["id"]: q.get("form") for q in plan["parts"]}
    for a, src, k, level in p.get("links") or []:                                        # a part used again: same mesh, same geometry
        if level in ("component", "part", "mesh") and mine.get(a) != mine.get(src):
            doubt.append(f"{a}: reuse entry {k} takes it from {src}, but it is {mine.get(a)} here and {mine.get(src)} there. Give both the same form, or lower reuse to drawing")
    out = []
    for q in plan["parts"]:                                                                # cards and meshes that do not fly: size, shift, share uncovered per picture
        L = laws.get(q["id"])
        if L and of(q) != "none" and q.get("place", "fixed") == "fixed":
            eye = lens_of(s, part[q["id"]]["group"])
            v = next((v for v in s.get("vectors") or [] if v["id"] == L["force"]), {})
            q = {**q, "play": room.play(part[q["id"]], L, eye.c, max(.3, eye.depth(add(s["anchors"][q["anchor"]], q.get("offset") or [0, 0, 0]))), v.get("dir"), q["form"] == "ground")}
        out.append({k: q[k] for k in ("id", "form", "into", "why", "note", "confidence") if k in q} if of(q) == "none" else q)       # left from an earlier form: the page would draw it
    stay = {k for q in plan["parts"] if q.get("place", "fixed") == "fixed" for k, _ in part[q["id"]]["members"]}
    s["items"] = [it for it in s["items"] if it.get("emitter") or it.get("src") not in stay]           # marks on a card or mesh are carried by it: their dots are only the boxes projected on the plane of the reference
    faces = {}
    for q in live: faces.setdefault(FORMS[q["form"]]["face"], []).append(q["id"])
    for k, v in faces.items(): print(f"{FACES[k][2]}: {' '.join(v)}")
    return bad, doubt, {"title": plan.get("title") or p["title"], "notes": plan.get("notes", ""), "space": s, "plan": {"space": plan["space"]}, "tour": tour, "parts": out}


def back(d):
    """data in the page → file to edit"""
    return {"title": d["title"], "notes": d["notes"], **({"space": d["plan"]["space"]} if d.get("plan") else {}), "parts": [{k: v for k, v in q.items() if k != "play"} for q in d["parts"]]}


def export(a):
    b = Book(a.folder)
    s = b.space()
    if not s:
        stop("the page has no 3D simulation yet")
    Path(a.file).write_text(json.dumps(s, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(a.file)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    desk(__doc__, "d3", draft, audit, {"space": ([("folder", {}), ("file", {})], export)}, back)
