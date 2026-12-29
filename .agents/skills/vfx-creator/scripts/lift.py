"""Nhấc nét vẽ từ ảnh ref ra texture: phóng to giữ nét cọ, tách nền, nắn thẳng dải, cắt mảnh, trải lên khối.

Dùng khi ref vẽ tay cầu kỳ mà công thức sinh hình không ra được tay vẽ ấy. Chỉ nhấc từ ảnh của chính người dùng.
  python lift.py up REF.png OUT.png --k 4            phóng to, xem thử nét
  import lift: upscale, unmix, strip, cut, bake      dùng trong draw.py của effect
Ảnh là mảng float 0..1, RGB, giá trị màn hình (sRGB). Toạ độ luôn tính theo px của ảnh ref gốc."""
import sys
from pathlib import Path
import cv2
import numpy as np

S = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1))


def load(p):
    return cv2.cvtColor(cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB).astype(np.float32) / 255


def save(p, a):
    a = np.clip(a, 0, 1); a = (a * 255 + .5).astype(np.uint8)
    cv2.imencode(".png", cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA if a.shape[-1] == 4 else cv2.COLOR_RGB2BGR))[1].tofile(str(p))


def _flow(g, sig, rho):
    s = cv2.GaussianBlur(g, (0, 0), sig); gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(s, cv2.CV_32F, 0, 1, ksize=3)
    A, B, C = [cv2.GaussianBlur(q, (0, 0), rho) for q in (gx * gx, gx * gy, gy * gy)]
    return s, .5 * np.arctan2(2 * B, A - C), np.sqrt((A - C) ** 2 + 4 * B * B) / (A + C + 1e-6)      # hướng cắt ngang nét, độ rõ hướng 0..1


def coherent(img, it=2, sig=1.2, rho=3., amt=.55):
    """lọc sốc theo hướng nét: mép sắc lại, nét liền theo chiều cọ chạy"""
    out, K = img.copy(), np.ones((3, 3), np.uint8); H, W = img.shape[:2]; X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    for _ in range(it):
        s, th, coh = _flow(cv2.cvtColor(np.clip(out, 0, 1).astype(np.float32), cv2.COLOR_RGB2GRAY), sig, rho); vx, vy = np.cos(th), np.sin(th)
        xx, xy, yy = [cv2.Sobel(s, cv2.CV_32F, a, b, ksize=3) for a, b in ((2, 0), (1, 1), (0, 2))]
        L = vx * vx * xx + 2 * vx * vy * xy + vy * vy * yy; w = (np.tanh(np.abs(L) * 24) * amt)[..., None]
        out = out * (1 - w) + np.where(L[..., None] < 0, cv2.dilate(out, K), cv2.erode(out, K)) * w; acc = out.copy()
        for d in (-2., -1., 1., 2.): acc += cv2.remap(out, X - vy * d, Y + vx * d, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = acc / 5
    return out


def upscale(img, k=4, it=2, detail=.35, grain=.6):
    """phóng từng nấc hai lần; chỗ có hướng nét rõ thì làm sắc, chỗ lấm tấm (sương, tuyết) giữ nguyên hạt"""
    a = img.astype(np.float32)
    while k > 1:
        b = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); c = coherent(b, it); hp = b - cv2.GaussianBlur(b, (0, 0), 1.6)
        coh = _flow(cv2.cvtColor(np.clip(b, 0, 1).astype(np.float32), cv2.COLOR_RGB2GRAY), 1.2, 5.)[2]
        w = S(coh, .3, .62)[..., None]; a = np.clip((c + detail * hp) * w + (b * grain + c * (1 - grain) + .5 * hp) * (1 - w), 0, 1); k //= 2
    return a


def cached(ref, k=4):
    """ảnh ref đã phóng, lưu cạnh ảnh gốc để các lần vẽ sau khỏi tính lại"""
    p = Path(ref); q = p.with_name(p.stem + f"_x{k}.png")
    if not q.exists() or q.stat().st_mtime < p.stat().st_mtime: save(q, upscale(load(p), k))
    return load(q)


tolin = lambda x: np.where(x <= .04045, x / 12.92, ((np.maximum(x, 0) + .055) / 1.055) ** 2.4).astype(np.float32)
togam = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055).astype(np.float32)


def bleed(f, m):
    """màu của chỗ có nét loang ra chỗ gần trong suốt, gần trước xa sau; không để điểm ảnh đen nằm dưới độ phủ mỏng"""
    m = np.float32(m)[..., None]; o = (f * m).sum((0, 1)) / max(float(m.sum()), 1e-3) * np.ones_like(f)
    for s in (96, 24, 6):
        w = cv2.GaussianBlur(np.repeat(m, 3, 2), (0, 0), s); q = cv2.GaussianBlur(np.float32(f * m), (0, 0), s) / np.maximum(w, 1e-4); k = S(w, .002, .05); o = o * (1 - k) + q * k
    return np.float32(o)


def unmix(rgb, back, lo=.01, solid=1., linear=True, thin=None, top=.9):
    """tách nét sáng khỏi nền tối: độ phủ nhỏ nhất đủ dựng lại đúng màu ảnh khi đặt lên nền back.
    linear: runtime trộn màu ở không gian tuyến tính nên phải tách ở đó, không thì nét lên hình sáng bệch.
    top: màu sáng nhất mà nét được dùng; để tới 1 thì phần sáng rơi vào đoạn HDR của tone và ngả tím.
    solid < 1: nét đục hơn mức tối thiểu (mũ). thin: màu cho chỗ gần như trong, tránh lấm màu do chia cho số quá nhỏ."""
    c, b = np.asarray(rgb, np.float32), np.broadcast_to(np.asarray(back, np.float32), np.shape(rgb))
    if linear: c, b, top = tolin(c), tolin(b), float(tolin(np.float32(top)))
    a = np.clip((c - b) / np.maximum(top - b, 1e-3), 0, 1).max(-1); a = np.clip((a - lo) / (1 - lo), 0, 1) ** solid
    f = np.clip(b + (c - b) / np.maximum(a, 1e-3)[..., None], 0, 1); f = togam(f) if linear else f
    m = S(a, .015, .12)[..., None]; low = np.asarray(thin, np.float32) if thin is not None else bleed(f, m[..., 0])
    return (f * m + np.clip(low, 0, 1) * (1 - m)).astype(np.float32), a.astype(np.float32)


def spline(P, n):
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]; t = np.linspace(0, 1, 24, endpoint=False)[:, None]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.vstack(o + [P[-1:]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(o, axis=0).T))]; x = np.linspace(0, s[-1], n)
    return np.stack([np.interp(x, s, o[:, j]) for j in (0, 1)], 1), float(s[-1])


def sample(up, k, x, y, blur=0):
    return cv2.remap(up, np.float32(x * k + (k - 1) / 2), np.float32(y * k + (k - 1) / 2), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def strip(up, k, path, width, W, H):
    """nắn thẳng một dải theo đường path (px ref); width: số hoặc danh sách bề rộng dọc đường. Trả ảnh H x W và độ dài đường"""
    C, L = spline(path, W); T = np.gradient(C, axis=0); T /= np.hypot(*T.T)[:, None] + 1e-9; N = np.stack([-T[:, 1], T[:, 0]], 1)
    w = np.interp(np.linspace(0, 1, W), np.linspace(0, 1, np.size(width)), np.atleast_1d(width)); v = (np.arange(H) + .5) / H - .5
    x, y = C[None, :, 0] + v[:, None] * w * N[None, :, 0], C[None, :, 1] + v[:, None] * w * N[None, :, 1]
    return sample(up, k, x, y), L


def polymask(poly, x, y, soft=.35):
    """độ phủ của đa giác tại các điểm (x, y), px ref; mép mềm soft px"""
    P = np.float32(poly); d = np.full(x.shape, 1e9, np.float32); ins = np.zeros(x.shape, bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b - a; t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / max(e @ e, 1e-6), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]))
        ins ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-9) + a[0])
    return S(np.where(ins, d, -d), -soft, soft)


def cut(up, k, poly, root, tip, N, pad=.04, foot=False, soft=.35, asp=None):
    """cắt một mảnh theo đa giác, dựng đứng: root ở dưới, tip ở trên. asp: ô cao gấp asp lần rộng, giữ đúng tỉ lệ thật. Trả rgb, alpha và (bề rộng, bề cao) của ô tính bằng px ref"""
    P, r, t = np.float32(poly), np.float32(root), np.float32(tip); u = (t - r) / np.hypot(*(t - r)); s = np.float32([-u[1], u[0]])
    a, b = (P - r) @ u, (P - r) @ s; lo, hi = (0 if foot else a.min()), a.max(); ln = (hi - lo) / (1 - (pad if foot else 2 * pad)); lo = lo if foot else lo - pad * ln
    m = ln / asp if asp else np.abs(b).max() * 2 * (1 + 2 * pad); W = round(N / asp) if asp else N; mid = (b.max() + b.min()) / 2 if asp else 0
    al = lo + (1 - (np.arange(N) + .5) / N)[:, None] * ln; ac = ((np.arange(W) + .5) / W - .5)[None] * m + mid
    x, y = r[0] + al * u[0] + ac * s[0], r[1] + al * u[1] + ac * s[1]; x, y = np.broadcast_arrays(np.float32(x), np.float32(y))
    return sample(up, k, x, y), polymask(P, x, y, soft), (float(m), float(ln))


def lineback(C, q=30, wide=.16):
    """nền ngay sau một dải nét: màu hai mép trên dưới của dải, lấy mức tối thường gặp dọc theo nét rồi nối tuyến tính qua bề ngang"""
    H, W = C.shape[:2]; h = max(2, H // 14); r = int(W * wide); o = []
    for e in (C[:h].mean(0), C[-h:].mean(0)):
        l = e @ np.float32([.3, .59, .11]); b = np.empty_like(e)
        for x in range(0, W, 8):
            i = np.arange(max(0, x - r), min(W, x + r)); i = i[l[i] <= np.percentile(l[i], q) + 1e-6]; b[x:x + 8] = e[i].mean(0)
        o.append(cv2.GaussianBlur(b[None], (0, 0), W * .05, borderType=cv2.BORDER_REPLICATE)[0])
    v = ((np.arange(H) + .5) / H)[:, None, None]; return o[0][None] * (1 - v) + o[1][None] * v


def seam(A, B, err=None):
    """đường ghép ít lộ nhất giữa hai tấm chồng nhau cùng cỡ (trái là A, phải là B), chạy từ trên xuống. Trả mặt nạ 0..1 của B"""
    e = ((A - B) ** 2).sum(-1) if err is None else err; H, W = e.shape; D = e.copy()
    for y in range(1, H):
        p = np.pad(D[y - 1], 1, constant_values=1e9); D[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    x = int(D[-1].argmin()); X = np.zeros(H, int)
    for y in range(H - 1, -1, -1):
        if y < H - 1: a = max(0, x - 1); x = a + int(D[y, a:x + 2].argmin())
        X[y] = x
    return S(np.arange(W)[None] - X[:, None], -2.5, 2.5)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 3 and sys.argv[1] == "up":
        k = int(sys.argv[sys.argv.index("--k") + 1]) if "--k" in sys.argv else 4; save(sys.argv[3], upscale(load(sys.argv[2]), k)); print(sys.argv[3])
    else: print(__doc__)
