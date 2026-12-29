"""Screen effects of a VFX: what happens to the finished picture (shake, blur, colour shift, flash, negative…) and which
invisible part bends what lies behind it.

  python screen.py kinds   [KIND …]                              the vocabulary: what each kind does, when, when not, its parameters
  python screen.py init    INPUT_DIR screen.json [--measure m.json] [--fps 30]   measure the pictures, draft what was found
  python screen.py plan    INPUT_DIR screen.json                 recover the plan of the page to edit it
  python screen.py check   INPUT_DIR screen.json                 validate, write nothing
  python screen.py render  INPUT_DIR screen.json                 validate, then write the Screen step of the shared page
  python screen.py settle  INPUT_DIR                             after vfx-3d: turn picture numbers into seconds, hang every effect on an anchor and a force
  python screen.py compare INPUT_DIR OUT.png [--only FX1,FX2]    clean picture | sample run by the page | reference, with the numbers of all three

Times are picture numbers, 1 is the first picture, decimals allowed. measure.py measures every frame of a video, bend.py finds
local bending, clean.py says which pictures can still be trusted. compare needs Playwright and Chrome or Edge.
"""
import argparse, base64, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parent / "vfx-pipeline-visualization" / "scripts"))
sys.path.insert(0, str(HERE / "scripts"))
from book import Book, stop

VOC = json.loads((HERE / "assets" / "effects.json").read_text(encoding="utf-8"))
KINDS = VOC["kinds"]
FLASH = {k for k, v in KINDS.items() if v.get("flash")}
SPOT = {k for k, v in KINDS.items() if v.get("spot")}              # bend only around one place
MADE = ("run", "t0", "t1", "peak", "anchor", "curve", "place")     # written by this script, never part of a plan
R = lambda v, n=4: round(float(v), n)
number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
said = lambda v: isinstance(v, str) and bool(v.strip())


def simplify(p, tol=.05, most=8):
    """fewer points for a polyline [[t, k], …], keeping both ends and the peaks"""
    if len(p) < 3:
        return p
    keep = {0, len(p) - 1}
    while len(keep) < most:
        q = sorted(keep)
        far = (0, None)
        for a, b in zip(q, q[1:]):
            for i in range(a + 1, b):
                k = p[a][1] + (p[b][1] - p[a][1]) * (p[i][0] - p[a][0]) / ((p[b][0] - p[a][0]) or 1)
                far = max(far, (abs(p[i][1] - k), i))
        if far[1] is None or far[0] < tol:
            break
        keep.add(far[1])
    return [p[i] for i in sorted(keep)]


def project(space, P, t=None):
    c = space["camera"]
    shots = c.get("shots") or []                                  # a film with cuts: the camera that runs at second t
    if shots:
        c = {**c, **(next((k for k in reversed(shots) if k["time"][0] - .001 <= (t or 0)), shots[0]))}
    v = [a - b for a, b in zip(P, c["pos"])]
    d = lambda k: sum(a * b for a, b in zip(v, c[k]))
    z = d("f")
    w, h = c["size"]
    return [R(.5 + d("r") / z * c["focal_px"] / w), R(.5 - d("u") / z * c["focal_px"] / h)] if z > .01 else None


def forces_of(b):
    """every peak of every 3D force: [{id, name, anchor, peak}]. Empty before the 3D step"""
    sp = b.space() or {}
    out = []
    for v in sp.get("vectors") or []:
        t0 = v["time"][0] if isinstance(v.get("time"), list) else v.get("time") or 0
        pk = v.get("peaks") or [v["peak"] if v.get("peak") is not None else t0]
        out += [{"id": v["id"], "name": v["name"], "anchor": v.get("anchor") or v.get("on"), "peak": x} for x in pk if x is not None]
    return out, sp


def people(b):
    return {q["id"]: q for q in (b.get("parts") or {}).get("parts", [])}


def bends(part):
    """object: an invisible quad or mesh in the scene. spot: a screen effect at that place. None: no such part"""
    return ((part.get("warp") or {}).get("as") or "spot") if part.get("carrier") == "warp" else None


def box_at(part, pic):
    """the box of a part in the picture nearest to picture number pic"""
    q = [(abs(i + 1 - pic), b) for i, b in enumerate(part.get("union") or []) if b]
    return min(q, key=lambda x: x[0])[1] if q else None


def heart(b, ids, pic):
    """centre of the named parts at that moment, 0–1 from the top left"""
    P, im = people(b), b.need("bbox")["images"][0]
    q = [box_at(P[i], pic) for i in ids or [] if i in P]
    q = [v for v in q if v]
    return [R(sum(v[0] + v[2] / 2 for v in q) / len(q) / im["w"], 3), R(sum(v[1] + v[3] / 2 for v in q) / len(q) / im["h"], 3)] if q else None


def draft(b, m, fps=0):
    from measure import Axis, signals
    axis, n, P = Axis(b, fps or (m.get("fps") if m.get("fps") and len(m["t"]) == len(b.need("bbox")["files"]) else 0)), len(b.need("bbox")["files"]), m["pic"]
    step = (P[-1] - P[0]) / max(1, len(P) - 1)                    # pictures per measured frame
    rate = m["fps"] * step if m.get("fps") else 1 / axis.lasts(1, 2) if axis.lasts(1, 2) else None      # pictures per second
    out, seen, sig = [], set(), signals(m)

    def add(kind, when, params, hold=False, proof="", parts=()):
        out.append({"id": f"FX{len(out) + 1}", "kind": kind, "name": KINDS.get(kind, {}).get("name", ""), "when": [[R(p, 3), R(k, 3)] for p, k in when], **({"hold": True} if hold else {}), "params": params,
                    "center": heart(b, parts, when[0][0]) or [.5, .5], "seen": [], "clean": None, "parts": list(parts), "reads": "", "why": "", "proof": proof, "confidence": "medium"})
        seen.add(kind)

    def near(i):
        """the picture that shows measured frame i, None when there is none"""
        p = round(P[i])
        return p if 1 <= p <= n and abs(P[i] - p) <= min(.5, 2.5 * step) else None
    for q in sig:
        i, a, z = q["top"], q["i0"], q["i1"]
        nxt = P[z + 1] if z + 1 < len(P) else P[z] + step
        if q["kind"] in FLASH:
            add(q["kind"], [[P[a], 1], [nxt, 0]], {"color": "#ffffff", "amount": .8} if q["kind"] == "flash" else {"gain": 1} if q["kind"] == "invert" else {"threshold": .4}, True, q["text"])
        elif q["kind"] == "chroma":
            at = lambda j: next((abs(m[k][j]) / (2 * r ** 1.5) for k, r in (("sepOut", .8), ("sepMid", .5)) if m[k][j] is not None), 0)
            v = [[P[j], at(j)] for j in range(max(0, a - 1), min(len(P), z + 2))]
            top = max(x for _, x in v) or 1
            add("chroma", simplify([[s, x / top] for s, x in v]), {"amount": R(top), "power": 1.5}, proof=q["text"])
        elif q["kind"] == "edge":
            base = sorted(m["noise"])[len(P) // 5]
            v = [[P[j], max(0, m["noise"][j] - base)] for j in range(max(0, a - 1), min(len(P), z + 2))]
            top = max(x for _, x in v) or 1
            add("edge", simplify([[s, x / top] for s, x in v]), {"amount": .01, "ink": R(min(2, top * 8), 2), "inner": .45, "scale": 5, "speed": .6}, proof=q["text"])
        elif q["kind"] == "shake":
            add("shake", [[P[a], 1], [nxt + (.2 * rate if rate else 3), 0]], {"amp": .12, "freq": 18}, proof=q["text"])
        elif q["kind"] == "radial":
            add("radial", [[P[a], 1], [nxt, 0]], {"amount": .12}, proof=q["text"])
        elif q["kind"] == "grade":
            add("grade", [[P[a], 1], [P[z], 1], [nxt, 0]], {"exposure": R(math.log2(max(.1, 1 + q["value"] * 2)), 2)}, proof=q["text"])
        if near(i):
            out[-1]["seen"], out[-1]["clean"] = [near(i)], near(max(0, a - 1))
    H = b.need("bbox")["images"][0]["h"]
    for p in people(b).values():                                  # parts that are no drawing: each needs the effect that runs it
        if p.get("carrier") not in ("warp", "screen"):
            continue
        lit = [i + 1 for i, v in enumerate(p.get("union") or []) if v]
        c, big = p["clock"], max((max(v[2:4]) for v in p.get("union") or [] if v), default=.3 * H)
        warp = p["carrier"] == "warp"
        add("warp" if warp else "", [[c[0], 0], [max(c[1], c[0] + .01), 1], [max(c[2], c[1] + .02), 0]] if c[1] > c[0] else [[c[0], 1], [c[2], 0]], {"radius": R(min(1.2, big / H / 2), 3), "amount": .006} if warp else {}, parts=[p["id"]])
        out[-1].update(name=p["name"], why=(p.get("warp") or {}).get("why", ""), seen=[min(lit, key=lambda v: abs(v - c[1]))] if lit else [], clean=max(1, lit[0] - 1) if lit and lit[0] > 1 else None)
    return {"note": "", **({"fps": fps} if fps else {}), "effects": out, "skip": {k: "" for k, v in KINDS.items() if v["asks"] and k not in seen}, "look": {"soft": "", "glow": ""}, "leave": {}}


def value(q, t):
    """strength at t, the same as HAUKY.at in the runtime"""
    k = q["curve"]
    if t < k[0][0] or t > k[-1][0]:
        return 0
    i = max(j for j, p in enumerate(k) if p[0] <= t + 1e-6)
    if q.get("hold") or i == len(k) - 1:
        return k[i][1]
    (a, x), (z, y) = k[i], k[i + 1]
    return x + (y - x) * (t - a) / (z - a)


def frame(b):
    """sharpness and glow of the whole frame at the height of the effect: two numbers that no part answers for"""
    import io
    import numpy as np
    from PIL import Image
    sys.path.insert(0, str(HERE.parent / "vfx-creator" / "scripts"))
    from alike import edge, haze
    P = [np.asarray(Image.open(io.BytesIO(base64.b64decode(q["src"].split(",", 1)[1]))).convert("RGB")) for q in b.need("bbox")["images"]]
    bare = np.median(np.stack(P[:: max(1, len(P) // 12)]), 0).astype(np.uint8)
    top = sorted(P, key=lambda a: -float(np.abs(a.astype(np.float32) - bare).mean()))[:8]
    e = [v for v in map(edge, top) if v]
    return {"edge": R(float(np.median(e)), 1) if e else None, "haze": R(float(np.median([haze(a, bare) for a in top])), 2)}


def audit(b, plan, base):
    from measure import Axis, decode, pictures, seconds, signals
    bad, doubt = [], []
    n, axis = len(b.need("bbox")["files"]), Axis(b, plan.get("fps") or 0)
    F, sp = forces_of(b)
    A, P = sp.get("anchors") or {}, people(b)
    fps = sp.get("fps") or axis.fps or 30
    timed = axis.lasts(1, 2) is not None                          # without a clock every rule in seconds has to wait
    lasts = lambda a, z: axis.lasts(axis.pic(a), axis.pic(z))     # between two places on the page's axis, in seconds
    out, seen = [], set()
    for q in plan.get("effects") or []:
        w = q.get("id") or "?"
        if w in seen:
            bad.append(f"{w}: declared twice")
        seen.add(w)
        k = KINDS.get(q.get("kind"))
        if not k:
            bad.append(f"{w}: no kind {q.get('kind') or '(empty)'}. Choose: {', '.join(KINDS)}. screen.py kinds explains them")
            continue
        for x in sorted(set(q) & {"curve"}):
            bad.append(f"{w}: write the times in `when` as picture numbers, `{x}` is computed from it")
        when = q.get("when") or []
        if k["run"] == "scene" and not when:
            c = [[0, 1], [sp.get("end") or n - 1, 1]]
        elif len(when) < 2 or not all(isinstance(p, list) and len(p) == 2 and all(map(number, p)) for p in when):
            bad.append(f"{w}: when is [[picture number, strength 0–1], …], two points or more")
            continue
        else:
            c = [[R(axis.t(p)), v] for p, v in when]
        if any(z[0] <= a[0] for a, z in zip(c, c[1:])):
            bad.append(f"{w}: the picture numbers in when have to rise")
        if any(not 0 <= p[1] <= 1 for p in c) or max(p[1] for p in c) < .5:
            bad.append(f"{w}: strength lies between 0 and 1 and peaks near 1. Weaker or stronger is set in params")
        for name, v in (q.get("params") or {}).items():
            r, what = k["params"].get(name), k["en"]["params"].get(name)
            if not r:
                bad.append(f"{w}: {q['kind']} has no parameter {name}. It has: {', '.join(k['params'])}")
            elif r[1] == "color":
                if not (isinstance(v, str) and len(v) == 7 and v[0] == "#"):
                    bad.append(f"{w}: {name} is a colour written #rrggbb")
            elif r[1] == "pair":
                if not (isinstance(v, list) and len(v) == 2 and all(map(number, v))):
                    bad.append(f"{w}: {name} is two numbers [start, end]")
            elif not number(v) or not r[1] <= v <= r[2]:
                bad.append(f"{w}: {name} = {v}, allowed is {r[1]} to {r[2]} ({what})")
        for name, what in (("name", "what the page calls it"), ("reads", "what the viewer sees and understands"), ("why", "why the effect needs it")):
            if not said(q.get(name)):
                bad.append(f"{w}: {name} is missing ({what})")
        pics = q.get("seen") or []
        if any(not (isinstance(i, int) and 1 <= i <= n) for i in [*pics, *([q["clean"]] if q.get("clean") else [])]):
            bad.append(f"{w}: seen and clean are picture numbers, 1 to {n}")
            continue
        if not pics and not q.get("added"):
            bad.append(f"{w}: no reference picture shows it (seen). Added on purpose, to do better than the reference: write \"added\": true and say so in why")
        if pics and not said(q.get("proof")):
            bad.append(f"{w}: proof is missing, the number or the thing seen on the picture")
        if k["run"] == "post" and not q.get("clean"):
            bad.append(f"{w}: clean is missing, the nearest picture without this effect: the page runs the sample on it")
        ids = q.get("parts") or []
        bad += [f"{w}: there is no part {i}" for i in ids if P and i not in P]
        way = [bends(P[i]) for i in ids if i in P and bends(P[i])]
        place = "object" if "object" in way else "spot" if way or q["kind"] in SPOT else "frame"
        if q["kind"] in SPOT and not way:
            doubt.append(f"{w}: {q['kind']} bends one place, but no part owns it. Give the bent area a part with carrier warp and its boxes, or say in why that no part can hold it")
        e = {**q, "curve": c, "run": k["run"], "place": place, "params": {n_: v[2] if isinstance(v[1], str) else v[3] for n_, v in k["params"].items()} | (q.get("params") or {})}
        top = max(c, key=lambda p: p[1])
        if q.get("at") is not None:
            Q = A.get(q["at"]) if isinstance(q["at"], str) else q["at"]
            if not (isinstance(Q, list) and len(Q) == 3 and all(map(number, Q))):
                bad.append(f"{w}: at is the name of a 3D anchor ({', '.join(A) or 'none yet, leave it out before vfx-3d'}) or [x, y, z] in metres")
            else:
                e["at"], e["anchor"] = [R(x, 3) for x in Q], q["at"] if isinstance(q["at"], str) else ""
                e["center"] = project(sp, Q, top[0]) or [.5, .5]
        elif q.get("center") is None:
            e["center"] = heart(b, ids, axis.pic(top[0])) or [.5, .5]
        elif not (isinstance(q["center"], list) and len(q["center"]) == 2 and all(map(number, q["center"]))):
            bad.append(f"{w}: center is [across, down], 0–1 from the top left")
        on = [p[0] for p in c if p[1] > .02]
        off = c[-1][0] if not q.get("hold") else next((z[0] for a, z in zip(c, c[1:]) if a[1] > .02 >= z[1]), c[-1][0])
        e.update(t0=R(on[0] if on else c[0][0], 3), t1=R(off, 3), peak=R(top[0], 3))
        out.append(e)
        if not timed:
            continue
        live, amount = lasts(e["t0"], off), (q.get("params") or {}).get("amount", 1)
        if q["kind"] in FLASH and live > .25 and amount > .4:
            bad.append(f"{w}: {q['kind']} lasts {live:.2f} s. Above 0.25 s it hides the effect")
        elif q["kind"] in FLASH and live > .12:
            doubt.append(f"{w}: {q['kind']} lasts {live:.2f} s, normally one to three frames")
        if live < .9 / fps:
            doubt.append(f"{w}: lives {live:.3f} s, shorter than one frame ({1 / fps:.3f} s), so it may never show")
        if q["kind"] == "chroma" and amount > .03 and live > .3:
            doubt.append(f"{w}: colours {amount * 200:.0f}% of the frame height apart for {live:.1f} s tire the eye")
        if q["kind"] == "edge" and (q.get("params") or {}).get("inner", .45) < .25:
            doubt.append(f"{w}: the rim noise starts at {q['params']['inner']}, inside the area the player looks at")
        if q["kind"] in ("shake", "flash") and lasts(c[0][0], top[0]) > max(.07, live * .5):
            doubt.append(f"{w}: rises slower than it falls. A {q['kind']} caused by a hit is strongest on its first frame")
        if q.get("force"):
            f = [x for x in F if x["id"] == q["force"]]
            if not f:
                bad.append(f"{w}: the 3D step has no force {q['force']}")
            else:
                gap = min((e["t0"] - x["peak"] for x in f), key=abs)
                if not -.05 <= gap <= .15:
                    doubt.append(f"{w}: starts {abs(gap):.2f} s {'after' if gap > 0 else 'before'} the peak of force {q['force']}")
        elif k["run"] in ("post", "camera") and F:
            doubt.append(f"{w}: no force causes it (force). screen.py settle proposes one")
    if not timed:
        doubt.append("no seconds yet, so durations and flash rate are not checked. Write \"fps\" when the pictures are consecutive video frames, or run screen.py settle after vfx-3d")
    marks = sorted(axis.lasts(1, axis.pic(e["t0"])) for e in out if timed and e["kind"] in FLASH and e["params"].get("amount", 1) > .1)
    for i, t in enumerate(marks):
        group = [x for x in marks[i:] if x < t + 1]
        if len(group) > 3:
            bad.append(f"{len(group)} flashes within one second from {t:.2f} s. The safe limit for light sensitive people is three")
            break
    for e in out:
        same = [x for x in out if x is not e and x["run"] == "post" and e["run"] == "post" and value(x, e["peak"]) > .6]
        if len(same) >= 4:
            doubt.append(f"around picture {axis.pic(e['peak']):.1f} {len(same) + 1} effects peak together, none of them reads")
            break
    L, F0 = plan.get("look") or {}, frame(b)
    if not all(said(L.get(k)) for k in ("soft", "glow")):
        bad.append(f"look: answer both questions about the whole frame. Measured at the height of the effect: edges {F0['edge']} px wide, haze and glow over {F0['haze']:.0%} of the frame. soft: does that softness come from the textures, from motion blur or from a screen effect? glow: how much is bloom, how much is a layer of its own, which part?")
    used, skip = {e["kind"] for e in out}, plan.get("skip") or {}
    for k, v in KINDS.items():
        if k in used and said(skip.get(k)):
            bad.append(f"{k}: used and skipped at the same time")
        if v["asks"] and k not in used and not said(skip.get(k)):
            bad.append(f"skip.{k}: no answer yet. Declare it in effects, or write why it is not there")
    bad += [f"skip.{k}: there is no such kind" for k in skip if k not in KINDS]
    mine, form = {i for e in out for i in e.get("parts") or []}, {q["id"]: q.get("form") for q in (b.get("d3") or {}).get("parts", [])}
    for i, p in P.items():
        if i in mine or said((plan.get("leave") or {}).get(i)):
            continue
        if p.get("carrier") == "warp":
            bad.append(f"part {i} {p['name']}: invisible and bends what is behind it, but no effect runs it. Declare warp or shock with \"parts\": [\"{i}\"]")
        elif p.get("carrier") == "screen":
            bad.append(f"part {i} {p['name']}: carrier screen, but no effect names it in parts. Which kind is it?")
        elif form.get(i) == "screen" and (p.get("light") or {}).get("kind") not in ("cast", "mirror"):
            bad.append(f"part {i} {p['name']}: the 3D step gives it no shape in the scene. Name it in the parts of an effect, or say in leave why it is none")
    m = json.loads((base / plan["measure"]).read_text(encoding="utf-8")) if isinstance(plan.get("measure"), str) else plan.get("measure") or pictures(b)
    sig = m["signals"] if "signals" in m else signals(m)
    doubt += [f"measured {q['kind']} but nothing declares it: {q['text']}" for q in sig if q["kind"] not in used]
    if not bad and not out and not said(plan.get("note")):
        bad.append("without any effect, note has to say why")
    keep = ("t", "pic", "name", "lum", "corner", "sat", "sepIn", "sepMid", "sepOut", "noise", "near", "source", "fps")
    if m.get("pic"):
        m = {**m, "t": [R(axis.t(p)) for p in m["pic"]]}          # a clock that came later moves the measured rows along
    from clean import judge
    size, times = decode(b.need("bbox")["images"][0]["src"]).shape[0], seconds(b, n)[0]
    state = [judge(out, t, size) for t in times]
    pics = [{"image": i + 1, "t": R(t), "state": max((x["how"] for x in fx), key=("sach", "go", "giua", "tranh").index, default="sach"), "rim": rim, "fx": fx} for i, (t, (fx, rim)) in enumerate(zip(times, state))]
    data = {"note": plan.get("note", ""), **({"fps": plan["fps"]} if plan.get("fps") else {}), "clock": axis.clock, "frames": pics, "effects": out, "skip": skip, "leave": plan.get("leave") or {}, "look": {**L, **F0},
            "measure": {**{k: m[k] for k in keep if k in m}, "signals": sig}}
    return bad, doubt, data


def recover(b):
    """the plan inside the page. Pages of the old vfx-post skill hold seconds only: they are turned into picture numbers"""
    from measure import Axis
    p = b.need("post")
    axis = Axis(b, p.get("fps") or 0)
    back = lambda q: {**{k: v for k, v in q.items() if k not in MADE}, **({} if q.get("when") or q["run"] == "scene" else {"when": [[R(axis.pic(t), 3), k] for t, k in q["curve"]]}), **({"at": q["anchor"]} if q.get("anchor") else {})}
    return {**{k: v for k, v in p.items() if k not in ("frames", "clock")}, "effects": [back(q) for q in p["effects"]]}


def settle(b, plan):
    """hang every effect on what the 3D step found. What the plan says already stays as it is"""
    from measure import Axis
    axis, (F, sp) = Axis(b), forces_of(b)
    A = sp.get("anchors") or {}
    if not axis.clock or not A:
        stop("the page has no 3D step with a clock and anchors yet, run vfx-3d first")
    home = {q["id"]: q.get("anchor") for q in (b.get("d3") or {}).get("parts", [])}
    for q in plan["effects"]:
        run = KINDS[q["kind"]]["run"]
        if run not in ("post", "camera") or not q.get("when"):
            continue
        t0, top, note = axis.t(q["when"][0][0]), axis.t(max(q["when"], key=lambda p: p[1])[0]), []
        c = q.get("center") or heart(b, q.get("parts"), axis.pic(top))
        if q.get("at") is None and q["kind"] not in ("invert", "twotone", "flash", "grade", "grain", "blur", "smear", "vignette"):
            own = next((home[i] for i in q.get("parts") or [] if home.get(i) in A), None)
            spot = [(math.dist(project(sp, v, top) or [9, 9], c or [.5, .5]), k) for k, v in A.items()]
            if own or min(spot)[0] < .1:
                q["at"] = own or min(spot)[1]
                note.append(f"at {q['at']}")
        if not q.get("force") and F:
            gap, f = min(((abs(t0 - x["peak"]), x["id"]) for x in F))
            if gap <= .15:
                q["force"] = f
                note.append(f"force {f}")
        print(f"{q['id']:5} {q['kind']:9} picture {q['when'][0][0]:g} = {t0:.3f} s", "|", ", ".join(note) or "nothing new")
    return plan


def compare(folder, out, only):
    import cv2, numpy as np
    from measure import decode, row, shrink
    from pipeline import Browser
    b = Book(folder)
    plan = b.need("post")
    br = Browser(b.path)
    rows = []
    for q in plan["effects"]:
        if only and q["id"] not in only or q["run"] != "post" or not q.get("seen"):
            continue
        got = br.p.evaluate("id=>postPair(id)", q["id"])
        ims = [decode(got[k]) for k in ("clean", "sample", "ref")]
        print(f"\n{q['id']} {q['kind']} | clean picture {q['clean']}, reference picture {got['seen']}")
        num = [row(shrink(i))[0] for i in ims]
        for k, name in (("lum", "brightness"), ("corner", "corner brightness"), ("sat", "saturation"), ("sepMid", "blue − red, middle"), ("sepOut", "blue − red, rim"), ("noise", "colour noise at the rim")):
            v = ["   –  " if x[k] is None else f"{x[k] * 100:6.2f}" for x in num]
            print(f"   {name:24} clean {v[0]}  sample {v[1]}  reference {v[2]}")
        for i, t in zip(ims, ("clean " + str(q["clean"]), "sample " + q["id"], f"ref {got['seen']}")):
            cv2.putText(i, t, (10, 26), 0, .8, (0, 0, 0), 4)
            cv2.putText(i, t, (10, 26), 0, .8, (255, 255, 255), 2)
        rows.append(np.hstack(ims))
    log = br.log
    br.close()
    if not rows:
        stop("no effect runs as a shader on the finished picture and has a reference picture to compare with")
    cv2.imencode(".png", np.vstack(rows))[1].tofile(str(out))
    print(out, "| console errors:", log or "none")


def kinds(only):
    for k, v in KINDS.items():
        if only and k not in only:
            continue
        e = v["en"]
        print(f"{k:9} {VOC['runsEn'][v['run']]}{', only around one place' if v.get('spot') else ''}{'' if v['asks'] else ' | rare: no answer needed in skip'}\n          {e['does']}.\n          Use: {e['when']}.\n          Not: {e['not']}.")
        for n, r in v["params"].items():
            print(f"            {n:10} {'#rrggbb' if r[1] == 'color' else '[start, end]' if r[1] == 'pair' else f'{r[1]:g} to {r[2]:g}'}, default {r[2] if isinstance(r[1], str) else r[3]}: {e['params'][n]}")


def finish(b, plan, base, name, write):
    bad, doubt, data = audit(b, plan, base)
    if bad:
        print(*(f"BAD    {x}" for x in bad), sep="\n")
        stop(f"{name} cannot be used yet, {len(bad)} BAD")
    for x in doubt:
        print("REVIEW", x)
    from clean import tell
    print("Which reference pictures can be trusted for textures and for reading the life of a particle:")
    tell(data["frames"])
    print(f"{len(data['effects'])} effects: {', '.join(e['id'] + ' ' + e['kind'] + ' (' + e['place'] + ')' for e in data['effects']) or 'none'} | {len(data['skip'])} kinds left out | {len(doubt)} to review")
    if write:
        b.put("post", data)
        b.save()


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("kinds")
    q.add_argument("kind", nargs="*", help="only these kinds")
    for n in ("init", "plan", "check", "render", "compare"):
        q = sub.add_parser(n)
        q.add_argument("folder")
        q.add_argument("file", type=Path)
        if n == "init":
            q.add_argument("--measure", type=Path, help="file written by measure.py --video, instead of measuring the reference pictures")
            q.add_argument("--fps", type=float, default=0, help="the reference pictures are consecutive frames of a video at this rate")
        if n == "compare":
            q.add_argument("--only", default="", help="effect IDs, separated by commas")
    q = sub.add_parser("settle")
    q.add_argument("folder")
    a = ap.parse_args()
    if a.cmd == "kinds":
        return kinds(a.kind)
    if a.cmd == "compare":
        return compare(a.folder, a.file, [i for i in a.only.split(",") if i])
    b = Book(a.folder)
    if a.cmd == "settle":
        return finish(b, settle(b, recover(b)), Path("."), "the Screen step", True)
    if a.cmd in ("init", "plan"):
        if a.file.exists():
            stop(f"{a.file} exists and is not overwritten. Go on editing it or choose another name")
        if a.cmd == "plan":
            plan = recover(b)
        else:
            from measure import pictures, tell
            b.need("bbox", "parts")
            m = json.loads(a.measure.read_text(encoding="utf-8")) if a.measure else pictures(b)
            tell(m)
            plan = draft(b, m, a.fps)
            if a.measure:
                plan["measure"] = str(a.measure.resolve())
        a.file.parent.mkdir(parents=True, exist_ok=True)
        a.file.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        return print(a.file)
    finish(b, json.loads(a.file.read_text(encoding="utf-8-sig")), a.file.resolve().parent, a.file.name, a.cmd == "render")


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
