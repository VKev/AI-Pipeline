"""Các loại texture vẽ màu theo lối stylized, dùng qua paint.py như mọi loại khác. Lớp dùng chúng đặt params.paint.

pal, core, rim, second: tên bảng trong brush.PAL, hoặc năm mã màu tối → sáng đo bằng `look.py stroke`.
Đây là điểm xuất phát đã chạy được cho một beam pháp sư. Effect khác thì chép hàm gần nhất sang tex/draw.py rồi sửa dáng theo nét của ref.
"""
from paint import *
from brush import PAL, Canvas, anyswell, hexc, soft, spline, swell


def tones(p):
    return PAL[p] if isinstance(p, str) else [hexc(c) for c in p]


def cloud(H, W, g, cx, cy):
    return noise(H, W, W * cx, H * cy, g) + .5 * noise(H, W, W * cx * .45, H * cy * .45, g)


def steps(n, cols, cuts, soften=.12):
    """Mây tách bậc: mỗi bậc một màu, ranh giới gọn nhưng không răng cưa."""
    c = np.broadcast_to(cols[0], n.shape + (3,)).copy()
    for k, q in zip(cols[1:], cuts):
        c += (k - c) * smooth(n, q - soften, q + soften)[..., None]
    return c


def strip(N, ground, a=0.):
    W, H = N, N // 4
    return Canvas(H, W, ground, a), W, H, (lambda v: (v * .5 + .5) * H), np.linspace(-1, 1, H, dtype=np.float32)[:, None], np.arange(W, dtype=np.float32)[None] / W


@kind("lòng ống stylized: mây chàm tách bậc, khoảng tối hình hạnh nhân, màng hồng sạch, bản cọ lam mép ngoài sắc mép trong mất", wrap="RepeatU", even=True)
def beampaint(g, i, N, pal="tim", core="hong", rim="xanh", dark="", edge=.9):
    """pal: lòng ống; core: màng quanh trục; rim: hai mép; dark: khe hở, bỏ trống thì lấy bậc tối nhất của pal hạ thêm."""
    B, K, R = tones(pal), tones(core), tones(rim)
    C, W, H, Y, y, u = strip(N, B[1])
    yy = np.clip(np.abs(y + .06 * cloud(H, W, g, .2, .3)) / edge, 0, 1)
    G = steps(cloud(H, W, g, .16, .3), [B[0], (B[0] + B[1]) / 2, B[1], B[2]], (-.55, .15, .95), .22)
    pk = steps(cloud(H, W, g, .2, .26), [K[0], K[1], K[2]], (-.3, .7), .25)
    G += (pk - G) * (1 - smooth(yy + .1 * cloud(H, W, g, .12, .3), .26, .52))[..., None]
    G += (R[2] - G) * smooth(yy, .6, .84)[..., None] * .85
    C.rgb[:] = G
    C.a[:] = np.clip(.78 + .06 * cloud(H, W, g, .12, .35) + .17 * smooth(yy, .6, .85), .55, .96)
    X = lambda: g.uniform(0, W)
    def arc(v, L, b):                                                    # nét chạy theo dòng, võng một phía
        x, L = X(), L * W
        return [(x, Y(v)), (x + L * .35, Y(v + b)), (x + L * .72, Y(v + b * .7)), (x + L, Y(v - b * g.uniform(.1, .7)))]
    for k in range(9):                                                   # khoảng hở tối: hình hạnh nhân, đặt giữa các mảng
        C.lay(g, arc(g.choice((1, -1)) * g.uniform(.3, .62), g.uniform(.12, .26), g.normal(0, .05)), g.uniform(.05, .1) * H, hexc(dark) if dark else B[0] * .8, g.uniform(.55, .85), g.choice((1, -1)), form=swell((0, 0), (.3, 1), (1, 0)), lost=.9)
    for k in range(9):                                                   # màng hồng to
        C.styl(g, arc(g.uniform(-.36, .36), g.uniform(.26, .5), g.normal(0, .1)), g.uniform(.05, .1) * H, K, .62, g.choice((1, -1)), hi=.5)
    for k in range(6):                                                   # màng lam tím
        C.styl(g, arc(g.choice((1, -1)) * g.uniform(.35, .66), g.uniform(.2, .42), g.normal(0, .1)), g.uniform(.035, .07) * H, (R, B)[g.integers(2)], .7, g.choice((1, -1)), hi=.6)
    for s in (1, -1):                                                    # bản cọ ôm mép: ngoài thẳng và sắc, trong lấn thành lưỡi rồi mất
        for k in range(5):
            w, x, L = g.uniform(.07, .12), (k / 5 + g.uniform(-.05, .05)) * W, g.uniform(.3, .5) * W
            C.lay(g, [(x, Y(s * (edge - w))), (x + L, Y(s * (edge - w)))], w * H * 1.05, [R[2], (R[2] + R[3]) / 2 if k % 2 else R[3]], .92, s, form=anyswell(g, .5), lost=1.2)
        for k in range(5):
            x, L, d = X(), g.uniform(.16, .3) * W, g.uniform(.2, .5)
            C.styl(g, [(x, Y(s * (edge - .05))), (x + L * .4, Y(s * (edge - .1))), (x + L * .75, Y(s * (edge - .12 - d * .5))), (x + L, Y(s * (edge - .1 - d)))], g.uniform(.022, .05) * H, R, .92, s, flank=1.4)
        for k in range(4):
            x, L = X(), g.uniform(.14, .34) * W
            C.lay(g, [(x, Y(s * (edge - .025))), (x + L, Y(s * (edge - .025)))], .012 * H, R[4], .95, 2, form=anyswell(g))
    for k in range(16):                                                  # điểm nhấn: nét ngắn sáng, thưa
        C.lay(g, arc(g.uniform(-.7, .7), g.uniform(.03, .1), g.normal(0, .04)), g.uniform(.006, .014) * H, (R, K)[g.integers(2)][g.integers(3, 5)], .9, 2, form=anyswell(g))
    C.shine(k=(.2, .22), knee=.86)
    return C.rgb, C.a * (1 - smooth(np.abs(y), edge - .004, edge + .022))


@kind("bản cọ trên mặt ống: bốn năm nét sạch, dày mỏng rõ, sườn tối thân sáng", wrap="RepeatU", even=True)
def bandpaint(g, i, N, pal="lam", n=6):
    C, W, H, Y, y, u = strip(N, tones(pal)[1])
    pal = tones(pal)
    for k in range(n):
        w = (.2, .15, .11, .08, .06, .05)[k % 6]
        v, x, L, b = (.0, .38, -.4, .2, -.18, .5)[k % 6] * g.uniform(.8, 1.1), (k * .37 + g.uniform(-.05, .05)) * W, g.uniform(.45, .75) * W, g.normal(0, .09)
        C.styl(g, [(x, Y(v)), (x + L * .35, Y(v + b)), (x + L * .7, Y(v + b * .6)), (x + L, Y(v - b))], w * H * .5, pal, .9, (1, -1)[k % 2], lost=.8)
    for k in range(7):
        v, x, L = g.uniform(-.6, .6), g.uniform(0, W), g.uniform(.06, .16) * W
        C.lay(g, [(x, Y(v)), (x + L, Y(v + g.normal(0, .03)))], g.uniform(.008, .018) * H, pal[4 - k % 2], .95, 2, form=anyswell(g))
    C.shine(k=(.2, .2), knee=.86)
    return C.rgb, C.a * (1 - smooth(np.abs(y), .86, .98))


@kind("lõi stylized: trục trắng liền mạch dày mỏng, màng hồng sạch ôm ngoài, lưỡi rời thân bay chéo", wrap="RepeatU", even=True)
def corepaint(g, i, N, pal="hong"):
    P = tones(pal)
    C, W, H, Y, y, u = strip(N, P[2])
    C.a[:] = .5 * np.exp(-(np.abs(y) / (.4 + around(g, u[0], 3, .05))) ** 2.6)
    for k in range(6):
        v, x, L, b = (.22, -.2, .1, -.3, .3, -.08)[k], (k * .39) * W, g.uniform(.3, .5) * W, g.normal(0, .1)
        C.styl(g, [(x, Y(v * .4)), (x + L * .4, Y(v + b * .4)), (x + L * .75, Y(v + b)), (x + L, Y(v * 1.7))], g.uniform(.06, .11) * H, P, .85, 1 if v > 0 else -1, hi=.8)
    e = np.abs(y - around(g, u[0], 4, .025))                              # trục trắng: một mảng liền, mép gọn
    wd = np.clip(.07 + around(g, u[0], 3, .05) + around(g, u[0], 7, .025), .03, .2)
    m = 1 - smooth(e, wd - .025, wd + .02)
    fl = 1 - smooth(e, wd * 1.25, wd * 2.1 + .05)
    for c, k in ((P[3], fl * .85), (hexc("#ffffff"), m)):
        C.rgb += (c - C.rgb) * k[..., None]
        C.a = 1 - (1 - C.a) * (1 - k)
    for k in range(9):                                                   # lưỡi trắng rời trục
        s, x, L, d = g.choice((1, -1)), g.uniform(0, W), g.uniform(.1, .22) * W, g.uniform(.2, .5)
        C.styl(g, [(x, Y(s * .05)), (x + L * .45, Y(s * .14)), (x + L * .8, Y(s * (.1 + d * .6))), (x + L, Y(s * (.08 + d)))], g.uniform(.018, .038) * H, P, .95, s, lo=2, form=swell((0, .7), (.3, 1), (.6, .4), (1, 0)))
    return C.rgb, C.a * (1 - smooth(np.abs(y), .82, .98))


@kind("dải lụa stylized: một bản sáng dày mỏng, hai sườn tối, vài sợi rời có khe hở, đầu sợi tách ra", wrap="RepeatU", even=True)
def silkpaint(g, i, N, pal="hong", strands=4, film=.3, loose=.5, fat=1., white=1):
    """film: màng trong phủ cả dải; strands: số sợi rời quanh bản chính; loose: đầu sợi tách ra xa bao nhiêu."""
    C, W, H, Y, y, u = strip(N, tones(pal)[1])
    P, mid = tones(pal), around(g, u[0], 2, .06)
    e = np.abs(y - mid)
    C.a[:] = film * (1 - smooth(e, .34, .72)) * np.clip(.8 + around(g, u[0], 2, .3), .3, 1)
    C.rgb += (P[2] - C.rgb) * (.6 * smooth(-(y - mid), -.3, .5))[..., None]
    def run(v0, v1, x, L, n=7):
        t = np.linspace(0, 1, n)
        return [(x + L * s, Y(np.clip(mid[int(x + L * s) % W] + v0 + (v1 - v0) * s ** 2, -.86, .86))) for s in t]
    x = g.uniform(0, W)
    for k in range(2):                                                   # bản chính: hai nét gối nhau cho khép vòng
        C.styl(g, run(-.12, -.12 + .1 * k, x + k * .5 * W, .66 * W), .17 * H * fat, P, .92, -1, lost=.7, form=swell((0, 0), (.14, .5), (.4, 1), (.7, .6), (1, 0)))
    for k in range(strands):                                             # sợi rời: chừa khe hở với bản chính
        s = (1, 1, -1, 1, -1, 1)[k % 6]
        v = s * (.34, .55, .5, .2, .68, .74)[k % 6]
        C.styl(g, run(v, v + s * loose * g.uniform(.05, .3), g.uniform(0, W), g.uniform(.35, .65) * W), (.055, .042, .048, .036, .034, .034)[k % 6] * H * fat, P, .9, s, flank=1.6 if k < 2 else 0, form=anyswell(g))
    for k in range(white):
        C.lay(g, run(-.24, -.22, x + g.uniform(.1, .5) * W, g.uniform(.25, .4) * W), .03 * H * fat, P[4], .95, -1, form=anyswell(g), lost=.7)
    C.shine(k=(.18, .18), knee=.88)
    return C.rgb, C.a * (1 - smooth(np.abs(y), .87, .985))


# ---------- hình lẻ ----------
def sprite(N, ground):
    return Canvas(N, N, ground, 0., wrap=False)


@kind("lưỡi điện lam: mảng trắng lam dày mỏng 1:6, gập góc, có màng tam giác ở chỗ rẽ, đầu móc", n=8)
def clawpaint(g, i, N, pal="lam"):
    L_ = tones(pal)
    C, x, s = sprite(N, L_[2]), N / 2, 1 if (i + i // 4) % 2 else -1
    p = lambda a, b: np.array([x + s * a * N, b * N])
    belly = swell((0, 0), (.16, .75), (.32, 1), (.55, .3), (.75, .22), (1, 0))
    hook = swell((0, .1), (.3, .25), (.62, .55), (.82, 1), (1, 0))
    w, j = N * g.uniform(.052, .072), i % 4
    if j == 0:                                                            # vòm hai chân: nét dày gập xuống, chân kia mảnh
        C.styl(g, [p(-.32, .72), p(-.2, .42), p(-.02, .3), p(.14, .4), p(.2, .62)], w, L_, .97, s, form=hook, lo=2)
        C.styl(g, [p(.0, .3), p(.16, .32), p(.3, .22), p(.36, .1)], w * .6, L_, .95, -s, form=belly, lo=2)
        C.web(g, p(-.06, .32), p(.1, .33), p(.09, .42), w * .5, L_[4])
    elif j == 1:                                                          # tia chẻ ba từ một bụng
        C.styl(g, [p(.05, .92), p(-.03, .7), p(.02, .52)], w * .8, L_, .97, s, form=swell((0, 0), (.6, .5), (1, 1)), lo=2)
        for a, b, k in ((-.22, .2, .9), (.12, .1, 1.), (.3, .34, .55)):
            C.styl(g, [p(.02, .54), p(a * .4, .42), p(a * .9, b + .08), p(a, b)], w * k, L_, .97, s if a > 0 else -s, form=swell((0, 1), (.3, .55), (.62, .75), (1, 0)), lo=2)
        C.web(g, p(-.05, .46), p(.09, .45), p(.02, .6), w * .6, L_[4])
    elif j == 2:                                                          # móc câu cong gắt
        C.styl(g, [p(-.3, .86), p(-.24, .52), p(-.02, .24), p(.2, .24), p(.26, .42), p(.16, .5)], w, L_, .97, -s, form=belly, lo=2)
        C.styl(g, [p(-.22, .56), p(-.06, .5), p(.06, .6)], w * .45, L_, .95, s, form=belly, lo=2)
    else:                                                                 # chữ S vuốt dài
        C.styl(g, [p(.3, .9), p(.02, .74), p(-.12, .5), p(.1, .3), p(.1, .08)], w * 1.1, L_, .97, s, form=belly, lo=2)
        C.styl(g, [p(-.1, .52), p(-.28, .42), p(-.34, .22)], w * .5, L_, .95, -s, form=belly, lo=2)
        C.web(g, p(-.12, .46), p(-.1, .57), p(-.2, .46), w * .4, L_[3])
    for k in range(3):                                                    # vụn văng
        a, b = g.uniform(-.34, .34), g.uniform(.15, .8)
        C.lay(g, [p(a, b), p(a + g.normal(0, .02), b - g.uniform(.04, .09))], N * g.uniform(.006, .012), L_[g.integers(3, 5)], .95, 2, form=anyswell(g))
    C.shine(.014, .05, (.45, .4), .8)
    return C.rgb, C.a


@kind("mạch điện stylized: thân trắng dày mỏng, chỗ gập phình, chỗ rẽ có màng, viền lam mỏng", n=4)
def webpaint(g, i, N, pal="lam"):
    L_, C, segs, node = tones(pal), sprite(N, tones(pal)[2]), [], []
    def grow(p, a, w, l, d):
        q, P = np.array(p, float), [p]
        for _ in range(3):
            a += g.choice((1, -1)) * g.uniform(.25, .7)
            q = q + np.array([math.sin(a), -math.cos(a)]) * l * N / 3 * g.uniform(.7, 1.25)
            P.append(tuple(q))
        segs.append((P, w))
        if d and .12 * N < q[0] < .88 * N and q[1] > .12 * N:
            node.append((q, a, w))
            for s in (1, -1):
                grow(tuple(q), a + s * g.uniform(.45, 1.1), w * g.uniform(.55, .85), l * g.uniform(.6, .85), d - 1)
    while True:                                                           # vẽ lại tới khi cả mạng vươn đủ cao
        segs.clear(), node.clear()
        grow((N * g.uniform(.42, .58), N * .93), g.uniform(-.2, .2), .017, .36, 3)
        if min(q[1] for P, _ in segs for q in P) < .2 * N and len(segs) > 8:
            break
    F = [swell((0, .8), (.2, .5), (.36, .8), (.52, .45), (.68, .75), (.84, .4), (1, .55)) if k < 3 else swell((0, .9), (.35, .4), (.45, .8), (1, 0)) for k in range(len(segs))]
    for col, m, op, sh in ((L_[1], 3., .3, 0), (L_[2], 1.7, .8, 0), (L_[4], 1., .98, 2)):
        for (P, w), f in zip(segs, F):
            C.lay(g, P, N * w * m, col, op, sh, form=f)
    for q, a, w in node:
        d = lambda b, r: q + np.array([math.sin(a + b), -math.cos(a + b)]) * N * w * r
        C.web(g, d(math.pi, 2.4), d(.75, 2.6), d(-.75, 2.6), N * w * .7, L_[4])
    C.shine(.012, .045, (.35, .35), .8)
    y = np.linspace(0, 1, N, dtype=np.float32)[:, None]
    x = np.abs(np.linspace(-1, 1, N, dtype=np.float32))[None]
    return C.rgb, C.a * smooth(y, .02, .12) * (1 - smooth(y, .88, .98)) * (1 - smooth(x, .86, .97))


@kind("nút sáng stylized: bốn cánh lệch dày mỏng, tâm trắng, sườn hồng và lam", n=2)
def nodepaint(g, i, N, pal="hong", second="lam"):
    H_, L_, O = tones(pal), tones(second), N / 2
    C = sprite(N, H_[2])
    Y, X = (np.mgrid[0:N, 0:N].astype(np.float32) + .5) / N - .5
    C.a += (.4 * np.exp(-(X / .15) ** 2 - (Y / .24) ** 2)).astype(np.float32)
    ray = swell((0, 1), (.25, .5), (.45, .34), (1, 0))
    for a, l, w, pal in ((4, .46, .05, H_), (184, .44, .055, H_), (31, .4, .034, H_), (207, .36, .038, H_), (-34, .36, .03, L_), (149, .33, .034, L_), (78, .2, .026, H_), (-97, .17, .024, L_)):
        a = math.radians(a + g.uniform(-7, 7))
        d, k = np.array([math.sin(a), -math.cos(a)]) * N * l, g.uniform(-.12, .12)
        C.styl(g, [(O, O), (O + d[0] * .5 - d[1] * k, O + d[1] * .5 + d[0] * k), (O + d[0], O + d[1])], N * w, pal, .95, g.choice((1, -1)), lo=2, form=ray)
    a = math.radians(14)                                                 # tâm lõm bốn phía như chỗ nhiều nét dồn lại, không phải hình tròn
    p, q = np.abs(X * math.cos(a) + Y * math.sin(a)) / .15, np.abs(Y * math.cos(a) - X * math.sin(a)) / .26
    m = 1 - smooth(p ** .62 + q ** .62, .8, 1.02)
    C.rgb += (1 - C.rgb) * m[..., None]
    C.a = 1 - (1 - C.a) * (1 - m)
    C.shine(.012, .05, (.3, .35), .85)
    return C.rgb, C.a


@kind("vụn nét stylized: gạch bụng lệch, móc cong, dấu tích, hai gạch song song", n=8)
def fleckpaint(g, i, N, pals=("lam", "hong", "nhat", "hong")):
    pal, O, j, s = tones(pals[i % len(pals)]), N / 2, i % 4, (1 if i < 4 else -1)
    C = sprite(N, pal[3])
    f = swell((0, 0), (.22, 1), (.5, .5), (1, 0))
    go = lambda P, w, sh=1: C.styl(g, P, w, pal, .97, sh, form=f, lo=2, flank=1.7)
    if j == 0:
        go([(O, N * .92), (O + s * N * .03, O), (O, N * .08)], N * .1, s)
    elif j == 1:
        go([(O - s * N * .1, N * .9), (O + s * N * .12, N * .55), (O - s * N * .16, N * .12)], N * .1, s)
    elif j == 2:
        go([(O, N * .9), (O + s * N * .02, N * .28)], N * .085, s)
        go([(O + s * N * .02, N * .32), (O + s * N * .2, N * .5)], N * .06, -s)
    else:
        for d, l in ((-.1, .8), (.1, .5)):
            go([(O + s * N * d, N * (.5 + l * .5)), (O + s * N * d * .7, N * (.5 - l * .5))], N * .06, s)
    C.shine(.02, .06, (.35, .3), .85)
    return C.rgb, C.a


# ---------- cầu, chùm lóe, mảng lửa, thoi, màn lụa ----------
def grid(N):
    Y, X = (np.mgrid[0:N, 0:N].astype(np.float32) - N / 2 + .5) / (N / 2)
    return X, Y, np.hypot(X, Y)


def bands(C, d, cols, cuts, w=.03):
    """tô các bậc tông sạch theo khoảng cách d: cols[0] trong cùng"""
    C.rgb[:] = cols[0]
    for c, k in zip(cols[1:], cuts):
        C.rgb += (c - C.rgb) * soft(d, k - w, k + w)[..., None]


@kind("quả cầu stylized: vỏ trong sẫm, lưỡi liềm lồng nhau, lõi trắng lệch tâm, viền mảnh đứt quãng", n=2, even=True)
def orbpaint(g, i, N, pal="cau", size=.62):
    P, S, R = tones(pal), N / 2, size
    C = sprite(N, P[1])
    X, Y, q = grid(N)
    lx, ly = ((-.16, .02), (-.08, -.1))[i % 2]
    bands(C, np.hypot(X - lx * R / .6, (Y - ly) * 1.12) / R + .07 * np.sin(3 * np.arctan2(Y, X) + i), [P[4], P[3], P[2], P[1]], (.26, .46, .8))
    C.a[:] = .93 * (1 - soft(q, R * .975, R))
    arc = lambda r, a, s: [(S + S * R * r * math.cos(a + s * t), S + S * R * r * math.sin(a + s * t)) for t in np.linspace(0, 1, 9)]
    for r, a, s, w, k in ((.84, .5, 1.9, .085, 1), (.8, 3.3, 1.5, .06, 1), (.6, -1.4, 1.7, .05, 2), (.62, 2.0, 1.2, .035, 2), (.4, .2, 2.2, .03, 3)):
        C.styl(g, arc(r, a + i * .9 + g.normal(0, .1), s), N * w * .5, P, .9, -1, lo=k, form=swell((0, 0), (.3, .7), (.55, 1), (1, 0)), flank=1.3)
    for a, s in ((-2.6, 1.5), (-.7, 1.1), (1.0, 1.7)):
        C.lay(g, arc(.965, a + g.normal(0, .12), s), N * .008, P[4], .95, 2, form=swell((0, 0), (.4, 1), (1, 0)))
    C.lay(g, [(S + S * lx * R, S + S * ly * R), (S + S * R * .4, S + S * (ly - .05) * R), (S + S * R * .9, S + S * (ly - .02) * R)], N * .02, P[4], .9, 2, form=swell((0, 1), (.4, .5), (1, 0)))
    C.shine(.012, .04, (.35, .3), .85)
    return C.rgb, C.a


@kind("chùm lóe stylized: lõi trắng nhỏ, cánh to nhỏ hai sắc, tia mảnh xen giữa, quầng tách bậc", n=4, even=True)
def flashpaint(g, i, N, pal="hong", second="tim", rays=11, core=.1, fat=1., body=.9):
    """fat: bề ngang cánh, 1 ra ngôi sao rõ cánh, 0.4 ra chùm tia mềm có lõi; body: độ đặc của quầng, trên 0.6 thì đọc ra cái đĩa."""
    P, Q, S = tones(pal), tones(second), N / 2
    C = sprite(N, P[1])
    X, Y, q = grid(N)
    th = np.arctan2(Y, X)
    d = q * (1 + .13 * np.sin(3 * th + g.uniform(0, 6)) + .09 * np.sin(7 * th + g.uniform(0, 6)))
    bands(C, d, [P[4], P[3], P[2], Q[1]], (core * 1.25, core * 2.3, core * 3.9), .035)
    C.a[:] = np.clip(1.15 * body * np.exp(-(d / .3) ** (1.7 if body > .6 else 1.2)), 0, .9) * (1 - soft(q, .75, .95))
    at = lambda r, a: (S + S * r * math.cos(a), S + S * r * math.sin(a))
    for k in range(rays):                                                  # cánh: bụng ở một phần ba, ngọn nhọn, hơi cong
        a, L, c = k * 2.39996 + g.normal(0, .12), g.choice((.42, .58, .74, .92)) * g.uniform(.9, 1.03) * (.55 + .45 * min(1, fat)), g.normal(0, .1)
        pl = P if k % 3 else Q
        C.styl(g, [at(core * .5, a), at(L * .45, a + c * .4), at(L, a + c)], N * g.choice((.012, .02, .034)) * (.6 + .5 * L) * fat, pl, .6 + .35 * min(1, fat), 1 if k % 2 else -1, lo=2 if k % 3 else 1, lost=1., form=swell((0, .55), (.3, 1), (.6, .42), (1, 0)))
    for k in range(rays + 6):
        a, r0 = g.uniform(0, TAU), g.uniform(.1, .3)
        L = r0 + g.uniform(.12, .5) * (.5 + .5 * min(1, fat))
        C.lay(g, [at(r0, a), at((r0 + L) / 2, a + .01), at(min(L, .94), a)], N * g.uniform(.0035, .008), P[4] if k % 3 else P[3], .95, 2, form=anyswell(g))
    m = 1 - soft(d, core * .55, core * 1.15)
    C.rgb += (P[4] - C.rgb) * m[..., None]
    C.a = np.maximum(C.a, m)
    C.shine(.012, .045, (.3, .25), .85)
    return C.rgb, C.a * (1 - soft(q, .9, .985))


@kind("mảng lửa vụn stylized: than đỏ loang tách bậc, mảnh lửa ngắn văng từ tâm thành từng cụm, đầu nhọn", n=2, even=True)
def shardpaint(g, i, N, pal="lua", clumps=5, n=70):
    P, S = tones(pal), N / 2
    C = sprite(N, P[0])
    X, Y, q = grid(N)
    th, A = np.arctan2(Y, X), [TAU * k / clumps + g.normal(0, .3) for k in range(clumps)]
    reach = .3 + .42 * sum(np.exp((np.cos(th - a) - 1) * 5) * g.uniform(.6, 1.1) for a in A).clip(0, 1) + .05 * np.sin(9 * th + i)
    d = q / reach
    bands(C, d, [P[2], P[1], P[0]], (.34, .66), .05)
    C.a[:] = .78 * (1 - soft(d, .55, 1.05))
    at = lambda r, a: (S + S * r * math.cos(a), S + S * r * math.sin(a))
    for k in range(n):
        a = A[k % clumps] + g.normal(0, .34)
        r0 = g.uniform(.05, .62) * (1 if k % 4 else .5)
        L = g.choice((.08, .14, .24, .36)) * g.uniform(.8, 1.2)
        r1, c = min(.93, r0 + L), g.normal(0, .16)
        lo = 2 if r0 < .28 else 1
        if L > .18:
            C.styl(g, [at(r0, a), at((r0 + r1) / 2, a + c * .3), at(r1, a + c)], N * g.uniform(.011, .024), P, .96, 1 if k % 2 else -1, lo=lo, form=anyswell(g))
        else:
            C.lay(g, [at(r0, a), at(r1, a + c)], N * g.uniform(.005, .012), P[min(4, lo + 1 + k % 2)], .95, 2, form=anyswell(g))
    C.shine(.012, .05, (.35, .35), .8)
    return C.rgb, C.a * (1 - soft(q, .88, .98))


@kind("thoi lửa stylized: bụng giữa, hai đầu nhọn, viền đậm một mép, ruột gần trắng", n=8)
def spindlepaint(g, i, N, pal="cam", thin=.12, pals=None):
    """pals: danh sách bảng màu, mỗi ô một bảng, để một lớp ra nhiều sắc."""
    P, x = tones(pals[i % len(pals)] if pals else pal), N / 2
    C = sprite(N, P[1])
    m, w, c, s = g.uniform(.34, .6), N * thin * g.uniform(.75, 1.3), N * g.uniform(.008, .026) * g.choice((1, -1)), 1 if i % 2 else -1
    lens = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** (math.log(.5) / math.log(m))) ** 1.25
    for a, b, k, off, col, sharp in ((.05, .95, 1.5, 0, P[1], 0), (.06, .94, 1., .16, P[2], s), (.13, .84, .64, .22, P[3], s), (.22, .7, .34, .26, P[4], 2)):
        C.lay(g, [(x, N * a), (x + c + s * w * off, N * (a + b) / 2), (x, N * b)], w * k, col, .97 if sharp else .6, sharp, form=lens, hair=0, dry=0, head=.01, lost=.4 if sharp else 1.2)   # mảng ngoài mềm: không ra viền cứng
    if i % 4 == 3:
        C.lay(g, [(x - s * w * 1.3, N * .5), (x - s * w * 1.45, N * .72)], w * .16, P[2], .9, 2, form=anyswell(g))
    C.shine(.02, .06, (.4, .45), .7)
    return C.rgb, C.a


@kind("màn lụa hai sắc: thân mỏng trong, một nửa sắc này một nửa sắc kia, thớ mềm, vài sợi sáng dày mỏng", wrap="RepeatU", even=True)
def veilpaint(g, i, N, pal="tim", second="ngoc", film=.5, strands=4):
    A, B = tones(pal), tones(second)
    C, W, H, Y, y, u = strip(N, A[1])
    mid = around(g, u[0], 2, .1)
    e, turn = y - mid, .22 * around(g, u[0], 2, .6)
    k = soft(e + turn, -.22, .3)[..., None]
    C.rgb[:] = A[2] * (1 - k) + B[2] * k
    C.rgb += (A[1] - C.rgb) * (.75 * soft(-e, .18, .6))[..., None]
    C.a[:] = film * (1 - soft(np.abs(e), .16, .84)) * np.clip(.82 + around(g, u[0], 3, .3), .35, 1)
    def run(v0, v1, x, L):
        return [(x + L * s, Y(np.clip(mid[int(x + L * s) % W] + v0 + (v1 - v0) * s, -.82, .82))) for s in np.linspace(0, 1, 7)]
    for j in range(7):                                                     # thớ: nét to, mềm, gần cùng tông với nền
        v = -.5 + j * .17 + g.normal(0, .04)
        P = A if v < .05 else B
        C.lay(g, run(v, v + g.normal(0, .08), g.uniform(0, W), g.uniform(.5, .85) * W), g.uniform(.045, .1) * H, P[2 + j % 2], .55, (1, -1)[j % 2], form=anyswell(g), lost=1.2, cover=.55)
    for j in range(strands):
        v = (-.2, .12, -.42, .36, .55)[j % 5]
        C.styl(g, run(v, v + g.uniform(-.12, .12), g.uniform(0, W), g.uniform(.45, .75) * W), (.05, .036, .026, .03, .02)[j % 5] * H, A if v < 0 else B, .92, 1 if v < 0 else -1, form=anyswell(g), flank=0, lost=.8)
    C.shine(k=(.2, .2), knee=.85)
    return C.rgb, C.a * (1 - soft(np.abs(y), .8, .98))


# ---------- tia điện và tia năng lượng: mỗi loại một dáng, vẽ trọn cả tia trong một ô, chân ở đáy ô ----------
def halo(C, col, near=.01, far=.04, k=(.6, .3)):
    """Quầng ôm sát nét, một màu đậm; không làm nhạt thân tia."""
    m = C.a.copy()
    b = np.clip(blur(m, C.W * near) * k[0] * 1.5 + blur(m, C.W * far) * k[1] * 2.2, 0, .85)
    a = 1 - (1 - m) * (1 - b)
    C.rgb = (C.rgb * m[..., None] + np.asarray(col, np.float32) * (a - m)[..., None]) / np.maximum(a, 1e-4)[..., None]
    C.a = a


def kinked(g, N, a, b, corners=4, sway=.2):
    """Khung tia sét từ a tới b: khúc dài khúc ngắn lệch hẳn nhau, có khúc gần như chạy ngang, góc gập gắt."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    n = np.array([-d[1], d[0]])
    s, u, Q = g.choice((1, -1)), np.cumsum(g.dirichlet(np.full(corners + 1, 1.3)))[:-1], [a]
    for t in u:
        Q.append(a + d * t + n * s * sway * g.uniform(.3, 1))
        s = -s if g.random() < .82 else s
    return Q + [b]


def stair(g, a, b, n=8):
    """Khung sét thật: leo bậc thang về một phía. Khúc dài chạy gần đúng hướng, khúc ngắn bẻ ngang, lệch khỏi trục rất ít."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    r, s, Q = 0., g.choice((1, -1)), [np.zeros(2)]
    for k in range(n + 1):
        long = (k % 2 == 0) != (g.random() < .18)
        r = s * g.uniform(.12, .5) if long else -s * g.uniform(.65, 1.3)
        s = -s if g.random() < .3 else s
        Q.append(Q[-1] + np.array([math.cos(r), math.sin(r)]) * (g.uniform(.8, 1.5) if long else g.uniform(.35, .75)))
    Q, d = np.array(Q), b - a
    c, e = Q[-1], np.array([[d[0], -d[1]], [d[1], d[0]]])
    m = np.array([[c[0], c[1]], [-c[1], c[0]]]) / (c @ c)                    # xoay và co để điểm cuối trùng b
    return [a + e @ (m @ q) for q in Q]


def limb(C, g, Q, w, K, P, web=1., bend=.07, body=4):
    """Một thân điện: khúc nào cũng thắt giữa và hơi cong, góc nào cũng phình và có màng."""
    unit = lambda v: v / max(np.hypot(*v), 1e-6)
    for a, b, ka, kb in zip(Q[:-1], Q[1:], K[:-1], K[1:]):
        L, t = np.hypot(*(b - a)), unit(b - a)
        m = (a + b) / 2 + np.array([-t[1], t[0]]) * L * g.normal(0, bend)
        top = max(ka, kb, .05)
        C.lay(g, [a - t * w * ka * .6, m, b + t * w * kb * .6], w * top, [P[body - 1] * .4 + P[body] * .6, P[body]], .98, 2, hair=0, dry=0, head=.001, tone=0, form=swell((0, ka / top), (.5, min(ka, kb) / top * g.uniform(.6, .9)), (1, kb / top)))
    for p, c, q, k in zip(Q[:-2], Q[1:-1], Q[2:], K[1:-1]):
        r = min(w * k * 2.3 * web, .45 * min(np.hypot(*(p - c)), np.hypot(*(q - c))))
        C.web(g, c + unit(p - c) * r, c, c + unit(q - c) * r, w * k * .62, P[body])


@kind("tia sét stylized: khúc dài ngắn lệch nhau, góc phình có màng và mấu thừa, thân thắt giữa, nhánh mảnh, vụn rời, quầng ôm sát", foot=True, n=8)
def boltpaint(g, i, N, pal="set", fat=.021, corners=4, sway=.2, branches=2, bend=.07, glow=1., steps=0):
    """steps > 0: khung bậc thang chừng ấy góc, gốc dày ngọn mảnh (sét to đọc từ xa); fat: nửa bề ngang ở góc phình; corners, sway: gập nhiều hay ít, rộng hay hẹp; bend lớn thì thân lượn mềm; glow 0 thì là tia mảnh không quầng."""
    P, w = tones(pal), N * fat * g.uniform(.85, 1.2)
    C, at = sprite(N, P[1]), lambda x, y: np.array([x * N, y * N])
    unit = lambda v: v / max(np.hypot(*v), 1e-6)
    Q = kinked(g, N, at(.5, .96), at(.5 + g.normal(0, .03), .07), corners + (i % 3 == 0) - (i % 4 == 3), sway)
    K = [.6] + [float(g.choice((.5, .7, .95))) for _ in Q[1:-1]] + [.1]
    if steps:
        Q = stair(g, at(.5, .96), at(.5 + g.normal(0, .03), .05), steps + i % 3 - 1)
        K = [float(np.interp(k / (len(Q) - 1), (0, .55, .85, 1), (1.05, .85, .5, .1)) * g.uniform(.75, 1.15)) for k in range(len(Q))]
        K[-1] = .08
    K[1 + i % (len(Q) - 2)] = 1.15                                          # một góc phình hẳn: chỗ mắt nhìn vào
    limb(C, g, Q, w, K, P, bend=bend)
    for k in range(1, len(Q) - 1):                                         # mấu thừa: nét đi quá góc một chút rồi mới gập
        if (k + i) % 2 == 0:
            t = unit(Q[k] - Q[k - 1])
            C.lay(g, [Q[k], Q[k] + t * N * g.uniform(.025, .06) * (.55 if steps else 1)], w * K[k] * .8, P[4], .97, 2, hair=0, dry=0, head=.001, form=swell((0, 1), (.4, .5), (1, 0)))
    for k in range(branches):                                              # nhánh: rẽ từ góc, mảnh bằng nửa thân, tự gập một lần
        j = 1 + (i + 2 * k) % (len(Q) - 2)
        t, s = unit(Q[j + 1] - Q[j - 1]), 1 if (k + i) % 2 else -1
        d = unit(t + s * np.array([-t[1], t[0]]) * g.uniform(.7, 1.4)) * N * (g.uniform(.07, .16) if steps else g.uniform(.13, .27))
        B = [Q[j], *[np.clip(p, N * .05, N * .95) for p in kinked(g, N, Q[j], Q[j] + d, 1 + k % 2, .22)[1:]]]
        limb(C, g, B, w * .55, [1.1] + [.8] * (len(B) - 2) + [.08], P, bend=bend * 1.4)
        C.web(g, Q[j] + unit(d) * w * 3, Q[j], Q[j] + t * w * 3, w * .6, P[4])
    if i % 4 == 1:                                                         # khép thành ô tam giác rồi đi tiếp
        a, b = Q[1], Q[2]
        c = (a + b) / 2 + np.array([-(b - a)[1], (b - a)[0]]) * .42
        limb(C, g, [a, c, b], w * .6, [.9, 1., .7], P, bend=.03)
    if i % 4 == 2 and not steps:                                           # ngọn chẻ như vương miện
        for s in (-1, 1):
            C.lay(g, [Q[-1] + [0, N * .02], Q[-1] + [s * N * .035, -N * .015]], w * .6, P[4], .95, 2, hair=0, dry=0, form=swell((0, 1), (1, 0)))
    j = int(np.argmax(K[:-1]))
    if fat > .012:                                                         # khe mảnh chạy trong khúc dày nhất: hai sợi chập làm một
        a, b = Q[j], Q[j + 1]
        C.lay(g, [a * .75 + b * .25, (a + b) / 2 + w * .12, a * .35 + b * .65], w * .16, P[2], .8, 2, hair=0, dry=0, form=anyswell(g))
    for _ in range(3):                                                     # vụn rời
        a, r = Q[int(g.integers(1, len(Q)))] + g.normal(0, N * .07, 2), g.uniform(0, TAU)
        a = np.clip(a, N * .08, N * .92)
        C.lay(g, [a, a + np.array([math.cos(r), math.sin(r)]) * N * g.uniform(.02, .05)], w * g.uniform(.3, .55), P[4], .95, 2, hair=0, dry=0, form=anyswell(g))
    if glow:
        halo(C, P[1], .009, .032, (.62 * glow, .3 * glow))
    return C.rgb, C.a * frame(N, N, .025)


@kind("sét nóng chẻ gốc: hai ba chân mảnh từ nguồn chập lại, ngọn phình như mũi giáo, viền san hô", foot=True, n=8)
def hotpaint(g, i, N, pal="nong", fat=.024):
    P, w = tones(pal), N * fat * g.uniform(.8, 1.2)
    C, at = sprite(N, P[1]), lambda x, y: np.array([x * N, y * N])
    s = 1 if i % 2 else -1
    J, T = at(.5 + s * g.uniform(.03, .1), g.uniform(.4, .66)), at(.5 - s * g.uniform(.0, .08), .06)
    M = J * .45 + T * .55 + [s * N * g.uniform(-.015, .035), 0]
    legs = [[at(.5, .97), at(.5 - s * g.uniform(.03, .08), g.uniform(.74, .86)), J]]                  # chân chính gãy nhẹ một lần
    if i % 4 != 2:                                                         # chân phụ mảnh hơn, chập vào thấp hơn hoặc cao hơn
        z = J + (T - J) * g.uniform(-.12, .16)
        legs.append([at(.5 + s * g.uniform(.05, .13), .97), z + [s * N * g.uniform(.05, .1), N * g.uniform(.12, .22)], z])
    spear = swell((0, .5), (.25, .42), (.6, 1), (.8, .7), (1, 0))
    for off, col, ww, op in ((0, P[1], 1.4, .8), (0, P[2], 1.2, .95), (.1, P[3], .95, .98), (.18, P[4], .55, .98)):
        for k, q in enumerate(legs):
            C.lay(g, q, w * (.5, .3)[k] * ww, col, op, 2, hair=0, dry=0, head=.001, form=swell((0, .25), (.4, .75), (.6, .5), (1, 1.)))
        C.lay(g, np.array([J, M, T]) + [[0, 0], [s * w * off, 0], [0, N * .03 * off]], w * ww, col, op, 2 if off == 0 else s, hair=0, dry=0, head=.001, lost=.5, form=spear)
    if len(legs) > 1:
        C.web(g, legs[0][1] * .25 + J * .75, legs[1][1] * .25 + legs[1][2] * .75, J, w * .4, P[4])
    if i % 3 == 0:                                                         # nhánh gãy ngang ở lưng
        e = J + np.array([s * N * .19, -N * g.uniform(.02, .12)])
        limb(C, g, [J, (J + e) / 2 + [0, N * .035], e], w * .36, [.9, .8, .1], P, bend=.05)
    halo(C, P[0], .012, .045, (.6, .34))
    return C.rgb, C.a * frame(N, N, .025)


@kind("gai năng lượng: chân rộng tan vào nguồn, thân cong nhẹ, mút kim ngả màu; một phần tư chẻ chữ Y có màng ở chạc", foot=True, n=8)
def thornpaint(g, i, N, pal="nong", fat=.05):
    P, w, s = tones(pal), N * fat * g.uniform(.7, 1.25), 1 if i % 2 else -1
    C, at = sprite(N, P[2]), lambda x, y: np.array([x * N, y * N])
    top, bow = at(.5 + s * g.uniform(0, .05), g.uniform(.05, .2)), s * N * g.uniform(.015, .05)
    Q = [at(.5, .97), at(.5, .6) + [bow, 0], top]
    thorn = swell((0, .9), (.25, 1), (.6, .5), (1, 0))
    for off, k, col, side, op in ((0, 1.5, P[1], 0, .5), (.1, 1.05, P[2], s, .95), (.2, .7, P[3], s, .95), (.24, .36, P[4], 2, .98)):
        C.lay(g, np.array(Q) + [[0, 0], [s * w * off, 0], [0, N * .1 * off]], w * k, col, op, side, hair=0, dry=0, head=.001, lost=.6 if side else 1.2, form=thorn)
    if i % 4 == 1:
        j = at(.5, .62) + [bow, 0]
        e = j + np.array([-s * N * .12, -N * g.uniform(.2, .3)])
        limb(C, g, [j, e], w * .5, [1.1, .05], P, bend=.05)
        C.web(g, j + (e - j) * .3, j, j + (top - j) * .22, w * .4, P[4])
    halo(C, P[0], .012, .04, (.35, .22))
    Y = np.arange(N, dtype=np.float32)[:, None] / N
    C.a *= 1 - .8 * soft(Y, .72, .97)
    return C.rgb, C.a * frame(N, N, .025)


@kind("tia năng lượng mềm: màn mỏng xòe từ chân, một mép sắc một mép mất, vài thớ sáng dài ngắn, ngọn tan", foot=True, n=6)
def raypaint(g, i, N, pal="nhat", spread=.13, strands=6, body=.5):
    """spread: nửa bề ngang ở ngọn; body: độ đặc của màn. Tia lụa dài: spread nhỏ, strands nhiều; tia ở lõi: spread to, strands ít."""
    P, s = tones(pal), 1 if i % 2 else -1
    C, at = sprite(N, P[2]), lambda x, y: (x * N, y * N)
    W, c, L = spread * g.uniform(.75, 1.25), s * g.uniform(.0, .06), (.03, .16, .3)[i % 3]
    mid = lambda t: .5 + c * math.sin(math.pi * t)
    for k in range(3):                                                     # màn: ba lớp mỏng lệch nhau, không lớp nào đặc
        o = (-.35, .1, .5)[k] * W * s
        C.lay(g, [at(mid(t) + o * t, .97 - (.97 - L) * t) for t in (0, .35, .7, 1)], N * W * (.75, .6, .42)[k], [P[3], P[1 + (k + i) % 2]], body * (.7, .8, .9)[k], (s, 0, 0)[k], hair=0, dry=0, lost=(1.5, 1., 1.)[k], form=swell((0, .14), (.5, .7), (.85, 1), (1, .8)))
    for k in range(strands):
        o, t0, t1 = g.uniform(-.8, .8) * W, g.uniform(0, .3), g.uniform(.6, 1.)
        C.lay(g, [at(mid(t) + o * t, .97 - (.97 - L) * t) for t in np.linspace(t0, t1, 5)], N * g.choice((.0035, .006, .011)), P[3 + k % 2], .85, (1, 2, -1)[k % 3], hair=0, dry=0, form=anyswell(g))
    Y = np.arange(N, dtype=np.float32)[:, None] / N
    C.a *= soft(Y, L * .6, L + .34) * (1 - .55 * soft(Y, .8, .97) * 0)
    C.shine(.012, .04, (.25, .2), .85)
    return C.rgb, C.a * frame(N, N, .025)


# ---------------------------------------------------------------- nét trọn: một ô là một dải từ đuôi tới đầu, dùng với `uv: "stroke"`
@kind("dải lụa vẽ trọn một nét: đuôi mờ xẻ thớ, vai dày loang màu nước, một mép sắc một mép tơi, chỗ gập có khe tối, đầu sáng rồi nhọn", n=4, even=True)
def ribbonpaint(g, i, N, pal="ngoc", asp=4, fat=.62, film=.62, splay=1., rim=1., grain=0., folds=2, strokes=7, lead=.68, sway=.1, bright=1., loose=3):
    """asp: dài chia rộng của ô; fat: phần bề rộng ô mà vai dải chiếm; film: độ đục của màng; splay: đuôi xẻ nhiều hay ít; rim: độ rõ của mép sắc;
    grain: thớ cọ khô (0 lụa ướt, 1 sương cọ khô); folds: số chỗ gập; lead: vai dày nằm ở đâu trên chiều dài; sway: dải uốn trong ô; loose: nét rời chạy kèm."""
    P = tones(pal)
    W, H = N, int(round(N / asp))
    C = Canvas(H, W, P[1], 0., wrap=False)
    m = .035                                                               # chừa hai đầu ô
    s, a, ph = (1, -1)[i % 2], np.clip(lead + g.uniform(-.09, .07), .3, .82), g.uniform(0, 6.28)
    u, yy = np.arange(W, dtype=np.float32) / W, np.arange(H, dtype=np.float32)[:, None] / H
    t = np.clip((u - m) / (1 - 2 * m), 0, 1)
    kx, ky = np.array([0, a * .3, a * .62, a * .85, min(a * 1.12, .93), (a + 2) / 3, 1]), np.array([.03, g.uniform(.26, .38), g.uniform(.7, .88), .97, .98, g.uniform(.6, .74), .02])
    F = np.interp(np.linspace(0, 1, 257), kx, ky)
    F = np.convolve(np.pad(F, 24, 'edge'), np.hanning(49) / np.hanning(49).sum(), 'valid')          # vai tròn, không nhọn như hình thoi
    half = lambda x: np.interp(np.clip(x, 0, 1), np.linspace(0, 1, 257), F) * fat * .5
    mid = lambda x: .5 + sway * (.75 * np.sin(x * 3.3 + ph) + .25 * np.sin(x * 7.1 + ph * 2)) * .5
    c, h = mid(t)[None], np.maximum(half(t), .012)[None]
    q = (yy - c) / h * s                                                   # -1 mép tơi, +1 mép sắc
    # màng: loang màu nước kéo theo dòng, tỉ lệ dọc ngang chừng 3:1; vũng đậm, viền vũng sáng
    n1, n2, n3 = noise(H, W, W * .085, H * .13, g), noise(H, W, W * .035, H * .055, g), noise(H, W, W * .05, H * .018, g)
    q1 = q + .16 * n1 + .07 * n2
    torn = np.clip(noise(H, W, W * .045, H * .05, g) * .22 * (1.25 - t), -.5, .5)
    body = soft(q1 + torn, -1.12, -.35) * (1 - soft(q + .02 * n1, .86, 1.0))
    wash = .30 + .42 * t + .2 * n1 * .6 + .1 * n2 + .16 * q
    C.rgb[:] = steps(np.clip(wash, -.2, 1.3), [P[0], P[1], (P[1] + P[2]) / 2, P[2], P[3]], (.26, .46, .66, .92 / max(bright, .3)), .13)
    pool = np.exp(-((n1 + .5 * n2 - .15) / .16) ** 2)
    C.a[:] = np.clip(body * film * (.42 + .5 * soft(t, .02, a) + .2 * n1 * .7 + .1 * n2) * (1 - soft(t, .93, 1)) * soft(t, .02, .16), 0, .94)
    C.rgb += (P[3] - C.rgb) * (pool * .16 * body)[..., None]
    C.a += (1 - C.a) * pool * body * .06 * film
    if grain:                                                              # cọ khô: rãnh hở chạy dọc theo dòng
        k = soft(n3 + .35 * n1, -.55, .75)
        C.a *= 1 - grain * (1 - k) * .85
        C.rgb += (P[3] - C.rgb) * (soft(n3, .5, 1.6) * .5 * grain * body)[..., None]

    def flow(v0, v1, a0, a1, bow=0.):                                      # đường chạy theo dải: v là chỗ đứng giữa hai mép, tự chụm lại ở hai đầu
        x = np.linspace(a0, a1, 7)
        v = v0 + (v1 - v0) * (x - a0) / (a1 - a0) + bow * np.sin(np.linspace(0, math.pi, 7))
        return np.stack([(m + x * (1 - 2 * m)) * W, (mid(x) + s * v * np.maximum(half(x), .02)) * H], 1)
    belly = lambda k: swell((0, 0), (k * .6, .55), (k, 1), ((k + 1) / 2, .5), (1, 0))
    T = fat * H * .5
    for k in range(int(round(4 * splay))):                                 # đuôi xẻ: mấy lưỡi tách ra ngoài dải rồi chụm vào vai
        v = np.linspace(-1.5, 1.25, int(round(4 * splay)))[k] + g.normal(0, .1)
        x = np.linspace(g.uniform(0, .12), g.uniform(.45, .7), 6)
        e = np.stack([(m + x * (1 - 2 * m)) * W, (mid(x) + s * v * (half(x) * .6 + .3 * fat * .5 * (1 - (x - x[0]) / (x[-1] - x[0])) ** 1.4)) * H], 1)
        C.lay(g, e, T * g.uniform(.07, .16), [P[1], P[2]], .5, g.choice((1, -1)), hair=.05 + .3 * grain, dry=.1, form=belly(g.uniform(.5, .75)), lost=1.3)
    for k in range(strokes):                                               # mảng lớn chồng lên nhau, dày mỏng chênh năm lần
        v, L = -.72 + 1.4 * (k + .5) / strokes + g.normal(0, .08), g.uniform(.38, .72)
        a0 = np.clip(a - L * g.uniform(.45, .8), .02, .96 - L)
        C.styl(g, flow(v, v + g.normal(0, .22), a0, a0 + L, g.normal(0, .14)), T * g.uniform(.07, .24) * (6.5 / max(strokes, 3)) ** .6 * (1.2 if v > 0 else .85), P, .36 + .3 * (v > -.1) * bright, 1, form=belly(g.uniform(.4, .72)), hi=.45 * bright, lost=1.4, flank=1.5)
    for k in range(folds):                                                 # chỗ gập: một khe tối hình hạnh nhân kẹp giữa hai lưỡi sáng bắt chéo
        x, L, v = np.clip(a + (.17 * (k - (folds - 1) / 2) * 2 + g.uniform(-.05, .05)), .2, .8), g.uniform(.2, .34), g.uniform(-.35, .25)
        C.lay(g, flow(v - .1, v + .12, x - L / 2, x + L / 2), T * g.uniform(.1, .17), P[0], .62, 0, hair=0, form=swell((0, 0), (.4, 1), (1, 0)), cover=0)
        C.styl(g, flow(v - .3, v + .42, x - L * .75, min(.97, x + L * .7)), T * g.uniform(.05, .09), P, .8 * bright, 1, form=belly(.6), hi=.8, lost=1.)
    if rim:                                                                # mép sắc: hai ba nét gối nhau, dày nhất ở vai, đứt quãng ở đuôi
        for a0, a1, w, v in ((.08, .66, .09, .9), (.3, .985, .17, .84), (.5, .96, .07, .6)):
            C.lay(g, flow(v, v, a0 + g.uniform(-.03, .03), min(.985, a1 + g.uniform(-.03, .03))), T * w * rim, [P[2 + (a0 > .2)], P[4]], .92, 1, hair=.02 + .2 * grain, dry=.05, form=belly(g.uniform(.55, .72)), lost=1.3)
        for k in range(3):                                                 # mép tơi: viền mảnh đứt đoạn
            a0 = g.uniform(.18, .6)
            C.lay(g, flow(-.86 + g.normal(0, .06), -.8 + g.normal(0, .08), a0, a0 + g.uniform(.14, .3)), T * g.uniform(.02, .045), P[2 + k % 2], .7, 0, hair=.05, form=anyswell(g))
    for k in range(loose):                                                 # nét rời chạy kèm, đứng hẳn ngoài mép
        a0, v = g.uniform(.12, .66), g.choice((-1, -1, 1)) * g.uniform(1.12, 1.38)
        C.styl(g, flow(v, v * g.uniform(.86, 1.02), a0, a0 + g.uniform(.12, .26)), T * g.uniform(.025, .06), P, .75, 1, form=anyswell(g), hi=.7, flank=1.2)
    for k in range(18):                                                    # lấm tấm dọc mép tơi
        x = g.uniform(.1, .95)
        z, r = flow(-g.uniform(.7, 1.5), 0, x, x + .01)[0], T * g.uniform(.008, .03)
        C.lay(g, [z, z + [r * g.uniform(1.5, 4), g.normal(0, r)]], r, P[3 + (g.random() < .4)], .8, 0, hair=0, form=swell((0, .4), (.5, 1), (1, .3)))
    C.shine(.005, .02, (.3, .2), .8)
    e = np.minimum(yy, 1 - yy) * soft(np.minimum(u, 1 - u), 0, .03)[None] ** .5
    return np.clip(C.rgb, 0, 1).astype(np.float32), (np.clip(C.a, 0, 1) * soft(e, 0, .05)).astype(np.float32)


# ---------------------------------------------------------------- đồ nét từ ref rồi vẽ lại sạch
@kind("đồ nét ref: nắn thẳng từng nét đã khai trong style.json, vẽ lại thành mảng sạch có bậc tông; quầng và nhòe để shader", n=4, even=True)
def refpaint(g, i, N, regions=(), style="style.json", asp=6, step=.45, gain=1.15, passes=5, crisp=1., lo=.08, specks=.07, flow=.1, pal=None, up=0, foot=0, rim=None):
    """regions: id trong style.json, mỗi ô một nét, hết thì quay vòng và lật mặt. asp: dài chia rộng của nét. pal: năm mã màu tối → sáng để thay màu của ref.
    up: dựng nét đứng lên, đầu nhọn ở trên. foot: chân nằm sát mép dưới của ô để cắm vào mặt."""
    import json
    import style as st
    import paint
    J = json.loads((paint.FOLDER / style).read_text(encoding="utf-8"))
    R = {q["id"]: q for q in J["regions"]}
    q = dict(R[regions[i % len(regions)]], foot=foot)
    if rim is not None:
        q["rim"] = rim
    if (i // len(regions)) % 2:
        q["flip"] = not q.get("flip")
    f, a = st.cell_of(st.load(paint.FOLDER / J["refs"][q.get("ref", 0)]), q, N, asp, step=step, gain=gain, passes=passes, crisp=crisp, lo=lo, specks=specks, flow=flow)
    if pal:
        f = repal(f, a, pal)
    return (np.rot90(f).copy(), np.rot90(a).copy()) if up else (f, a)


def repal(f, a, pal):
    """Giữ sáng tối của nét, thay sắc: bậc tông thứ k của ref thành màu thứ k của pal. Chỗ mỏng không được trắng: cọ nhạt thì ra màu đậm hơn."""
    import style as st
    T, own = np.array(tones(pal)), st.light(st.tones(f, a)[None].astype(np.float32))[0]
    k = np.interp(st.light(f), np.maximum.accumulate(own + np.arange(5) * .2), np.arange(5))
    k = np.minimum(k, .3 + 5 * np.clip(a, 0, 1) ** 1.5)
    j = np.clip(np.floor(k), 0, 3).astype(int)
    return (T[j] + (T[j + 1] - T[j]) * (k - j)[..., None]).astype(np.float32)


@kind("thân dòng ghép liền: chồng nhiều nét đồ từ ref lên một mảng nền, tối và rộng ở dưới, trắng và gọn ở trên; lặp theo chiều dài", wrap="RepeatU", even=True)
def reftile(g, i, N, regions=(), style="style.json", asp=5, base=("#24506e", "#5c96b4"), fill=.62, fillop=.75, layers=((5, .62, ("#1f5276", "#3d7fa2", "#6fb0cb", "#a2d5e6", "#cfeef7")), (6, .42, ("#5c96b4", "#8fc3da", "#bfe3f0", "#e2f5fb", "#ffffff")), (5, .2, ("#8fc3da", "#c4e8f3", "#e6f8fc", "#ffffff", "#ffffff"))), spread=.62, flow=.13):
    """regions: các nét trong style.json. layers: (số nét, bề cao so với tấm, bảng màu) từ dưới lên. fill: nền chiếm bao nhiêu bề ngang."""
    import json
    import style as st
    import paint
    J = json.loads((paint.FOLDER / style).read_text(encoding="utf-8"))
    R = {q["id"]: q for q in J["regions"]}
    W, H = N, int(round(N / asp))
    rgb, al = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    x, v = np.arange(W) / W * 2 * np.pi, np.abs(np.linspace(-1, 1, H))[:, None]
    wob = lambda: sum(np.sin(x * k + g.uniform(0, 6.3)) * g.uniform(.3, 1) / k for k in range(1, 6))[None] * .06
    m = 1 - st.S(v + wob(), fill - .02, fill + .05)                         # nền: một mảng, mép lượn, không loang
    b = np.array(tones(list(base)))
    t = st.S(v + wob() * 2, .15, .5)[..., None]
    rgb[:], al[:] = b[-1] * (1 - t) + b[0] * t, m * fillop
    ims, k = {}, 0
    for n, size, pal in layers:
        for c in range(n):
            q = dict(R[regions[int(g.integers(len(regions)))]])
            if g.random() < .5: q["flip"] = 1
            r = q.get("ref", 0)
            ims.setdefault(r, st.load(paint.FOLDER / J["refs"][r]))
            w = min(W - 2, int(H * size * g.uniform(.75, 1.3) * st.span(q)))
            f, a = st.cell_of(ims[r], q, w, st.span(q), flow=flow, lo=.12, gain=1.3)
            f = repal(f, a, pal)
            h, w = a.shape
            y, x0 = int(H / 2 + np.clip(g.normal(0, .45), -1, 1) * spread * (H - h) / 2 - h / 2), int((c + g.uniform(-.3, .3)) / n * W + g.uniform(0, W / n))
            y = int(np.clip(y, 0, H - h))
            X = (np.arange(w) + x0) % W
            o, u = al[y:y + h][:, X], a * .95
            z = u + o * (1 - u)
            col = (f * u[..., None] + rgb[y:y + h][:, X] * (o * (1 - u))[..., None]) / np.maximum(z, 1e-4)[..., None]
            for jx, xx in enumerate(X):
                rgb[y:y + h, xx], al[y:y + h, xx] = col[:, jx], z[:, jx]
    return rgb, al * (1 - st.S(v, .9, .99))
