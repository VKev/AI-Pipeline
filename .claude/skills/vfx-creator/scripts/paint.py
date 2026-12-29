"""Vẽ texture riêng cho một effect: nét cọ méo lệch, mỗi ô một dáng, R là vị trí trên dải màu, A là độ phủ.

  python paint.py kinds                              # các loại hình có sẵn và tham số của từng loại
  python paint.py make EFFECT/tex/paint.json [id …]  # vẽ tex/<id>.png, ghi tex/index.csv, kèm tờ soát tex/check.png
  python paint.py check EFFECT/tex [id …]            # soát lại: chạm mép ô, lộ đường ghép, quá đều, ô trùng nhau, một tông phẳng
  python paint.py palette ref.png x,y,w,h [--back x,y,w,h] [--n 5]   # đo dải màu trong ref, in sẵn params.ramp

Texture ra luôn là xám. Loại nào vẽ bằng nhiều màu (bộ cọ brush.py, lift.py) thì được đổi sang xám lúc lưu, dải màu ghi vào
tex/ramps.json theo id texture; lớp dùng nó chỉ cần "ramp": "<id>". Hình có hai sắc khác nhau ở cùng độ sáng thì make báo tên.

tex/paint.json, đặt cạnh effect.json
  {"draw": "draw.py",                                 bỏ trống nếu không tự viết hình
   "textures": [
     {"id": "chg-strand", "kind": "strand", "comp": "CHG", "why": "dải hút của ref bện nhiều sợi", "seed": 3, "style": "braid"},
     {"id": "hit-spike",  "kind": "spike",  "comp": "HIT", "grid": [4,2], "cell": 256, "seed": 7, "bend": 0.12},
     {"id": "hit-body",   "file": "hit-body.png", "grid": [3,2], "frames": 6}      hình đồ nét bằng trace_puff.py, chỉ khai vào bảng
   ]}

tex/draw.py: hình tự viết khi các loại có sẵn không giống ref. Mỗi hàm vẽ MỘT ô vuông N px và trả (r, a) trong khoảng 0..1;
r là ảnh xám (N, N), hoặc ảnh màu (N, N, 3) khi muốn pha sắc bằng mắt lúc vẽ, make sẽ tự tách thành xám và dải màu
  from paint import *
  @kind("lưỡi băng có gân", foot=True, n=6)
  def icicle(g, i, N, bend=.1): ...                   g: ngẫu nhiên có hạt giống, i: số ô, foot: chân hình chạm đáy ô

Id trùng với kho của skill thì bản vẽ riêng thắng. Cần numpy, opencv-python, Pillow.
"""
import argparse, csv, importlib.util, inspect, itertools, json, math, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-texture" / "scripts"))
try:
    import grey as shades
except ImportError:
    sys.exit("Thiếu skill vfx-texture nằm cạnh vfx-creator: cách đổi màu sang xám nằm ở đó.")

TAU = 2 * math.pi
KINDS = {}


def kind(note, wrap="Clamp", foot=False, n=1, slot="main", even=False):
    """Khai một loại hình. wrap: Clamp, Repeat hoặc RepeatU; even: hình vốn đều (vòng, vân) nên không chấm độ đều."""
    def keep(f):
        KINDS[f.__name__] = dict(fn=f, note=note, wrap=wrap, foot=foot, n=n, slot=slot, even=even)
        return f
    return keep


# ---------------------------------------------------------------- cọ
def blur(a, s):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s) if s > 0 else a


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(P, n=160):
    """Đường cong đi qua mọi điểm, chia theo độ dài."""
    p = np.asarray(P, float)
    m = len(p)
    if m == 2:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    d = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-6) ** .5)]
    u = np.linspace(0, d[-1], n)
    i = np.clip(np.searchsorted(d, u, "right") - 1, 0, m - 2)
    t = ((u - d[i]) / (d[i + 1] - d[i]))[:, None]
    a, b, c, e = q[i], q[i + 1], q[i + 2], q[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t ** 2 + (3 * b - a - 3 * c + e) * t ** 3)


def wobble(g, n, k=5, amp=1.):
    """Độ run của tay dọc một nét."""
    x = np.linspace(0, 1, n)
    return amp * sum(g.uniform(-1, 1) / (j + 1) ** .7 * np.sin(TAU * (x * (j + 1) * g.uniform(.6, 1.4) + g.random())) for j in range(k)) / 1.6


def around(g, u, k=5, amp=1.):
    """Như wobble nhưng khép kín quanh vòng: u 0..1 là một vòng."""
    return amp * sum(g.uniform(-1, 1) / j ** .8 * np.cos(TAU * (j * u + g.random())) for j in range(1, k + 1))


def fill(shape, P):
    """Tô đặc một đa giác, mép khử răng cưa."""
    m = np.zeros(shape, np.float32)
    cv2.fillPoly(m, [np.round(np.asarray(P, float) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4)
    return m


def outline(g, x, y, R, rough=.2, squash=1., turn=0., n=80):
    """Đường bao của một múi: tròn méo, phình một bên."""
    u = np.linspace(0, 1, n, endpoint=False)
    r = R * (1 + around(g, u, 5, rough))
    X, Y = r * np.cos(TAU * u), r * np.sin(TAU * u) * squash
    c, s = math.cos(turn), math.sin(turn)
    return np.c_[x + X * c - Y * s, y + X * s + Y * c]


def stroke(c, P, w, v=1., g=None, rough=.15, n=160, shape=None):
    """Một nét cọ vào canvas c (lấy giá trị lớn hơn). Hai mép gợn khác nhau; shape(u) là bề rộng dọc nét, v là số hoặc (sáng ở gốc, sáng ở ngọn)."""
    p = curve(P, n)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    side = np.c_[-t[:, 1], t[:, 0]]
    u = np.linspace(0, 1, n)
    half = (np.sin(np.pi * u) ** .6 if shape is None else shape(u)) * w / 2
    a, b = (wobble(g, n, 6, rough), wobble(g, n, 6, rough)) if g is not None else (0, 0)
    m = fill(c.shape, np.vstack([p + side * (half * (1 + a))[:, None], (p - side * (half * (1 + b))[:, None])[::-1]]))
    if isinstance(v, (tuple, list)):
        tone, wide = np.zeros(c.shape, np.float32), max(2, int(np.max(half) * 2.6) + 2)
        for i in range(n - 1):
            k = v[0] + (v[1] - v[0]) * i / (n - 1)
            cv2.line(tone, tuple(int(q) for q in p[i]), tuple(int(q) for q in p[i + 1]), float(k), wide)
        m *= tone
    else:
        m *= v
    np.maximum(c, m, out=c)
    return p


def glow(c, near=3, far=12, k=(.5, .3), core=1.):
    """Nét phát sáng: giữ lõi, thêm hai vành sáng mềm."""
    return np.clip(c * core + blur(c, near) * k[0] + blur(c, far) * k[1], 0, 1)


def frame(h, w, m=.03, foot=False):
    """Mặt nạ kéo về 0 ở mép ô để ô bên không lem sang; foot giữ nguyên mép dưới."""
    y = np.minimum(np.arange(h) if foot else np.minimum(np.arange(h), np.arange(h)[::-1]), h * m) / (h * m)
    x = np.minimum(np.minimum(np.arange(w), np.arange(w)[::-1]), w * m) / (w * m)
    return (y[:, None] * x[None]).astype(np.float32)


def noise(h, w, cx, cy, g):
    """Nhiễu ghép liền hai chiều, trung bình 0, độ lệch 1; cx, cy là cỡ mảng theo px (kéo dài một chiều thì ra vệt)."""
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    f = np.exp(-2 * np.pi ** 2 * ((fx * cx) ** 2 + (fy * cy) ** 2))
    n = np.fft.ifft2(np.fft.fft2(g.normal(size=(h, w))) * f).real
    return ((n - n.mean()) / n.std()).astype(np.float32)


def bleed(r, a, s):
    """Kéo tông ra ngoài mép hình đặc, để mép không viền đen khi lọc ảnh."""
    k = blur(a, s)
    return np.where(a > .5, r, blur(r * a, s) / np.maximum(k, 1e-3) * (k > 1e-3)).astype(np.float32)


def polar(f, N, P=1024, Q=2048):
    """Vẽ theo toạ độ cực rồi cuốn thành vòng: f(bán kính 0..1 dạng cột, góc 0..1 dạng hàng, P, Q) trả (r, a)."""
    v, a = f(np.linspace(0, 1, P, dtype=np.float32)[:, None], np.linspace(0, 1, Q, endpoint=False, dtype=np.float32)[None], P, Q)
    Y, X = np.mgrid[0:N, 0:N].astype(np.float32) - N / 2 + .5
    d, w = np.hypot(X, Y) / (N / 2) * P, np.arctan2(Y, X) / TAU % 1 * Q
    wrap = lambda m: cv2.remap(np.hstack([m, m[:, :4]]).astype(np.float32), w.astype(np.float32), np.clip(d, 0, P - 1).astype(np.float32), cv2.INTER_LINEAR) * (d < P * .985)
    return wrap(np.broadcast_to(v, (P, Q))), wrap(np.broadcast_to(a, (P, Q)))


def lines(r, k=1.3, m=.03, foot=False):
    """Kết quả của hình nét sáng: độ phủ đi theo độ sáng, mép ô về 0."""
    p = frame(*r.shape, m, foot)
    return r * p, np.clip(r * k, 0, 1) * p


# ---------------------------------------------------------------- lóe, gai, tia
@kind("ngôi sao lóe: nhiều kim dài ngắn, vài kim chính dài gấp đôi", n=4)
def flash(g, i, N, rays=44, heavy=5, core=.1, fat=1.):
    c, O = np.zeros((N, N), np.float32), N / 2
    for k in range(rays):
        big = k % heavy == 0
        a = TAU * (k + g.uniform(-.45, .45)) / rays
        l, b = O * (g.uniform(.62, .94) if big else g.uniform(.24, .5)), a + g.normal(0, .05)
        stroke(c, [(O, O), (O + l * .5 * math.cos(a), O + l * .5 * math.sin(a)), (O + l * math.cos(b), O + l * math.sin(b))],
               N * g.uniform(.005, .013) * (1.6 if big else 1) * fat, (1, .42), g, .25, shape=lambda u: (1 - u) ** .75 * 1.7)
    m = fill(c.shape, outline(g, O, O, O * core, .32))
    q = np.hypot(*(np.mgrid[0:N, 0:N] - O)) / O
    r = c * .62 + blur(c, N * .009) * .3 + blur(m, N * .026) * 1.1 + .5 * np.exp(-(q / (2 * core)) ** 1.4) + .2 * np.exp(-(q / .46) ** 1.6)
    return lines(np.clip(np.maximum(r, 1.25 * np.exp(-(q / (1.2 * core)) ** 2)), 0, 1), m=.05)


@kind("gai mọc từ điểm chạm: chân xòe, thân cong, mũi kéo dài, có nhánh rách", foot=True, n=8)
def spike(g, i, N, bend=.08, fat=1., torn=3):
    c = np.zeros((N, N), np.float32)
    hot, x, b = c.copy(), N / 2, N * g.uniform(-bend, bend)
    main = curve([(x, N * .985), (x + b * .15, N * .78), (x - b * g.uniform(.3, .9), N * .5), (x + b * .55, N * .22), (x + b, N * .045)], 80)
    stroke(c, main, N * g.uniform(.09, .13) * fat, .62, g, .4, 200, lambda u: (1 - u) ** 1.1 * (.45 + 1.2 * np.exp(-((u - .18) / .16) ** 2)) + .02)
    stroke(hot, main[:62], N * g.uniform(.03, .047) * fat, 1, g, .35, 160, lambda u: (1 - u) ** .8)
    for _ in range(g.integers(max(1, torn - 1), torn + 2)):
        q, s, l = main[g.integers(16, 52)], g.choice((-1, 1)), N * g.uniform(.1, .25)
        e = q + [s * l * g.uniform(.35, .7), -l]
        stroke(c, [q + [0, N * .027], q + [s * l * .12, -l * .35], e], N * g.uniform(.023, .047), .6, g, .4, 70, lambda u: (1 - u) ** .8)
        stroke(hot, [q, (q + e) / 2 + g.normal(0, N * .006, 2)], N * .014, .95, g, .3, 40, lambda u: 1 - u)
    return lines(np.clip(np.maximum(c, blur(hot, N * .005)) + blur(c, N * .018) * .28 + blur(hot, N * .027) * .3, 0, 1), 1.5, .02, True)


@kind("lá, lưỡi: hai tông, chỗ phình lệch về một đầu", n=8)
def leaf(g, i, N, bend=.05, fat=1.):
    c, x, b, k = np.zeros((N, N), np.float32), N / 2, N * g.uniform(-bend, bend), g.uniform(.32, .62)
    hot, w = c.copy(), N * g.uniform(.23, .32) * fat
    P = [(x - b * .4, N * .97), (x + b * .5, N * .62), (x + b * .7, N * .36), (x - b * .5, N * .03)]
    form = lambda u: np.where(u < k, (np.maximum(u, 0) / k) ** .85, (np.maximum(1 - u, 0) / (1 - k)) ** 1.05)
    stroke(c, P, w, .58, g, .13, 200, form)
    stroke(hot, curve(P, 40)[5:35], w * .42, 1, g, .16, 160, form)
    return lines(np.clip(np.maximum(c, blur(hot, N * .012) * 1.05) + blur(c, N * .03) * .34, 0, 1), 1.5, .02)


@kind("kim: tia bay, một đầu tù một đầu nhọn, thân hơi cong", n=8)
def needle(g, i, N, fat=1.):
    c, x, b = np.zeros((N, N), np.float32), N / 2, N * g.uniform(-.04, .04)
    stroke(c, [(x - b, N * .95), (x + b, N * .5), (x - b * .4, N * .05)], N * g.uniform(.05, .1) * fat, (.55, 1), g, .25, 160,
           lambda u: np.clip(u / .82, 0, 1) ** 1.3 * np.clip((1 - u) / .14, 0, 1) ** .6)
    return lines(glow(c, N * .008, N * .03, (.35, .25)))


@kind("đốm tàn: hạt, giọt, mảnh, dấu phẩy, mỗi ô một dáng", n=8)
def ember(g, i, N):
    c, O = np.zeros((N, N), np.float32), N / 2
    k = i % 4
    if k == 0:
        stroke(c, [(O + N * g.normal(0, .03), N * .86), (O + N * g.normal(0, .04), O), (O + N * g.normal(0, .04), N * .14)], N * g.uniform(.14, .22), 1, g, .2, 90)
    elif k == 1:
        c = fill(c.shape, outline(g, O, O, N * .2, .2, g.uniform(.7, .95), g.uniform(0, 3)))
    elif k == 2:
        c = fill(c.shape, [(O - N * g.uniform(.08, .18), N * .72), (O + N * g.uniform(.12, .22), N * .62), (O + N * g.uniform(-.06, .06), N * .22)])
    else:
        stroke(c, [(O - N * .18, N * .62), (O - N * .02, N * .42), (O + N * .12, N * .4), (O + N * .22, N * .24)], N * .12, 1, g, .25, 80)
    c = blur(c, N * .008)
    return lines(np.clip(c * .8 + blur(cv2.erode(c, np.ones((max(3, N // 20),) * 2)), N * .016) * .5 + blur(c, N * .05) * .38, 0, 1), 1.4, .04)


@kind("mảnh năng lượng: thập lệch, vệt gãy, móc", n=8)
def shard(g, i, N):
    c, O, k = np.zeros((N, N), np.float32), N / 2, i % 4
    if k == 0:
        for a, l in ((-1.5, .44), (1.6, .4), (.12, .26), (3.04, .3)):
            a += g.normal(0, .08)
            stroke(c, [(O, O), (O + N * l * math.cos(a), O + N * l * math.sin(a))], N * .14, 1, g, .25, 60, lambda u: (1 - u) ** 1.35)
    elif k == 1:
        stroke(c, [(O - N * .12, N * .85), (O - N * .03, O + N * .04), (O + N * .14, N * .14)], N * .15, 1, g, .22, 80)
    elif k == 2:
        stroke(c, [(O - N * .21, N * .3), (O - N * .12, N * .62), (O + N * .06, N * .7), (O + N * .23, N * .42)], N * .1, 1, g, .25, 90)
    else:
        stroke(c, [(O - N * .08, N * .8), (O + N * .05, O), (O - N * .04, N * .2)], N * .125, 1, g, .3, 80)
        stroke(c, [(O + N * .04, O), (O + N * .25, O - N * .12)], N * .07, .9, g, .3, 40, lambda u: 1 - u)
    return lines(glow(c, N * .016, N * .066, (.4, .42), .9), 1.35, .04)


@kind("tia sét đứng trong ô cao gấp đôi rộng, có nhánh; nối liền chân tới ngọn", foot=True, n=8)
def bolt(g, i, N, branch=4, kink=1.):
    W = N // 2
    c, x, y, d = np.zeros((N, W), np.float32), W / 2, N * .985, 0.
    P = [(x, y)]
    while y > N * .05:
        y -= N * g.uniform(.03, .1)
        d = float(np.clip(-d * g.uniform(.4, 1.3) + g.normal(0, W * .09 * kink), -W * .2, W * .2))
        x = float(np.clip(W / 2 + (x - W / 2) * .86 + d, W * .16, W * .84))
        P.append((x, max(y, N * .02)))
    P[-1] = (W / 2 + g.uniform(-.03, .03) * W, N * .02)
    P, n = np.array(P), len(P)
    for k in range(n - 1):
        stroke(c, [P[k], (P[k] + P[k + 1]) / 2 + g.normal(0, N * .003, 2), P[k + 1]], N * (.02 - .008 * k / n) * g.uniform(.7, 1.35), 1, g, .3, 22, lambda u: .75 + .35 * np.sin(np.pi * u))
    for _ in range(g.integers(max(1, branch - 1), branch + 2)):
        q, s, w = P[g.integers(1, n - 2)].copy(), g.choice((-1, 1)), N * g.uniform(.007, .012)
        for _ in range(g.integers(2, 5)):
            e = q + [s * W * g.uniform(.03, .12), -N * g.uniform(.008, .06) * g.choice((1, 1, -.5))]
            stroke(c, [q, (q + e) / 2 + g.normal(0, N * .004, 2), e], w, .86, g, .3, 18, lambda u: 1 - .45 * u)
            q, w, s = e, w * .72, s if g.random() < .7 else -s
    return lines(glow(c, N * .006, N * .026, (.55, .6), .95), 1.2, .015, True)


# ---------------------------------------------------------------- khối
@kind("cụm khói hoặc lửa nhiều múi, ba mảng tông cứng, sáng một phía", n=6)
def puff(g, i, N, lobes=7, light=(-.5, -.8), tones=(.2, .5, .84), rough=.16):
    r, a, L = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32), np.array(light, float) / math.hypot(*light)
    C = [(N / 2 + N * g.normal(0, .02), N / 2 + N * g.normal(0, .02), N * g.uniform(.2, .25))]
    for k in range(lobes):
        w, d = TAU * k / lobes + g.normal(0, .35), N * g.uniform(.15, .3)
        C.append((N / 2 + d * math.cos(w), N / 2 + d * math.sin(w), min(N * g.uniform(.09, .2), (N * .45 - d) / 1.3)))
    for x, y, R in C[:1] + sorted(C[1:], key=lambda q: -(q[0] * L[0] + q[1] * L[1])):
        P = outline(g, x, y, R, rough, g.uniform(.8, 1), g.uniform(0, 3))
        m = fill(r.shape, P)
        lit, dark = m * (1 - fill(r.shape, P - L * R * g.uniform(.3, .55))), m * (1 - fill(r.shape, P + L * R * g.uniform(.2, .4)))
        r = r * (1 - m) + m * (tones[1] + (tones[2] - tones[1]) * lit + (tones[0] - tones[1]) * dark)
        a = np.maximum(a, m)
    return bleed(blur(r, N * .002), a, N * .02), a * frame(N, N, .02)


@kind("lửa bốc: nhiều lưỡi chồng nhau, chân sáng, ngọn tách", foot=True, n=6)
def flame(g, i, N, tongues=20, spread=.36, tall=.9):
    c = np.zeros((N, N), np.float32)
    a, O, Y = c.copy(), N / 2, np.mgrid[0:N, 0:N][0] / N
    for _ in range(tongues):
        w, b, v = -np.pi / 2 + g.normal(0, spread), g.uniform(-.55, .55), g.choice((.38, .5, .62, .75, .9))
        l = N * g.uniform(.38 * tall, tall) * math.cos((w + np.pi / 2) * .9)
        s = np.array([O + N * g.normal(0, .047), N * .97 - N * g.uniform(0, .08)])
        t = np.zeros_like(c)
        stroke(t, [s, s + l * .5 * np.array([math.cos(w + b * .4), math.sin(w + b * .4)]), s + l * np.array([math.cos(w + b), math.sin(w + b)])],
               N * g.uniform(.034, .096) * (1.15 - v * .55), 1, g, .42, 150, lambda u: np.clip(u / .16, 0, 1) ** .7 * (1 - u) ** .7 * 1.25)
        c, a = c * (1 - t) + v * (.78 + .22 * Y) * t, np.maximum(a, t)
    c = np.clip(c * (.72 + .5 * Y ** 1.5), 0, 1).astype(np.float32)
    return bleed(blur(c, N * .0015), a, N * .02), blur(a, N * .0018) * frame(N, N, .03, True)


@kind("quả cầu năng lượng: vân xoáy trong lòng, viền sáng méo, quầng ngoài", n=2)
def orb(g, i, N, size=.6, swirls=9):
    Y, X = (np.mgrid[0:N, 0:N].astype(np.float32) - N / 2 + .5) / (N / 2)
    c, O, u = np.zeros((N, N), np.float32), N / 2, np.linspace(0, 1, 7)
    edge = size * (1 + around(g, np.arctan2(Y, X) / TAU % 1, 4, .035))
    q = np.hypot(X, Y)
    for _ in range(swirls):
        d, w = np.linspace(.08, size * .87, 7) * g.uniform(.7, 1), g.uniform(0, TAU) + u * g.uniform(1.6, 2.9)
        stroke(c, np.c_[O + O * d * np.cos(w), O + O * d * np.sin(w)], N * g.uniform(.023, .066), g.uniform(.5, 1), g, .35, 100)
    body = (1 - smooth(q, edge * .95, edge * 1.03)) * (.4 + .45 * np.exp(-((X - .1) ** 2 + (Y + .06) ** 2) / .05))
    rim = np.exp(-((q - edge * .96) / .022) ** 2) * (.7 + .3 * np.sin(np.arctan2(Y, X) * 2 + 1))
    halo = np.exp(-(np.clip(q - edge, 0, 9) / .13) ** 1.3) * .42
    r = np.maximum(np.clip(np.maximum(np.maximum(body, rim), c * (q < edge * 1.05)) + blur(c, N * .014) * .3, 0, 1), halo)
    return r, np.clip(np.maximum((1 - smooth(q, edge * .95, edge * 1.03)) * .97, halo * 1.7), 0, 1) * (1 - smooth(q, .88, .97))


@kind("màn bụi mềm không thấy mép cụm", n=4)
def haze(g, i, N):
    Y, X = (np.mgrid[0:N, 0:N].astype(np.float32) - N / 2 + .5) / (N / 2)
    n = .55 * noise(N, N, N * .12, N * .08, g) + .3 * noise(N, N, N * .05, N * .04, g) + .15 * noise(N, N, N * .02, N * .018, g)
    q = np.hypot(X + .12 * noise(N, N, N * .16, N * .16, g), Y + .12 * noise(N, N, N * .16, N * .16, g))
    return np.clip(.5 + .22 * n - .18 * Y, 0, 1), np.clip(np.clip(1 - q / .92, 0, 1) ** 1.25 * np.clip(.62 + .42 * n, 0, 1.2) * 1.1, 0, 1) * frame(N, N)


@kind("bụi hất: vệt tỏa hình quạt từ chân ô", foot=True, n=4)
def spray(g, i, N, fan=.5):
    Y, X = np.mgrid[0:N, 0:N].astype(np.float32) / N
    x, y = X - .5, 1 - Y + .04
    ang, d, w = np.arctan2(x, y), np.hypot(x, y), fan * g.uniform(.8, 1.2)
    u, v = ((ang / np.pi + .5) * (N - 1)).astype(np.float32), np.clip(d * (N - 1) * .8, 0, N - 1).astype(np.float32)
    s, lo = (cv2.remap(noise(N, N, N * k, N * h, g), u, v, cv2.INTER_LINEAR) for k, h in ((.014, .23), (.066, .18)))
    a = np.exp(-(ang / w) ** 2) * smooth(d, .04, .14) * np.clip(1 - d / (.86 + .1 * lo), 0, 1) ** .75 * np.clip(.55 + .34 * s + .25 * lo, 0, 1.2)
    return np.clip(.52 + .16 * s + .12 * lo, 0, 1), np.clip(blur(a, N * .004), 0, 1) * frame(N, N, .03, True)


# ---------------------------------------------------------------- vòng, vết
@kind("vòng nét mảnh: nhiều sợi chồng lệch nhau, có chỗ hở, một phía dày hơn", even=True)
def ring(g, i, N, strands=5, thick=1., broken=.4, band=.3, radius=.82):
    def f(r, u, P, Q):
        side = .35 + .65 * np.clip(.5 + .5 * np.cos(TAU * (u - g.random())), 0, 1) ** .8
        o = np.zeros((P, Q), np.float32)
        for k in range(strands):
            c, w = radius + around(g, u, 4, .014) + (k - (strands - 1) / 2) * .013 * side, thick * g.uniform(.0025, .0075) * (1 + around(g, u, 5, .5))
            on = smooth(around(g, u, 4, .65) + .55 - broken, -.08, .38)
            o = np.maximum(o, np.exp(-((r - c) / np.maximum(w, .001)) ** 2) * on * (.55 + .45 * side))
        soft = np.exp(-((r - radius) / (.044 * side + .006)) ** 2) * (band + .4 * band * noise(P, Q, 90, 5, g)) * side
        v = np.clip(blur(o, 1.4) + np.clip(soft, 0, 1), 0, 1)
        return np.clip(v + blur(v, 7) * .45, 0, 1), np.clip(v * 1.15 + blur(v, 11) * .4, 0, 1)
    return polar(f, N)


@kind("vòng sóng khí: vành khói rách, mép ngoài sắc hơn mép trong", even=True)
def shock(g, i, N, radius=.8, width=.06):
    def f(r, u, P, Q):
        w = width * (1 + .55 * np.clip(around(g, u, 3, .9), -.8, 1.2))
        n1, n2, n3 = noise(P, Q, 110, 7, g), noise(P, Q, 45, 16, g), noise(P, Q, 200, 3, g)
        d = (r - radius - around(g, u, 5, .012) + n2 * .006) / w
        a = np.where(d > 0, np.exp(-(d / .42) ** 2), np.exp(-(d / 1.25) ** 2)) * np.clip(.62 + .3 * n1 + .16 * n3, 0, 1) * (.62 + .38 * np.clip(.5 + .5 * np.cos(TAU * u), 0, 1))
        a = a + np.exp(-((d - 1) / .85) ** 2) * smooth(n1 + n3 * .4, 1.1, 2.2) * .5
        return np.clip(.45 + .15 * n1 + .4 * np.exp(-((d - .05) / .4) ** 2) * (.6 + .4 * n3), 0, 1), np.clip(a, 0, 1)
    return polar(f, N)


GLYPHS = [[[(.5, .05), (.2, .5), (.5, .95), (.8, .5), (.5, .05)], [(.5, .3), (.5, .7)]], [[(.2, .1), (.75, .25), (.3, .55), (.7, .9)], [(.3, .55), (.8, .5)]], [[(.25, .95), (.25, .1), (.8, .4), (.3, .55)]],
          [[(.15, .2), (.85, .2)], [(.5, .2), (.5, .95), (.8, .75)]], [[(.2, .9), (.5, .1), (.8, .9)], [(.33, .6), (.7, .6)]], [[(.8, .12), (.25, .3), (.25, .75), (.8, .9)], [(.25, .5), (.65, .5)]],
          [[(.2, .1), (.2, .9)], [(.2, .5), (.8, .12)], [(.35, .42), (.8, .92)]], [[(.5, .08), (.82, .4), (.5, .62), (.18, .4), (.5, .08)], [(.5, .62), (.5, .95)]], [[(.2, .15), (.8, .15), (.3, .9), (.85, .9)]],
          [[(.25, .1), (.7, .35), (.7, .75), (.25, .92), (.45, .5), (.25, .1)]], [[(.15, .85), (.45, .15), (.6, .6), (.88, .1)]], [[(.5, .05), (.5, .95)], [(.2, .3), (.5, .45), (.8, .3)]]]


def glyph(c, k, x, y, s, turn, w, g, v=1.):
    ca, sa = math.cos(turn), math.sin(turn)
    for part in GLYPHS[k % len(GLYPHS)]:
        q = (np.array(part) - .5 + g.normal(0, .025, (len(part), 2))) * [s * .72, s]
        q = np.c_[q[:, 0] * ca - q[:, 1] * sa + x, q[:, 0] * sa + q[:, 1] * ca + y]
        for a, b in zip(q[:-1], q[1:]):
            stroke(c, [a, (a + b) / 2 + g.normal(0, s * .03, 2), b], w * g.uniform(.75, 1.3), v, g, .2, 24, lambda u: .6 + .4 * np.sin(np.pi * u))


def circle_line(c, R, w, v, g, gaps=2, cut=()):
    """Một vòng nét tay: run nhẹ, dày mỏng, có chỗ hở; cut là [(góc, nửa bề rộng)] chừa ra."""
    S, n = c.shape[0] / 2, 900
    th = np.linspace(0, TAU, n)
    r, ww, on = R * (1 + .0025 * around(g, th / TAU, 7)), w * (1 + .4 * around(g, th / TAU, 9)), np.ones(n)
    far = lambda a: np.abs((th - a + np.pi) % TAU - np.pi)
    for _ in range(gaps):
        on *= smooth(far(g.uniform(0, TAU)), .02, .02 + g.uniform(.05, .22))
    for a, h in cut:
        on *= smooth(far(a), h, h + .012)
    P = np.round(np.c_[S + S * r * np.cos(th), S + S * r * np.sin(th)] * 16).astype(int)
    for k in range(n - 1):
        if on[k] > .04:
            cv2.line(c, tuple(int(q) for q in P[k]), tuple(int(q) for q in P[k + 1]), float(v * (.45 + .55 * on[k]) * on[k] ** .3), max(1, int(round(ww[k] * (.4 + .6 * on[k])))), cv2.LINE_AA, 4)


@kind("một ký tự rune mỗi ô", n=12)
def rune(g, i, N):
    c = np.zeros((N, N), np.float32)
    glyph(c, i, N / 2, N / 2, N * .64, g.uniform(-.25, .25), N * .05, g)
    return lines(glow(c * .72, N * .02, N * .066, (.35, .35)))


@kind("vòng phép: vòng kép, dải chữ, thoi ở các hướng, vạch chia lệch", even=True)
def circle(g, i, N, runes=60, points=4, ticks=24, radius=.86):
    c, S, R = np.zeros((N, N), np.float32), N / 2, radius
    at = lambda r, a: np.array([S + S * r * math.cos(a), S + S * r * math.sin(a)])
    dirs = [(-np.pi / 2 + TAU * k / points + g.normal(0, .03), .1) for k in range(points)]
    for r, w, v, gaps in ((1, .006, 1, 3), (.962, .0032, .9, 4), (.8, .0048, 1, 4), (.765, .0027, .8, 6), (.735, .0012, .5, 8)):
        circle_line(c, R * r, max(1.2, N * w), v, g, gaps, dirs if r > .77 else ())
    for k in range(runes):
        a = TAU * k / max(runes, 1) + g.normal(0, .006)
        if g.random() < .13 or any(abs((a - d + np.pi) % TAU - np.pi) < h + .03 for d, h in dirs):
            continue
        glyph(c, int(g.integers(len(GLYPHS))), *at(R * .882, a), S * .07 * g.uniform(.8, 1.1), a + np.pi / 2, N * .003, g, .7 + .3 * g.random())
    for a, h in dirs:
        t = np.array([-math.sin(a), math.cos(a)]) * S * h
        for s in (1, -1):
            stroke(c, [at(R * .78, a), at(R * .88, a) + s * t * .8, at(R * .94, a) + s * t * .9, at(R * 1.12, a)], N * .0036, 1, g, .35, 120, lambda u: .55 + 1.5 * u * (1 - u))
            stroke(c, [at(R * .82, a), at(R * .92, a) + s * t * .5, at(R * 1.05, a)], N * .0022, .8, g, .35, 90)
        stroke(c, [at(R * .62, a), at(R * .8, a), at(R, a)], N * .005, 1, g, .3, 60)
    for k in range(ticks):
        a = TAU * k / max(ticks, 1) + .06 + g.normal(0, .012)
        stroke(c, [at(R * .8, a), at(R * (.782 if k % 3 else .765), a + g.normal(0, .006))], N * .0017, .6, g, .2, 12, lambda u: 1 - .6 * u)
    r = glow(c, N * .0034, N * .0146, (.6, .5))
    return r, np.clip(r * 1.35, 0, 1)


@kind("vết nứt cháy trên đất: tâm vỡ, rãnh gãy khúc tỏa ra", n=1)
def crack(g, i, N, arms=20):
    c, O = np.zeros((N, N), np.float32), N / 2
    for k in range(arms):
        a, l, q, n, w = TAU * k / arms + g.normal(0, .12), O * g.uniform(.34, .9), np.array([O, O]), int(g.integers(3, 6)), N * g.uniform(.03, .057)
        for j in range(n):
            e = q + l / n * np.array([math.cos(a), math.sin(a)]) + g.normal(0, l * .07, 2)
            stroke(c, [q, (q + e) / 2 + g.normal(0, N * .006, 2), e], w, .72 - .1 * j, g, .4, 40, lambda u, j=j, n=n: (1 - (j + u) / n) ** .8 + .08)
            q, a = e, a + g.normal(0, .34)
    hot = fill(c.shape, outline(g, O, O, O * .19, .35))
    return lines(np.clip(np.maximum(c, blur(hot, N * .016) * 1.1) + blur(c, N * .013) * .35 + blur(hot, N * .06) * .6, 0, 1), 1.35, .05)


@kind("vệt xoáy cong đuôi mảnh, vài sợi chạy song song", n=6)
def swirl(g, i, N, sweep=2.1):
    c, O, a, s, q = np.zeros((N, N), np.float32), N / 2, g.uniform(0, TAU), sweep * g.uniform(.75, 1.25), np.linspace(0, 1, 9)
    for k in range(3):
        r, w = O * (.8 - .055 * k + g.normal(0, .012)) * (1 - .24 * q), a + k * .13 + s * (1 - .16 * k) * q
        stroke(c, np.c_[O + r * np.cos(w), O + r * np.sin(w)], N * (.026, .014, .008)[k] * g.uniform(.8, 1.2), (.9, .7, .5)[k], g, .3, 160, lambda u: np.clip(u / .12, 0, 1) ** .8 * (1 - u) ** .75 * 1.3)
    return lines(glow(c, N * .012, N * .043, (.45, .4), .92), 1.3, .04)


# ---------------------------------------------------------------- dải và vân ghép liền
@kind("mặt cắt dải năng lượng cho lớp mesh path hoặc thân beam: u dọc dải ghép liền, v ngang dải. style: braid, shell, core, line", wrap="RepeatU", even=True)
def strand(g, i, N, style="braid", threads=6):
    H, W = N // 4, N
    y, u = np.linspace(-1, 1, H, dtype=np.float32)[:, None], np.linspace(0, 1, W, endpoint=False, dtype=np.float32)[None]
    line = lambda c, w: np.exp(-((y - c - .035 * np.sin(TAU * (u + c))) / w) ** 2)
    if style == "braid":
        o = np.zeros((H, W), np.float32)
        for _ in range(threads):
            o = np.maximum(o, np.exp(-((y - around(g, u, 3, .42)) / (g.uniform(.1, .24) * (1 + around(g, u, 3, .35)))) ** 2) * g.uniform(.55, 1))
        r = blur(np.tile(o, (1, 3)), N * .0025)[:, W:2 * W] * .62 + .42 * np.exp(-(y / .58) ** 2)
    elif style == "shell":
        r = line(.7, .1) + .55 * line(.52, .09) + .92 * line(-.72, .11) + .5 * line(-.48, .12) + .35 * np.exp(-(y / .82) ** 4)
    elif style == "core":
        r = np.exp(-(y / .2) ** 2) + .52 * np.exp(-(y / .46) ** 2) + .3 * line(.42, .07) + .28 * line(-.38, .08)
    else:
        r = np.exp(-((y - around(g, u, 3, .05)) / .115) ** 2) + .4 * np.exp(-(y / .42) ** 2)
    r = np.clip(r, 0, 1) * (1 - smooth(np.abs(y), .72, 1))
    return np.broadcast_to(r, (H, W)).astype(np.float32), np.ones((H, W), np.float32)


@kind("vân chảy dọc u, ghép liền hai chiều; dùng cho ô erode và warp", wrap="Repeat", slot="erode", even=True)
def flow(g, i, N, long=.15, thin=.0025, fine=.4):
    H, W = N // 4, N
    a, b, c = noise(H, W, W * long, W * thin, g), noise(H, W, W * long * .6, W * thin * 2.4, g), noise(H, W, W * long * 1.5, W * thin * .5, g)
    return np.clip((1 - fine) * smooth(a, .1, 1.7) + fine * smooth(c, .7, 2.) + .2 * smooth(b, -.2, 1.6), 0, 1), np.ones((H, W), np.float32)


@kind("lưới lục giác ghép liền, cạnh đậm nhạt khác nhau", wrap="Repeat", even=True)
def hexes(g, i, N, cols=2, rows=2):
    a, h = N / (3 * cols), N / (3 * cols) * math.sqrt(3)
    H, off, tone = int(round(h * rows)), {}, {}
    c = np.zeros((H, N), np.float32)
    spot = lambda p: (round(p[0] / a * 2) % (6 * cols), round(p[1] / h * 2) % (2 * rows))
    for x in range(-1, 2 * cols + 2):
        for y in range(-1, rows + 2):
            m = np.array([1.5 * a * x, h * y + (h / 2 if x % 2 else 0)])
            P = [m + a * np.array([math.cos(k * np.pi / 3), math.sin(k * np.pi / 3)]) for k in range(4)]
            for p, q in zip(P[:-1], P[1:]):
                e = tuple(sorted((spot(p), spot(q))))
                for s in e:
                    off.setdefault(s, g.normal(0, a * .035, 2))
                w, v = tone.setdefault(e, (N * g.uniform(.007, .013), g.uniform(.45, 1)))
                stroke(c, [p + off[spot(p)], q + off[spot(q)]], w, v, None, 0, 24, lambda u: .7 + .3 * np.cos(TAU * u))
    r = np.tile(c, (3, 3))
    r = cv2.resize(glow(r, N * .0065, N * .023, (.5, .35), .9)[H:2 * H, N:2 * N], (N, N), interpolation=cv2.INTER_AREA)
    return r, np.clip(r * 1.3, 0, 1)


# ---------------------------------------------------------------- xuất
def save(path, r, a, spread=False):
    """r là ảnh xám (H, W) hoặc ảnh màu (H, W, 3); độ phủ luôn ở a. spread: loang tông của nét ra vùng trong suốt."""
    r, a = np.asarray(r, np.float32), np.asarray(a, np.float32)
    r = r if r.ndim == 3 else np.repeat(r[..., None], 3, 2)
    a = np.broadcast_to(a, r.shape[:2])
    if (spread or r.std(2).max() > .004) and (a < .004).any() and (a > .3).any():      # mip và lọc ảnh không kéo màu đen vào mép nét
        m = np.float32(a > .02)[..., None]; o = r
        for s in (12, 3):
            w = cv2.GaussianBlur(m[..., 0], (0, 0), s)[..., None]; q = cv2.GaussianBlur(np.float32(r * m), (0, 0), s) / np.maximum(w, 1e-4); o = np.where(m > 0, o, np.where(w > .01, q, o))
        r = o
    d = np.dstack([r, a])
    Image.fromarray(np.round(np.clip(d, 0, 1) * 255).astype(np.uint8), "RGBA").save(path)


def sheet_of(cells, gx, gy, cell):
    """Xếp ô thành lưới; cell là cạnh dài của một ô (px)."""
    h, w = cells[0][0].shape[:2]
    W, H = round(cell * w / max(h, w)), round(cell * h / max(h, w))
    out = [np.zeros((gy * H, gx * W) + np.shape(cells[0][j])[2:], np.float32) for j in (0, 1)]
    for k, c in enumerate(cells):
        y, x = k // gx * H, k % gx * W
        for j in (0, 1):
            out[j][y:y + H, x:x + W] = cv2.resize(np.asarray(c[j], np.float32), (W, H), interpolation=cv2.INTER_AREA)
    return out


def drain(r, a):
    """Ảnh màu → (ảnh xám, dải màu). Ảnh vốn đã xám thì trả lại nguyên, dải màu None."""
    r = np.asarray(r, np.float32)
    a = np.broadcast_to(np.asarray(a, np.float32), r.shape[:2])
    if r.ndim < 3 or not (a > .06).any() or np.abs(r - r.mean(2, keepdims=True))[a > .06].mean() < .006:
        return r, None
    t, pos, col, err = shades.split(r, a)
    return np.float32(t), {"pos": [round(x, 2) for x in pos], "hex": shades.hexes(col), "lech": round(err, 1)}


def ramps(folder):
    f = Path(folder) / "ramps.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def dyed(d, q):
    """Tô lại một ảnh xám RGBA 0..1 theo dải màu của nó, để nhìn và so với ref."""
    return np.dstack([np.float32(shades.tint(d[..., 0], q["pos"], shades.rgbs(q["hex"])) / 255), d[..., 3:]])


GRIDS = {1: (1, 1), 2: (2, 1), 3: (3, 1), 4: (2, 2), 6: (3, 2), 8: (4, 2), 9: (3, 3), 12: (4, 3), 16: (4, 4)}
HEAD = ("id", "file", "slots", "grid", "frames", "wrap", "foot", "even", "comp")


def rows(folder):
    p = Path(folder) / "index.csv"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


FOLDER = Path(".")                                               # thư mục tex/ đang vẽ, cho loại nào cần đọc tệp cạnh paint.json


def load_kinds(folder=None, draw=None):
    """Nạp mọi loại vẽ vào bảng KINDS của chính module này. Tiến trình con cũng gọi hàm này lúc bắt đầu."""
    global FOLDER
    me = sys.modules[__name__]
    sys.modules.setdefault("paint", me)                           # để draw.py khai hình vào đúng bảng này
    for n in ("brush_kinds", "lift_kinds"):                       # các loại vẽ màu; nhấc nét và đo màu từ ref
        importlib.import_module(n)
    if folder is not None:
        FOLDER = sys.modules["paint"].FOLDER = Path(folder)       # tiến trình con chạy tệp này trong một vùng tên khác, phải ghi cả hai chỗ
    if draw:
        s = importlib.util.spec_from_file_location("draw", FOLDER / draw)
        s.loader.exec_module(importlib.util.module_from_spec(s))


def _start(folder, draw):
    cv2.setNumThreads(1)                                          # mỗi tiến trình một luồng, không giành máy của nhau
    load_kinds(folder, draw)


def _cell(kind_, seed, k, N, o):
    return [np.asarray(x, np.float32) for x in KINDS[kind_]["fn"](np.random.default_rng([seed, k]), k, N, **o)]


def make(src, only):
    src = Path(src)
    spec, folder = json.loads(src.read_text(encoding="utf-8")), src.parent
    load_kinds(folder, spec.get("draw"))
    todo = spec["textures"]
    ids = [q.get("id") for q in todo]
    if len(set(ids)) != len(ids) or not all(ids):
        sys.exit("paint.json: id trùng nhau hoặc bỏ trống")
    if set(only) - set(ids):
        sys.exit("paint.json không có: " + ", ".join(sorted(set(only) - set(ids))))
    index, jobs, late = rows(folder), [], []
    for q in todo:
        if only and q["id"] not in only:
            continue
        o = {k: v for k, v in q.items() if k not in ("id", "kind", "comp", "why", "file", "grid", "frames", "cell", "seed", "slots", "wrap", "foot", "even")}
        if q.get("file"):
            if not (folder / q["file"]).exists():
                sys.exit(f"{q['id']}: chưa có {folder / q['file']}")
            K, (gx, gy) = dict(wrap="Clamp", foot=False, slot="main", even=False), q.get("grid", (1, 1))
            n, name = q.get("frames", gx * gy), q["file"]
        else:
            if q.get("kind") not in KINDS:
                sys.exit(f"{q['id']}: không có loại {q.get('kind')}. Có sẵn: {', '.join(KINDS)}")
            K = KINDS[q["kind"]]
            known = list(inspect.signature(K["fn"]).parameters)[3:]
            if set(o) - set(known):
                sys.exit(f"{q['id']}: {q['kind']} không nhận {', '.join(sorted(set(o) - set(known)))}. Nhận: {', '.join(known) or 'không gì'}")
            n = q.get("frames") or (q["grid"][0] * q["grid"][1] if q.get("grid") else K["n"])
            side = math.ceil(math.sqrt(n))
            gx, gy = q.get("grid") or GRIDS.get(n) or (side, math.ceil(n / side))
            if n > gx * gy or n > 1 and K["wrap"] != "Clamp":
                sys.exit(f"{q['id']}: lưới {gx}×{gy} không chứa nổi {n} ô, hoặc hình ghép liền mà lại chia ô")
            cell = q.get("cell", 1024 if n == 1 else 512 if n < 5 else 256)
            N = int(min(2048, max(512, 2 * cell)))
            name = q["id"] + ".png"
            jobs += [(cell, q["id"], k, (q["kind"], q.get("seed", 1), k, N, o)) for k in range(n)]
            late.append((q["id"], name, n, gx, gy, cell))
        index[q["id"]] = dict(id=q["id"], file=name, slots=q.get("slots", K["slot"] + ":100"), grid=f"{gx}x{gy}" if n > 1 else "", frames=n if n > 1 else "", wrap=q.get("wrap", K["wrap"]),
                              foot=1 if q.get("foot", K["foot"]) else "", even=1 if q.get("even", K["even"]) else "", comp=q.get("comp", ""))
    got = {}
    if len(jobs) > 3:                                             # ô nào vẽ ở tiến trình nào cũng ra cùng một hình: hạt giống theo (seed, số ô)
        refs = folder / "style.json"
        if refs.exists():                                         # ảnh ref phóng to làm một lần trước khi chia việc
            import lift
            for r in json.loads(refs.read_text(encoding="utf-8")).get("refs", []) if any(j[3][0].startswith(("lift", "silkband", "beam")) for j in jobs) else []:
                lift.cached(folder / r)
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
        with ProcessPoolExecutor(min(10, len(jobs), max(1, (os.cpu_count() or 4) - 2)), initializer=_start, initargs=(str(folder.resolve()), spec.get("draw"))) as pool:
            for (_, i, k, _), f in [(j, pool.submit(_cell, *j[3])) for j in sorted(jobs, key=lambda j: -j[0])]:
                got[i, k] = f.result()
    else:
        for _, i, k, a in jobs:
            got[i, k] = _cell(*a)
    dye = {k: v for k, v in ramps(folder).items() if k in index}
    for i, name, n, gx, gy, cell in late:
        r, a = sheet_of([got[i, k] for k in range(n)], gx, gy, cell)
        r, dye[i] = drain(r, a)
        save(folder / name, r, a, dye[i] is not None)
        if dye[i] is None:
            del dye[i]
        elif dye[i]["lech"] > 16:
            print(f"HAI SẮC {i}: tô lại lệch {dye[i]['lech']:.0f}/255, hình có hai màu khác nhau ở cùng độ sáng. Tách thành hai lớp xám, mỗi lớp một dải màu.")
    if dye or (folder / "ramps.json").exists():
        (folder / "ramps.json").write_text(json.dumps(dye, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(folder / "index.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, HEAD, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(index.values())
    return check(folder, only)


def attempt(src, tid, sets, out):
    """Vẽ một texture với nhiều bộ thông số rồi chấm từng bộ cạnh nét ref bằng style.py. Không đụng vào thư mục tex/."""
    import style
    src, out = Path(src), Path(out)
    spec = json.loads(src.read_text(encoding="utf-8"))
    base = next((q for q in spec["textures"] if q["id"] == tid), None)
    if base is None:
        sys.exit("paint.json không có: " + tid)
    J = json.loads((src.parent / "style.json").read_text(encoding="utf-8"))
    J["refs"] = [str((src.parent / r).resolve()) for r in J["refs"]]
    value = lambda x: json.loads(x) if re.fullmatch(r"-?[\d.]+|\[.*\]|\{.*\}|true|false|null", x) else x
    keys, lists = zip(*((s.split("=", 1)[0], [value(x) for x in s.split("=", 1)[1].split("/")]) for s in sets))
    tries = [dict(zip(keys, v)) for v in itertools.product(*lists)]
    if len(tries) > 16:
        sys.exit(f"{len(tries)} bộ là quá nhiều để so bằng mắt, bớt còn 16")
    if out.exists() and not (out / "TRY").exists():
        sys.exit(f"{out} đã có thứ khác bên trong, chọn thư mục mới")
    out.mkdir(parents=True, exist_ok=True)
    (out / "TRY").write_text("thư mục thử thông số của paint.py try, xóa được", encoding="utf-8")
    ids = [f"{tid}_{k}" for k in range(len(tries))]
    draw = {"draw": str((src.parent / spec["draw"]).resolve())} if spec.get("draw") else {}
    (out / "paint.json").write_text(json.dumps({**draw, "textures": [{**base, **t, "id": i} for i, t in zip(ids, tries)]}, ensure_ascii=False), encoding="utf-8")
    J.update(regions=[{**q, "tex": ids} for q in J["regions"] if tid in (q.get("tex") or [])], seen={}, film={i: "đang thử" for i in ids} if tid in J.get("film", {}) else {}, match={})
    if not J["regions"]:
        sys.exit(f"style.json chưa có vùng nào trỏ tới {tid}, không có gì để so")
    (out / "style.json").write_text(json.dumps(J, ensure_ascii=False), encoding="utf-8")
    make(out / "paint.json", [])
    for i, t in zip(ids, tries):
        print(i, json.dumps(t, ensure_ascii=False))
    style.match(out / "style.json", out / "match.png", [])
    print(out / "match.png")


# ---------------------------------------------------------------- soát
def overlap(a, b):
    return (a & b).sum() / max(1, (a | b).sum())


def faults(r, a, q):
    """Lỗi máy thấy được của một texture. Hình có đẹp hay không thì phải tự nhìn check.png. r: xám (H, W) hoặc màu (H, W, 3)."""
    rgb = r if r.ndim == 3 and np.abs(r - r.mean(2, keepdims=True))[a > .35].mean() > .012 else None
    r = r @ np.float32([.3, .59, .11]) if rgb is not None else r[..., 0] if r.ndim == 3 else r
    gx, gy = (int(v) for v in (q.get("grid") or "1x1").split("x"))
    n, H, W = int(q.get("frames") or 1), r.shape[0] // gy, r.shape[1] // gx
    flat = a.min() > .98                                          # ảnh không dùng alpha: độ phủ nằm ở r
    bad, masks, m = [], [], max(1, round(min(H, W) * .012))
    for k in range(n):
        y, x = k // gx * H, k % gx * W
        R = r[y:y + H, x:x + W]
        A = R if flat else a[y:y + H, x:x + W]
        mask = A > .35
        if mask.mean() < .004:
            bad.append(f"ô {k + 1} gần như trống")
            continue
        if q.get("wrap", "Clamp") == "Clamp":
            sides = [A[:m], A[:, :m], A[:, -m:]] + ([] if q.get("foot") else [A[-m:]])
            if max(s.max() for s in sides) > .08:
                bad.append(f"ô {k + 1} chạm mép ô")
        tone, span = np.subtract(*np.percentile(R[mask], (92, 8))), 0
        if rgb is not None:                                       # hình vẽ màu: tông đổi bằng sắc thì cũng tính
            c = rgb[y:y + H, x:x + W][mask]
            span = max(np.subtract(*np.percentile(d, (92, 8))) for d in (c[:, 0] - c[:, 1], c[:, 1] - c[:, 2]))
            if tone > .25 and span < .05:
                bad.append(f"ô {k + 1} các bậc tông cùng một sắc, chỉ khác độ sáng")
        if max(tone, span) < .12:
            bad.append(f"ô {k + 1} một tông phẳng")
        if not q.get("even"):
            Y, X = np.nonzero(mask)
            c = mask[Y.min():Y.max() + 1, X.min():X.max() + 1]
            P = max(cv2.findContours(c.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
            hull, area = cv2.contourArea(cv2.convexHull(P)), cv2.contourArea(P)
            w, h = sorted(cv2.minAreaRect(P)[1])
            if w > .85 * h and area > .93 * hull and abs(area / max(1, w * h) - math.pi / 4) < .06:
                bad.append(f"ô {k + 1} gần như hình tròn")
            elif overlap(c, c[:, ::-1]) > .94 or overlap(c, c[::-1]) > .94:
                bad.append(f"ô {k + 1} đối xứng như máy vẽ")
        masks.append((k, mask))
    same = [f"{i + 1} và {j + 1}" for t, (i, p) in enumerate(masks) for j, s in masks[t + 1:] if overlap(p, s) > .88]
    if same:
        bad.append("ô gần giống nhau: " + ", ".join(same[:4]))
    for axis, on in ((1, q.get("wrap") in ("Repeat", "RepeatU")), (0, q.get("wrap") == "Repeat")):
        if on:
            e = np.moveaxis(r, axis, 0)
            if np.abs(e[0] - e[-1]).mean() > 2.5 * np.abs(np.diff(e, axis=0)).mean() + .004:
                bad.append("lộ đường ghép theo " + ("u" if axis else "v"))
    return bad


def baked(folder, i, q, d):
    """Có style.json thì đây là effect vẽ theo ref: quầng và nhòe phải do shader, không nằm trong texture."""
    f = folder / "style.json"
    if not f.exists() or q.get("wrap", "Clamp") != "Clamp":
        return []
    J = json.loads(f.read_text(encoding="utf-8"))
    if i in J.get("film", {}) or not any(i in (r.get("tex") or []) for r in J["regions"] if r.get("treat") == "stylized"):
        return []
    import style
    gx, gy = (int(v) for v in (q.get("grid") or "1x1").split("x"))
    k = style.bake(d[:d.shape[0] // gy, :d.shape[1] // gx])
    return [f"{k:.0%} diện tích là loang mờ nướng sẵn, để params.halo hoặc params.blur làm"] if k > .3 else []


def check(folder, only=()):
    folder, S, bands, ok = Path(folder), 260, [], True
    dye = ramps(folder)
    for i, q in rows(folder).items():
        if only and i not in only:
            continue
        im = Image.open(folder / q["file"]).convert("RGBA")
        d = np.asarray(im, np.float32) / 255
        hue = dyed(d, dye[i]) if i in dye else d
        bad = faults(hue[..., :3], d[..., 3], q) + baked(folder, i, q, d)
        if i not in dye and drain(d[..., :3], d[..., 3])[1]:
            bad.append("có màu, texture phải là xám: đổi bằng texture.py grey của vfx-texture")
        ok &= not bad
        print("ĐẠT " if not bad else "XEM ", i, "|", f"{im.width}×{im.height}", "|", "; ".join(bad) or "không thấy lỗi máy đo được")
        band = Image.new("RGB", ((5 if dye else 4) * (S + 4), S + 18), (24, 27, 32))
        ImageDraw.Draw(band).text((4, 3), i + (" ?" if bad else ""), fill=(255, 220, 90))
        def put(k, bg, pic):
            t = Image.new("RGB", (S, S), bg)
            t.paste(pic, ((S - pic.width) // 2, (S - pic.height) // 2), pic)
            band.paste(t, (k * (S + 4), 18))
        fit = im.copy()
        fit.thumbnail((S, S), Image.LANCZOS)
        put(0, (18, 20, 30), fit)
        put(1, (196, 200, 206), fit)
        gx, gy = (int(v) for v in (q.get("grid") or "1x1").split("x"))
        if q.get("wrap", "Clamp") == "Clamp":                     # ô đầu tiên phóng to
            one = im.crop((0, 0, im.width // gx, im.height // gy))
            one.thumbnail((S, S), Image.LANCZOS)
        else:                                                     # lát 3 lần để lộ đường ghép
            t = im.copy()
            t.thumbnail((S // 3, S // 3), Image.LANCZOS)
            one = Image.new("RGBA", (t.width * 3, t.height * (3 if q["wrap"] == "Repeat" else 1)))
            for y in range(0, one.height, t.height):
                for x in range(0, one.width, t.width):
                    one.paste(t, (x, y))
        put(2, (18, 20, 30), one)
        far = im.crop((0, 0, im.width // gx, im.height // gy))
        far.thumbnail((64, 64), Image.LANCZOS)
        put(3, (70, 78, 92), far.resize((far.width * 3, far.height * 3), Image.NEAREST))
        if i in dye:
            pic = Image.fromarray(np.uint8(np.clip(hue, 0, 1) * 255 + .5), "RGBA")
            pic.thumbnail((S, S), Image.LANCZOS)
            put(4, (18, 20, 30), pic)
        bands.append(band)
    if bands:
        cols = 1 if len(bands) < 5 else 2
        w, h = bands[0].size
        out = Image.new("RGB", (cols * (w + 8), math.ceil(len(bands) / cols) * h), (24, 27, 32))
        for k, b in enumerate(bands):
            out.paste(b, (k % cols * (w + 8), k // cols * h))
        out.save(folder / "check.png")
        print(folder / "check.png", "| cột: nền tối, nền sáng, một ô hoặc lát 3 lần, 64 px" + (", tô theo tex/ramps.json" if dye else ""))
    return ok


# ---------------------------------------------------------------- màu từ ref
def palette(image, box, back, n):
    cut = lambda b: np.asarray(Image.open(image).convert("RGB"))[b[1]:b[1] + b[3], b[0]:b[0] + b[2]].reshape(-1, 3)
    lab = lambda p: cv2.cvtColor((p.astype(np.float32) / 255)[None], cv2.COLOR_RGB2LAB)[0]
    p = cut(box)
    if back:                                                      # bỏ điểm ảnh giống nền
        b = lab(cut(back))
        p = p[np.linalg.norm(lab(p) - np.median(b, 0), axis=1) > 2 * np.median(np.linalg.norm(b - np.median(b, 0), axis=1)) + 8]
    if len(p) < 50 * n:
        sys.exit("Vùng cắt còn quá ít điểm ảnh khác nền, chọn vùng to hơn.")
    q = lab(p[np.random.default_rng(1).permutation(len(p))[:60000]])
    _, k, c = cv2.kmeans(q, n, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .2), 4, cv2.KMEANS_PP_CENTERS)
    c = c[np.argsort(c[:, 0])]
    rgb = np.clip(cv2.cvtColor(c[None].astype(np.float32), cv2.COLOR_LAB2RGB)[0] * 255, 0, 255)
    share = np.bincount(np.linalg.norm(q[:, None] - c[None], axis=2).argmin(1), minlength=n) / len(q)
    for t, s in zip(rgb, share):
        print("#%02x%02x%02x" % tuple(int(round(v)) for v in t), f"{s * 100:4.0f}%", "tuyến tính", [round(float(v), 3) for v in shades.linear(t)])
    pos = [round(x / (n - 1), 3) for x in range(n)]
    print("Bước Texture:", json.dumps({"ramp": [[p, h] for p, h in zip(pos, shades.hexes(rgb))]}))
    print("effect.json:", json.dumps({"ramp": shades.ramp(pos, rgb)}))
    print("Mốc sáng nhất trên ảnh đã bị tonemap ép: nhân lên cho đúng bậc lõi của lớp.")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    load_kinds()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("kinds")
    for n, x in (("make", "src"), ("check", "folder")):
        p = sub.add_parser(n)
        p.add_argument(x)
        p.add_argument("ids", nargs="*")
    p = sub.add_parser("try")
    p.add_argument("src")
    p.add_argument("id")
    p.add_argument("sets", nargs="+", help="soft=2/4/6 broad=4/8")
    p.add_argument("--out", required=True, help="thư mục nháp")
    p = sub.add_parser("palette")
    box = lambda s: [int(v) for v in s.split(",")]
    p.add_argument("image")
    p.add_argument("box", type=box)
    p.add_argument("--back", type=box, help="vùng nền không có VFX, để loại màu nền")
    p.add_argument("--n", type=int, default=5)
    a = ap.parse_args()
    if a.cmd == "kinds":
        for k, q in KINDS.items():
            o = [f"{p.name}={p.default}" for p in list(inspect.signature(q["fn"]).parameters.values())[3:]]
            print(f"{k:8} {q['wrap']:7} {q['n']:2} ô  {q['note']}" + (f"  [{', '.join(o)}]" if o else ""))
    elif a.cmd == "make":
        sys.exit(0 if make(a.src, a.ids) else 1)
    elif a.cmd == "check":
        sys.exit(0 if check(a.folder, a.ids) else 1)
    elif a.cmd == "try":
        attempt(a.src, a.id, a.sets, a.out)
    else:
        palette(a.image, a.box, a.back, a.n)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
