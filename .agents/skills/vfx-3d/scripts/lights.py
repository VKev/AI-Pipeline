"""Lamps of the scene: which part shines, where it stands in metres, how far it reaches and which surface answers how.

The Part step names light that is cast on a surface or mirrored in it, and how shiny that surface is. On the picture that is a patch.
In space it is one lamp and one solid, and the patch follows from both, from every angle. Called by shape.py.

  "lights": [{"id": "L1", "name": "Hand glow", "from": ["HN1"], "at": "HAND", "offset": [0, 0, 0], "to": "TARGET", "reach": 1.2, "why": "..."}]
  at, to   anchor or [x, y, z]. With "to" the lamp is a line (beam, blade), without it a point
  reach    metres along the surface from the nearest point to where the light has fallen to half
  a solid gets "material": the ID from materials of the Part step

  python lights.py test
"""
import difflib, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solids, space as S

HALF = .77            # a point lamp h above a floor gives half of its brightness .77 h away from the foot point
KEYS = {"id", "name", "from", "at", "to", "offset", "reach", "why"}
SAME = {"floor": "floor", "water": "floor", "wall": "wall", "body": "person", "weapon": "weapon"}          # surface of the Part step: body of the Motion step


def lit(p):
    """parts that are light on a surface: they need a lamp and a solid"""
    return [q for q in p["parts"] if (q.get("light") or {}).get("kind") in ("cast", "mirror")]


def draft(p, bodies, sp, parts):
    """fills lights and the material of the solids where the plan has none yet. bodies: what vfx-motion calls each solid"""
    what = {q["id"]: q.get("what") for q in bodies}
    for m in p.get("materials") or []:
        if any(q.get("material") == m["id"] for q in sp.get("solids") or []):
            continue
        fits = [q for q in sp.get("solids") or [] if not q.get("material") and (what.get(q["id"]) == SAME.get(m["what"], "-") or q["name"].lower() == m["name"].lower() or m["what"] in ("floor", "water") and q["shape"] == "plane" and "normal" not in q)]
        if fits:                                                           # two people: the one whose name is closer
            max(fits, key=lambda q: difflib.SequenceMatcher(None, q["name"].lower(), m["name"].lower()).ratio())["material"] = m["id"]
    if "lights" in sp:
        return
    made, home, by = {}, {q["id"]: q for q in parts}, {q["id"]: q for q in p["parts"]}
    for q in lit(p):
        src = tuple(sorted(i for i in q["light"].get("from") or [] if i in home))
        if not src or src in made:
            continue
        # the drawn part gives the place, a halo round it only when nothing else is named
        i = next((i for i in src if by[i].get("carrier") != "light"), src[0])
        h = home[i]
        made[src] = {"id": f"L{len(made) + 1}", "name": by[i]["name"], "from": list(src), "at": h["anchor"], **({"to": h["to"]} if h.get("to") else {}), "offset": h.get("offset") or [0, 0, 0],
                     "reach": 1.0, "why": "NOT REVIEWED: stands where its source stands, reach is a guess."}
    sp["lights"] = list(made.values())


def spots(q, A):
    """points of the lamp: one, or many along a line"""
    at = lambda v: list(A[v]) if isinstance(v, str) else list(v)
    off = q.get("offset") or [0, 0, 0]
    a = S.add(at(q["at"]), off)
    if not q.get("to"):
        return [a]
    b = S.add(at(q["to"]), off)
    return [S.add(a, S.mul(S.sub(b, a), k / 24)) for k in range(25)]


def check(sp, p, s, lens, box_of, clock):
    """(blocking lines, lines to review). Writes s["lights"] and material, finish of s["solids"] for the page and the build.
    lens(part): camera that sees this part. box_of(part): (picture, box) at its largest. clock(picture): second"""
    bad, doubt, A = [], [], s["anchors"]
    M, by = {m["id"]: m for m in p.get("materials") or []}, {q["id"]: q for q in p["parts"]}
    SO = {q.id: q for q in solids.resolve(sp, A)}
    spot = lambda v: isinstance(v, str) and v in A or isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v)
    good, rows, seen = [], sp.get("lights") or [], set()
    for q in rows:
        k = f"light {q.get('id')}"
        wrong = [w for w, ok in ((f"unknown key {', '.join(sorted(set(q) - KEYS))}", not set(q) - KEYS), ("needs a unique id", q.get("id") and q["id"] not in seen), ("needs name and why", str(q.get("name") or "").strip() and str(q.get("why") or "").strip()),
                                 ("at is an anchor or [x, y, z]", spot(q.get("at"))), ("to is an anchor or [x, y, z]", q.get("to") is None or spot(q["to"])), ("offset is [x, y, z]", q.get("offset") is None or isinstance(q["offset"], list) and spot(q["offset"])),
                                 ("reach is metres above 0", isinstance(q.get("reach"), (int, float)) and q["reach"] > 0), ("from is a list of part IDs", isinstance(q.get("from"), list) and q["from"] and all(i in by for i in q["from"])),
                                 ("is a draft of the machine, review place and reach and rewrite why", "NOT REVIEWED" not in str(q.get("why")))) if not ok]
        seen.add(q.get("id"))
        bad += [f"{k}: {w}" for w in wrong]
        if not wrong or wrong == ["is a draft of the machine, review place and reach and rewrite why"]:
            good.append(q)
    for q in sp.get("solids") or []:
        if q.get("material") and q["material"] not in M:
            bad.append(f"solid {q['id']}: material {q['material']} is not in materials of the Part step. Known: {', '.join(M) or 'none'}")
    of = {}
    for k, q in ((q["material"], SO[q["id"]]) for q in sp.get("solids") or [] if q.get("material") in M):
        of.setdefault(k, []).append(q)
    say, high = {q["id"]: [] for q in good}, {}
    for r in lit(p):
        k, L = r["id"], r["light"]
        lamp = next((q for q in good if set(q["from"]) & set(L.get("from") or [])), None)
        body = of.get(L.get("on"))
        if not lamp:
            bad.append(f"{k}: light {L['kind']} without a lamp. Add an entry to space.lights with from {', '.join(L.get('from') or [])}")
        if not body:
            bad.append(f"{k}: lies on {L.get('on')}, but no solid of the space has this material. Set material on that solid, or add the solid")
        if not lamp or not body:
            continue
        # the point of the lamp nearest to the surface makes the brightest spot
        h, foot, n, at, so = min(((*so.near(P), P, so) for P in spots(lamp, A) for so in body), key=lambda x: x[0])
        i, box = box_of(r)
        if not box:
            continue
        cam, line = lens(r), bool(lamp.get("to"))
        ghost = S.sub(at, S.mul(n, 2 * h))
        x, y = cam.to(ghost if L["kind"] == "mirror" else foot)
        dx, dy = max(box[0] - x, 0, x - box[0] - box[2]), max(box[1] - y, 0, y - box[1] - box[3])
        text = f"{L['kind']} on {so.id}: {h:.2f} m away" + (f", its image falls on pixel {x:.0f}, {y:.0f}" if L["kind"] == "mirror" else f", brightest at pixel {x:.0f}, {y:.0f}")
        far = math.hypot(dx / max(1, box[2]), dy / max(1, box[3]))
        if far > .5 and not (line and dx <= 0):
            doubt.append(f"{k}: {'the image of' if L['kind'] == 'mirror' else 'the brightest point below'} {lamp['id']} falls on pixel {x:.0f}, {y:.0f}, the box of the part in picture {i + 1} is {box[0]:.0f}, {box[1]:.0f}, {box[2]:.0f} × {box[3]:.0f}. Height or depth of the lamp is off, or another part shines there")
        if L["kind"] == "cast" and so.shape == "plane" and not line and h > .05:
            wide = box[2] * max(.1, cam.depth(foot)) / cam.F / 2
            if wide < .5 * HALF * h:
                doubt.append(f"{k}: {2 * wide:.2f} m wide, but a lamp {h:.2f} m above the surface makes a pool at least {2 * HALF * h:.2f} m wide. The lamp hangs lower, or this is a drawn mark and no light")
            text += f", pool {2 * wide:.2f} m wide on the picture"
            if not .33 < lamp["reach"] / max(HALF * h, .6 * wide) < 3:
                doubt.append(f"light {lamp['id']}: reach {lamp['reach']:g} m, height and picture ask for about {max(HALF * h, .6 * wide):.2f} m")
        say[lamp["id"]].append(text)
        high[lamp["id"]] = min(h, high.get(lamp["id"], h))
    pos = lambda q: [[round(x, 3) for x in P] for P in (lambda w: (w[0], w[-1]))(spots(q, A))]
    s["lights"] = []
    for q in good:
        c = [by[i]["clock"] for i in q["from"]]
        a, z = pos(q)
        s["lights"].append({"id": q["id"], "name": q["name"], "from": q["from"], "at": a, **({"to": z, "end": q["to"] if isinstance(q["to"], str) else None} if q.get("to") else {}), "anchor": q["at"] if isinstance(q["at"], str) else None, "reach": q["reach"], "height": round(high.get(q["id"], q["reach"] / HALF), 3),
                            "time": [round(clock(min(x[0] for x in c)), 3), round(clock(max(c, key=lambda x: x[2] - x[0])[1]), 3), round(clock(max(x[2] for x in c)), 3)], "why": q["why"], "say": say[q["id"]]})
        if not say[q["id"]]:
            doubt.append(f"light {q['id']}: no part of the Part step shows its light. Leave it out, or check there whether floor and bodies stay dark")
    mat = {q["id"]: q.get("material") for q in sp.get("solids") or []}
    for q in s.get("solids") or []:
        m = M.get(mat.get(q["id"]))
        if m:
            q.update(material=m["id"], finish=m["finish"])
    return bad, doubt


def test():
    class Eye:                                                            # at (0, 1.6, 6), looks along -z, slightly down
        F = 900
        def __init__(self): a = -.15; self.f, self.u, self.r, self.p = [0, math.sin(a), -math.cos(a)], [0, math.cos(a), math.sin(a)], [1, 0, 0], [0, 1.6, 6]
        def depth(self, P): return S.dot(S.sub(P, self.p), self.f)
        def to(self, P): q = S.sub(P, self.p); d = S.dot(q, self.f); return 640 + self.F * S.dot(q, self.r) / d, 360 - self.F * S.dot(q, self.u) / d
    eye, A = Eye(), {"HAND": [0, 1.2, 0], "FLOOR": [0, 0, 0]}
    foot, ghost = eye.to([0, 0, 0]), eye.to([0, -1.2, 0])
    around = lambda c, w, h: [c[0] - w / 2, c[1] - h / 2, w, h]
    def run(boxes, lights, on="STONE", solid="STONE"):
        parts = [{"id": "ORB", "name": "Orb", "clock": [1, 2, 4], "carrier": "card"}] + [{"id": k, "name": k, "clock": [1, 2, 4], "light": {"kind": kind, "from": ["ORB"], "on": on}} for k, (kind, _) in boxes.items()]
        sp = {"solids": [{"id": "SAN", "name": "Floor", "shape": "plane", "at": "FLOOR", "matter": "hard", "hold": "fixed", "gives": ["stop"], "material": solid}], "lights": lights}
        s = {"anchors": A, "solids": [{"id": "SAN"}]}
        return (*check(sp, {"parts": parts, "materials": [{"id": "STONE", "name": "Stone", "what": "floor", "finish": "satin"}]}, s, lambda q: eye, lambda q: (0, boxes[q["id"]][1]), lambda x: x / 30), s)
    lamp = [{"id": "L1", "name": "Orb", "from": ["ORB"], "at": "HAND", "reach": 1.0, "why": "f1"}]
    bad, doubt, s = run({"POOL": ("cast", around(foot, 420, 90)), "STREAK": ("mirror", around(ghost, 60, 160))}, lamp)
    assert not bad and not doubt and len(s["lights"][0]["say"]) == 2 and s["solids"][0]["finish"] == "satin", (bad, doubt)
    assert any("without a lamp" in x for x in run({"POOL": ("cast", around(foot, 420, 90))}, [])[0])
    assert any("no solid" in x for x in run({"POOL": ("cast", around(foot, 420, 90))}, lamp, solid=None)[0])
    assert any("falls on pixel" in x for x in run({"STREAK": ("mirror", around((foot[0] + 400, foot[1]), 60, 90))}, lamp)[1])
    assert any("drawn mark" in x for x in run({"POOL": ("cast", around(foot, 60, 14))}, lamp)[1])
    print("PASS: pool under the lamp and image below the floor accepted; missing lamp, missing surface, image in the wrong place and a pool too small for its height caught")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test() if sys.argv[1:] == ["test"] else print(__doc__)
