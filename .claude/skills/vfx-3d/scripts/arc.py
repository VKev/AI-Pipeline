#!/usr/bin/env python3
"""One flat, even arc for a weapon swing.

  arc.py fit   ARC.json                      find the circle in 3D whose picture is the blade path
  arc.py mesh  ARC.json OUT.obj [--from S --to S --out W --in W]   ring sector for the bands
  arc.py check MESH.obj [...]                is it flat, is it round

A swing turns around the shoulder, so the tip draws a circle on one plane. Guessing a depth for every
point of the path gives a ribbon that looks right in the picture and kinks as soon as the view turns.

ARC.json:
{"image": [1344, 756],
 "camera": {"horizon_y": 485, "vfov": 35, "person": [640, 230, 2.1]},      as in the motion plan
 "origin": {"px": [960, 352], "depth": 5.85},                             the anchor under which the floor origin lies
 "path":   [[356, 12], [470, 45], ...],    blade tip from the first to the last picture, 6 points or more
 "hit":    {"px": [966, 353], "depth": 5.85},   optional: a point of the arc whose depth is known
 "hilt":   [465, 225],                          optional: guard at the moment of the last path point
 "reach":  [1.6, 2.4],                          arm plus weapon in metres
 "floor":  0.04}
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import space as sp


def lens(q):
    W, H = q["image"]
    cam = sp.Camera(W, H, q["camera"])
    if q.get("origin"):
        p = cam.at(*q["origin"]["px"], q["origin"]["depth"])
        cam.shift = [p[0], 0, p[2]]
    return cam


def axes(n):
    n = n / np.linalg.norm(n)
    a = np.cross(n, [0, 1, 0] if abs(n[1]) < .95 else [1, 0, 0])
    a /= np.linalg.norm(a)
    return n, a, np.cross(n, a)


def ring(c, R, n, t):
    _, a, b = axes(n)
    return c + R * (np.outer(np.cos(t), a) + np.outer(np.sin(t), b))


def project(cam, P):
    q = P - np.array(cam.pos)
    d = np.maximum(q @ np.array(cam.f), .05)
    return np.c_[cam.W / 2 + cam.F * (q @ np.array(cam.r)) / d, cam.H / 2 - cam.F * (q @ np.array(cam.u)) / d], d


def onplane(cam, c, n, px):
    r = np.array(cam.ray(*px))
    o = np.array(cam.pos)
    return o + r * (((c - o) @ n) / (r @ n))


def solve(res, x, steps=70):
    """Levenberg-Marquardt with a soft loss, numpy only."""
    def cost(r):
        return float((2 * (np.sqrt(1 + r * r) - 1)).sum())
    lam, r = 1e-2, res(x)
    best = cost(r)
    for _ in range(steps):
        J = np.array([(res(x + h) - r) / 1e-5 for h in np.eye(len(x)) * 1e-5]).T
        w = 1 / np.sqrt(1 + r * r)
        A, g = J.T @ (J * w[:, None]), J.T @ (r * w)
        for _ in range(8):
            y = x - np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), g)
            s = res(y)
            k = cost(s)
            if k < best:
                gain, x, r, best, lam = best - k, y, s, k, lam * .4
                break
            lam *= 4
        else:
            break
        if gain < 1e-6 * (1 + best):
            break
    return x, best


def fit(f):
    q = json.loads(Path(f).read_text(encoding="utf-8"))
    cam, px = lens(q), np.array([p[:2] for p in q["path"]], float)
    if len(px) < 6:
        sys.exit("path needs 6 points or more, spread over the whole swing")
    lo, hi = q.get("reach", [1.6, 2.4])
    floor, t = q.get("floor", .04), np.linspace(0, 2 * math.pi, 241)
    hit = np.array(cam.at(*q["hit"]["px"], q["hit"]["depth"])) if q.get("hit") else None
    unit = max(q["image"]) / 1344

    def parts(x):
        return x[:3], x[3], np.array([math.sin(x[4]) * math.cos(x[5]), math.cos(x[4]), math.sin(x[4]) * math.sin(x[5])])

    def off(x):
        P = ring(*parts(x), t)
        s, d = project(cam, P)
        a, b = s[:-1], s[1:] - s[:-1]
        k = np.clip(((px[:, None] - a) * b).sum(2) / np.maximum((b * b).sum(1), 1e-9), 0, 1)
        return np.sqrt((((a + k[..., None] * b) - px[:, None]) ** 2).sum(2)).min(1), P, d

    def res(x):
        c, R, n = parts(x)
        e, P, d = off(x)
        out = [e / (20 * unit), [max(0, floor - P[:, 1].min()) * 40, max(0, .7 - d.min()) * 25, max(0, lo - R) * 25, max(0, R - hi) * 25]]
        if hit is not None:
            out.append([np.linalg.norm(P - hit, axis=1).min() * 3])
        if q.get("hilt"):
            a, b = onplane(cam, c, n, px[-1]) - c, onplane(cam, c, n, q["hilt"]) - c
            out.append([np.linalg.norm(np.cross(a, b)) / max(1e-6, np.linalg.norm(a) * np.linalg.norm(b)) * 5])
        return np.concatenate([np.asarray(o, float) for o in out])

    mid = hit if hit is not None else np.array(cam.at(*px.mean(0), 5))
    rng, best = np.random.default_rng(1), None
    for _ in range(36):                                  # the picture allows a mirrored tilt, so start from many sides
        c = mid + rng.normal(0, .8, 3) + np.array([0, .3, 0])
        n = axes(rng.normal(0, 1, 3) + [0, .6, 0])[0]
        x, k = solve(res, np.r_[c, rng.uniform(lo, hi), math.acos(n[1]), math.atan2(n[2], n[0])], 45)
        if best is None or k < best[1]:
            best = x, k
    c, R, n = parts(best[0])
    e, P, d = off(best[0])
    n, a, b = axes(n)
    A = [onplane(cam, c, n, p) - c for p in px]
    A = np.unwrap([math.atan2(v @ b, v @ a) for v in A])
    sweep = float(A[-1] - A[0])
    q["arc"] = dict(centre=[round(float(v), 4) for v in c], radius=round(float(R), 4), normal=[round(float(v), 5) for v in n], start=round(float(A[0]), 5), turn=1 if sweep > 0 else -1, sweep_deg=round(abs(math.degrees(sweep)), 1), length=round(abs(sweep) * float(R), 4))
    Path(f).write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")
    g = ring(c, R, n, np.linspace(A[0], A[-1], 200))
    print(f"centre {q['arc']['centre']}  radius {R:.2f} m  sweep {abs(math.degrees(sweep)):.0f} deg  length {q['arc']['length']:.2f} m")
    print(f"off the drawn path: mean {e.mean():.0f} px, worst {e.max():.0f} px at point {int(e.argmax()) + 1}; lowest point {g[:, 1].min():.2f} m above the floor")
    if e.mean() > 14 * unit or e.max() > 40 * unit:
        print("REVIEW: one circle does not follow this path. Two cuts in one picture? Fit each on its own. A drawing in false perspective? Keep the circle and note it as a change.")
    print("The centre should sit at the shoulder of the attacker, 0 to 40 cm away. If not, correct reach, hit depth or the camera.")


def point(A, s, w):
    """metres along the arc from the first path point, metres inward from the tip circle"""
    t = A["start"] + A["turn"] * s / A["radius"]
    return ring(np.array(A["centre"]), A["radius"] - w, np.array(A["normal"]), np.array([t]))[0]


def mesh(o):
    q = json.loads(Path(o.arc).read_text(encoding="utf-8"))
    A = q.get("arc") or sys.exit("run arc.py fit first")
    s0, s1 = o.s0, A["length"] if o.s1 is None else o.s1
    w0, w1 = o.w0, .55 * A["radius"] if o.w1 is None else o.w1
    n, V, T, F = max(24, math.ceil((s1 - s0) / A["radius"] / math.radians(3))), [], [], []
    for i in range(n + 1):
        for j in range(3):
            V.append(point(A, s0 + (s1 - s0) * i / n, w0 + (w1 - w0) * j / 2))
            T.append((i / n, 1 - j / 2))
    for i in range(n):
        for j in range(2):
            k = i * 3 + j
            F += [(k, k + 1, k + 3), (k + 3, k + 1, k + 4)]
    V = np.array(V)
    Path(o.out).parent.mkdir(parents=True, exist_ok=True)
    Path(o.out).write_text("\n".join([f"v {a:.5f} {b:.5f} {c:.5f}" for a, b, c in V] + [f"vt {u:.5f} {v:.5f}" for u, v in T] + ["f " + " ".join(f"{k + 1}/{k + 1}" for k in f) for f in F]) + "\n", encoding="utf-8")
    e = V.max(0) - V.min(0)
    k = round(float(max(e[0], e[2])), 5)
    print(f"{o.out}: {len(V)} vertices, flat ring sector. scale3 [{k}, {k}, {k}], orient fixed, at [0,0,0]")
    print(f"u 0 to 1 = {s0:.2f} to {s1:.2f} m along the swing, v 1 to 0 = {w0:.2f} to {w1:.2f} m inward from the tip. Paint at about {(s1 - s0) / (w1 - w0):.1f}:1")


def measure(f):
    """(off plane in %, radius spread of the outer edge in %, sweep in degrees) of a band mesh"""
    V, T, first = [], [], {}
    for r in Path(f).read_text(encoding="utf-8").splitlines():
        a = r.split()
        if a[:1] == ["v"]:
            V.append([float(x) for x in a[1:4]])
        elif a[:1] == ["vt"]:
            T.append([float(x) for x in a[1:3]])
        elif a[:1] == ["f"]:
            for c in a[1:]:
                g = c.split("/")
                first.setdefault(int(g[0]) - 1, int(g[1]) - 1 if len(g) > 1 and g[1] else None)
    V = np.array(V)
    m = V.mean(0)
    n = np.linalg.svd(V - m)[2][2]
    h = (V - m) @ n
    flat = float(h.max() - h.min()) / float(np.linalg.norm(V.max(0) - V.min(0))) * 100
    E = [V[i] for i, t in first.items() if t is not None and abs(T[t][1] - max(x[1] for x in T)) < 1e-3]
    if len(E) < 6:
        return flat, None, None
    _, a, b = axes(n)
    P = np.c_[(np.array(E) - m) @ a, (np.array(E) - m) @ b]
    x = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)[0]
    r = np.linalg.norm(P - x[:2], axis=1)
    t = np.sort(np.arctan2(*(P - x[:2]).T[::-1]))
    gap = max(np.diff(t).max(), t[0] + 2 * math.pi - t[-1])
    return flat, float((r.max() - r.min()) / r.mean() * 100), 360 - math.degrees(gap)


def check(files):
    bad = 0
    for f in files:
        flat, even, deg = measure(f)
        why = [w for w in (flat > 4 and "bent out of its plane", even is not None and even > 6 and "outer edge is not a circle") if w]
        bad += bool(why)
        print(("BAD " if why else "OK  ") + f"{Path(f).name}: off plane {flat:.1f}%" + (f", outer radius spread {even:.1f}%, sweep {deg:.0f} deg" if even is not None else "") + (" | " + ", ".join(why) if why else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="do", required=True)
    s.add_parser("fit").add_argument("arc")
    m = s.add_parser("mesh")
    m.add_argument("arc")
    m.add_argument("out")
    m.add_argument("--from", dest="s0", type=float, default=0.)
    m.add_argument("--to", dest="s1", type=float)
    m.add_argument("--out", dest="w0", type=float, default=-.3, help="metres outside the tip circle, negative = beyond the tip")
    m.add_argument("--in", dest="w1", type=float)
    s.add_parser("check").add_argument("files", nargs="+")
    o = a.parse_args()
    fit(o.arc) if o.do == "fit" else mesh(o) if o.do == "mesh" else check(o.files)
