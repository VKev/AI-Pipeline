"""Đo nét trên ảnh ref, rồi chấm texture đã vẽ so với đúng nét đó. Cần numpy, opencv-python.

  python style.py scan  ref.png --box x,y,w,h --out scan.png      chỗ nào là nét vẽ (phải stylized), chỗ nào chỉ là loang (để shader lo)
  python style.py read  tex/style.json --out read.png             đo từng vùng đã khai: số vệt, độ sạch, mép, bậc tông; ghi kết quả vào mục "do"
  python style.py match tex/style.json --out match.png            nét ref đã nắn thẳng nằm cạnh texture đã vẽ, ở cùng cỡ; in ĐẠT hoặc SỬA

style.json khai mỗi vùng một mục, xem references/match-ref.md:
  {"refs": ["1.png"], "regions": [
    {"id": "lua", "ref": 0, "what": "Lụa hút lớn", "treat": "stylized", "path": [[x,y],…], "width": 46,
     "read": "một mảng màng, một mép sắc, đuôi tan", "tex": ["b-lua"]},
    {"id": "quang", "ref": 0, "what": "Quầng quanh lõi", "treat": "shader", "box": [x,y,w,h], "why": "loang mềm, không có mép"}]}
Thêm "film": {"id texture": "lý do"} cho lớp phủ mỏng cố ý trong (sương trên kính, màng băng): không bị báo là quầng nướng sẵn.
Thêm "seen": {"id texture": "lý do"} khi máy báo SỬA mà đã đặt cạnh ref và thấy đúng: in ra XEM kèm lý do.
Hình của vùng, chọn một: path + width (nét dài), ring [cx,cy,rx,ry] + band (vòng), box + rot (hình rời), thêm poly khi là vật đặc.
"""
import argparse, csv, json, math, sys
from pathlib import Path
import cv2
import numpy as np
import paint

nums = lambda s: [float(v) for v in s.split(",")]
S = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
gauss = lambda im, sx, sy=None: cv2.GaussianBlur(im, (0, 0), max(sx, .01), sigmaY=max(sx if sy is None else sy, .01), borderType=cv2.BORDER_REPLICATE)
light = lambda im: cv2.cvtColor(np.clip(im, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)[..., 0]


def load(p):
    im = cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None:
        sys.exit(f"không đọc được {p}")
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA if im.shape[2] == 4 else cv2.COLOR_BGR2RGB).astype(np.float32) / 255


def save(p, im):
    cv2.imencode(".png", cv2.cvtColor((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), cv2.COLOR_RGB2BGR))[1].tofile(str(p))


def label(im, text, at=(4, 14)):
    """Ghi chữ lên ảnh số thực; OpenCV mới chỉ nhận ảnh 8 bit."""
    x, y = at
    b = (np.clip(im[max(0, y - 13):y + 5], 0, 1) * 255).astype(np.uint8).copy()
    cv2.putText(b, "".join(ch if ord(ch) < 128 else "-" for ch in text), (x, min(y, 13)), 0, .45, (255, 230, 76), 1, cv2.LINE_AA)
    im[max(0, y - 13):y + 5] = b.astype(np.float32) / 255


# ---------------------------------------------------------------- nắn một nét của ref thành hình chữ nhật
def curve(P, n):
    P = np.asarray(P, float)
    E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, 40, endpoint=False)[:, None]
    Q = np.vstack([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(E, E[1:], E[2:], E[3:])] + [P[-1:]])
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])], 1), L[-1]


def span(q):
    """dài : rộng của vùng trên ảnh."""
    if q.get("path"):
        return curve(q["path"], 64)[1] / q["width"]
    if q.get("ring"):
        _, _, rx, ry = q["ring"][:4]
        return math.pi * (3 * (rx + ry) - math.sqrt((3 * rx + ry) * (rx + 3 * ry))) / (q["band"] * (rx + ry))
    return q["box"][2] / q["box"][3]


def pinch(q, u):
    """Bề ngang dọc nét: thu về mũi nhọn ở hai đầu để texture không cụt."""
    a, b = q.get("taper", [.3, .2])
    x, y = np.clip(u / max(a, 1e-3), 0, 1), np.clip((1 - u) / max(b, 1e-3), 0, 1)
    return np.minimum(1 - (1 - x) ** 2.4, 1 - (1 - y) ** 2.4)


def flat(im, q, H, W=None):
    """Cắt vùng q ra khỏi ảnh thành H×W: nét chạy từ trái sang phải, bên trái đường đi nằm phía trên."""
    W = W or int(round(H * span(q)))
    v = (np.arange(H, dtype=np.float32) + .5) / H * 2 - 1
    if q.get("path"):
        Q, _ = curve(q["path"], W)
        T = np.gradient(gauss(Q.astype(np.float32), .01, W * .012), axis=0)
        N = np.stack([-T[:, 1], T[:, 0]], 1) / np.maximum(np.hypot(*T.T), 1e-6)[:, None]
        X, Y = Q[:, 0] + N[:, 0] * v[:, None] * q["width"] / 2, Q[:, 1] + N[:, 1] * v[:, None] * q["width"] / 2
    elif q.get("ring"):
        cx, cy, rx, ry = q["ring"][:4]
        a = np.radians(q.get("start", 0)) + np.linspace(0, 2 * math.pi, W, endpoint=False)[None]
        r, w = 1 - v[:, None] * q["band"] / 2, math.radians(q.get("rot", 0))
        x, y = rx * r * np.sin(a), -ry * r * np.cos(a)
        X, Y = cx + x * math.cos(w) - y * math.sin(w), cy + x * math.sin(w) + y * math.cos(w)
    else:
        x, y, w, h = q["box"]
        a = math.radians(q.get("rot", 0))                                  # xoay ảnh để trục dài đứng thẳng
        u = (np.arange(W, dtype=np.float32) + .5) / W * 2 - 1
        gx, gy = u[None] * w / 2, v[:, None] * h / 2
        X, Y = x + w / 2 + gx * math.cos(a) - gy * math.sin(a), y + h / 2 + gx * math.sin(a) + gy * math.cos(a)
    return np.clip(cv2.remap(im[..., :3], np.broadcast_to(X, (H, W)).astype(np.float32), np.broadcast_to(Y, (H, W)).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)


def ground(c, q, share=.12):
    """Nền sau nét: hai dải rìa của hình đã nắn, nối thẳng qua nhau, làm mượt dọc theo nét."""
    H, W = c.shape[:2]
    m = max(2, int(H * share))
    top, bot = np.percentile(c[:m], 35, 0), np.percentile(c[-m:], 35, 0)
    top, bot = (gauss(x[None].astype(np.float32), W * .05, .01)[0] for x in (top, bot))
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = top[None] * (1 - v) + bot[None] * v
    if not q.get("path") and not q.get("ring"):
        n = max(2, int(W * share))
        l, r = np.percentile(c[:, :n], 35, 1), np.percentile(c[:, -n:], 35, 1)
        u = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
        bg = (bg + l[:, None] * (1 - u) + r[:, None] * u) / 2
        bg = gauss(bg.astype(np.float32), W * .06)
    return bg.astype(np.float32)


def longest(a, n, tilt=24):
    """Giữ thứ gì kéo dài theo dòng, bỏ hạt và mảnh rời nằm đè lên nét."""
    o = np.zeros_like(a)
    for t in np.linspace(-tilt, tilt, 9):
        k = np.zeros((n, n), np.uint8)
        d = np.array([math.cos(math.radians(t)), math.sin(math.radians(t))]) * n / 2
        cv2.line(k, tuple(int(v) for v in n / 2 - d), tuple(int(v) for v in n / 2 + d), 1)
        o = np.maximum(o, cv2.morphologyEx(a, cv2.MORPH_OPEN, k))
    return o


def brushup(c, H, passes=5, long_=.05, crisp=1.):
    """Vẽ lại sạch: loang dọc theo thớ nét cho hết nhiễu ảnh nén, rồi dồn biên cho mảng gọn và mép sắc."""
    h, w = c.shape[:2]
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    s, n = H * .018, max(3, int(H * long_))
    for k in range(passes):
        L = gauss(light(c), s * .5)
        gx, gy = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)
        A, B, D = gauss(gx * gx, s * 1.6), gauss(gx * gy, s * 1.6), gauss(gy * gy, s * 1.6)
        th = .5 * np.arctan2(2 * B, A - D)                                 # hướng dốc nhất, tức là vuông góc với thớ
        nx, ny = np.cos(th), np.sin(th)
        acc, tot = c.copy(), 1.
        for sg in (1, -1):                                                 # loang dọc thớ
            x, y = X.copy(), Y.copy()
            for j in range(1, n + 1):
                x, y = x - sg * ny, y + sg * nx
                if j % 2 == 0:
                    g = math.exp(-(j / n) ** 2 * 1.6)
                    acc += cv2.remap(c, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * g
                    tot += g
        c = acc / tot
        L = gauss(light(c), s * .8)                                        # dồn biên: chỗ lồi nở ra, chỗ lõm co lại
        gxx, gyy, gxy = cv2.Sobel(L, cv2.CV_32F, 2, 0, ksize=5), cv2.Sobel(L, cv2.CV_32F, 0, 2, ksize=5), cv2.Sobel(L, cv2.CV_32F, 1, 1, ksize=5)
        v = nx * nx * gxx + 2 * nx * ny * gxy + ny * ny * gyy
        e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        q = S(np.abs(v), .02, .35)[..., None] * crisp
        c = c * (1 - q) + np.where((v < 0)[..., None], cv2.dilate(c, e), cv2.erode(c, e)) * q
    return c


def tones(im, m, n=5):
    """n bậc tông tối → sáng của phần có nét."""
    p = im[m > .25]
    if len(p) < 40:
        return np.zeros((n, 3))
    L = light(p[None])[0]
    k = np.digitize(L, np.quantile(L, np.linspace(0, 1, n + 1)[1:-1]))
    return np.array([np.median(p[k == i], 0) if (k == i).any() else np.median(p, 0) for i in range(n)])


hexs = lambda T: ["#%02x%02x%02x" % tuple(int(round(v * 255)) for v in t) for t in T]


def matte(c, bg, gain=1.):
    """Tách nét sáng khỏi nền tối: độ đặc theo phần sáng thêm, màu là màu phải phủ lên để ra đúng ảnh."""
    d = np.clip(c - bg, 0, 1)
    a = np.clip((d @ np.float32([.25, .5, .25])) / np.maximum(.92 - bg @ np.float32([.25, .5, .25]), .2), 0, 1)
    a = np.clip(a ** .72 * gain, 0, 1)
    f = np.clip(bg + d / np.maximum(a, .06)[..., None], 0, 1)
    return a, f


def shape_of(a, h, lo=.07):
    """Giữ thân nét và các lưỡi dính với nó, bỏ vệt mờ rời rạc quanh đó: những thứ ấy là nền, là loang, để shader lo."""
    m = (gauss(a, h * .006) > lo).astype(np.uint8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n < 2:
        return a
    power = np.bincount(lb.ravel(), a.ravel(), n)
    power[0] = 0
    keep = power > power.max() * .06
    k = gauss(keep[lb].astype(np.float32), h * .008)
    return a * np.clip(k * 1.6, 0, 1) * S(a, lo * .5, lo * 1.5)


def redraw(im, q, H, W=None, step=.45, specks=.07, gain=1.15, passes=5, crisp=1., lo=.08, flow=.1):
    """Một ô texture vẽ lại theo nét của ref: (rgb, a). Chỉ giữ hình và mảng màu; nhòe, quầng, loang bỏ ra ngoài cho shader.
    step: tách bậc tông rõ tới đâu; specks: bỏ vật rời ngắn hơn chừng này bề cao; lo: phần mờ hơn mức này coi là loang; flow: vuốt dọc nét, tính theo bề cao, cho mép chảy dài thay vì lởm chởm."""
    c = flat(im, q, H, W)
    h, w = c.shape[:2]
    line = bool(q.get("path") or q.get("ring"))
    v, u = np.linspace(-1, 1, h, dtype=np.float32)[:, None], np.linspace(0, 1, w, dtype=np.float32)[None]
    if q.get("poly"):                                                      # vật đặc: cắt theo đa giác, màu giữ nguyên, không tách nền
        x, y, bw, bh = q["box"]
        r, P = math.radians(q.get("rot", 0)), np.asarray(q["poly"], float) - [x + bw / 2, y + bh / 2]
        P = np.stack([P[:, 0] * math.cos(r) + P[:, 1] * math.sin(r), -P[:, 0] * math.sin(r) + P[:, 1] * math.cos(r)], 1)
        m = np.zeros((h * 4, w * 4), np.uint8)
        cv2.fillPoly(m, [np.int32((P / [bw, bh] + .5) * [w * 4, h * 4])], 255)
        a = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        f = brushup(c.astype(np.float32), h, passes, .02, crisp)
        d = cv2.distanceTransform((a > .5).astype(np.uint8), cv2.DIST_L2, 5) / h
        k = (1 - S(d, .006, .03)) * q.get("rim", .55)                      # viền sáng mảnh quanh mép vật đặc
        f = f * (1 - k[..., None]) + np.maximum(f, np.percentile(f[a > .5], 97, 0) if (a > .5).any() else 1) * k[..., None]
    else:
        bg = ground(c, q)
        if q.get("ground"):
            bg[:] = np.array([int(q["ground"][i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
        if line and specks:
            a = light(np.clip(c - bg, 0, 1) + .02)
            keep = longest(gauss(a, h * .008), max(5, int(min(w * specks, h * .5))))
            c = bg + np.clip(c - bg, 0, 1) * np.clip(gauss(keep, h * .01) / np.maximum(gauss(a, h * .008), 1e-3), 0, 1)[..., None]
        if line and flow:
            c = gauss(c.astype(np.float32), h * flow, .01)
        c = brushup(c.astype(np.float32), h, passes, .06 if line else .02, crisp)
        a, f = matte(c, bg, gain)
        a = shape_of(a, h, lo)
    T = tones(f, a)
    L, TL = light(f), light(T[None].astype(np.float32))[0]
    TL = np.maximum.accumulate(TL + np.arange(5) * .3)
    t = np.interp(L, TL, np.arange(5))                                     # bậc tông: mỗi bậc một sắc, ranh giới gọn mà không răng cưa
    t = t * (1 - step) + (np.floor(t) + S(t % 1, .32, .68)) * step
    i = np.clip(np.floor(t), 0, 3).astype(int)
    g = T[i] + (T[i + 1] - T[i]) * (t - i)[..., None]
    f = f * (1 - .8 * step) + g * .8 * step
    if not q.get("poly"):
        a = a * (1 - S(np.abs(v), .84, .99))
    if q.get("path"):
        e = q.get("fade", [.1, .03])
        a = a * S(u, .004, max(e[0], .006)) * (1 - S(u, 1 - max(e[1], .006), .996))
        k = np.maximum(pinch(q, u), .02)                                   # bóp hai đầu thành mũi nhọn
        my = ((v / k + 1) / 2 * h - .5).repeat(w, 1).astype(np.float32) if k.shape[1] == 1 else ((v / k + 1) / 2 * h - .5).astype(np.float32)
        mx = np.broadcast_to(np.arange(w, dtype=np.float32)[None], (h, w)).astype(np.float32)
        a = cv2.remap(a.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        f = cv2.remap(f.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    elif not q.get("ring") and not q.get("poly"):
        a = a * (1 - S(np.abs(u * 2 - 1), .84, .99))
    return np.clip(f, 0, 1).astype(np.float32), np.clip(a, 0, 1).astype(np.float32)


def cell_of(im, q, N, asp, **k):
    """Đặt nét đã vẽ lại vào một ô asp:1, giữ nguyên tỉ lệ của ref; thiếu chỗ thì chừa trống, không kéo."""
    W, H = (N, int(round(N / asp))) if asp >= 1 else (int(round(N * asp)), N)
    r = span(q)
    w, h = (W, int(round(W / r))) if r >= W / H else (int(round(H * r)), H)
    m = .94 if not q.get("ring") else 1
    w, h = max(8, int(w * m)), max(8, int(h * m))
    f, a = redraw(im, q, h, w, **k)
    if q.get("flip"): f, a = f[::-1], a[::-1]
    o, b = np.empty((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    o[:] = np.median(f[a > .3], 0) if (a > .3).any() else 0
    y, x = (H - h) // 2, (W - w) // 2
    if q.get("foot"): x = 0                                                # chân đặt sát mép để làm điểm cắm
    o[y:y + h, x:x + w], b[y:y + h, x:x + w] = f, a
    return o, b


# ---------------------------------------------------------------- số đo của một nét, dùng chung cho ref và texture
def peaks(L, drop=3.):
    """Số vệt sáng gặp trên một lát cắt ngang: đỉnh nào cao hơn hai khe bên cạnh ít nhất `drop` mức sáng thì tính."""
    n = 0
    for col in L.T:
        lo, hi, up = col[0], col[0], True
        for v in col[1:]:
            if up:
                hi = max(hi, v)
                if hi - v > drop and hi - lo > drop:
                    n, up, lo = n + 1, False, v
            else:
                lo = min(lo, v)
                if v - lo > drop:
                    up, hi = True, v
        n += up and hi - lo > drop
    return n / L.shape[1]


def stats(c, bg, long=True, H=72):
    """c, bg: ảnh màu cùng cỡ, nét đã nắn thẳng. Đưa về cao 72 px để ref nhỏ và texture lớn so được với nhau."""
    k = H / c.shape[0]
    c, bg = (cv2.resize(x, (max(24, int(c.shape[1] * k)), H), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC) for x in (c, bg))
    c = gauss(np.clip(c, 0, 1), .7)
    L, M = light(c), light(bg)
    d = np.clip(L - M, 0, None)
    top = np.percentile(d, 98)
    m = d > max(3, .16 * top)
    x = slice(int(L.shape[1] * .15), int(L.shape[1] * .85))
    n = peaks(gauss(L, 1.6, .4)[:, x]) if long else 0
    band = [float((gauss(d, a) - gauss(d, b)).std()) for a, b in ((.8, 1.7), (1.7, 3.6), (3.6, 7.5), (7.5, 15))]
    hair = (band[0] + band[1]) / max(1e-3, band[2] + band[3])
    g = np.abs(np.gradient(gauss(L, 1.2, .3), axis=0))[:, x]
    mid = H // 2
    e = sorted((float(np.percentile(g[:mid].max(0), 60)), float(np.percentile(g[mid:].max(0), 60))))
    lab = cv2.cvtColor(tones(c, m.astype(np.float32))[None].astype(np.float32), cv2.COLOR_RGB2LAB)[0]
    return dict(vet=round(n, 1), hair=round(hair, 2), mep=[round(v, 1) for v in e], tuong_phan=round(float(top), 0), phu=round(float(m.mean()), 2), tong=lab), hexs(tones(c, m.astype(np.float32)))


def judge(r, t, long):
    o = []
    if long and t["vet"] > max(r["vet"] * 1.5, r["vet"] + 1.2, 2.6): o.append(f"quá nhiều vệt ({t['vet']} so với {r['vet']}): như tóc, gộp thành mảng lớn")
    if long and t["vet"] < r["vet"] * .5: o.append(f"ít vệt hơn ref ({t['vet']} so với {r['vet']}): phẳng, thêm mảng và khe tối")
    if t["hair"] > max(r["hair"] * 1.45, .52 if long else 1.0): o.append(f"nét nhỏ lấn mảng lớn ({t['hair']} so với {r['hair']})")
    if t["hair"] < r["hair"] * .5: o.append(f"mờ, thiếu nét gọn ({t['hair']} so với {r['hair']})")
    if t["mep"][1] < r["mep"][1] * .55: o.append(f"mép sắc chưa đủ sắc ({t['mep'][1]} so với {r['mep'][1]} mức mỗi px)")
    if r["mep"][0] < .6 * r["mep"][1] and t["mep"][0] > .85 * t["mep"][1]: o.append("hai mép sắc như nhau, ref có một mép mất dần")
    dE = float(np.linalg.norm(r["tong"][1:] - t["tong"][1:], axis=1).mean())
    if dE > 16: o.append(f"màu lệch ref {dE:.0f} (dưới 16 là gần)")
    return o, dE


# ---------------------------------------------------------------- lệnh
def regions(path):
    J = json.loads(Path(path).read_text(encoding="utf-8"))
    base = Path(path).parent
    R = [load(base / r) for r in J["refs"]]
    bad = []
    for q in J["regions"]:
        t = q.get("treat")
        if t not in ("stylized", "shader", "mesh"): bad.append(f"{q['id']}: treat phải là stylized, shader hoặc mesh")
        elif t == "stylized" and not (q.get("read") and q.get("tex")): bad.append(f"{q['id']}: vùng stylized cần read (nét được vẽ thế nào) và tex")
        elif t != "stylized" and not q.get("why"): bad.append(f"{q['id']}: không vẽ tay thì cần why")
        if not (q.get("path") and q.get("width") or q.get("ring") and q.get("band") or q.get("box")): bad.append(f"{q['id']}: thiếu path + width, ring + band, hoặc box")
    if bad: sys.exit("\n".join(bad))
    return J, base, R


def scan(im, box, out):
    x, y, w, h = (int(v) for v in box) if box else (0, 0, im.shape[1], im.shape[0])
    c = im[y:y + h, x:x + w, :3]
    k = max(w, h) / 420
    L = gauss(light(c), .9)
    bg = cv2.erode(gauss(L, 2 * k), np.ones((3, 3), np.uint8), iterations=int(24 * k))
    lit = gauss(L, 1.5) - gauss(bg, 12 * k) > 7
    g = np.hypot(cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)) / 8
    line = cv2.morphologyEx(((g > 2.6) & lit).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(line, np.ones((3, 3), np.uint8)))
    drawn = np.zeros_like(line)
    rows = []
    for i in range(1, n):
        bx, by, bw, bh, area = st[i]
        if area < 60 * k * k: continue
        drawn[lb == i] = 1
        rows.append((area, bx + x, by + y, bw, bh, float(np.percentile(g[lb == i], 85))))
    soft = lit & (cv2.dilate(drawn, np.ones((5, 5), np.uint8)) == 0)
    o = c.copy() * .75
    o[drawn > 0] = o[drawn > 0] * .45 + np.float32([.1, 1, .9]) * .55
    o[soft] = o[soft] * .6 + np.float32([1, .5, .1]) * .4
    z = max(1, round(1500 / (2 * w), 1))
    big = lambda a: cv2.resize(a, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
    save(out, np.hstack([big(c), big(o)]))
    print(out, f"| trái: ref; phải: xanh là nét vẽ có mép ({drawn.mean() * 100:.0f}% vùng), cam là loang không mép ({soft.mean() * 100:.0f}%)")
    print("Xanh: khai treat stylized, tách theo từng loại nét. Cam: treat shader. Nhân vật và cảnh cũng ra xanh, tự bỏ.")
    for a, bx, by, bw, bh, e in sorted(rows, reverse=True)[:24]:
        print(f"  {bx},{by},{bw},{bh}  mép {e:.0f}/px")


def read(path, out):
    J, base, R = regions(path)
    rows = []
    for q in J["regions"]:
        H = 150
        long = bool(q.get("path") or q.get("ring"))
        c = flat(R[q.get("ref", 0)], q, H)
        s, hx = stats(c, ground(c, q), long)
        q["do"] = dict(vet=s["vet"], hair=s["hair"], mep=s["mep"], tuong_phan=s["tuong_phan"], tong=hx)
        soft = s["mep"][1] < 1.6
        note = ""
        if q["treat"] == "stylized" and soft: note = "không thấy mép nào: có chắc là nét vẽ không, hay để shader"
        if q["treat"] == "shader" and s["mep"][1] > 4 and s["hair"] > .3: note = "có mép và có nét: phải stylized"
        print(f"{q['id']:12} {q['treat']:9} vệt {s['vet']:3} | nét nhỏ/mảng lớn {s['hair']:.2f} | mép {s['mep'][0]}–{s['mep'][1]} | {' '.join(hx)}" + (f"  << {note}" if note else ""))
        rows.append((q["id"] + " · " + q["treat"], [c]))
    Path(path).write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
    if out: sheet(rows, out)


def sheet(rows, out, H=150, W=1500):
    o = []
    for name, cs in rows:
        strip, x = np.full((H + 22, W, 3), .09, np.float32), 0
        for c in cs:
            c = cv2.resize(c, (max(1, int(c.shape[1] * H / c.shape[0])), H), interpolation=cv2.INTER_AREA if c.shape[0] > H else cv2.INTER_CUBIC)[:, :max(1, W - x)]
            strip[20:20 + H, x:x + c.shape[1]] = c
            x += c.shape[1] + 8
            if x >= W: break
        label(strip, name)
        o.append(strip)
    save(out, np.vstack(o))
    print(out)


def cells(base, i, index):
    q = index.get(i)
    if not q: return None
    im = load(base / q["file"])
    dye = paint.ramps(base).get(i)
    if dye: im = paint.dyed(im if im.shape[2] == 4 else np.dstack([im, np.ones(im.shape[:2], np.float32)]), dye)     # texture xám: tô lại rồi mới so với nét ref
    gx, gy = (int(v) for v in (q.get("grid") or "1x1").split("x"))
    H, W = im.shape[0] // gy, im.shape[1] // gx
    return [im[y * H:y * H + H, x * W:x * W + W] for y in range(gy) for x in range(gx)][:int(q.get("frames") or 1)]


def pose(t, q, H):
    """Đặt một ô texture vào cùng tư thế với vùng ref đã nắn: nằm ngang, sát hình, cao H."""
    if q.get("ring") and q.get("disk"):                                    # texture là cả cái đĩa: trải vành ra thành dải
        n = t.shape[0] / 2
        W, (r, b) = int(H * span(q)), q["disk"]
        v, a = 1 - 2 * (np.arange(H) + .5) / H, np.linspace(0, 2 * math.pi, W, endpoint=False)
        R = n * r * (1 + v[:, None] * b / 2)
        return cv2.remap(t, (n + R * np.sin(a)[None]).astype(np.float32), (n - R * np.cos(a)[None]).astype(np.float32), cv2.INTER_LINEAR)
    if q.get("box"):
        if t.shape[2] == 4 and (t[..., 3] > .1).any():
            y, x = np.where(t[..., 3] > .1)
            t = t[y.min():y.max() + 1, x.min():x.max() + 1]
        if q.get("poly") and t.shape[0] > t.shape[1]:
            t = np.rot90(t, -1).copy()
    elif q.get("path") and t.shape[0] > 1.5 * t.shape[1]:                # nét vẽ dựng đứng (gai, kim): đặt nằm như nét ref
        t = np.rot90(t, -1).copy()
    return cv2.resize(t, (max(8, int(H * t.shape[1] / t.shape[0])), H), interpolation=cv2.INTER_AREA)


def bake(t):
    """Phần diện tích chỉ là loang mờ quanh hình: quầng hay nhòe nướng sẵn, việc của shader."""
    if t.shape[2] < 4 or t[..., 3].min() > .5: return 0.
    a = cv2.resize(t[..., 3], (256, max(8, int(256 * t.shape[0] / t.shape[1]))), interpolation=cv2.INTER_AREA)
    g = np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)) / 8
    return float(((a > .012) & (a < .2) & (g < .012)).sum() / max(1, (a > .2).sum()))


def match(path, out, only):
    J, base, R = regions(path)
    with open(base / "index.csv", encoding="utf-8-sig") as f:
        index = {r["id"]: r for r in csv.DictReader(f)}
    by = {}
    for q in J["regions"]:
        if q["treat"] == "stylized":
            for i in q["tex"]: by.setdefault(i, []).append(q)
    ok, rows, res, H = True, [], {}, 150
    for i, Q in by.items():                                                # một texture nhiều ô, một họ nét nhiều vùng: ô nào cũng phải giống ít nhất một vùng, vùng nào cũng phải có ô giống nó
        if only and i not in only and not any(q["id"] in only for q in Q): continue
        T = cells(base, i, index)
        if T is None:
            ok = False
            print(f"SỬA  {i}: chưa vẽ, cần cho {', '.join(q['id'] for q in Q)}")
            continue
        C = [flat(R[q.get("ref", 0)], q, H) for q in Q]
        G = [ground(c, q) for c, q in zip(C, Q)]
        L = [bool(q.get("path") or q.get("ring")) for q in Q]
        S0 = [stats(c, b, l)[0] for c, b, l in zip(C, G, L)]
        shots, table = [], []
        for t in T:
            line = []
            for k, q in enumerate(Q):
                p = pose(t, q, H)
                b = cv2.resize(G[k], (p.shape[1], H))
                a = p[..., 3:] if p.shape[2] == 4 else np.ones(p.shape[:2] + (1,), np.float32)
                m = b * (1 - a) + p[..., :3] * a
                if not k: shots.append(m)
                say, dE = judge(S0[k], stats(m, b, L[k])[0], L[k])
                line.append([v for v in say if not (i in J.get("grey", []) and "màu" in v)])
            table.append(line)
        cell = [min(l, key=len) for l in table]
        lost = [q["id"] for k, q in enumerate(Q) if not any(not l[k] for l in table)]
        soft = float(np.median([bake(t) for t in T]))
        bad = {n + 1: v for n, v in enumerate(cell) if v}
        say = [f"{soft:.0%} diện tích là loang mờ nướng sẵn quanh hình: bỏ đi, dùng params.halo hoặc params.blur"] if soft > .3 and i not in J.get("film", {}) else []
        good = len(bad) <= len(T) * .34 and len(lost) <= len(Q) * .34 and not say
        seen = J.get("seen", {}).get(i)                                      # đã tự nhìn và chấp nhận, có ghi lý do
        ok &= good or bool(seen)
        res[i] = good or bool(seen)
        print(("ĐẠT " if good else "XEM " if seen else "SỬA ") + f" {i} ({len(T) - len(bad)}/{len(T)} ô giống nét ref, {len(Q) - len(lost)}/{len(Q)} vùng có ô giống)" + (f"; vùng chưa có ô nào: {', '.join(lost)}" if lost else "") + (f"\n       đã xem bằng mắt: {seen}" if seen and not good else "")
              + "".join("\n       " + v for v in say) + "".join(f"\n       ô {k}: " + "; ".join(v) for k, v in list(bad.items())[:4]))
        rows.append((f"ref: {' '.join(q['id'] for q in Q)}", C))
        rows.append((f"texture: {i}", shots))
    J["match"] = {**J.get("match", {}), **res}
    Path(path).write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
    if rows and out: sheet(rows, out)
    print("Số đạt mới là điều kiện cần. Mở ảnh: che nhãn đi, có nhận ra texture nào thuộc nét ref nào không?")
    return ok


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("scan"); p.add_argument("ref"); p.add_argument("--box", type=nums); p.add_argument("--out", required=True)
    p = sub.add_parser("read"); p.add_argument("style"); p.add_argument("--out")
    p = sub.add_parser("match"); p.add_argument("style"); p.add_argument("ids", nargs="*"); p.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "scan": scan(load(a.ref), a.box, a.out)
    elif a.cmd == "read": read(a.style, a.out)
    else: sys.exit(0 if match(a.style, a.out, a.ids) else 1)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
