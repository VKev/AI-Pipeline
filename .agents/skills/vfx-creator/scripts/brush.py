"""Bộ cọ màu để vẽ texture stylized. Quy tắc đo trên tranh, xem references/stylized-painting.md:
  - lòng nét sạch, gần một tông; giàu chi tiết là do nhiều mảng sạch chồng nhau, không do lông cọ
  - bề dày trong một nét đổi 3–6 lần: phình ở chỗ gập, thắt giữa, nhọn hai đầu
  - bốn, năm bậc tông, mỗi bậc một màu: càng sáng càng lệch sắc và nhạt màu
  - một mép sắc, một mép mất dần vào mảng bên cạnh

  C = Canvas(H, W, ground); C.styl(g, điểm, nửa_bề_ngang, PAL["lam"]); return C.rgb, C.a
"""
import math
import cv2
import numpy as np


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def soft(x, a, b):
    k = np.asarray(b - a)
    t = np.clip((x - a) / np.where(k == 0, 1e-6, k), 0, 1)
    return t * t * (3 - 2 * t)


def spline(P, n):
    """Catmull-Rom qua các điểm, chia đều theo độ dài."""
    P = np.asarray(P, np.float64)
    if len(P) == 2:
        Q = P[0] + (P[1] - P[0]) * np.linspace(0, 1, 40)[:, None]
    else:
        E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        Q = np.vstack([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(E, E[1:], E[2:], E[3:])] + [P[-1:]])
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])], 1), L[-1]


# năm bậc tối → sáng, sắc xoay dần: đo trên beam pháp sư, thay bằng bảng đo từ ref của mình
PAL = {k: [hexc(c) for c in v] for k, v in {
    "lam": ("#5557c8", "#5f8eec", "#6ccdf6", "#b4f0fd", "#f2feff"),
    "hong": ("#7a55d6", "#c86cf0", "#ee97fa", "#fbccff", "#fff6ff"),
    "tim": ("#4b43b4", "#7a62e8", "#a98cf8", "#d8c6ff", "#fbf7ff"),
    "xanh": ("#5f78e4", "#78b4f8", "#92e2fc", "#caf6ff", "#ffffff"),
    "nhat": ("#5a63b8", "#8b93e6", "#b3bdf8", "#dbe4ff", "#ffffff"),
    "lua": ("#8f2a1c", "#e0571a", "#ff9a34", "#ffd77a", "#fff8dc"),
    "cam": ("#b23a1c", "#ef6a30", "#ff9c62", "#ffcfa4", "#fff4e8"),
    "mau": ("#443a8e", "#7a52c8", "#b070ea", "#d9a6fb", "#f8e8ff"),
    "ngoc": ("#2f5c86", "#4b90b6", "#7ac3da", "#abe5f2", "#e9fdfe"),
    "set": ("#2f5fe0", "#58a6ff", "#a6defe", "#e6f7ff", "#ffffff"),
    "sethong": ("#8a48d8", "#d070ea", "#f7a8f0", "#ffe2fa", "#ffffff"),
    "nong": ("#d2589e", "#ff8468", "#ffbb9c", "#ffe8dc", "#ffffff"),
    "cau": ("#2d4fa8", "#4a86dc", "#7cc2f6", "#c0ecfd", "#fbffff")}.items()}


def swell(*k):
    """Dày mỏng dọc nét: các cặp (vị trí, bề dày). Không đưa gì thì ra bụng lệch đầu, eo, rồi bụng nhỏ."""
    k = k or ((0, 0), (.1, .45), (.26, 1), (.48, .38), (.66, .62), (1, 0))
    x, y = zip(*k)
    x, y = np.array(x, float), np.array(y, float)
    def f(t):
        i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(x) - 2)
        return y[i] + (y[i + 1] - y[i]) * soft((t - x[i]) / (x[i + 1] - x[i]), 0, 1)
    return f


def anyswell(g, thin=.3):
    """Một kiểu dày mỏng ngẫu nhiên có một hoặc hai bụng, bụng chính lệch hẳn về một phía."""
    a = g.uniform(.16, .4)
    k = [(0, 0), (a * .4, g.uniform(.3, .6)), (a, 1), (a + .22, g.uniform(thin * .8, thin * 1.5))]
    if g.random() < .6:
        k += [(a + .4, g.uniform(.4, .7))]
    k += [(1, 0)]
    return swell(*(k if g.random() < .7 else [(1 - x, y) for x, y in k[::-1]]))


class Canvas:
    """rgb là màu nhìn thấy (sRGB), a là độ đặc. wrap: ghép liền theo u."""
    def __init__(self, H, W, ground, a=0., wrap=True):
        self.H, self.W, self.wrap = H, W, wrap
        self.rgb = np.broadcast_to(np.asarray(ground, np.float32), (H, W, 3)).copy()
        self.a = np.broadcast_to(np.asarray(a, np.float32), (H, W)).copy()

    def at(self, x, y):
        return self.rgb[int(np.clip(y, 0, self.H - 1)), int(x) % self.W if self.wrap else int(np.clip(x, 0, self.W - 1))]

    def lay(self, g, P, w, col, op=.6, sharp=1, hair=.08, dry=.15, head=.12, tail=.5, tone=.1, cover=1., form=None, edge=.0, lost=.8):
        """P: điểm (x, y) px; w: nửa bề ngang px; col: một màu hoặc [đầu, cuối]; sharp: mép sắc ở phía nào (±1), 0: hai mép mềm, 2: hai mép sắc;
        lost: mép kia mất dần trên bao nhiêu nửa bề ngang; tone: chênh tông giữa mép sắc và mép mềm; cover: nét này góp bao nhiêu vào độ đặc của texture."""
        w = max(w, .7)
        L = spline(P, 8)[1]
        n, m = int(max(8, L * 1.7)), int(max(5, w * 2 * 1.7))
        Q, _ = spline(P, n)
        T = np.gradient(Q, axis=0)
        N = np.stack([-T[:, 1], T[:, 0]], 1) / np.maximum(np.hypot(T[:, 0], T[:, 1]), 1e-6)[:, None]
        t, d = np.linspace(0, 1, n)[:, None], np.linspace(-1, 1, m)[None]
        k = form(t) if form else np.clip(t / max(head, 1e-3), 0, 1) ** .6 * np.clip((1 - t) / max(tail, 1e-3), 0, 1) ** .7
        hw = w * np.clip(k, 0, None)
        X, Y = Q[:, :1] + N[:, :1] * d * hw, Q[:, 1:] + N[:, 1:] * d * hw
        b = cv2.resize(g.normal(0, 1, (max(3, int(L / (w * 5 + 30)) + 3), max(4, min(13, int(w * .3) + 4)))).astype(np.float32), (m, n), interpolation=cv2.INTER_CUBIC)
        q = d * (sharp if abs(sharp) == 1 else 1)
        e = np.clip(1.6 / np.maximum(hw, .5), .03, .9)
        A = (soft(q, -1, -1 + e) if sharp == 2 else soft(q, -1, -1 + lost)) * (1 - soft(q, 1 - e, 1.) if sharp else 1 - soft(q, 1 - lost, 1.))
        A = A * np.clip(.82 + hair * .5 * b, .05, 1.2) * (1 - soft(t, 1 - dry, 1) * soft(-b, -.8, .8)) * soft(t + .07 * b, 0, max(.05, head * 1.6)) * (hw > .15)
        c = np.asarray(col, np.float32)
        c = c[None, None] * np.ones((n, m, 1), np.float32) if c.ndim == 1 else (c[0] + (c[1] - c[0]) * t[..., None]).repeat(m, 1)
        lift = (tone * (soft(q, -.2, .95) - .45) + hair * .16 * b + edge * np.exp(-((q - .86) / .12) ** 2) * bool(sharp))[..., None]
        c = np.where(lift > 0, c + (1 - c) * np.clip(lift, 0, 1), c * (1 + np.clip(lift, -.8, 0)))
        self._splat(X, Y, np.clip(A, 0, 1) * op, c, cover)

    def _splat(self, X, Y, A, c, cover):
        xi, yi = np.round(X).astype(int), np.round(Y).astype(int)
        x0, y0 = xi.min() - 1, max(0, yi.min() - 1)
        w, h = xi.max() - x0 + 2, min(self.H, yi.max() + 2) - y0
        ok = (yi >= y0) & (yi < y0 + h)
        if h <= 0 or not ok.any():
            return
        i = ((yi - y0) * w + (xi - x0))[ok]
        z = lambda v: cv2.GaussianBlur(np.bincount(i, v, w * h).reshape(h, w).astype(np.float32), (3, 3), .6)
        s = z(np.ones(len(i)))
        al = z(A[ok]) / np.maximum(s, 1.)
        cs = np.stack([z(c[..., j][ok] * A[ok]) for j in range(3)], -1) / np.maximum(z(A[ok]), 1e-5)[..., None]
        cols = np.arange(x0, x0 + w)
        if self.wrap:
            if w > self.W:                                                 # nét dài hơn texture: gập lại từng khúc
                for a in range(0, w, self.W):
                    self._over(y0, h, cols[a:a + self.W] % self.W, al[:, a:a + self.W], cs[:, a:a + self.W], cover)
                return
            cols = cols % self.W
        else:
            v = (cols >= 0) & (cols < self.W)
            cols, al, cs = cols[v], al[:, v], cs[:, v]
        self._over(y0, h, cols, al, cs, cover)

    def _over(self, y0, h, cols, al, cs, cover):
        r = np.ix_(np.arange(y0, y0 + h), cols)
        self.rgb[r] += (cs - self.rgb[r]) * al[..., None]
        self.a[r] += (1 - self.a[r]) * al * cover

    def styl(self, g, P, w, pal, op=.95, side=1, form=None, lo=1, hi=1., cover=1., flank=1.5, lost=.5):
        """Một nét stylized = ba mảng sạch lồng nhau: sườn tối rộng hơn và mất mép, thân một tông có mép sắc,
        mảng sáng nhỏ nằm lệch về phía mép sắc, chỉ phủ phần bụng nét. lo: bậc tông của sườn; hi: độ rõ của mảng sáng."""
        P, f = np.asarray(P, np.float64), form or anyswell(g)
        n = np.array([-(P[-1] - P[0])[1], (P[-1] - P[0])[0]]) / max(np.hypot(*(P[-1] - P[0])), 1e-6)
        if flank:
            self.lay(g, P - n * side * w * .35, w * flank, [pal[lo - 1], pal[lo]], op * .55, side, form=f, cover=cover * .7, lost=1.1)
        self.lay(g, P, w, [pal[lo + 1], pal[min(4, lo + 1 + int(g.random() < .5))]], op, side, form=f, cover=cover, lost=lost)
        if hi:
            Q, _ = spline(P, 40)
            a, b = sorted(g.uniform(0, .35, 2) * [1, 1])
            Q = Q[int(a * 40):int((1 - b) * 40)][::6]
            if len(Q) > 1:
                self.lay(g, Q + n * side * w * .38, w * .42, [pal[min(4, lo + 2)], pal[4]], op * hi, side, form=f, cover=cover, lost=.6)

    def web(self, g, A, B, C, w, col, op=.95):
        """Màng ở chỗ hai nét gặp nhau: tam giác cong lõm nối ba điểm, đọc ra như mực kéo dính."""
        A, B, C = (np.asarray(p, float) for p in (A, B, C))
        m = (A + B + C) / 3
        for a, b in ((A, B), (B, C), (C, A)):
            self.lay(g, [a, (a + b) / 2 * .45 + m * .55, b], w, col, op, 2, form=swell((0, .5), (.5, 1), (1, .5)))

    def shine(self, near=.006, far=.03, k=(.35, .3), knee=.72):
        """Nét sáng loang ra màu quanh nó, như cọ khí: mềm mà vẫn giữ nét sắc ở trên."""
        L = self.rgb @ np.float32([.3, .59, .11])
        m = (np.clip((L - knee) / (1 - knee), 0, 1) * self.a)[..., None] * self.rgb
        p = self.W // 4
        z = np.concatenate([m[:, -p:], m, m[:, :p]], 1) if self.wrap else m
        for s, w in zip((near, far), k):
            b = cv2.GaussianBlur(z, (0, 0), s * self.W)
            b = b[:, p:p + self.W] if self.wrap else b
            self.rgb = 1 - (1 - self.rgb) * (1 - np.clip(b * w * 1.6, 0, 1))
            self.a = 1 - (1 - self.a) * (1 - np.clip(b.max(2) * w, 0, 1))

    def hairs(self, g, n, y, w, l, op, lift=.45, bend=0., dark=.3, cover=.5):
        """Tầng nhỏ nhất, dùng ít: nét mảnh lấy màu ngay tại chỗ rồi sáng hoặc tối đi, nên không lạc màu."""
        for _ in range(n):
            x, yy, L = g.uniform(0, self.W), y(g), g.uniform(*l) * self.W
            s, c = g.uniform(-1, 1) * bend * self.H, self.at(x + L / 2, yy)
            c = c * (1 - g.uniform(.2, .5)) if g.random() < dark else c + (1 - c) * g.uniform(.4, 1) * lift
            self.lay(g, [(x, yy), (x + L * .5, yy + s), (x + L, yy + s * g.uniform(-.5, 2))], g.uniform(*w) * self.H, c, g.uniform(*op), 0, .1, .3, .25, .6, 0, cover)
