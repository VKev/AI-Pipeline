"""Đời của một mảnh: cùng một mảng (bọt, khói, lửa, mảnh vỡ) qua các khung liền nhau thì dời, xoay, giãn, mảnh đi, thủng, đứt, nhạt ra sao.

  python life.py scale INPUT_DIR                                   ảnh ref có bị phóng to không: một điểm ảnh gốc bằng mấy điểm ảnh của tệp
  python life.py read  INPUT_DIR anim.json [--part PS1,PS2]        đo mọi mảng của part rồi ghi vào evolve.measured, vẽ băng hình và cuộn hình chạy thử vào thư mục life/ cạnh anim.json
  python life.py read  INPUT_DIR anim.json --part PA1 --eye        chỉ xếp ảnh ref cạnh nhau: mảng trong hoặc lẫn màu nền thì đọc bằng mắt
  python life.py strip INPUT_DIR SO.png --piece S10,S12            băng hình một mảng: ref | phần của mảng | mất (đỏ), mới (lục), hướng trôi (mũi tên)

Mảng lấy từ bước BBox (một mã đi qua các ảnh), part lấy từ bước Part. Ảnh phải chụp liền nhau với camera đứng yên: nền là điểm giữa của mọi ảnh.

Đọc số thế nào
  same   sau khi dời, xoay, giãn cho khớp, phần hình nhỏ hơn nằm sẵn trong hình lớn hơn (mòn bớt vẫn tính là trùng). Từ 0,7: vẫn là hình cũ, đừng vẽ hình mới, hãy dời và cắt hình cũ
  bend   phần trùng thêm được nhờ uốn từng chỗ. Từ 0,08: cần vector trôi (motion vector), chỉ dời cả tấm thì sai
  area   diện tích còn lại so với khung trước, tính bằng độ phủ nên sợi mảnh hơn một điểm ảnh vẫn tính đúng
  thin   bề dày trung bình, điểm ảnh gốc, đo trên nét đã giải ngược độ nhòe. Dưới 1 là sợi mảnh hơn một điểm ảnh gốc
  bits, holes   số mảnh rời, số lỗ thủng
  peak   chỗ đặc nhất còn đặc bao nhiêu. Tụt mà diện tích giữ nguyên: đang nhạt đi. Tụt cùng diện tích: sợi đang mảnh dưới một điểm ảnh
Cần numpy, scipy, Pillow.
"""
import argparse, json, math, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_fill_holes, distance_transform_edt, gaussian_filter, grey_dilation, grey_opening, label, map_coordinates, maximum_filter
from scipy.signal import fftconvolve

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "vfx-pipeline-visualization" / "scripts"))


# ---------------------------------------------------------------- ảnh
def shrink(a, s):
    """thu nhỏ s lần bằng trung bình vùng, về đúng lưới điểm ảnh gốc"""
    h, w = round(a.shape[0] / s), round(a.shape[1] / s)
    if a.ndim == 2:
        return np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.BOX))
    return np.asarray([np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize((w, h), Image.BOX)) for k in range(a.shape[2])]).transpose(1, 2, 0)


def native(pics):
    """ảnh đã bị phóng to mấy lần. Thu nhỏ rồi phóng lại mà không mất gì thì phần chi tiết đó vốn không có"""
    g, S = [np.asarray(p, np.float32).mean(-1) for p in pics[:: max(1, len(pics) // 4)][:4]], (1.25, 1.5, 2, 2.5, 3, 3.5, 4, 5)
    e = []
    for s in S:
        v = []
        for a in g:
            h, w = a.shape
            v.append(np.abs(a - np.asarray(Image.fromarray(a).resize((round(w / s), round(h / s)), Image.BOX).resize((w, h), Image.LANCZOS))).mean())
        e.append(np.mean(v))
    drop = [s for s, x, y in zip(S[1:], e, e[1:]) if y < x]                          # ảnh thật thì thu càng nhỏ càng sai; ảnh phóng to thì sai số tụt xuống ở đúng cỡ gốc
    return max(drop) if drop else 1


def solid(shape, seed, w):
    """nhiễu gân đều bậc 0..1: chỗ nhiễu đổi dấu thành sợi, không thành đốm"""
    r, n = np.random.default_rng(seed), 0
    for k, a in ((1.5, .6), (.8, .4)):
        m = gaussian_filter(r.standard_normal(shape).astype(np.float32), w * k)
        n = n + a * (1 - np.minimum(np.abs(m) / m.std() * 1.25, 2))
    q = np.empty(n.size, np.float32)
    q[np.argsort(n, axis=None)] = np.linspace(0, 1, n.size)
    return q.reshape(shape)


def up(a, k):
    return map_coordinates(a, np.mgrid[0:a.shape[0] * k, 0:a.shape[1] * k].astype(np.float32) / k + (.5 / k - .5), order=1, mode="nearest")


def even(c):
    """chỗ rộng và đều thì gần 1, đám sợi lổn nhổn thì 0: (độ đều, độ phủ của chỗ rộng)"""
    a, b = grey_opening(c, 4), maximum_filter(gaussian_filter(c, .5), 3)
    return np.clip((gaussian_filter(a, 1.2) / (gaussian_filter(b, 1.2) + 1e-3) - .6) / .18, 0, 1), gaussian_filter(grey_dilation(a, 4), 1.)


def faint(c):
    """1 ở vệt mờ: cả vùng rộng không chỗ nào trắng hẳn. Vân lổn nhổn trong đó là nhiễu nén, không phải sợi"""
    s, top = gaussian_filter(c, 1.6), gaussian_filter(maximum_filter(gaussian_filter(c, .5), 7), 2)
    return np.clip((.72 - top) / .14, 0, 1) * np.clip((s - .12) / .1, 0, 1)


def sheer(c):
    """màng trong: chỗ rộng từ bốn điểm ảnh gốc, độ phủ lưng chừng mà lại đều. Lưng chừng nhưng lổn nhổn là đám sợi: trả 1 để giải ra sợi"""
    k, P = even(c)
    k = k * np.clip((P - .2) / .2, 0, 1)
    film = 1 - k * k * (3 - 2 * k) * (1 - P / .84)
    m = faint(c)
    return np.clip(film * (1 - m) + np.minimum(film, 1.15 * gaussian_filter(c, 1.6)) * m, .25, 1).astype(np.float32)


def sharp(c, k=6, seed=1, start=None, steps=46, blur=.62, amount=.55, veil=0.):
    """Giải ngược độ nhòe: tìm hình sắc nét, lưới mịn hơn k lần, mà khi làm nhòe lại thì đúng bằng độ phủ c đo trên ref.
    Ref chỉ cho biết điểm ảnh này phủ 40%. Cắt ngưỡng thì hoặc mất, hoặc thành mảng béo. Ở đây nó thành sợi mảnh có đúng 40% diện tích.
    start: trường của khung trước đã trôi tới đây, để sợi giữ nguyên chỗ thay vì sôi lên mỗi khung. veil: sợi dưới một điểm ảnh gốc trong bớt bao nhiêu (0–1), diện tích bù lại cho đủ độ phủ. Trả (hình mịn, trường, sai số, độ đặc của màng ở lưới gốc)"""
    h, w = c.shape
    s = gaussian_filter(c, .7)
    k_, P = even(c)
    wide = k_ * np.clip((P - .4) / .2, 0, 1)
    c = c * (1 - wide) + np.clip((s - .1) / .75, 0, 1) * wide                               # lòng mảng rộng: vân ô vuông của ảnh nén không phải lỗ
    m = faint(c)
    c = c * (1 - m) + gaussian_filter(c, 1.6) * m
    film = sheer(c) * (1 - veil * np.clip(1 - 1.2 * s, 0, 1) * (1 - m))
    c = np.clip(c / film, 0, 1)
    C = gaussian_filter(up(c, k), k * .3)
    p = (C - .42) * 2 + (solid(C.shape, seed, k * .55) - .5) * amount * up(1 - .85 * np.clip((P - .3) / .3, 0, 1), k) * np.clip(C * 4, 0, 1) * 2 - (C < .05) * 2
    if start is not None:
        p = np.where(C > .05, .45 * p + .55 * np.clip(start, -1, 1), p)
    down = lambda u: gaussian_filter(u, blur * k).reshape(h, k, w, k).mean((1, 3))
    for i in range(steps):
        u = 1 / (1 + np.exp(-np.clip(p * (3 + 6 * i / steps), -30, 30)))
        p = np.clip(gaussian_filter(p + gaussian_filter(np.repeat(np.repeat(c - down(u), k, 0), k, 1), k * .3) * 1.5, .55), -1.2, 1.2)
    u = 1 / (1 + np.exp(-np.clip(p * 9, -30, 30)))
    return u, p, float(np.abs(c - down(u)).sum() / max(c.sum(), 1e-6)), film


def flow(a, b, far=3, win=2.2, start=(0, 0), most=7):
    """trường trôi từ ảnh a sang ảnh b (điểm ảnh): Lucas–Kanade cửa sổ mềm, từ thô tới mịn. Chỗ không có gì thì theo hàng xóm"""
    h, w = a.shape
    S = np.array(start, np.float32)[:, None, None]
    F = np.zeros((2, h, w), np.float32) + S
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    for s in (far, far / 2, far / 4):
        A, B = gaussian_filter(a, max(s, .5)), gaussian_filter(b, max(s, .5))
        for _ in range(5):
            W = map_coordinates(B, [Y + F[1], X + F[0]], order=1, mode="nearest")
            gy, gx = np.gradient((A + W) / 2)
            d = A - W
            g = lambda z: gaussian_filter(z, win + s)
            xx, yy, xy, xt, yt = g(gx * gx), g(gy * gy), g(gx * gy), g(gx * d), g(gy * d)
            e = .02 * (xx + yy).max() + 1e-7
            D = (xx + e) * (yy + e) - xy * xy
            F += np.stack([((yy + e) * xt - xy * yt) / D, ((xx + e) * yt - xy * xt) / D])
        m = gaussian_filter(np.maximum(a, W), 1.5) + 1e-3                                # làm mượt có trọng số: chỗ trống mượn của chỗ có hình
        F = np.stack([gaussian_filter(q * m, win) / gaussian_filter(m, win) for q in F])
        F = S + (F - S) * np.minimum(1, most / (np.hypot(*(F - S)) + 1e-6))
    return F


def warp(a, F, back=1.):
    """ảnh a trôi theo F (đi ngược để lấy mẫu)"""
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    return map_coordinates(a, [Y - back * F[1], X - back * F[0]], order=1, mode="constant")


def rigid(a, F):
    """phép dời, xoay, giãn gần nhất với trường trôi, tính trên chỗ có hình: (ma trận 2×3, trường của nó)"""
    y, x = np.nonzero(a > .2)
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    if len(x) < 6:
        m = np.array([[F[0].mean(), 0, 0], [F[1].mean(), 0, 0]])
    else:
        w = np.sqrt(a[y, x])[:, None]
        cx, cy = x.mean(), y.mean()
        M = np.stack([np.ones(len(x)), x - cx, y - cy], 1)
        R = np.diag([1e-3, .04 * len(x), .04 * len(x)])                                  # mảng nhỏ thì đừng tin độ giãn
        m = np.linalg.solve((M * w * w).T @ M + R, (M * w * w).T @ np.stack([F[0][y, x], F[1][y, x]], 1)).T
        m = np.array([[m[0, 0] - m[0, 1] * cx - m[0, 2] * cy, m[0, 1], m[0, 2]], [m[1, 0] - m[1, 1] * cx - m[1, 2] * cy, m[1, 1], m[1, 2]]])
    return m, np.stack([m[0, 0] + m[0, 1] * X + m[0, 2] * Y, m[1, 0] + m[1, 1] * X + m[1, 2] * Y])


def settle(P, I):
    """khớp nền vào khung này: camera rung hay lướt nửa điểm ảnh là mép đá, mép cỏ hiện thành sợi giả"""
    h, w = P.shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    y, x, b = (Y - h / 2) / h, (X - w / 2) / h, gaussian_filter(I.mean(-1), .7)
    a, q = gaussian_filter(P.mean(-1), .7), np.zeros(6)
    at = lambda q: (Y + q[3] + q[4] * x + q[5] * y, X + q[0] + q[1] * x + q[2] * y)
    for _ in range(8):
        m = map_coordinates(a, at(q), order=1, mode="nearest")
        gy, gx = np.gradient(m)
        d = b - m
        k = 1 / (1 + (d / 9) ** 2) ** 2                                                    # chỗ có hiệu ứng, có nhân vật thì khác hẳn: không tính
        J = np.stack([gx, gx * x, gx * y, gy, gy * x, gy * y], -1).reshape(-1, 6)
        W = (J * k.reshape(-1, 1))
        q = q + np.linalg.solve(W.T @ J + np.eye(6) * 1e-3, W.T @ d.ravel())
    return np.stack([map_coordinates(P[..., c], at(q), order=1, mode="nearest") for c in range(3)], -1)


# ---------------------------------------------------------------- một mảng qua các khung
def plates_of(folder):
    """[(ảnh đầu, nền)] của từng góc máy, đọc từ biến môi trường VFX_PLATES="0:a.png,22:b.png". Không có thì một nền chung"""
    import os
    v = os.environ.get("VFX_PLATES")
    return [(int(x.split(":", 1)[0]), np.asarray(Image.open(x.split(":", 1)[1]).convert("RGB"), np.float32)) for x in v.split(",")] if v else []


class Plates:
    """nền đã khớp của từng ảnh, chỉ tính khi cần"""
    def __init__(self, R):
        self.R, self.done = R, {}

    def __getitem__(self, i):
        if i not in self.done:
            R = self.R
            base = next((p for k, p in reversed(R.shot) if i >= k), R.base)
            self.done[i] = settle(base, R.im[i])
        return self.done[i]


class Reel:
    """ảnh ref ở độ phân giải gốc, và nền"""
    def __init__(self, folder, files):
        big = [np.asarray(Image.open(Path(folder) / f).convert("RGB")) for f in files]
        self.s = native(big)
        self.im = [shrink(a.astype(np.float32), self.s) if self.s > 1 else a.astype(np.float32) for a in big]
        shots = plates_of(folder)                                          # video nhiều góc máy: mỗi góc một nền sạch riêng
        self.shot = shots
        self.base = (shots[0][1] if shots else np.median(np.stack(self.im), 0)) if len(big) >= 5 else None
        self.plate = Plates(self) if self.base is not None else [None] * len(big)


def matte(I, P, F):
    """độ phủ của chất màu F trên nền P: kênh nào cũng phải ngả về F bằng nhau, nên dải lam, da, áo không lọt vào. Trừ quầng loang mượt"""
    G = F - P
    k = np.where(np.abs(G) > 36, (I - P) / np.where(np.abs(G) > 36, G, 1), 9)
    c = np.clip(np.where(k.min(-1) > 8, 0, k.min(-1)), 0, 1.1) / .94
    haze = np.minimum(gaussian_filter(grey_opening(c, 9), 2), .5)
    return np.clip(((c - haze) / (1 - haze) - .10) / .88, 0, 1).astype(np.float32)


def cuts(R, boxes, colour=None):
    """độ phủ của mảng ở từng ảnh, trong ô đặt quanh hộp. colour: màu của mảng, không có thì đọc từ chỗ sáng khác nền nhất"""
    at = [i for i, b in enumerate(boxes) if b]
    B = {i: np.array(boxes[i][:4], float) / R.s for i in at}
    w, h = (int(math.ceil(max(b[k] for b in B.values()))) + 14 for k in (2, 3))
    H, W = R.im[0].shape[:2]
    raw = {}
    for i in at:
        x, y = int(round(B[i][0] + B[i][2] / 2 - w / 2)), int(round(B[i][1] + B[i][3] / 2 - h / 2))
        ys, xs = np.clip(np.arange(y, y + h), 0, H - 1), np.clip(np.arange(x, x + w), 0, W - 1)
        I = R.im[i][ys][:, xs]
        Y, X = np.mgrid[y:y + h, x:x + w] + .5
        d = np.maximum.reduce([B[i][0] - X, X - B[i][0] - B[i][2], B[i][1] - Y, Y - B[i][1] - B[i][3]])
        P = R.plate[i][ys][:, xs] if R.base is not None else np.broadcast_to(np.median(I[d > 1], 0), I.shape)
        raw[i] = (I, P, d, (x, y))
    if colour is None:
        d = np.concatenate([np.concatenate([I, (np.abs(I - P).sum(-1) * (k < 0) * (I.min(-1) + 40))[..., None]], -1).reshape(-1, 4) for I, P, k, _ in raw.values()])
        colour = np.median(d[d[:, 3] >= np.percentile(d[:, 3], 98.8), :3], 0) + 3
    out = []
    for i in at:
        I, P, d, o = raw[i]
        c = matte(I, P, np.asarray(colour, np.float32))
        g, n = label(c > .22, np.ones((3, 3)))                                           # vật thò hẳn ra ngoài hộp là vật khác (dải nước, tay áo)
        for j in range(1, n + 1):
            if c[(g == j) & (d < 1)].sum() < .55 * c[g == j].sum() or c[g == j].sum() < .9:            # vụn dưới một điểm ảnh là nhiễu nén
                c[g == j] = 0
        near = gaussian_filter((c > .22).astype(np.float32), 1.1) > .06                  # chỗ mờ chỉ giữ khi dính vào mảng thật
        out.append(dict(i=i, at=o, c=c * near * np.clip(2 - d, 0, 1), I=I))
    return out, colour


def nudge(a, b, far=14):
    """dời nguyên cả tấm bao nhiêu thì trùng nhất, để trường trôi chỉ còn phải lo phần uốn"""
    A, B = gaussian_filter(a, .8), gaussian_filter(b, .8)
    v = fftconvolve(B, A[::-1, ::-1], "same")
    y, x = np.mgrid[0:v.shape[0], 0:v.shape[1]]
    y, x = y - v.shape[0] // 2, x - v.shape[1] // 2
    v = v / max((A * A).sum(), 1e-6) - .012 * np.hypot(x, y) - (np.hypot(x, y) > far) * 9
    j = np.unravel_index(v.argmax(), v.shape)
    return float(x[j]), float(y[j])


def tally(m, least):
    g, n = label(m, np.ones((3, 3)))
    return int((np.bincount(g.ravel())[1:] >= least).sum()) if n else 0


def shape(c, seed, start=None):
    """số đo của một khung: diện tích, bề dày thật, số mảnh, số lỗ, độ đặc, trục dài"""
    u, p, err, film = sharp(c, 4, seed, start, 30)
    area = float(c.sum())
    gy, gx = np.gradient(gaussian_filter(u, .6))
    rim = float(np.hypot(gx, gy).sum()) / 4
    big = up(c, 3) > .33
    y, x = np.nonzero(c > .25)
    long, wide, ang = 0., 0., 0.
    if len(x) > 3:
        Q = np.stack([x, y], 1).astype(float)
        e, v = np.linalg.eigh(np.cov((Q - Q.mean(0)).T) + 1e-6 * np.eye(2))
        s = (Q - Q.mean(0)) @ v[:, ::-1]
        long, wide = (float(np.ptp(s[:, k]) + 1) for k in (0, 1))
        ang = math.degrees(math.atan2(-v[1, 1], v[0, 1])) % 180
    hold = binary_fill_holes(big) & ~big
    return dict(area=area, thin=2 * float(u.sum()) / 16 / max(rim, 1e-6), bits=tally(big, 7), holes=tally(hold, 5), peak=float(np.percentile(c[c > .2], 92)) if (c > .2).any() else 0., long=long, wide=wide, ang=ang, err=err), u, up(film, 4), p


def follow(R, boxes, seed=1, colour=None):
    """đo cả đời một mảng: shape từng khung và phép đổi giữa hai khung liền nhau"""
    Q, colour = cuts(R, boxes, colour)
    S, steps, prev = [], [], None
    for a in Q:
        start = None
        if prev is not None and a["i"] == prev["i"] + 1:
            F = flow(prev["c"], a["c"], start=nudge(prev["c"], a["c"]))
            m, G = rigid(prev["c"], F)
            soft = lambda z: gaussian_filter(z, .9)                                           # sợi mảnh lệch nửa điểm ảnh vẫn là một sợi
            hit = lambda z: float(np.minimum(soft(z), soft(a["c"])).sum() / max(min(z.sum(), a["c"].sum()), 1e-6))   # chia cho hình nhỏ hơn: mòn bớt hay mọc thêm vẫn là hình cũ
            r, f = warp(prev["c"], G), warp(prev["c"], F)
            lost, new = np.clip(r - a["c"], 0, 1), np.clip(a["c"] - r, 0, 1)
            k = 4
            Fk = np.stack([up(F[0], k), up(F[1], k)]) * k
            start = warp(prev["p"], Fk)
            E = m[:, 1:] + np.eye(2)
            U, sv, Vt = np.linalg.svd(E)
            T = U @ Vt
            solid_ = prev["c"] > .3
            deep = distance_transform_edt(solid_)
            rim = float(lost[deep <= 1.01].sum() / max(lost.sum(), 1e-6))
            yy, xx = np.mgrid[0:a["c"].shape[0], 0:a["c"].shape[1]]
            t = math.radians(prev["m"]["ang"])
            axis = (xx - xx.mean()) * math.cos(t) - (yy - yy.mean()) * math.sin(t)
            span = np.percentile(np.abs(axis[solid_]), 95) if solid_.any() else 1
            c0, c1 = prev["c"].shape[1] / 2, prev["c"].shape[0] / 2
            steps.append(dict(prev=prev, now=a, F=F, r=r, lost=lost, new=new, n=dict(
                move=[round(float(a["at"][0] - prev["at"][0] + m[0] @ [1, c0, c1]), 1), round(float(a["at"][1] - prev["at"][1] + m[1] @ [1, c0, c1]), 1)],
                turn=round(math.degrees(math.atan2(T[0, 1], T[0, 0])), 0), pull=[round(float(sv[0]), 2), round(float(sv[1]), 2)],
                same=round(hit(r), 2), bend=round(hit(f) - hit(r), 2), lost=round(float(lost.sum() / max(r.sum(), 1e-6)), 2), new=round(float(new.sum() / max(a["c"].sum(), 1e-6)), 2),
                rim=round(rim, 2), ends=round(float(lost[np.abs(axis) > .55 * span].sum() / max(lost.sum(), 1e-6)), 2))))
        a["m"], a["v"], a["film"], a["p"] = shape(a["c"], seed, start)
        a["u"] = a["v"] * a["film"]
        if steps and steps[-1]["now"] is a:
            x, y, n = steps[-1]["prev"]["m"], a["m"], steps[-1]["n"]
            n.update(area=round(min(y["area"] / max(x["area"], 1.5), 20), 2), thin=round(y["thin"] / max(x["thin"], 1e-6), 2), peak=round(y["peak"] / max(x["peak"], 1e-6), 2))
            n["say"] = say(n, x, y)
        prev = a
    return Q, steps, colour


def say(n, x, y):
    """một câu cho mỗi bước đổi. Số nào cũng từ phép đo, không đoán"""
    out, d = [], math.hypot(*n["move"])
    if x["area"] < 1.5 or y["area"] < 1.5:                                                  # dưới một điểm ảnh rưỡi thì không còn hình để so
        return "chưa thấy hình" if x["area"] < 1.5 and y["area"] < 1.5 else "hiện ra" if x["area"] < 1.5 else "mất hẳn"
    out.append(f"dời {d:.0f} px" if d >= 1 else "đứng chỗ")
    if abs(n["turn"]) >= 6 and x["long"] > 5:
        out.append(f"xoay {abs(n['turn']):.0f}°")
    if n["pull"][0] > 1.12:
        out.append(f"giãn {n['pull'][0]:.2f}×")
    out.append("vẫn hình cũ" if n["same"] + n["bend"] >= .7 else "hình đổi nhiều" if n["same"] + n["bend"] >= .5 else "thành hình khác")
    if n["bend"] >= .08:
        out.append("uốn từng chỗ")
    if n["area"] > 1.15:
        out.append(f"còn tóe ra, to gấp {n['area']:.1f}")
    elif n["area"] < .85:
        how = []
        if y["holes"] > x["holes"]:
            how.append(f"thủng thêm {y['holes'] - x['holes']} lỗ")
        if y["bits"] > x["bits"]:
            how.append(f"đứt thành {y['bits']} mảnh")
        if n["rim"] > .72:
            how.append("mòn từ mép")
        elif n["rim"] < .5:
            how.append("mất từ trong lòng")
        if n["ends"] > .6:
            how.append("hai đầu rút trước")
        if n["peak"] < .8:
            how.append("nhạt đi")
        out.append(f"còn {100 * n['area']:.0f}% diện tích" + (": " + ", ".join(how) if how else ""))
    elif y["bits"] > x["bits"]:
        out.append(f"đứt thành {y['bits']} mảnh")
    return ", ".join(out)


def strip(Q, steps, H=150):
    """ba hàng: ref, phần của mảng đã tách, đổi gì so với khung trước"""
    h, w = Q[0]["c"].shape
    k = max(2, min(12, round(H / h), round(320 / w)))
    W, T = w * k, 18
    O = Image.new("RGB", (len(Q) * (W + 6) - 6, 3 * (h * k + 4) + T), (16, 16, 16))
    g = ImageDraw.Draw(O)
    try:
        g.font = ImageFont.truetype("arial.ttf", 13)
    except OSError:
        pass
    big = lambda a: Image.fromarray(np.uint8(np.clip(a, 0, 255))).resize((W, h * k), Image.BICUBIC)
    by = {id(s["now"]): s for s in steps}
    for n, q in enumerate(Q):
        x = n * (W + 6)
        g.text((x + 3, 1), f"ảnh {q['i'] + 1}" if getattr(g, "font", None) else str(q["i"] + 1), fill=(240, 240, 240))
        O.paste(big(q["I"]), (x, T))
        u = np.asarray(Image.fromarray(np.uint8(np.clip(q["u"], 0, 1) * 255)).resize((W, h * k), Image.BICUBIC), np.float32)
        O.paste(Image.fromarray(np.uint8(np.repeat(22 + u[..., None] * .9, 3, -1))), (x, T + h * k + 4))
        s = by.get(id(q))
        y0 = T + 2 * (h * k + 4)
        if not s:
            g.text((x + 6, y0 + h * k / 2 - 6), "mới hiện" if n == 0 else "mất một khung", fill=(150, 150, 150))
            continue
        keep = np.minimum(s["r"], q["c"])[..., None]
        O.paste(big(20 + keep * [150, 150, 150] + s["lost"][..., None] * [225, 62, 40] + s["new"][..., None] * [40, 200, 90]), (x, y0))
        gap = max(4, round(26 / k))
        for yy in range(gap // 2, h, gap):
            for xx in range(gap // 2, w, gap):
                if s["prev"]["c"][yy, xx] < .22:
                    continue
                dx, dy = (float(v) for v in s["F"][:, yy, xx])
                if math.hypot(dx, dy) * k < 3:
                    continue
                a, b = (x + (xx + .5) * k, y0 + (yy + .5) * k), (x + (xx + .5 + dx) * k, y0 + (yy + .5 + dy) * k)
                g.line([a, b], fill=(255, 224, 90), width=2)
                g.ellipse([b[0] - 2, b[1] - 2, b[0] + 2, b[1] + 2], fill=(255, 224, 90))
    return O


def reel(Q, steps, reach=.10, drift=.25):
    """cuộn hình của một mảng cho trang chạy thử, mỗi khung ref một ô xếp ngang. A: khoảng cách tới mép. R: độ đặc của màng. G, B: chỗ này trôi đi đâu ở ô sau (phần của ô, B hướng lên)"""
    h, w = Q[0]["c"].shape
    k = 4
    H, by, C = h * k, {id(s["prev"]): s for s in steps}, []
    b8 = lambda v: np.uint8(np.clip(v, 0, 1) * 255 + .5)
    for q in Q:
        m = q["v"] > .5
        e = (np.where(m, distance_transform_edt(m), -distance_transform_edt(~m)) / H).astype(np.float32) if m.any() else np.full(m.shape, -reach, np.float32)
        s = by.get(id(q))
        g = [up(s["F"][0] / w, k), up(-s["F"][1] / h, k)] if s else [np.zeros(m.shape, np.float32)] * 2
        C.append(np.dstack([b8(q["film"]), b8(.5 + .5 * g[0] / drift), b8(.5 + .5 * g[1] / drift), np.maximum(1, b8(.5 + .5 * e / reach))]))
    return Image.fromarray(np.hstack(C), "RGBA")


def film(R, boxes, most=9, W=300, H=230):
    """chỉ xếp ảnh ref của một mảng, cùng một khung cắt: dùng khi mảng trong, lẫn màu nền, máy tách không nổi"""
    at = [i for i, x in enumerate(boxes) if x]
    if len(at) > most:
        at = [at[round(k * (len(at) - 1) / (most - 1))] for k in range(most)]
    B = np.array([boxes[i][:4] for i in at], float)
    big = np.array([B[:, 0].min(), B[:, 1].min(), (B[:, 0] + B[:, 2]).max(), (B[:, 1] + B[:, 3]).max()]) / R.s
    m = .12 * max(big[2] - big[0], big[3] - big[1])
    h, w = R.im[0].shape[:2]
    x0, y0, x1, y1 = (int(v) for v in (max(0, big[0] - m), max(0, big[1] - m), min(w, big[2] + m), min(h, big[3] + m)))
    k = min(W / (x1 - x0), H / (y1 - y0))
    z = (max(1, round((x1 - x0) * k)), max(1, round((y1 - y0) * k)))
    O = Image.new("RGB", (len(at) * (z[0] + 6) - 6, z[1] + 18), (16, 16, 16))
    g = ImageDraw.Draw(O)
    try:
        g.font = ImageFont.truetype("arial.ttf", 13)
    except OSError:
        pass
    for n, i in enumerate(at):
        g.text((n * (z[0] + 6) + 3, 1), f"ảnh {i + 1}" if getattr(g, "font", None) else str(i + 1), fill=(240, 240, 240))
        O.paste(Image.fromarray(np.uint8(np.clip(R.im[i][y0:y1, x0:x1], 0, 255))).resize(z, Image.BICUBIC), (n * (z[0] + 6), 18))
    return O, at


def sums(all_, fps):
    """gộp mọi mảng của một part: sống mấy khung, tỉ lệ giữ hình, mất kiểu gì ở đoạn đầu, giữa, cuối đời"""
    med = lambda v: round(float(np.median(v)), 2) if len(v) else None
    st = [(k / max(len(s), 1), n) for Q, s, _ in all_ for k, n in enumerate(x["n"] for x in s)]
    live = [len(Q) for Q, _, _ in all_]
    out = dict(pieces=len(all_), frames=[int(np.min(live)), int(np.median(live)), int(np.max(live))], thin=med([q["m"]["thin"] for Q, _, _ in all_ for q in Q]), steps=len(st))
    if not st:
        return out
    N = [n for _, n in st]
    back = sum(a["n"]["say"] == "mất hẳn" and any(z["m"]["area"] >= 1.5 for z in Q[Q.index(a["now"]) + 1:]) for Q, s, _ in all_ for a in s)
    out["blink"] = round(back / len(N), 2)                                              # mất rồi hiện lại: màu của mảng lẫn với nền, số đo không dùng được
    N = [n for n in N if n["say"] not in ("hiện ra", "mất hẳn", "chưa thấy hình")] or N
    out.update(same=med([n["same"] for n in N]), bend=med([n["bend"] for n in N]), move=med([math.hypot(*n["move"]) for n in N]), area=med([n["area"] for n in N]),
               kept=round(float(np.mean([n["same"] + n["bend"] >= .7 for n in N])), 2), torn=round(float(np.mean(["đứt thành" in n["say"] or "thủng" in n["say"] for n in N])), 2),
               rim=med([n["rim"] for n in N if n["area"] < .85]), fade=round(float(np.mean([n["peak"] < .8 for n in N])), 2), grow=round(float(np.mean([n["area"] > 1.15 for n in N])), 2))
    first = [Q[min(range(len(Q)), key=lambda k: -Q[k]["m"]["area"])]["i"] - Q[0]["i"] for Q, _, _ in all_]
    out["peakAt"] = med(first)                                                          # to nhất ở khung thứ mấy kể từ lúc hiện
    out["fps"] = fps
    need = []
    need.append("warp" if out["kept"] >= .4 or out["bend"] >= .06 else "split")          # đổi hẳn mỗi khung: thường là hai lớp dính nhau, tách tiếp trước khi nghĩ tới vẽ theo khung
    if out["torn"] >= .25 or (out["rim"] or 1) < .72:
        need.append("dissolve")
    if out["fade"] >= .4:
        need.append("fade")
    out["need"] = need
    return out


# ---------------------------------------------------------------- lệnh
def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("scale", "read", "strip")), ap.add_argument("folder"), ap.add_argument("file", nargs="?", type=Path)
    ap.add_argument("--part"), ap.add_argument("--piece"), ap.add_argument("--fps", type=float, default=0), ap.add_argument("--eye", action="store_true", help="không đo, chỉ xếp ảnh ref để đọc bằng mắt: thân nước trong, khói mờ, vật lẫn màu nền"), ap.add_argument("--show", type=int, default=3, help="mỗi part in băng hình của mấy mảng")
    a = ap.parse_args()
    from book import Book
    b = Book(a.folder)
    box = b.need("bbox")
    R = Reel(a.folder, box["files"])
    print(f"Một điểm ảnh gốc = {R.s:g} điểm ảnh của tệp" + (f". Ảnh thật chỉ {R.im[0].shape[1]}×{R.im[0].shape[0]}: nét mảnh hơn một điểm ảnh gốc hiện thành vệt mờ, đừng đọc nó là mảng béo" if R.s > 1 else ""))
    if a.cmd == "scale":
        return
    T = {t["id"]: t for t in box["tracks"]}
    if a.cmd == "strip":
        rows = []
        for i in a.piece.split(","):
            Q, st, _ = follow(R, T[i]["boxes"], colour=None)
            rows.append(strip(Q, st))
            print(i, *(f"\n  {s['prev']['i'] + 1}→{s['now']['i'] + 1}: {s['n']['say']}" for s in st))
        O = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 8 for r in rows)))
        y = 0
        for r in rows:
            O.paste(r, (0, y))
            y += r.height + 8
        O.save(a.file)
        return print(a.file, O.size)
    P = {q["id"]: q for q in b.need("parts")["parts"]}
    plan = json.loads(a.file.read_text(encoding="utf-8-sig"))
    K = (b.space() or {}).get("clock")
    fps = a.fps or ((K[-1][0] - K[0][0]) / ((K[-1][1] - K[0][1]) or 1) if isinstance(K, list) else 0) or 25
    want = a.part.split(",") if a.part else [q["id"] for q in plan["parts"] if q.get("evolve") is not None]
    if not want:
        sys.exit("Chưa part nào có evolve. Chỉ part bằng --part, hoặc thêm \"evolve\": {} vào part có hình tự đổi trong lúc sống")
    for q in plan["parts"]:
        if q["id"] not in want:
            continue
        mine = [i for i, _ in P[q["id"]]["members"] if i in T and sum(x is not None for x in T[i]["boxes"])]
        if a.eye:
            e = q["evolve"] = q.get("evolve") or {}
            for k in ("measured", "pieces", "moves"):
                e.pop(k, None)
            d = a.file.parent / "life"
            d.mkdir(exist_ok=True)
            e["strips"] = []
            for i in sorted(mine, key=lambda i: -sum(z[2] * z[3] for z in T[i]["boxes"] if z))[:a.show]:
                O, at = film(R, T[i]["boxes"])
                O.save(d / f"{q['id']}-{i}.webp", quality=88)
                e["strips"].append({"piece": i, "name": T[i]["name"], "src": f"life/{q['id']}-{i}.webp", "frames": [z + 1 for z in at], "eye": True})
            print(f"{q['id']}: chỉ xếp ảnh ref của {', '.join(s['piece'] for s in e['strips'])}, không đo")
            continue
        done = {}
        for i in mine:
            x = max((z for z in T[i]["boxes"] if z), key=lambda z: z[2] * z[3])
            if max(x[2], x[3]) / R.s < 4:
                continue                                                                 # chấm dưới 4 điểm ảnh gốc: không đọc được hình
            done[i] = follow(R, T[i]["boxes"], len(done) + 1)
        if not done:
            print(f"{q['id']}: không mảng nào đủ to để đọc hình")
            continue
        e = q.setdefault("evolve", {}) or {}
        q["evolve"] = e
        e["measured"] = {**sums(list(done.values()), round(fps, 2)), "px": R.s, "colour": "#%02x%02x%02x" % tuple(int(v) for v in np.clip(np.median([c for _, _, c in done.values()], 0), 0, 255))}
        e["pieces"] = {i: [{"frame": z["i"] + 1, "area": round(z["m"]["area"], 1), "thin": round(z["m"]["thin"], 2), "bits": z["m"]["bits"], "holes": z["m"]["holes"]} for z in Q] for i, (Q, _, _) in done.items()}
        e["moves"] = {i: [{"from": s["prev"]["i"] + 1, "to": s["now"]["i"] + 1, **s["n"]} for s in st] for i, (_, st, _) in done.items() if st}
        top = sorted(done, key=lambda i: -sum(min(z["m"]["area"], 260) for z in done[i][0]))[:a.show]
        d = a.file.parent / "life"
        d.mkdir(exist_ok=True)
        e["strips"] = []
        for i in top:
            strip(done[i][0], done[i][1]).save(d / f"{q['id']}-{i}.webp", quality=88)
            reel(done[i][0], done[i][1]).save(d / f"{q['id']}-{i}-reel.png", optimize=True)
            e["strips"].append({"piece": i, "name": T[i]["name"], "src": f"life/{q['id']}-{i}.webp", "reel": f"life/{q['id']}-{i}-reel.png", "frames": [z["i"] + 1 for z in done[i][0]], "say": [[s["prev"]["i"] + 1, s["now"]["i"] + 1, s["n"]["say"]] for s in done[i][1]]})
        m = e["measured"]
        if m.get("blink", 0) > .04:
            print(f"\n{q['id']}: mảng mất rồi hiện lại ở {100 * m['blink']:.0f}% số bước, màu của nó lẫn với nền. Số đo dưới đây KHÔNG dùng được: đọc bằng mắt trên hàng ảnh ref của băng hình, rồi xóa measured, pieces, moves")
        print(f"\n{q['id']} {P[q['id']]['name']}: {m['pieces']} mảng, sống {m['frames'][0]}–{m['frames'][2]} khung (giữa {m['frames'][1]}), bề dày giữa {m['thin']} điểm ảnh gốc")
        if m.get("steps"):
            print(f"  {100 * m['kept']:.0f}% bước vẫn là hình cũ (trùng {m['same']}, uốn thêm {m['bend']}), dời {m['move']} px một khung, còn {100 * m['area']:.0f}% diện tích sau mỗi khung, {100 * m['torn']:.0f}% bước có thủng hoặc đứt, {100 * m['fade']:.0f}% bước nhạt đi")
            print(f"  gợi ý: {', '.join(m['need'])}")
        for i in top:
            print(f"  {i}", *(f"\n    {x}→{y}: {z}" for x, y, z in next(s for s in e["strips"] if s["piece"] == i)["say"]))
    a.file.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nĐã ghi số đo vào {a.file}. Nhìn băng hình trong {a.file.parent / 'life'} rồi viết unit, texture, stages, build.")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 2)
    except ImportError:
        pass
    main()
