"""Texture lấy từ chính ảnh ref: nhấc nét (lift*) hoặc vẽ mới bằng bậc màu đo trên nét (silkband, beam*). Dùng qua paint.py như mọi loại khác.

region, regions: id trong tex/style.json. Vùng dùng `path` + `width` cho nét dài, `poly` cho mảnh rời (thêm `root`, `tip` là hai điểm px nếu gốc và mũi không phải hai đầu xa nhau nhất).
Cách chọn loại và các bẫy đã gặp: references/lifting.md.
"""
import json

import lift
import paint
from paint import *

GREY = np.float32([.3, .59, .11])
capped = lambda f, t=.94: f * np.minimum(1, t / np.maximum(f.max(-1, keepdims=True), 1e-3))    # nét bán trong không được trắng tuyệt đối: rơi vào đoạn HDR thì mép ngả tím


def rgb(*names):
    return [np.float32([int(c[k:k + 2], 16) / 255 for k in (1, 3, 5)]) for c in names]


def ramp(P, t):
    """tra dải màu P (tối tới sáng) theo t 0..1"""
    P = np.float32(P)
    x = np.clip(t, 0, 1) * (len(P) - 1)
    j = np.minimum(x.astype(int), len(P) - 2)
    return P[j] + (P[j + 1] - P[j]) * (x - j)[..., None]


def region(name, style="style.json"):
    J = json.loads((paint.FOLDER / style).read_text(encoding="utf-8"))
    q = next((q for q in J["regions"] if q["id"] == name), None)
    if q is None:
        raise SystemExit(f"{style} không có vùng {name}")
    return q, lift.cached(paint.FOLDER / J["refs"][q.get("ref", 0)])


def measured(name, style="style.json", n=6):
    """bậc màu đo thẳng trên nét ở ref, từ khe tối tới lõi sáng"""
    q, up = region(name, style)
    if not q.get("path"):
        raise SystemExit(f"vùng {name} phải có path để đo màu")
    C = lift.strip(up, 4, q["path"], q["width"], 900, 100)[0].reshape(-1, 3)
    C = C[np.argsort(C @ GREY)]
    return [C[int(a * len(C)):int(a * len(C)) + len(C) // 25].mean(0) for a in np.linspace(.12, .95, n)]


# ------------------------------------------------------------------ nhấc nét
@kind("nhấc dải nét từ ref: nắn thẳng theo path, tách khỏi nền, giữ thớ cọ và mép sắc; clean bỏ hạt đè lên (px ref)", even=True, n=4)
def liftstrip(g, i, N, regions=(), style="style.json", asp=8, wide=1., solid=.85, fade=(.25, .15), side=.3, lo=.012, gain=1., top=.9, clean=0, hue=.14):
    q, up = region(regions[i % len(regions)], style)
    W = N * 2 if N < 1500 else N
    H = max(32, round(W / asp))
    C, _ = lift.strip(up, 4, q["path"], np.multiply(q["width"], wide), W, H)
    if clean:                                                             # mở hình thái: bỏ đốm nhỏ hơn clean px, giữ mảng
        n = max(3, int(clean * H / (np.max(q["width"]) * wide)) | 1)
        K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
        o = cv2.GaussianBlur(cv2.morphologyEx(np.float32(C), cv2.MORPH_OPEN, K), (0, 0), n / 5)
        C = C + (o - C) * lift.S(cv2.dilate((C - o).max(-1), K), .035, .1)[..., None]
    f, a = lift.unmix(C, lift.lineback(C), lo, solid, top=top)
    u, t = (np.arange(W) + .5) / W, np.abs((np.arange(H) + .5) / H - .5)[:, None] * 2
    wob = .05 * (.6 * np.sin(u * 23) + .4 * np.sin(u * 61 + 1))
    env = np.minimum(1, (u / fade[0]) ** .6) * np.minimum(1, ((1 - u) / fade[1]) ** .6) * (.95 + wob)
    a = np.clip(a * gain, 0, 1) * lift.S(env[None] - t, 0, side)
    if hue:                                                               # chỗ rất mỏng chia ra màu gắt: giữ hai kênh thấp không rơi quá xa kênh cao nhất
        f = np.maximum(f, f.max(-1, keepdims=True) - np.float32([hue * 3, hue, hue * 3]))
    return capped(f), a


@kind("nhấc mảnh rời từ ref: cắt theo poly, dựng đứng, giữ mặt đẽo và gờ trắng; hang: treo từ trên xuống", foot=True, n=4)
def liftcut(g, i, N, regions=(), style="style.json", root=.1, asp=None, hang=0, line=.75, linecol="#e6f5f7"):
    """root: phần chân tan mềm. line: gờ sáng mảnh ôm viền, thay chỗ viền dính nền"""
    q, up = region(regions[i % len(regions)], style)
    P = np.float32(q["poly"])
    d = np.hypot(*(P[:, None] - P[None]).transpose(2, 0, 1))
    a0, a1 = np.unravel_index(d.argmax(), d.shape)
    r, t = q.get("root"), q.get("tip")
    if r is None or t is None:                                            # hai đỉnh xa nhau nhất; đầu nào có nhiều đỉnh quanh nó hơn thì đó là gốc
        r, t = (P[a0], P[a1]) if (d[a0] < d.max() * .4).sum() >= (d[a1] < d.max() * .4).sum() else (P[a1], P[a0])
    f, a, _ = lift.cut(up, 4, P, r, t, N, foot=not hang and bool(root), asp=asp)
    v = 1 - (np.arange(N) + .5) / N
    v = 1 - v if hang else v
    e = cv2.erode(np.pad(a, ((0, N // 20), (0, 0)), mode="edge"), np.ones((3, 3), np.uint8), iterations=max(1, N // 170))[:N]
    m = np.clip(cv2.GaussianBlur((a > .5).astype(np.float32) - (e > .5).astype(np.float32), (0, 0), N / 900.), 0, 1)[..., None] * line
    if root:
        m = m * lift.S(v, root * .6, root * 1.6)[:, None, None]
        a = a * lift.S(v + .02 * np.sin(np.arange(N) * .05), 0, root)[:, None]
    return capped(f * (1 - m) + rgb(linecol)[0] * m, .97), a


# ------------------------------------------------------------------ vẽ mới, màu đo trên ref
@kind("dải lụa: màng trong, mảng rộng một mép sắc, sợi chảy dọc, một gờ sáng, sợi lơi ở hai đầu; bậc màu đo trên vùng ref", even=True, n=4)
def silkband(g, i, N, region="", style="style.json", asp=8, dark=1., deep="#1f5f8a", shine="#edfeff", h=.36, n=2, broad=8, hair=2, film=.5, lead=.5, tail=.25, twist=.4, rise=.5, wave=.05, crisp=1.4, thick=1.1, soft=6.):
    """ít sợi, nhiều mảng: n và hair nhỏ, broad 3–8, soft 5–9 thì gần tranh vẽ; n, hair lớn thì ra tóc"""
    P = sorted(measured(region, style)[1:], key=lambda c: float(c @ GREY))
    P = [rgb(deep)[0] * dark * .55 + P[0] * .45] + P + rgb(shine)
    W, H = N, round(N / asp)
    u, v = (np.arange(W) + .5) / W, ((np.arange(H) + .5) / H)[:, None]
    ph, sx = g.uniform(0, TAU, 6), 1 if g.uniform() < .5 else -1
    e = (lift.S(u, 0, lead) * lift.S(1 - u, 0, tail)) ** .62
    hh = h * e * (1 - twist * (.5 + .5 * np.sin(TAU * u * g.uniform(.8, 1.3) + ph[0])) * np.sin(np.pi * u)) + 1e-4
    c = .5 + wave * np.sin(TAU * u * .9 + ph[1]) * np.sin(np.pi * u)
    w, gain = (v - c[None]) / hh[None], (1 - rise) + rise * lift.S(u, 0, .8)
    q = np.clip((w * sx + 1) / 2, 0, 1)
    a = film * lift.S(1 - np.abs(w), 0, .55) * (.35 + .65 * q ** 1.3) * gain[None]
    lv = (.12 + .3 * q ** 1.5) * np.ones_like(a)

    def stroke(w0, dw, f, p, th, q0, q1, al, le, side=0, out=0.):
        nonlocal a, lv
        s = np.clip((u - q0) / (q1 - q0), 0, 1)
        y = c + hh * (w0 + dw * np.sin(TAU * f * u + p)) + out * h * np.maximum(0, np.abs(s - .5) * 2 - .45) ** 1.6 * np.sign(w0 + 1e-6)
        t = h * th * np.sin(np.pi * s) ** .6 * (.35 + .65 * e) * (.75 + .25 * np.sin(TAU * u * 1.7 + p))
        al = al * np.minimum(1, t * H / 1.1)[None]
        z = (v - y[None]) / np.maximum(t, 1.1 / H)[None]
        m = np.clip((1 - np.abs(z)) * 2., 0, 1)
        if side:                                                          # một mép sắc, mép kia tan
            m = np.where(z * side > 0, m, np.clip(1 - np.abs(z) / 3.4, 0, 1) ** 1.7)
        m = m * lift.S(s, 0, .22)[None] * lift.S(1 - s, 0, .22)[None] * (.55 + .45 * gain)[None]
        k = m * al
        lv = lv * (1 - k) + le * k if side else np.maximum(lv, le * m * .98)
        a = a + (1 - a) * k
    for _ in range(broad):
        x0 = g.uniform(0, .35)
        stroke(g.uniform(-.7, .8), g.uniform(.03, .14), g.uniform(.5, 1.1), g.uniform(0, TAU), g.uniform(.09, .26) * thick, x0, min(1, x0 + g.uniform(.5, .95)), g.uniform(.4, .75), g.uniform(.3, .8), sx if g.uniform() < .7 else -sx)
    for _ in range(n):
        x0 = g.uniform(0, .5)
        stroke(g.uniform(-.9, .92), g.uniform(.03, .16), g.uniform(.5, 1.2), g.uniform(0, TAU), g.uniform(.012, .042) * thick, x0, min(1, x0 + g.uniform(.35, .8)), g.uniform(.45, .85), g.uniform(.5, .88))
    if crisp:
        stroke(.88 * sx, .05, .7, ph[2], .085 * crisp * thick, 0, 1, .95, .97, sx)
        stroke(.45 * sx, .12, .8, ph[3], .05 * crisp * thick, .12, 1, .8, .9, sx)
    for _ in range(hair):
        x0 = g.choice([0, g.uniform(.2, .5)])
        stroke(g.choice([-1, 1]) * g.uniform(.75, 1.05), g.uniform(.04, .12), g.uniform(.6, 1.1), g.uniform(0, TAU), g.uniform(.01, .022) * thick, x0, min(1, x0 + g.uniform(.5, .8)), g.uniform(.4, .7), g.uniform(.45, .75), 0, g.uniform(.2, .6))
    a = np.clip(a, 0, 1) * lift.S(np.minimum(v, 1 - v), .0, .05)
    s = soft * W / 2048
    blur = lambda x: cv2.GaussianBlur(np.float32(x), (0, 0), s * 1.6, sigmaY=s)
    return capped(ramp(P, blur(np.clip(lv, 0, 1))), .97), blur(a)


@kind("thân tia: bó vệt thẳng rất dài dọc trục, một mép sắc một mép tan, mép ngoài xơ thành sợi; lặp theo chiều dài", wrap="RepeatU", even=True)
def beambody(g, i, N, region="", style="style.json", asp=6, n=74, pal=("#2f7fa6", "#5fb2d2", "#8fd3e6", "#bfeaf4", "#e6fbff"), shine="#f2ffff"):
    """region: đo màu trên nét ref; bỏ trống thì dùng pal"""
    P = sorted(measured(region, style)[1:], key=lambda c: float(c @ GREY)) if region else rgb(*pal)
    H = round(N / asp)
    u, v = (np.arange(N) + .5) / N, ((np.arange(H) + .5) / H)[:, None]
    y = np.abs(v - .5) * 2
    lv, a = .5 * (1 - y ** 2.) * np.ones((1, N)), lift.S(1 - y, .02, .8) * .66 * np.ones((1, N))
    for k in range(n):                                                    # vài vệt to làm mảng, còn lại mảnh; vệt tối (hue âm) khoét khe
        big = k < n // 5
        c, L = .5 + g.normal() * (.12 if big else .2), g.uniform(.45, .95) if big else g.uniform(.22, .7)
        x0, th = g.uniform(), g.uniform(.03, .075) if big else g.uniform(.006, .022)
        sl, hue = g.normal() * .035, g.uniform(.12, .3) if big else g.uniform(.2, .7) * (1 if g.uniform() < .72 else -.7)
        q = ((u - x0) % 1) / L
        w = th * np.sin(np.pi * np.clip(q, 0, 1)) ** .5 + 1e-5
        z = (v - (c + sl * (q - .5) + .006 * np.sin(TAU * (q * 1.3 + k)))[None]) / w[None]
        m = np.where(z * (1 if k % 2 else -1) > 0, np.clip(1 - np.abs(z) ** 3, 0, 1), np.clip(1 - np.abs(z) / (3.2 if big else 2.2), 0, 1) ** 1.6)
        m = m * (q < 1)[None] * lift.S(q, 0, .15)[None] * lift.S(1 - q, 0, .3)[None]
        lv = lv + m * hue * (1 - .5 * lv)
        a = np.maximum(a, m * (.35 + .65 * abs(hue))) if hue > 0 else a * (1 - .5 * m * lift.S(y, .3, .8))
    return capped(ramp(P + rgb(shine), np.clip(lv, 0, 1)), .95), np.clip(a, 0, 1) * lift.S(1 - y, .0, .16)


@kind("vệt sáng rời dọc tia: thoi rất dài, một mép sắc, lõi trắng, một hai vệt con", even=True, n=4)
def beamdash(g, i, N, region="", style="style.json", asp=16, pal=("#8fd3e6", "#bfeaf4", "#e6fbff"), shine="#f5ffff"):
    P = measured(region, style)[2:] if region else rgb(*pal)
    W = N * 2 if N < 1500 else N
    H = round(W / asp)
    u, v = (np.arange(W) + .5) / W, ((np.arange(H) + .5) / H)[:, None]
    lv = np.zeros((H, W))
    for k in range(3 + i % 2):
        c = .5 + (0 if k == 0 else g.choice([-1, 1]) * g.uniform(.12, .26))
        q0, q1 = (0, 1) if k == 0 else sorted(g.uniform(.08, .92, 2))
        q = np.clip((u - q0) / (max(q1, q0 + .3) - q0), 0, 1)
        th = (.13 if k == 0 else .05) * np.sin(np.pi * q ** .8) ** .7 + 1e-5
        z = (v - c - .05 * np.sin(TAU * (u * .7 + k * .3 + i * .2))[None]) / th[None]
        lv = np.maximum(lv, np.where(z * (1 if (k + i) % 2 else -1) > 0, np.clip((1 - np.abs(z)) * 4, 0, 1), np.clip(1 - np.abs(z) / 2.4, 0, 1) ** 1.5))
    return ramp(P + rgb(shine), lift.S(lv, .1, .85)), np.clip(lv, 0, 1) * lift.S(np.minimum(v, 1 - v), 0, .06)


@kind("dải lụa mảnh quấn tia: một sợi sáng uốn dài, màng mỏng tan về một bên, sợi phụ bắt chéo; bậc màu đo trên vùng ref", even=True, n=4)
def beamsilk(g, i, N, region="", style="style.json", asp=12, soft=3., body=.78, sub=.55, top="#dffbff", pal=("#3f8fb4", "#79c4dc", "#aee4f0", "#d8f7fc")):
    P = measured(region, style)[1:] if region else rgb(*pal)
    W, H = N, round(N / asp) * 2
    u, v = (np.arange(W) + .5) / W, ((np.arange(H) + .5) / H)[:, None]
    ph, s, e = g.uniform(0, TAU), 1 if i % 2 else -1, np.sin(np.pi * u) ** .55
    c = .5 + s * (.17 * np.sin(TAU * u * .8 + ph) + .05 * np.sin(TAU * u * 2.1 + ph * 2))
    h = .3 * e * (.55 + .45 * np.sin(TAU * u * 1.4 + ph + 1))
    z = (v - c[None]) * -s / np.maximum(h, 1e-3)[None]
    film = np.where((z > 0) & (z < 1), np.clip(1 - z, 0, 1) ** 1.1, 0) * (.75 + .25 * np.sin(v * 46 + 3 * np.sin(TAU * u * 1.2)[None])) * e[None]
    a, lv = film * body, film * .5
    for cc, th, hi, op in ((c, .085 * e * (.55 + .45 * np.sin(TAU * u * 1.1 + ph) ** 2), 1., 1.), (c - s * h * (.75 + .5 * np.sin(TAU * u * .9 + 2)), .034 * e, .7, .8 * sub),
                           (.5 + (c - .5) * -.55, .02 * np.sin(np.pi * np.clip(u * 1.5 - .3, 0, 1)) ** .6, .75, .8 * sub)):
        m = np.clip((1 - np.abs((v - cc[None]) / np.maximum(th, 1e-4)[None])) * 2.2, 0, 1) * op
        lv, a = np.maximum(lv, m * hi), np.maximum(a, m)
    blur = lambda x: cv2.GaussianBlur(np.float32(x), (0, 0), soft * 1.6 * W / 2048, sigmaY=soft * W / 2048)
    return capped(ramp(P + rgb(top), np.clip(blur(lv) * lift.S(np.minimum(v, 1 - v), 0, .05), 0, 1)), .98), blur(a)


@kind("lóe tỏa: tâm trắng, chùm tia mềm dài ngắn không đều, tan dần ra ngoài", n=2, even=True)
def softburst(g, i, N, core=.09, pal=("#3f8fc0", "#79c4e6", "#b9ecfb", "#f2feff")):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N * 2 - 1
    r, t, n, q = np.hypot(x, y), np.arctan2(y, x) / TAU % 1, 2048, np.zeros(2048)
    for f, k in ((9, .5), (23, .7), (61, .8), (140, .55), (330, .3)):
        z = g.normal(size=f)
        q += k * np.interp(np.arange(n) / n * f, np.arange(f + 1), np.r_[z, z[0]])
    q = ((q - q.min()) / np.ptp(q)) ** 1.7
    q = np.r_[q, q[0]]
    s = np.exp(-(r / (.1 + .62 * np.interp(t * n, np.arange(n + 1), q))) ** 1.35) * (.55 + .6 * np.interp((t * n + 700) % n, np.arange(n + 1), q))
    a = np.clip(s * .95 + .8 * np.exp(-(r / core) ** 1.5) + .4 * np.exp(-(r / (core * 2.8)) ** 1.4), 0, 1) * (1 - lift.S(r, .8, .98))
    return ramp(rgb(*pal), np.clip(a * 1.15, 0, 1) ** .8), a
