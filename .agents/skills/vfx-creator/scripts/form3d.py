"""Đặt hạt và dải vào không gian để component có khối ở mọi góc, thay vì trải trên mặt phẳng của ảnh ref.

  python form3d.py motion SPACE.json CHG.ribbon --clock 0:0,1:0.17,2:2.8 [--out lop.json]
        đổi motion 3D (shape.py space INPUT_DIR SPACE.json) thành phần mesh, orient, emit của một lớp.
        CHG là cả component, CHG.ribbon là một emitter; --ids D01,D02 lấy riêng vài track. --clock: thời gian ảnh → giây của effect.
  python form3d.py make converge --at -3.6,1.4,7.7 --radius 1.1 --count 10 --time -1.8,-0.3 --life 0.9,1.3 --turn 150 [--out lop.json]
        converge  dải hút từ mọi phía vào tâm, mỗi dải một đường xoắn     → mesh path
        burst     hạt bắn ra trong cầu hoặc nón (--axis, --cone)          → quad velocity
        bands     dải quấn quanh thân trên một vỏ, mỗi dải nghiêng một kiểu → mesh path
        helix     dải xoắn quanh trục từ --at tới --to                     → mesh path
        bolt      sét từ tâm ra vỏ, hoặc từ --at tới --to; gãy khúc theo mọi hướng → mesh path, sharp
        strike    sét stylized: cả tia là một hình vẽ (boltpaint 8 ô) đặt từ gốc tới ngọn; tia dài nối vài hình → quad radial
  python form3d.py check effect.json
        đo độ dày từng lớp và từng component từ số liệu, chưa cần dựng trang. Dưới 30% là một tấm phẳng.

Mét, y hướng lên. Cần numpy.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np

TAU, GOLD = 2 * math.pi, .6180339887


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def basis(axis):
    a = unit(axis)
    b = unit(np.cross(a, [1, 0, 0] if abs(a[1]) > .9 else [0, 1, 0]))
    return a, b, np.cross(a, b)


def spin(v, k, a):
    k = unit(k)
    return v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * np.dot(k, v) * (1 - math.cos(a))


def directions(n, axis=(0, 1, 0), cone=180, g=None, shake=.25):
    """n hướng rải đều trong nón cone độ quanh axis (180 là cả hình cầu), lắc nhẹ cho khỏi thẳng hàng."""
    a, b, c = basis(axis)
    lo, out = math.cos(math.radians(cone)), []
    for i in range(n):
        z, w = 1 - (1 - lo) * (i + .5) / n, TAU * (i * GOLD % 1) + (g.uniform(-shake, shake) if g is not None else 0)
        s = math.sqrt(max(0, 1 - z * z))
        out.append(a * z + s * (b * math.cos(w) + c * math.sin(w)))
    return out


def births(n, time):
    """Giờ sinh so le, không theo thứ tự vòng quanh tâm."""
    return [time[0] + (time[1] - time[0]) * ((i * GOLD + .3) % 1 if n > 1 else 0) for i in range(n)]


V = lambda p: [round(float(x), 4) for x in p]
F = lambda x: round(float(x), 4)


def converge(o, g):
    at, pts = np.array(o.at), []
    for d, t in zip(directions(o.count, o.axis, o.cone, g), births(o.count, o.time)):
        R, turn = o.radius * g.uniform(.8, 1.12), math.radians(o.turn) * g.uniform(.7, 1.25)
        tilt = spin(basis(d)[1], d, g.uniform(-.7, .7))            # mỗi dải xoắn trong một mặt phẳng khác
        path = [at + spin(d, tilt, turn * u ** 1.25) * (o.core + (R - o.core) * (1 - u) ** .9) for u in np.linspace(0, 1, 12)]
        pts.append(dict(path=[V(p) for p in path], wid=F(o.wid * g.uniform(.6, 1.4)), delay=F(t), life=F(g.uniform(*o.life)), heat=F(g.uniform(.6, 1))))
    return dict(mesh="path", family="energy", emit=dict(points=pts), head=[[0, .02], [.45, 1.04], [1, 1.04]], tail=[[0, 0], [.55, 0], [.85, .5], [1, 1]], profile=[[0, .2], [.35, 1], [.8, .8], [1, .35]])


def burst(o, g):
    at, pts = np.array(o.at), []
    for i, (d, t) in enumerate(zip(directions(o.count, o.axis, o.cone, g), births(o.count, o.time))):
        far = o.radius * (g.uniform(.95, 1.5) if i % 5 == 0 else g.uniform(.45, .95))   # vài hạt chính bay xa hẳn
        pts.append(dict(at=V(at + d * o.core), to=V(at + d * far), size=F(o.wid * g.uniform(.6, 1.5)), delay=F(t), life=F(g.uniform(*o.life)), frame=i))
    return dict(mesh="quad", orient="velocity", emit=dict(points=pts), move=dict(type="burst", speed="burst-speed"))


def bands(o, g):
    at, pts = np.array(o.at), []
    a, b, c = basis(o.axis)
    for i, t in enumerate(births(o.count, o.time)):
        w0, sweep, h, R = TAU * (i * GOLD % 1), math.radians(g.uniform(.6, 1.2) * o.turn), g.uniform(-1, 1) * o.height / 2, o.radius * g.uniform(.82, 1.15)
        lean, up = g.uniform(-.55, .55), g.uniform(-.25, .5) * o.height
        path = []
        for u in np.linspace(0, 1, 12):
            w = w0 + sweep * u
            path.append(at + R * (1 - .12 * math.sin(np.pi * u)) * (b * math.cos(w) + c * math.sin(w)) + a * (h + up * u + lean * R * math.sin(w - w0)))
        pts.append(dict(path=[V(p) for p in path], wid=F(o.wid * g.uniform(.6, 1.4)), delay=F(t), life=F(g.uniform(*o.life)), heat=F(g.uniform(.6, 1))))
    return dict(mesh="path", family="energy", emit=dict(points=pts), head=[[0, .05], [.4, 1.05], [1, 1.05]], tail=[[0, 0], [.6, 0], [1, 1]], profile=[[0, .1], [.4, 1], [1, .1]])


def helix(o, g):
    A, B, pts = np.array(o.at), np.array(o.to), []
    L = B - A
    _, b, c = basis(L)
    for i, t in enumerate(births(o.count, o.time)):
        w0, R, k = TAU * (i * GOLD % 1), o.radius * g.uniform(.8, 1.2), math.radians(o.turn) * g.uniform(.8, 1.2) * (1 if i % 3 else -1)
        path = [A + L * u + R * math.sin(math.pi / 2 * min(1, u * 5)) * (1 + .15 * math.sin(7 * u + i)) * (b * math.cos(w0 + k * u) + c * math.sin(w0 + k * u)) for u in np.linspace(0, 1, max(12, int(abs(k) / .35)))]
        pts.append(dict(path=[V(p) for p in path], wid=F(o.wid * g.uniform(.6, 1.4)), delay=F(t), life=F(g.uniform(*o.life)), heat=F(g.uniform(.6, 1))))
    return dict(mesh="path", family="energy", emit=dict(points=pts), head=[[0, .02], [.3, 1.04], [1, 1.04]], tail=[[0, 0], [.7, 0], [1, 1]], profile=[[0, .3], [.2, 1], [.85, 1], [1, .3]])


def zigzag(a, b, g, kink=.2, depth=4):
    """Đường sét giữa hai điểm. Mỗi khúc gãy lệch về một hướng ngẫu nhiên quanh trục, nên nhìn từ đâu cũng gãy."""
    q = [np.asarray(a, float), np.asarray(b, float)]
    for _ in range(depth):
        n = [q[0]]
        for x, y in zip(q, q[1:]):
            _, e1, e2 = basis(y - x)
            w = g.uniform(0, TAU)
            n += [x + (y - x) * g.uniform(.35, .65) + (e1 * math.cos(w) + e2 * math.sin(w)) * np.linalg.norm(y - x) * kink * g.uniform(.4, 1.2), y]
        q, kink = n, kink * .9
    return q


def bolt(o, g):
    at, pts = np.array(o.at), []
    ways = directions(o.count, o.axis, o.cone, g) if o.to is None else [None] * o.count
    for d, t in zip(ways, births(o.count, o.time)):
        a, b = (at, np.array(o.to)) if d is None else (at + d * o.core, at + d * o.radius * g.uniform(.6, 1.1))
        pts.append(dict(path=[V(p) for p in zigzag(a, b, g)], wid=F(o.wid * g.uniform(.6, 1.4)), delay=F(t), life=F(g.uniform(*o.life)), heat=F(g.uniform(.6, 1))))
    return dict(mesh="path", family="energy", sharp=True, emit=dict(points=pts), profile=[[0, 1], [.7, .8], [1, .15]], flicker=[70, .4])


def strike(o, g):
    """Góc, màng, nhánh nằm trong nét vẽ, nên tia không ra dải gãy khúc phẳng. --wid là bề ngang ô so với chiều dài (.95 là không bóp)."""
    at, pts, asp = np.array(o.at), [], o.wid if o.wid >= .2 else .95
    ways = directions(o.count, o.axis, o.cone, g) if o.to is None else [None] * o.count
    for i, (d, t) in enumerate(zip(ways, births(o.count, o.time))):
        a, b = (at, np.array(o.to)) if d is None else (at + d * o.core, at + d * o.radius * g.uniform(.7, 1.1))
        L, (_, e1, e2) = np.linalg.norm(b - a), basis(b - a)
        n, life, q = max(1, round(L / 1.3)), F(g.uniform(*o.life)), [a]
        for k in range(1, n):                                     # chỗ nối lệch khỏi đường thẳng, không thì lộ là vài hình xếp hàng
            w = g.uniform(0, TAU)
            q.append(a + (b - a) * k / n + (e1 * math.cos(w) + e2 * math.sin(w)) * L * .06)
        for k, (x, y) in enumerate(zip(q, q[1:] + [b])):
            s = np.linalg.norm(y - x)
            pts.append(dict(at=V(x), to=V(y), size=F(s), len=F(s / .9), wid=F(s / .9 * asp * g.uniform(.8, 1.2) * g.choice((1, -1))), delay=F(t), life=life, frame=i + 3 * k, heat=1))
    return dict(mesh="quad", family="simple", orient="radial", pivot=[.5, 0], blend="alpha", frame=dict(grid=[4, 2], frames=8, pick=True), params=dict(paint=[1., 1.], alphaPower=1), emit=dict(points=pts),
                lenCurve=[[0, .55], [.1, 1], [1, 1.03]], widCurve=[[0, 1], [.55, 1], [1, .55]], alphaCurve=[[0, 0], [.07, 1], [.3, .82], [.42, 1], [.68, .85], [1, 0]])


# ---------------------------------------------------------------- từ mô phỏng của vfx-3d
def clock(text):
    k = sorted([float(v) for v in q.split(":")] for q in text.split(","))
    if len(k) < 2 or any(b[0] - a[0] < 1e-6 or b[1] <= a[1] for a, b in zip(k, k[1:])):
        sys.exit("--clock cần ít nhất hai mốc tăng dần, dạng 0:0,1:0.17")
    def to(t):                                                    # ngoài hai đầu thì đi tiếp theo nhịp của đoạn gần nhất
        i = max(0, min(len(k) - 2, sum(t >= q[0] for q in k) - 1))
        a, b = k[i], k[i + 1]
        return a[1] + (t - a[0]) * (b[1] - a[1]) / (b[0] - a[0])
    return to


def from_motion(src, who, ids, to):
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    comp, _, em = who.partition(".")
    if comp not in {c["id"] for c in d["components"]}:
        sys.exit(f"Không có component {comp}. Có: " + ", ".join(c["id"] for c in d["components"]))
    items = [q for q in d["items"] if q["comp"] == comp and (not em or q.get("emitter") == em) and (not ids or q["id"] in ids) and q["path"]]
    if not items:
        sys.exit("Không có hạt nào khớp.")
    return layers_from(items, to, who)


def layers_from(items, to, who=""):
    """Hạt của bước Motion → phần mesh, orient, emit của lớp, mỗi dạng hạt một lớp."""
    groups = {}
    for q in items:
        groups.setdefault((q["shape"], tuple(q.get("n") or ())), []).append(q)
    out = []
    for (shape, n), qs in groups.items():
        pts = []
        for q in qs:
            k = [[to(p[0]), p[1:4], p[4], p[5]] for p in q["path"]]
            t0, life, big = k[0][0], max(.03, k[-1][0] - k[0][0]), max(p[2] for p in k)
            p = dict(delay=F(t0), life=F(life))
            if shape == "bolt":
                p.update(path=q["line"], wid=F(big * 2))
            elif shape == "ribbon":
                p.update(path=[V(x[1]) for x in k], wid=F(big * 2))
            else:
                p.update(track=[[F(x[0] - t0), V(x[1])] for x in k], size=F(big * 2))
            pts.append(p)
        a = max(qs, key=lambda q: len(q["path"]))["path"]         # curve chung lấy theo hạt có nhiều mốc nhất
        t0, t1 = to(a[0][0]), to(a[-1][0])
        big = max(p[4] for p in a) or 1
        u = lambda t: F((to(t) - t0) / max(t1 - t0, 1e-6))
        L = dict(mesh="path" if shape in ("ribbon", "bolt") else "quad", emit=dict(points=pts), alphaCurve=[[u(p[0]), F(p[5])] for p in a], motion3d=f"{who}: {', '.join(sorted({q['law'] for q in qs}))}, {len(qs)} hạt")
        if shape == "ribbon":
            L.update(head=[[0, .02], [.45, 1.04], [1, 1.04]], tail=[[0, 0], [.55, 0], [.85, .5], [1, 1]], profile=[[0, .2], [.35, 1], [1, .3]])
        elif shape == "bolt":
            L.update(sharp=True, profile=[[0, 1], [.7, .8], [1, .15]])
        else:
            L.update(orient="face" if shape == "ring" else "billboard" if shape == "ball" else "velocity", sizeCurve=[[u(p[0]), F(p[4] / big)] for p in a])
            if shape == "ring":
                L["axis"] = list(n)
        out.append(L)
    return out


# ---------------------------------------------------------------- đo
def slab(P):
    """flat: dày so với rộng, 0 là một tấm. line: rộng so với dài, 0 là một đường thẳng."""
    P = np.asarray(P, float)
    w = np.maximum(np.linalg.eigvalsh(np.cov(P.T)), 0)
    return math.sqrt(w[0] / max(w[1], 1e-12)), math.sqrt(w[1] / max(w[2], 1e-12))


def table(T, x, c):
    return float(np.interp(x, [k[0] for k in T], [k[c] for k in T]))


def windborne(d, l):
    """mặt phễu (mesh "wind") và dải bám gió (points[].gust) không ghi tọa độ: lấy mẫu trên trường gió ở giây của ảnh ref, chưa tính trục uốn"""
    W = next((w for w in d.get("winds") or [] if w["id"] == l.get("wind")), None)
    if not W:
        return []
    deg, way = W.get("tilt") or [0, [0, 0, 1]]
    lean = unit(np.cross([0, 1, 0], way)) if deg else np.array([1., 0, 0])
    q0 = W.get("ref", 0)
    big, tall = (table(W["keys"], q0, c) for c in (1, 2))

    def at(h, r, w):
        return list(np.array(W["at"], float) + [0, h * W["height"] * tall, 0] + spin(np.array([r * big * math.sin(w), 0, r * big * math.cos(w)]), lean, math.radians(deg) * min(1.1, max(0, h)) ** 2))

    def face(on, f):
        return (table(W["dish"], f, 1), table(W["dish"], f, 2)) if on == "dish" else (f, table(W["profile"], f, 1))
    P = []
    if l.get("mesh") == "wind":
        q = l.get("shell") or {}
        a, b = q.get("f") or [0, 1]
        for v in np.linspace(0, 1, 9):
            h, r = [table([[k[0], *k[1]] for k in q["path"]], v, c) for c in (1, 2)] if q.get("path") else face(q.get("on"), a + (b - a) * v)
            P += [at(h, r, w) for w in np.linspace(0, TAU, 16, endpoint=False)]
    three = lambda v: (list(v) + [0, 0])[:3] if isinstance(v, list) else [v or 0, 0, 0]
    for q in (l.get("emit") or {}).get("points") or []:
        g = q.get("gust")
        if not g:
            continue
        A, R, Y, F, O = (three(g.get(k)) for k in ("a", "r", "y", "f", "off"))
        for u in np.linspace(0, 1, 7):
            to = lambda v: v[0] + v[1] * u + v[2] * 4 * u * (1 - u)
            h, r = face(g["on"], to(F)) if g.get("on") in ("wall", "dish") else (to(Y) / W["height"], to(R))
            P.append(at(h, r + (to(O) if g.get("on") in ("wall", "dish") else 0), math.radians(to(A))))
    return P


def ages(l):
    """đời dài nhất của một hạt trong lớp, giây"""
    top = lambda v: max(v) if isinstance(v, list) and v and all(isinstance(q, (int, float)) for q in v) else v if isinstance(v, (int, float)) else 0
    pts = [q for q in (l.get("emit") or {}).get("points") or [] if isinstance(q, dict)]
    size = top(l.get("size")) or 1
    pts = [dict(q, size=q.get("size") or max(top(q.get("len")), top(q.get("wid")))) for q in pts]
    return max([top(l.get("life"))] + [top(q.get("life")) for q in pts]), len(pts), max([top(q.get("size")) * size for q in pts if q.get("size")] or [size])


def facing(d, base):
    """Tấm và dải luôn quay mặt về camera: ô vẽ sẵn chỗ cong, đuôi, phối cảnh thì đổi góc là sai. Trả về [(mức, lớp, lý do)]."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-3d" / "scripts"))
    try:
        import pack, turn
    except ImportError as e:
        print("Bỏ qua phép xoay thử texture:", e)
        return []
    T, out, seen = pack.textures(base), [], {}
    winds = {w["id"]: w for w in d.get("winds") or []}
    for l in d["layers"]:
        if l.get("rig") or l.get("todo"):          # rig: cả khối quay theo camera ở đúng góc ref. turnNote nói về độ dẹt, không tha được chỗ này
            continue
        life, n, big = ages(l)
        o, m, F = l.get("orient") or "billboard", l.get("mesh") or "quad", l.get("frame") or {}
        grid = tuple(F.get("grid") or (1, 1))
        if m == "path" and not any(l.get(k) for k in ("lay", "tube", "band", "fold")):      # dải phẳng quấn quanh trục
            for q in (l.get("emit") or {}).get("points") or []:
                g = q.get("gust") or {}
                if g.get("on") not in ("wall", "floor", "dish", "free"):
                    continue
                w = winds.get(l.get("wind")) or next(iter(winds.values()), None)
                a = g.get("a") or [0, 0]
                if not w or abs(a[1] if len(a) > 1 else 0) < 60:
                    continue
                f = lambda v: v[0] if isinstance(v, list) else v or 0
                r = f(g.get("r")) if g["on"] in ("floor", "free") or not g.get("f") else table(w["dish"], f(g["f"]), 2) if g["on"] == "dish" else table(w["profile"], f(g["f"]), 1)
                if r and (q.get("wid") or l.get("wid") or 0) > .15 * r:
                    out.append((1, l, f"dải rộng {(q.get('wid') or l.get('wid')):.2f} m ôm vòng bán kính {r:.2f} m mà luôn quay mặt về camera: chỗ quành bị xoắn. Dùng `band` để dải nằm theo mặt thật"))
                    break
            continue
        if m not in ("quad", "ribbon") or o not in ("billboard", "velocity", "radial", "upright") or life < .45 or big < .45:       # vụn nhỏ (lá, tàn, mảnh) tự lộn nhào, không ai thấy nó quay theo camera
            continue
        k = (l.get("tex") or {}).get("main")
        if k not in T or k == "white":
            continue
        use = None
        if F.get("pick") or F.get("hold") is not None:
            use = {q["frame"] for q in (l.get("emit") or {}).get("points") or [] if isinstance(q, dict) and isinstance(q.get("frame"), int)} or ({F["hold"]} if isinstance(F.get("hold"), int) else None)
        elif F.get("run"):
            use = {i for q in (l.get("emit") or {}).get("points") or [] if isinstance(q, dict) for i in range((q.get("frame") or 0) * F["run"], ((q.get("frame") or 0) + 1) * F["run"])}
        P = [q for q in (l.get("emit") or {}).get("points") or [] if isinstance(q, dict)]
        still = o == "billboard" and not l.get("spin") and max([abs(q.get("rot") or 0) for q in P] + [abs(v) for v in (l["rot"] if isinstance(l.get("rot"), list) else [l.get("rot") or 0])]) <= 25
        form, flip = "stand" if still else "sprite" if o == "billboard" else o, bool(l.get("mirror")) or .25 < sum(bool(q.get("flip") or q.get("mirror")) for q in P) / max(1, len(P)) < .75
        key = (k, grid, form, flip, tuple(sorted(use or ())))
        if key not in seen:
            seen[key] = turn.judge(T[k]["path"], grid, form, use=use, mirror=flip)
        bad, why = seen[key]
        if bad > turn.SHARE:
            out.append((1 if life >= .8 and n != 1 or life >= 1.5 else 0, l, f"{k} có {bad * 100:.0f}% số ô mang sẵn hướng nhìn: {'; '.join(why)}. Đổi góc camera là sai. Khối tròn thì để quay về camera, chỗ cong và đuôi vẽ thẳng rồi chạy trên `band` hoặc `path`"))
    return out


def pasted(d, base):
    """Hình của một góc máy trải lên mặt cong: ở góc đó trùng khít từng điểm ảnh, xoay ra thì giãn ở hông và gấp nếp như quả bóng nhăn.
    Nhận ra bằng hình học: uv của mọi đỉnh là đúng phép chiếu của MỘT camera lên mesh, mà mesh lại không phẳng. Trả về [(lớp, lý do)]."""
    out, seen = [], {}
    for l in d["layers"]:
        m, tex = l.get("mesh"), (l.get("tex") or {}).get("main")
        p = Path(base) / "mesh" / f"{m}.obj"
        if l.get("orient") != "fixed" or tex in (None, "white") or not m or not p.is_file():
            continue
        if m not in seen:
            seen[m] = projected(p)
        if seen[m]:
            out.append((l, f"{m}: {seen[m]}"))
    return out


def projected(path):
    V3, T2, faces = [], [], []
    for r in path.read_text(encoding="utf-8").splitlines():
        q = r.split()
        if q[:1] == ["v"]:
            V3.append([float(x) for x in q[1:4]])
        elif q[:1] == ["vt"]:
            T2.append([float(x) for x in q[1:3]])
        elif q[:1] == ["f"]:
            c = [(int(a[0]) - 1, int(a[1]) - 1) for a in (x.split("/") for x in q[1:]) if len(a) > 1 and a[1]]
            faces += [(c[0], c[i], c[i + 1]) for i in range(1, len(c) - 1)]
    if len(faces) < 12 or not T2:
        return None
    X, uv = np.array([[V3[a[0]] for a in f] for f in faces]), np.array([[T2[a[1]] for a in f] for f in faces])
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    a3 = np.linalg.norm(n, axis=1) / 2
    e = uv[:, 1:] - uv[:, :1]
    a2 = np.abs(e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]) / 2
    ok = a3 > a3.max() * 1e-5
    N = n[ok] / (2 * a3[ok][:, None])
    axis = np.linalg.eigh((N * a3[ok][:, None]).T @ N)[1][:, 2]
    lean = np.degrees(np.arccos(np.clip(np.abs(N @ axis), 0, 1)))
    if np.average(lean > 35, weights=a3[ok]) < .15:                          # gần phẳng: tấm, vết sàn, hình người dán: không có hông để giãn
        return None
    P, Q = X.reshape(-1, 3), uv.reshape(-1, 2)
    P = (P - P.mean(0)) / (P.std() or 1)
    one, z = np.ones((len(P), 1)), np.zeros((len(P), 4))
    H = np.hstack([P, one])
    A = np.vstack([np.hstack([H, z, -Q[:, :1] * H]), np.hstack([z, H, -Q[:, 1:] * H])])
    h = np.linalg.eigh(A.T @ A)[1][:, 0].reshape(3, 4)
    w = H @ h[2]
    if np.abs(w).min() < 1e-9 or (w > 0).any() and (w < 0).any():
        return None
    off = np.sqrt((((H @ h[:2].T) / w[:, None] - Q) ** 2).sum(1).mean()) / max(1e-6, np.ptp(Q, axis=0).max())
    if off > .01:                                                            # uv trải theo mặt (quanh trục, theo kinh vĩ): đúng cách
        return None
    big = (a3[ok] / np.maximum(a2[ok], 1e-9))
    r = np.percentile(big, 95) / np.percentile(big, 10)
    return f"uv là ảnh chụp từ một góc máy đem trải lên mặt cong, hông bị giãn tới {r:.1f} lần. Góc ref trùng khít, xoay ra thành quả bóng nhăn. Cụm rách, gai, điện: đổi sang tấm quay về camera, 2–3 lớp lệch sâu (`card` của vfx-3d); thứ có trục: tấm khóa trục `velocity`; vỏ thật: vẽ texture trải theo mặt" if r > 1.8 else None


def check(src):
    d, by, bad = json.loads(Path(src).read_text(encoding="utf-8")), {}, 0
    names = {c["id"]: c for c in d.get("components") or []}
    for l in d["layers"]:
        P = windborne(d, l)
        for q in (l.get("emit") or {}).get("points") or []:
            P += q.get("path") or [k[1] for k in q.get("track") or []] or [q[k] for k in ("at", "to") if q.get(k)]
        if len(P) < 6:
            continue
        by.setdefault(l.get("comp", "?"), []).extend(P)
        f, n = slab(P)
        on_floor = l.get("orient") == "ground" or l.get("turnNote")
        if f < .3 and n > .2 and not on_floor:
            bad += 1
            print(f"PHẲNG  {l['id']} {l.get('name', '')}: dày {f * 100:.0f}% bề rộng")
    for l, why in pasted(d, Path(src).parent):
        bad += not l.get("pasteNote")
        print("DÁN CONG" if not l.get("pasteNote") else "XEM LẠI ", l["id"], l.get("name", ""), "|", why)
    for hard, l, why in facing(d, Path(src).parent):
        hard = hard and not l.get("faceNote")
        bad += hard
        print("XOAY SAI" if hard else "XEM LẠI ", l["id"], l.get("name", ""), "|", why)
    for k, P in by.items():
        f, n = slab(P)
        flat = f < .3 and n > .2 and not (names.get(k) or {}).get("flat")
        bad += flat
        print("PHẲNG " if flat else "ĐẠT   ", k, (names.get(k) or {}).get("name", ""), f"dày {f * 100:.0f}%, rộng {n * 100:.0f}% chiều dài")
    return not bad


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    laws = dict(converge=converge, burst=burst, bands=bands, helix=helix, bolt=bolt, strike=strike)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    vec = lambda s: [float(v) for v in s.split(",")]
    m = sub.add_parser("motion")
    m.add_argument("src")
    m.add_argument("who")
    m.add_argument("--ids", type=lambda s: set(s.split(",")))
    m.add_argument("--clock", required=True)
    k = sub.add_parser("make")
    k.add_argument("law", choices=laws)
    k.add_argument("--at", type=vec, required=True)
    k.add_argument("--to", type=vec, help="điểm cuối của helix, bolt, strike")
    k.add_argument("--axis", type=vec, default=[0, 1, 0])
    k.add_argument("--cone", type=float, default=180, help="nửa góc quanh axis, 180 là mọi phía")
    k.add_argument("--radius", type=float, default=1)
    k.add_argument("--core", type=float, default=.08, help="bán kính quanh tâm nơi dải dừng hoặc hạt xuất phát")
    k.add_argument("--height", type=float, default=1.6, help="chiều cao vỏ của bands")
    k.add_argument("--count", type=int, default=10)
    k.add_argument("--turn", type=float, default=140, help="độ xoắn")
    k.add_argument("--wid", type=float, default=.06, help="bề rộng dải hoặc cỡ hạt")
    k.add_argument("--time", type=vec, default=[0, .1], help="giây sinh đầu tiên, cuối cùng")
    k.add_argument("--life", type=vec, default=[.5, .8])
    k.add_argument("--seed", type=int, default=1)
    for p in (m, k):
        p.add_argument("--out")
    sub.add_parser("check").add_argument("src")
    argv = sys.argv[1:]
    for i in range(len(argv) - 1):                                # "--at -3.6,1,2": argparse tưởng số âm là một cờ
        if argv[i].startswith("--") and "=" not in argv[i] and argv[i + 1][:1] == "-" and argv[i + 1][1:2] in tuple("0123456789."):
            argv[i], argv[i + 1] = argv[i] + "=" + argv[i + 1], ""
    a = ap.parse_args([v for v in argv if v])
    if a.cmd == "check":
        sys.exit(0 if check(a.src) else 1)
    if a.cmd == "make":
        if a.law == "helix" and a.to is None:
            sys.exit("helix cần --to")
        out = laws[a.law](a, np.random.default_rng(a.seed))
    else:
        out = from_motion(a.src, a.who, a.ids, clock(a.clock))
        out = out[0] if len(out) == 1 else out
    text = json.dumps(out, ensure_ascii=False)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(a.out)
    else:
        print(text)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
