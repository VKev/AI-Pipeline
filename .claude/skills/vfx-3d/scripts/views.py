"""One attack filmed from several cameras: put the clips on one clock, solve every camera, check it on the pictures.

  python views.py sync  FOLDER views.json --fps 30 [--speed 0.125] [--start 0]    FOLDER/<view>/*.png -> common clock, draft of views.json
  python views.py sheet views.json OUT.png --at 0,20,75 [--view a,b]              the same moment in every view, with a pixel ruler to read points from
  python views.py solve views.json                                                cameras, points and rings in metres, written back into views.json
  python views.py check views.json OUT.png [--at 20,75]                           floor grid, points and rings drawn over the pictures. Off by a hair = wrong depth later
  python views.py flat  views.json OUT.png --at 20 --on floor|A [--r 3] [--y 0.1]  one plane (floor, ring A) laid flat from every view and stacked: what really lies on it agrees

  python views.py depth views.json PIECES.json [--tone white|light] [--big 130]   loose pieces placed from the main view alone: how far away is each one really, asked of all other views

Take the pictures out with ../vfx-bbox/scripts/frames.py, one folder per view. Then fill in by hand, reading pixels from `sheet`:

  "vfov": 45                         null = solve it too (needs four views or more)
  "views": [{"id": "g1", "name": "front", "dir": "g1", "zero": 9, "base": 164, "main": false, "guess": [0, 10, 6]}]
        zero   number of the picture (from 0) that shows the common event. base  picture without the effect
        guess  [azimuth, height, distance]: 0 = front, 90 = from the right (+X), 180 = behind, height 0 = eye level, 80 = from above. By eye is enough
  "points": {"20": {"head": {"g1": [631, 284], "g2": [650, 300]}, "foot1": {...}}}    key = pictures after `zero`. A point needs two views
  "rings":  {"A": {"20": {"g1": [[287, 385], [300, 340], ...]}}}                      any visible stretch of the rim, no pairing between views
  "fix":    [{"point": "foot1", "xyz": [null, 0, null]}, {"at": 75, "point": "head", "xyz": [null, 1.45, null]},
             {"at": 75, "mid": ["foot1", "foot2"], "xyz": [0, null, 0]}]              floor, scale in metres, origin
Points that work: head, hands, feet, weapon tips, corners of the floor pattern. Two or three moments. The direction of the `main` view is kept at its guess.

PIECES.json  [{"id": "C13", "size": 0.85, "track": [[12, [x, y, z]], [30, [x, y, z]]]}]   size in metres, track = pictures after the event and the place read
        off the main view with a guessed distance. Written back into every piece: depth {k, score, was, next, sure}. k = multiply the distance to the main camera
        AND the size by this; the main view does not change at all. Use only the ones with sure: true, the others keep their guess.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

EXT = {".png", ".jpg", ".jpeg", ".webp"}


def files(folder):
    key = lambda p: [int(x) if x.isdigit() else x for x in __import__("re").split(r"(\d+)", p.stem)]
    return sorted((p for p in Path(folder).iterdir() if p.suffix.lower() in EXT), key=key)


class Views:
    def __init__(s, path):
        s.path = Path(path)
        s.d = json.loads(s.path.read_text(encoding="utf-8"))
        s.v = {q["id"]: q for q in s.d["views"]}
        s.W, s.H = s.d["size"]
        s.list = {i: files(s.path.parent / q["dir"]) for i, q in s.v.items()}

    def second(s, d):
        """pictures after the event -> second on the page"""
        return s.d.get("start", 0) + d / s.d["fps"] * s.d.get("speed", 1)

    def after(s, t):
        return round((t - s.d.get("start", 0)) * s.d["fps"] / s.d.get("speed", 1))

    def frame(s, i, d):
        n = len(s.list[i]) - 1
        return Image.open(s.list[i][min(n, max(0, s.v[i]["zero"] + d))]).convert("RGB")

    def bare(s, i):
        return Image.open(s.list[i][s.v[i].get("base", len(s.list[i]) - 1)]).convert("RGB")

    def cam(s, i, d):
        """camera of a view, d pictures after the event"""
        K = s.v[i].get("keys")
        if not K:
            sys.exit(f"{i} has no camera yet: run views.py solve")
        at = [k["at"] for k in K]
        f = lambda n: [float(np.interp(d, at, [k[n][j] for k in K])) for j in range(3)]
        return {"pos": f("pos"), "target": f("target"), "vfov": s.d["vfov"]}

    def save(s):
        s.path.write_text(json.dumps(s.d, ensure_ascii=False, indent=1), encoding="utf-8")


def aim(y, p):
    """view axes of a camera: forward, right, up. y turns to the right, p looks up"""
    F = np.stack([np.sin(y) * np.cos(p), np.sin(p), -np.cos(y) * np.cos(p)], -1)
    R = np.stack([np.cos(y), 0 * y, np.sin(y)], -1)
    return F, R, np.cross(R, F)


def shoot(f, W, H, pos, y, p, X):
    F, R, U = aim(np.asarray(y, float), np.asarray(p, float))
    q = np.asarray(X, float) - pos
    z = np.maximum((q * F).sum(-1), .05)
    return np.stack([W / 2 + f * (q * R).sum(-1) / z, H / 2 - f * (q * U).sum(-1) / z], -1)


def project(cam, W, H, X):
    p, t = np.array(cam["pos"]), np.array(cam["target"])
    F = (t - p) / np.linalg.norm(t - p)
    return shoot(H / 2 / math.tan(math.radians(cam["vfov"] / 2)), W, H, p, math.atan2(F[0], -F[2]), math.asin(F[1]), X)


def circle(c, n=180):
    N = np.array([np.sin(c[3]) * np.cos(c[4]), np.cos(c[3]), np.sin(c[3]) * np.sin(c[4])])
    a = np.cross([0, 1., 0], N) if abs(N[1]) < .999 else np.array([1., 0, 0])
    a /= np.linalg.norm(a)
    k = np.linspace(0, 2 * np.pi, n, endpoint=False)[:, None]
    return c[:3] + c[5] * (np.cos(k) * a + np.sin(k) * np.cross(N, a))


# ---------- sync ----------

def curve(paths):
    """how much each picture changes, and how bright it is: the shape of the attack in time, the same from every side"""
    from concurrent.futures import ThreadPoolExecutor
    small = lambda p: np.asarray(Image.open(p).convert("L").resize((96, 54), Image.BOX), np.float32)
    with ThreadPoolExecutor(8) as ex:
        A = np.stack(list(ex.map(small, paths)))
    move = np.r_[0, np.abs(np.diff(A, axis=0)).mean((1, 2))]
    white = np.percentile(A, 97, axis=(1, 2)) - np.percentile(A[-3:], 97)
    z = lambda q: (q - q.mean()) / (q.std() + 1e-6)
    return move, z(np.log(move + .2)) + .5 * z(white)


def sync(folder, out, fps, speed, start):
    folder, out = Path(folder), Path(out)
    dirs = sorted(d for d in folder.iterdir() if d.is_dir() and files(d))
    if len(dirs) < 2:
        sys.exit(f"{folder} needs one folder of pictures per view. One view only: this script is not needed, look at the build from all sides with vfx-creator/scripts/angles.py")
    C = {d.name: curve(files(d)) for d in dirs}
    a = C[dirs[0].name][1]
    quiet = np.median(C[dirs[0].name][0])
    first = int(np.argmax(np.diff(C[dirs[0].name][0][: max(4, len(a) // 2)], prepend=0)))
    views = []
    print(f"event in {dirs[0].name}: picture {first} (biggest jump of the first half, usual change {quiet:.2f})")
    for d in dirs:
        b, best = C[d.name][1], []
        for k in range(-len(a) // 3, len(a) // 3 + 1):
            i0, i1 = max(0, -k), min(len(a), len(b) - k)
            if i1 - i0 > len(a) // 2:
                best.append((float(np.corrcoef(a[i0:i1], b[i0 + k:i1 + k])[0, 1]), k))
        best.sort(reverse=True)
        c, k = best[0]
        rival = next((x for x, j in best if abs(j - k) > 2), 0)
        views.append({"id": d.name, "name": "", "dir": str(d.relative_to(out.parent) if out.parent in d.parents else d).replace("\\", "/"), "zero": first + k, "base": len(files(d)) - 1, "main": d == dirs[0], "guess": [0, 15, 6]})
        print(f"  {d.name:12} zero {first + k:4d}  shift {k:+d}  match {c:.2f}" + ("  UNSURE: check it by eye on `sheet`" if c < .8 or c - rival < .02 else ""))
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    keep = {q["id"]: q for q in old.get("views", [])}
    data = {"size": list(Image.open(files(dirs[0])[0]).size), "vfov": 45, "points": {}, "rings": {}, "fix": []} | old | {"fps": fps, "speed": speed, "start": start}
    data["views"] = [q | {k: v for k, v in keep.get(q["id"], {}).items() if k not in ("dir", "zero")} for q in views]
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{out}: {len(views)} views. Look at `sheet --at -1,0,1`: the event must happen in every view between the same two pictures. Then name each view and write its guess")


# ---------- solve ----------

def drift(V, T):
    """how the scenery of every view moves between the moments: scale, shift x, shift y against the last moment. Ties the camera down where the figure moves"""
    from concurrent.futures import ProcessPoolExecutor
    step = max(1, min(8, (T[-1] - T[0]) // 3))
    D = sorted(set(range(T[0], T[-1], step)) | set(T))                # small steps: two pictures far apart are matched on the effect instead of the floor
    jobs = [[str(V.list[i][min(len(V.list[i]) - 1, max(0, V.v[i]["zero"] + t))]) for t in D] for i in V.v]
    with ProcessPoolExecutor(min(6, len(jobs))) as ex:
        return np.array(list(ex.map(_drift, jobs)))[:, [D.index(t) for t in T]]


def _drift(paths):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-bbox" / "scripts"))
    import steady
    return [q[:3] for q in steady.track([Image.open(p).convert("RGB") for p in paths])]


def solve(V):
    from scipy.optimize import least_squares
    d, ids, W, H = V.d, list(V.v), V.W, V.H
    P, G = d.get("points") or {}, d.get("rings") or {}
    T = sorted({int(t) for t in P} | {int(t) for r in G.values() for t in r})
    if not T:
        sys.exit("No points yet. Read them from `sheet` and write them into " + str(V.path))
    pts = [(int(t), n) for t in P for n, q in P[t].items() if len(q) > 1]
    at, nv, nt, np_ = {q: i for i, q in enumerate(pts)}, len(ids), len(T), len(pts)
    obs = [(ids.index(g), T.index(t), at[(t, n)], *xy) for t, n in pts for g, xy in P[str(t)][n].items()]
    lone = [f"{n} at {t}" for t in P for n, q in P[t].items() if len(q) < 2]
    if lone:
        print("skipped, seen by one view only:", ", ".join(lone))
    if len(obs) * 2 < 5 * nv + 3 * np_:
        sys.exit(f"{len(obs)} readings for {nv} cameras and {np_} points: too few. Mark the same points in more views")
    vi, ti, pi = (np.array([o[k] for o in obs]) for k in range(3))
    UV = np.array([[o[3], o[4]] for o in obs], float)
    k = W / 1280                                                      # every pixel limit below was set on a 1280 px picture
    f0 = H / 2 / math.tan(math.radians((d.get("vfov") or 40) / 2))
    free = not d.get("vfov")
    # where every camera should stand, from the guess
    gs = np.array([V.v[i].get("guess") or [0, 15, 6] for i in ids], float)
    yp0 = np.stack([-np.radians(gs[:, 0]), -np.radians(gs[:, 1])], 1)
    F0, _, _ = aim(yp0[:, 0], yp0[:, 1])
    pos0 = np.array([0, 1., 0]) - F0 * gs[:, 2:]
    main = next((i for i, q in enumerate(d["views"]) if q.get("main")), 0)
    n1, n2, n3 = 3 * nv * nt, 5 * nv * nt, 5 * nv * nt + 1
    un = lambda x: (x[:n1].reshape(nv, nt, 3), x[n1:n2].reshape(nv, nt, 2), f0 * math.exp(x[n2]) if free else f0, x[n3:n3 + 3 * np_].reshape(-1, 3), x[n3 + 3 * np_ + nv:].reshape(-1, 6))
    fixed = []
    for q in d.get("fix") or []:
        for t in ([int(q["at"])] if q.get("at") is not None else T):
            who = [at[(t, n)] for n in q.get("mid") or [q["point"]] if (t, n) in at]
            if len(who) == len(q.get("mid") or [1]):
                fixed += [(who, j, v) for j, v in enumerate(q["xyz"]) if v is not None]
    if not any(j == 1 for _, j, _ in fixed) or not any(v for _, j, v in fixed if j == 1):
        print("LOOK: `fix` should hold a point on the floor (y 0) and one height in metres, or the scale is a guess")
    rims = [(n, ids.index(g), T.index(int(t)), np.array(c, float)) for n in G for t in G[n] for g, c in G[n][t].items()]
    names, open_ = list(G), []
    cut = lambda q, top: q if open_ else np.clip(q, -top, top)

    def res(x, rings=False):
        pos, yp, f, X, C = un(x)
        r = [cut((shoot(f, W, H, pos[vi, ti], yp[vi, ti, 0], yp[vi, ti, 1], X[pi]) - UV) / (3 * k), 40)]
        r.append([(X[w, j].mean() - v) / .01 for w, j, v in fixed])
        r.append([(yp[main, -1, 0] - yp0[main, 0]) / .01, (x[n2] / .2) if free else x[n2]])
        r += [(pos[:, 1:] - pos[:, :-1]) / .8, (yp[:, 1:] - yp[:, :-1]) / math.radians(.7)]      # a game camera follows the figure: it travels, its angle hardly turns
        r.append((pos - pos0[:, None]) / 40)
        if rings:
            ring = {n: circle(C[i]) for i, n in enumerate(names)}
            for n, g, t, uv in rims:
                q = shoot(f, W, H, pos[g, t], yp[g, t, 0], yp[g, t, 1], ring[n])
                r.append(cut(np.linalg.norm(uv[:, None] - q[None], axis=2).min(1), 60 * k) / (7 * k))
        return np.concatenate([np.ravel(q) for q in r])

    # scenery: points of the floor seen at the last moment must be where the tracked scenery says at the others
    go_ = drift(V, T) if nt > 1 else None
    for i, g in enumerate(ids if go_ is not None else []):
        V.v[g]["scenery"] = [[t, *np.round(q, 4).tolist()] for t, q in zip(T, go_[i])]
    gx, gy = np.meshgrid(np.linspace(.1, .9, 5) * W, np.linspace(.15, .92, 6) * H)
    grid = np.stack([gx.ravel(), gy.ravel()], 1)

    F, R, U = aim(yp0[:, 0], yp0[:, 1])
    ray = F[:, None] + R[:, None] * ((grid[None, :, :1] - W / 2) / f0) - U[:, None] * ((grid[None, :, 1:] - H / 2) / f0)
    floor = [(np.arcsin(-q[:, 1] / np.linalg.norm(q, axis=1)) > .12).mean() > .6 for q in ray]         # a view from above matches on the floor, a level one on whatever stands far behind

    def scenery(pos, yp, f, wall):
        r = []
        for g in range(nv):
            F, R, U = aim(yp[g, -1, 0], yp[g, -1, 1])
            ray = F + R * ((grid[:, :1] - W / 2) / f) - U * ((grid[:, 1:] - H / 2) / f)
            behind = 14 * math.exp(np.clip(wall[g], -1, 3))                                             # how far it stands behind is solved too
            X = pos[g, -1] + ray * (np.minimum(pos[g, -1, 1] / np.maximum(-ray[:, 1:2], 1e-3), 20) if floor[g] else behind)
            for t in range(nt - 1):
                s_, dx, dy = go_[g, t]
                want = (grid - [W / 2, H / 2]) * s_ + [W / 2 + dx * W, H / 2 + dy * H]
                r.append((shoot(f, W, H, pos[g, t], yp[g, t, 0], yp[g, t, 1], X) - want) / (8 * k))
        return r

    full = res
    def res(x, rings=False):
        pos, yp, f, _, _ = un(x)
        wall = x[n3 + 3 * np_: n3 + 3 * np_ + nv]
        return np.concatenate([full(x, rings), wall / 1.5, *(np.ravel(q) for q in (scenery(pos, yp, f, wall) if go_ is not None else []))])

    def fit(fn, x, n):
        """least squares whose derivatives are taken for many unknowns in one go: two cameras never touch the same reading"""
        open_.append(1)
        y = x + np.random.default_rng(1).normal(0, .01, x.shape)
        base, hit = fn(y), []
        for i in range(len(x)):
            z = y.copy(); z[i] += 1e-4
            hit.append(np.abs(fn(z) - base) > 1e-12)
        open_.clear()
        groups = []
        for i, h in enumerate(hit):
            for q in groups:
                if not (q[1] & h).any():
                    q[0].append(i); q[1] |= h
                    break
            else:
                groups.append([[i], h.copy()])
        M = np.array(hit).T

        def jac(x):
            a, J = fn(x), np.zeros(M.shape)
            for who, _ in groups:
                z = x.copy(); z[who] += 1e-6
                J[:, who] = ((fn(z) - a) / 1e-6)[:, None] * M[:, who]
            return J
        return least_squares(fn, x, jac=jac, loss="soft_l1", max_nfev=n)

    rng, best = np.random.default_rng(0), None
    for go in range(4):
        if best is not None and np.median(np.abs(full(best.x)[:2 * len(obs)])) < 1.5:
            break                                                     # already on the readings: other starts would end in the same place
        x0 = np.concatenate([np.repeat(pos0[:, None], nt, 1).ravel(), np.repeat(yp0[:, None], nt, 1).ravel(), [0], (rng.normal(0, .3, (np_, 3)) + [0, 1, 0]).ravel(), np.zeros(nv)])
        q = fit(res, x0 + (rng.normal(0, .03, x0.shape) if go else 0), 200)
        if best is None or q.cost < best.cost:
            best = q
    x = best.x
    if names:
        pos, yp, f, X, _ = un(x)
        C = []
        for n in names:                                               # start of every ring: tilt and direction are tried, the rest is fitted
            mine = [q for q in rims if q[0] == n]
            def far(c):
                R = circle(c, 60)
                return np.concatenate([np.minimum(np.linalg.norm(uv[:, None] - shoot(f, W, H, pos[g, t], yp[g, t, 0], yp[g, t, 1], R)[None], axis=2).min(1), 200 * k) / (7 * k) for _, g, t, uv in mine])
            tries = [least_squares(far, [0, 1, 0, a, b, r], loss="soft_l1", max_nfev=30) for a in (.15, .6, 1.2) for b in np.radians([0, 90, 180, 270]) for r in (1, 2)]
            C.append(min(tries, key=lambda q: q.cost).x)
        x = fit(lambda q: res(q, True), np.r_[x, np.ravel(C)], 60).x
    pos, yp, f, X, C = un(x)
    e = np.hypot(*(shoot(f, W, H, pos[vi, ti], yp[vi, ti, 0], yp[vi, ti, 1], X[pi]) - UV).T)
    d["vfov"] = round(2 * math.degrees(math.atan(H / 2 / f)), 3)
    bad = []
    print(f"vfov {d['vfov']}, {len(obs)} readings, mean error {e.mean():.1f} px")
    for i, g in enumerate(ids):
        F, _, _ = aim(yp[i, :, 0], yp[i, :, 1])
        V.v[g]["keys"] = [{"at": T[j], "pos": pos[i, j].round(4).tolist(), "target": (pos[i, j] + F[j] * gs[i, 2]).round(4).tolist()} for j in range(nt)]
        m, last = e[vi == i], pos[i, -1]
        far = m.mean() if len(m) else 0
        V.v[g]["error_px"] = round(float(far), 1)
        print(f"  {g:12} stands at {last.round(2).tolist()}, looks {'down' if yp[i, -1, 1] < 0 else 'up'} {abs(math.degrees(yp[i, -1, 1])):.0f} deg, travels {np.linalg.norm(pos[i, -1] - pos[i, 0]):.2f} m, error {far:.1f} px" + ("  BAD" if far > 12 * k else ""))
        if far > 12 * k:
            bad.append(g)
    for i in np.argsort(-e)[:3]:
        if e[i] > 12 * k:
            t, n = pts[pi[i]]
            print(f"  read again: {n} at {t} in {ids[vi[i]]}, {e[i]:.0f} px off")
    d["points3d"] = {f"{t}:{n}": X[i].round(4).tolist() for (t, n), i in at.items()}
    d["rings3d"] = {n: {"at": C[i][:3].round(4).tolist(), "axis": np.array([np.sin(C[i][3]) * np.cos(C[i][4]), np.cos(C[i][3]), np.sin(C[i][3]) * np.sin(C[i][4])]).round(4).tolist(), "radius": round(float(abs(C[i][5])), 4)} for i, n in enumerate(names)}
    for n, q in d["rings3d"].items():
        far = {}
        for m, g, t, uv in rims:
            if m == n:
                z = shoot(f, W, H, pos[g, t], yp[g, t, 0], yp[g, t, 1], circle(C[names.index(n)], 400))
                far.setdefault(ids[g], []).append(np.linalg.norm(uv[:, None] - z[None], axis=2).min(1).mean())
        print(f"  ring {n}: centre {q['at']}, axis {q['axis']}, radius {q['radius']} m, off by " + ", ".join(f"{g} {np.mean(v):.0f}" for g, v in far.items()) + " px")
    m = ids[main]
    c = V.cam(m, T[-1])
    pitch = yp[main, -1, 1]
    print(f"for `space.camera` of the plan, from the main view {m}: vfov {d['vfov']}, horizon_y {H / 2 + f * math.tan(pitch):.0f}, height_m {c['pos'][1]:.2f}")
    V.save()
    print(f"{V.path} written. Now look at `check`" + (": " + ", ".join(bad) + " is not solved, do not compare anything with it yet" if bad else ""))


# ---------- pictures ----------

def plane(V, on, r, y=0.):
    """centre, two axes and half size of the floor or of a solved ring. Floor: x to the right, z down, as seen from above"""
    if on == "floor":
        return np.array([0, y, 0.]), np.array([1., 0, 0]), np.array([0, 0, 1.]), r or 3.
    q = V.d["rings3d"][on]
    N = np.array(q["axis"])
    a = np.cross([0, 1., 0], N) if abs(N[1]) < .999 else np.array([1., 0, 0])
    a /= np.linalg.norm(a)
    return np.array(q["at"]), a, np.cross(N, a), r or q["radius"] * 1.5


def flat(V, out, times, only, on, r, y, size=360):
    from scipy.ndimage import map_coordinates
    c, a, b, r = plane(V, on, r, y)
    u, v = np.meshgrid(np.linspace(-r, r, size), np.linspace(-r, r, size))
    X = c + u[..., None] * a + v[..., None] * b
    cells = []
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-bbox" / "scripts"))
    import steady

    def mark(m, text):
        im = Image.fromarray(np.uint8(np.clip(m, 0, 255)))
        g, k = ImageDraw.Draw(im), size / 2 / r
        if on == "floor":
            for x in range(-int(r), int(r) + 1):
                g.line((size / 2 + x * k, 0, size / 2 + x * k, size), fill=(70, 74, 82)); g.line((0, size / 2 + x * k, size, size / 2 + x * k), fill=(70, 74, 82))
                g.text((size / 2 + x * k + 2, size - 12), f"x{x}", fill=(255, 210, 0)); g.text((2, size / 2 + x * k), f"z{x}", fill=(255, 210, 0))
        else:
            R = V.d["rings3d"][on]["radius"] * k
            g.ellipse((size / 2 - R, size / 2 - R, size / 2 + R, size / 2 + R), outline=(150, 40, 60))
            for d in range(0, 360, 30):
                x, y = math.cos(math.radians(d)), math.sin(math.radians(d))
                g.text((size / 2 + x * r * .93 * k - 8, size / 2 + y * r * .93 * k - 5), str(d), fill=(255, 210, 0))
        g.text((5, 4), text, fill=(255, 60, 120))
        return im
    for t in times:
        layers = []
        for i in only or V.v:
            cam = V.cam(i, t)
            eye = np.array(cam["pos"]) - c
            tilt = abs(eye @ np.cross(a, b)) / np.linalg.norm(eye)
            im, base = V.frame(i, t), V.bare(i)
            w, h = V.W // 2, V.H // 2
            k_, dx, dy = steady.track([im.resize((w, h)), base.resize((w, h))])[0][:3]
            base = steady.undo(base, (1 / k_, -dx / k_, -dy / k_))[0]
            D = np.asarray(im, np.float32) - np.asarray(base, np.float32)
            uv = project(cam, V.W, V.H, X.reshape(-1, 3)).reshape(size, size, 2)
            m = np.stack([map_coordinates(D[..., q], [uv[..., 1], uv[..., 0]], order=1, cval=np.nan) for q in range(3)], -1)
            cells.append(mark(np.nan_to_num(m) * 1.6 + 30, f"{i} {t:+d}, {math.degrees(math.asin(tilt)):.0f} deg" + (" too flat, not used" if tilt < .2 else "")))
            if tilt >= .2:
                layers.append(m)
        if layers:
            with np.errstate(all="ignore"):
                import warnings
                warnings.simplefilter("ignore")
                m = np.nanmedian(np.stack(layers), 0) if len(layers) > 2 else np.nanmin(np.stack(layers), 0)
            cells.append(mark(np.nan_to_num(m) * 2 + 30, f"ALL {t:+d}"))
        else:
            cells.append(Image.new("RGB", (size, size)))
    im = tile(cells, len(only or V.v) + 1)
    im.save(out)
    print(out, im.size, "| last column: median of the views, only what lies on the plane stays sharp" + ("" if on == "floor" else f". Degrees run as in the solved ring, circle = radius {V.d['rings3d'][on]['radius']}"))


def light(V, i, d, tone, big):
    """what the effect adds to one picture, 0..1. Shapes larger than `big` pixels (ribbon, dust ring) are unknown, not empty: a piece may hide behind them"""
    from scipy.ndimage import binary_dilation, find_objects, gaussian_filter, label
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-bbox" / "scripts"))
    import steady
    im, ba = V.frame(i, d), V.bare(i)
    q, x, y = steady.track([im, ba])[0][:3]
    b = np.nan_to_num(np.asarray(steady.undo(ba, (1 / q, -x / q, -y / q))[0], np.float32))
    a = np.asarray(im, np.float32)
    m = np.clip((a.min(-1) - 170) / 60, 0, 1) * np.clip((a.min(-1) - b.min(-1) - 12) / 30, 0, 1) if tone == "white" else np.clip((np.abs(a - b).max(-1) - 25) / 60, 0, 1)
    m = gaussian_filter(m, 1.2)
    lb, _ = label(m > .3)
    bad = [k + 1 for k, w in enumerate(find_objects(lb)) if max(w[0].stop - w[0].start, w[1].stop - w[1].start) > big]
    return np.where(binary_dilation(np.isin(lb, bad), iterations=6), np.nan, m)


def depth(V, src, tone, big):
    """slide every piece along the ray of the main view. Right depth = the other views, at several moments, also have something of that size there.
    Only presence is compared, never the shape: whether a piece faces the camera is not known yet, and a wrong guess about that must not spoil the depth"""
    from concurrent.futures import ThreadPoolExecutor
    from scipy.ndimage import gaussian_filter
    P = json.loads(Path(src).read_text(encoding="utf-8"))
    main = next((i for i, q in V.v.items() if q.get("main")), next(iter(V.v)))
    rest = [i for i in V.v if i != main]
    if len(rest) < 2:
        sys.exit("depth needs the main view and at least two others")
    KS = np.exp(np.linspace(math.log(.55), math.log(1.9), 70))
    step = max(1, round(max(q["track"][-1][0] for q in P) / 20))
    times = lambda q: sorted({int(round(t / step) * step) for t in q["track"][0][0] + (q["track"][-1][0] - q["track"][0][0]) * np.linspace(.08, .85, 4)})      # the last moments are too faint to ask
    keys = sorted({(i, d) for q in P for d in times(q) for i in rest})
    S, G = V.H / 720, (5, 10, 20)

    def soft(k):
        m = light(V, *k, tone, big * S)
        ok = np.isfinite(m)
        z, o = np.where(ok, m, 0), {}
        for g in G:
            a, b = gaussian_filter(z, g * S), gaussian_filter(ok.astype(np.float32), g * S)
            o[g] = np.where(b > .35, a / np.maximum(b, .05), np.nan)
        return k, o
    with ThreadPoolExecutor(8) as ex:
        M = dict(ex.map(soft, keys))
    here = int(np.abs(KS - 1).argmin())
    for q in P:
        T, hit, n, low = q["track"], np.zeros(len(KS)), np.zeros(len(KS)), np.zeros(len(KS), bool)
        for d in times(q):
            c = np.array(V.cam(main, d)["pos"])
            X = c + (np.array([np.interp(d, [t for t, _ in T], [x[j] for _, x in T]) for j in range(3)]) - c) * KS[:, None]
            low |= X[:, 1] < -.05                                  # under the floor
            for i in rest:
                cam = V.cam(i, d)
                uv = project(cam, V.W, V.H, X)
                px = q["size"] * KS / np.linalg.norm(X - np.array(cam["pos"]), axis=1) * V.H / 2 / math.tan(math.radians(cam["vfov"] / 2)) / S
                for m, (u, v) in enumerate(uv):
                    if 4 < u < V.W - 4 and 4 < v < V.H - 4:
                        x = M[i, d][5 if px[m] < 24 else 10 if px[m] < 55 else 20][int(v), int(u)]
                        if np.isfinite(x):
                            hit[m] += min(1., x / .22)
                            n[m] += 1
        sc = np.where((n >= max(3, .45 * n.max())) & ~low, hit / np.maximum(n, 1), 0)
        m = int(sc.argmax())
        was, nxt = float(sc[max(0, here - 1):here + 2].max()), float(np.where(np.abs(np.log(KS / KS[m])) > .15, sc, 0).max())
        q["depth"] = dict(k=round(float(KS[m]), 3), score=round(float(sc[m]), 3), was=round(was, 3), next=round(nxt, 3), sure=bool(sc[m] > was + .03))
    Path(src).write_text(json.dumps(P, ensure_ascii=False), encoding="utf-8")
    D = [q["depth"] for q in P]
    far = [q for q in P if q["depth"]["sure"] and abs(q["depth"]["k"] - 1) > .1]
    print(f"{len(P)} pieces, seen by the other views: {np.median([d['was'] for d in D]):.2f} where they stand now -> {np.median([d['score'] for d in D]):.2f} at the best depth")
    print(f"{sum(d['sure'] for d in D)} have a better depth, {len(far)} of them more than 10% away. Largest: " + ", ".join(f"{q['id']} x{q['depth']['k']}" for q in sorted(far, key=lambda q: -q["size"])[:10]))


def tile(cells, cols):
    w, h = cells[0].size
    im = Image.new("RGB", (cols * (w + 4), math.ceil(len(cells) / cols) * (h + 4)), (20, 22, 26))
    for i, c in enumerate(cells):
        im.paste(c, (i % cols * (w + 4), i // cols * (h + 4)))
    return im


def sheet(V, out, times, only, width):
    cells, k = [], width / V.W
    for d in times:
        for i in only or V.v:
            im = V.frame(i, d).resize((width, round(V.H * k)), Image.LANCZOS)
            g = ImageDraw.Draw(im)
            for x in range(0, V.W, 100):
                g.line((x * k, 0, x * k, 5 if x % 200 else 10), fill=(255, 60, 0)); x % 200 or g.text((x * k + 2, 9), str(x), fill=(255, 60, 0))
            for y in range(100, V.H, 100):
                g.line((0, y * k, 5 if y % 200 else 10, y * k), fill=(255, 60, 0)); y % 200 or g.text((12, y * k - 5), str(y), fill=(255, 60, 0))
            g.text((width - 150, 4), f"{i} {d:+d} = {V.second(d):.3f} s", fill=(255, 0, 90))
            cells.append(im)
    im = tile(cells, 1 if len(cells) == 1 else 2 if width > 700 else 3)
    im.save(out)
    print(out, im.size)


def check(V, out, times, only, width):
    k, cells = width / V.W, []
    times = times or sorted(int(t) for t in V.d.get("points") or {})
    for d in times:
        for i in only or V.v:
            im = V.frame(i, d).resize((width, round(V.H * k)), Image.LANCZOS)
            g, c = ImageDraw.Draw(im), V.cam(i, d)
            px = lambda X: [tuple(q) for q in project(c, V.W, V.H, X) * k]
            F = np.array(c["target"]) - c["pos"]
            for a in np.arange(-3, 3.1, 1):
                for L in (np.stack([np.full(25, a), np.zeros(25), np.linspace(-3, 3, 25)], 1), np.stack([np.linspace(-3, 3, 25), np.zeros(25), np.full(25, a)], 1)):
                    q = px(L)
                    front = (L - c["pos"]) @ F > .5
                    for u, v, o in zip(q, q[1:], front[:-1] & front[1:]):
                        if o:
                            g.line((*u, *v), fill=(255, 210, 0))
            for n, r in (V.d.get("rings3d") or {}).items():
                N = np.array(r["axis"])
                q = px(circle(np.array([*r["at"], math.acos(np.clip(N[1], -1, 1)), math.atan2(N[2], N[0]), r["radius"]])))
                g.line(q + q[:1], fill=(255, 0, 90), width=2)
            for n, X in (V.d.get("points3d") or {}).items():
                t, n = n.split(":", 1)
                if int(t) == d:
                    x, y = px(np.array([X]))[0]
                    g.ellipse((x - 4, y - 4, x + 4, y + 4), outline=(0, 160, 0), width=2)
                    g.text((x + 6, y - 6), n, fill=(0, 120, 0))
                    seen = V.d["points"][t][n].get(i)
                    if seen:
                        g.line((x, y, seen[0] * k, seen[1] * k), fill=(255, 0, 0), width=2)
            g.text((6, 4), f"{i} {d:+d}, error {V.v[i].get('error_px', '?')} px", fill=(255, 0, 90))
            cells.append(im)
    im = tile(cells, 2 if width > 700 else 3)
    im.save(out)
    print(out, im.size, "| yellow: 1 m floor grid, must lie on the floor and keep its lines while the view changes. Red ring: on the rim in EVERY view. Red dash: reading to solution")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sync", "sheet", "solve", "check", "flat", "depth"])
    ap.add_argument("src", type=Path), ap.add_argument("out", type=Path, nargs="?")
    ap.add_argument("--at", help="pictures after the event, for example --at=-1,0,20"), ap.add_argument("--view")
    ap.add_argument("--fps", type=float, default=30), ap.add_argument("--speed", type=float, default=1, help="1 second of the clip is this many seconds of the attack: 0.125 for eight times slow motion")
    ap.add_argument("--start", type=float, default=0, help="second of the page at which the event happens"), ap.add_argument("--w", type=int, default=640)
    ap.add_argument("--on", default="floor", help="floor, or the name of a solved ring"), ap.add_argument("--r", type=float, help="half size of the laid out square in metres")
    ap.add_argument("--y", type=float, default=0, help="height of the floor plane. Views disagree about a floor mark: it floats, raise this until they agree")
    ap.add_argument("--tone", choices=["white", "light"], default="light", help="depth: white = foam, snow, sparks only; light = anything the effect adds")
    ap.add_argument("--big", type=float, default=130, help="depth: shapes longer than this many pixels (of a 720 px high picture) are not pieces")
    a = ap.parse_args()
    if a.cmd != "solve" and not a.out:
        ap.error("the output file is missing")
    if a.cmd == "sync":
        return sync(a.src, a.out, a.fps, a.speed, a.start)
    V, at, only = Views(a.src), [int(x) for x in a.at.split(",")] if a.at else None, a.view.split(",") if a.view else None
    if a.cmd == "solve":
        solve(V)
    elif a.cmd == "sheet":
        sheet(V, a.out, at or [0], only, a.w)
    elif a.cmd == "depth":
        depth(V, a.out, a.tone, a.big)
    elif a.cmd == "flat":
        flat(V, a.out, at or [0], only, a.on, a.r, a.y)
    else:
        check(V, a.out, at, only, a.w)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
