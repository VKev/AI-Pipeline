"""Kéo thẳng hình cong trên ref rồi suy ra texture.

  python trace.py look  effect.json INPUT_DIR SO.png --layer PA1 --at 5,6,7,8     mỗi ảnh ba hàng: ref đã kéo thẳng | độ phủ | tông
  python trace.py take  effect.json INPUT_DIR OUT.npz --layer PA1 [--at 3,4,5]    ghi độ phủ, tông, độ tin của từng ảnh, cùng ô với texture của lớp
  python trace.py bits  effect.json INPUT_DIR SO.png [--at 5,6,9] [--not PA1,PB1]    tìm mọi mảnh rời (nước văng, mảnh vỡ), xoay thẳng, đánh số
  python trace.py bits  effect.json INPUT_DIR OUT/wt-splash.png --at … --pick 3,8,12,… ghi các mảnh đã chọn thành sheet, mỗi mảnh sáu bước từ liền tới đứt
  python trace.py split effect.json RA.html INPUT_DIR --layer PA1 --at 5,6,7,8    đếm dòng nước tách rời và phần hở giữa các dòng, ref cạnh bản dựng

Vì sao kéo thẳng: trên ảnh, dải cong và bị phối cảnh nén nên không đọc được khe, lỗ, sợi. Kéo thẳng theo đường 3D đã khớp (closeup.py fit) thì
mọi dòng chảy nằm ngang. Lúc đó làm mượt theo hàng ngang là sạch nhiễu nén mà mép trên dưới của từng dòng vẫn còn nguyên.

Tách nền: màu nhìn thấy = phủ × màu nước + (1 − phủ) × nền. Biết nền (điểm giữa mọi khung) và biết dải màu của lớp thì giải ra phủ và tông cho từng điểm.
Điểm nào không dải màu nào giải được (nhân vật, vật khác đè lên) thì độ tin về 0, water.py band dùng đường viền chấm tay ở đó.

Kết quả là khuôn: bố cục, khe, lỗ, chỗ trắng. Sợi mảnh hơn một điểm ảnh gốc thì ref không có, để shader sinh từ texture sợi.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, median_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from closeup import Built, Eyes, Ref, lay, sheet, unroll

WATER = ("#2a4f94@0", "#1f5fc4@.06", "#3f86e0@.22", "#6fb0f0@.4", "#a4d4fa@.6", "#d2ecfd@.8", "#ffffff@1")        # màu@tông. Phải có màu tối nhất nhìn thấy, thiếu thì khe lam đậm bị đọc thành lỗ


def hexes(k):
    """dải màu: mỗi hàng là r, g, b, tông"""
    return np.array([[*(int(h[i:i + 2], 16) for i in (1, 3, 5)), float(h.split("@")[1]) if "@" in h else j / (len(k) - 1)] for j, h in enumerate(k)], np.float32)


def matte(U, B, ramp, sig=14.):
    """phủ, tông 0..1, sai số. Thử mọi màu trên dải, màu nào giải thích điểm này khớp hơn thì nặng hơn"""
    n = 3
    C = np.concatenate([ramp[:-1] + (ramp[1:] - ramp[:-1]) * i / n for i in range(n)] + [ramp[-1:]])
    C, T = C[:, :3], C[:, 3]
    D, a, t, w, best = U - B, 0, 0, 1e-6, np.full(U.shape[:2], 1e9, np.float32)
    for c, k in zip(C, T):
        V = c - B
        q = np.clip((D * V).sum(-1) / np.maximum((V * V).sum(-1), 200.), 0, 1)
        r = np.linalg.norm(D - q[..., None] * V, axis=-1)
        g = np.exp(-(r / sig) ** 2) * (.35 + .65 * q) + 1e-9
        a, t, w, best = a + g * q, t + g * k, w + g, np.minimum(best, r)
    return a / w, t / w, best


def read(R, L, f, eyes, cols, rows, ramp, run=9.):
    """một ảnh ref: màu đã kéo thẳng, phủ, tông, độ tin"""
    t = R.t[f - 1]
    eye = eyes.at(t)
    U, ln = unroll(R.im[f - 1], L, t, eye, cols=cols, rows=rows, pad=0)
    B, _ = unroll(Image.fromarray(R.back(f).astype(np.uint8)), L, t, eye, cols=cols, rows=rows, pad=0)
    ease = lambda A: gaussian_filter1d(gaussian_filter1d(A, run, axis=1), .7, axis=0)       # dòng nằm ngang: mượt dài theo hàng, gần như không mượt dọc
    S = np.stack([ease(U[..., i]) for i in range(3)], -1)
    B = np.stack([gaussian_filter(B[..., i], (1, 4)) for i in range(3)], -1)
    a, k, r = matte(S, B, ramp)
    diff = np.abs(S - B).max(-1)
    a = a * np.clip((diff - 7) / 14, 0, 1)
    x, y = eye(lay(L, t, cols, rows, 0)[0])
    W, H = R.size
    sure = np.clip(1 - (r - 16) / 22, 0, 1) * ((x > 4) & (x < W - 5) & (y > 4) & (y < H - 5))      # ngoài khung hình thì ref không nói gì
    return U, a, k, gaussian_filter(sure, (1.5, 6)), ln


def dense(a, k):
    """độ nặng của nước: phủ, cộng thêm khi trắng. Dùng để đếm dòng"""
    return a * (.45 + .55 * k)


def streams(z, wide):
    """đếm dòng tách rời ở từng cột: đỉnh nào giữa hai bên đều tụt xuống dưới 62% của nó thì là một dòng riêng. Trả số dòng, phần hở trong lòng"""
    n, gap = [], []
    for x in range(0, z.shape[1], 6):
        c = gaussian_filter1d(z[:, x], .8)
        top = c.max()
        if top < .16:
            continue
        on = np.flatnonzero(c > .28 * top)
        i, j = on[0], on[-1]
        if (j - i) / len(c) * wide < .035:                                              # mảnh hơn 3,5 cm thì không xét tách
            continue
        m, low, peak, up = 0, c[i], c[i], True
        for v in c[i:j + 1]:
            if up:
                peak = max(peak, v)
                if v < .62 * peak:
                    m, low, up = m + 1, v, False
            else:
                low = min(low, v)
                if v > low / .62 and v > .28 * top:
                    peak, up = v, True
        n.append(m + (1 if up else 0))
        gap.append(float((c[i:j + 1] < .28 * top).mean()))
    return (float(np.mean(n)), float(np.mean(gap)) * 100, float(np.mean(np.array(n) >= 3)) * 100, len(n)) if n else None


def pieces(R, spec, eyes, at, skip, tint=(236, 240, 250), least=26):
    """mảnh rời sáng màu: tách khỏi nền, gộp các mẩu sát nhau, xoay trục dài đứng lên"""
    from scipy.ndimage import binary_dilation, label
    out = []
    for f in at:
        U, B = gaussian_filter(np.asarray(R.im[f - 1], np.float32), (.8, .8, 0)), R.back(f)
        V = np.array(tint, np.float32) - B
        a = np.clip(((U - B) * V).sum(-1) / np.maximum((V * V).sum(-1), 900), 0, 1)
        r = np.linalg.norm(U - B - a[..., None] * V, axis=-1)
        a = a * np.clip(1.6 - r / 34, 0, 1) * np.clip((U.min(-1) - 135) / 50, 0, 1)
        for i in skip:                                                             # bỏ vùng dải: chỉ lấy mảnh đã rời
            L = next(q for q in spec["layers"] if q["id"] == i)
            if L.get("mesh") != "path" or not (L.get("delay", 0) <= R.t[f - 1] <= L.get("delay", 0) + L["life"]):
                continue
            x, y = eyes.at(R.t[f - 1])(lay(L, R.t[f - 1], 900, 60, 0)[0])
            m = np.zeros(a.shape, bool)
            o = (x > 0) & (x < a.shape[1] - 1) & (y > 0) & (y < a.shape[0] - 1)
            m[y[o].astype(int), x[o].astype(int)] = True
            a[binary_dilation(m, iterations=5)] = 0
        g, n = label(binary_dilation(a > .42, iterations=4))
        for k in range(1, n + 1):
            y, x = np.nonzero((g == k) & (a > .3))
            if len(y) < least * 9 or not len(y):
                continue
            w = a[y, x]
            c = np.array([(x * w).sum(), (y * w).sum()]) / w.sum()
            q = np.stack([x, y], 1) - c
            e, v = np.linalg.eigh((q * w[:, None]).T @ q / w.sum())
            d = v[:, 1] * (-1 if v[1, 1] > 0 else 1)
            l = np.abs(q @ d).max() * 2.12
            out.append(dict(f=f, c=c, d=d, l=max(l, np.abs(q @ [-d[1], d[0]]).max() * 2.12 / .72), n=len(y), a=np.where(g == k, a, 0)))
    return out


def upright(q, w=192, h=256):
    from scipy.ndimage import map_coordinates
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (X + .5 - w / 2) / h, .5 - (Y + .5) / h
    d, l = q["d"], q["l"]
    x, y = q["c"][0] + (d[0] * v - d[1] * u) * l, q["c"][1] + (d[1] * v + d[0] * u) * l
    return map_coordinates(q["a"], [y, x], order=1), l


def steps(z, n=6, reach=.06):
    """một mảnh thành n bước: khoảng cách tới mép giảm dần nên cổ hẹp đứt trước, mảnh giãn ra theo hướng bay"""
    from scipy.ndimage import map_coordinates
    from water import signed
    h, w = z.shape
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    d = gaussian_filter(signed(gaussian_filter(z, 2.2) > .40, 1 / h, 1 / h), 1.4)
    out = []
    for i in range(n):
        t = i / (n - 1)
        k, wide = np.interp(t, [0, .3, 1], [.80, .95, 1.08]), np.interp(t, [0, .3, 1], [.92, 1, .94])
        e = map_coordinates(d, [(Y - h / 2) / k + h / 2, (X - w / 2) / wide + w / 2], order=1, mode="nearest") * k
        e = e + np.interp(t, [0, .25, 1], [.010, .002, -.016])
        out.append(np.minimum(e, np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y)) / h - .006))
    return [np.clip(.5 + .5 * e / reach, 0, 1) for e in out], [np.clip(gaussian_filter(z, 1.5), 0, 1)] * n


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("look", "take", "split", "bits")), ap.add_argument("src"), ap.add_argument("rest", nargs="+")
    ap.add_argument("--layer"), ap.add_argument("--not", dest="no", default=""), ap.add_argument("--pick"), ap.add_argument("--at"), ap.add_argument("--ramp", help="dải màu của chất, tối tới sáng, ghi màu@tông: #1f5fc4@0,#ffffff@1")
    ap.add_argument("--cols", type=int, default=2048), ap.add_argument("--rows", type=int, default=128), ap.add_argument("--run", type=float, default=9.)
    a = ap.parse_args()
    spec = json.loads(Path(a.src).read_text(encoding="utf-8"))
    if a.cmd == "bits":
        R = Ref(spec, a.rest[0])
        eyes = Eyes(spec, R.size)
        P = pieces(R, spec, eyes, [int(v) for v in a.at.split(",")] if a.at else range(1, len(R.im) + 1), [i for i in a.no.split(",") if i])
        P.sort(key=lambda q: -q["n"])
        if not a.pick:
            C = [Image.fromarray(np.uint8(np.clip(upright(q, 128, 170)[0], 0, 1) * 255)).convert("RGB") for q in P[:72]]
            return sheet(C, 12, a.rest[1], [f"{i} a{q['f']} {q['l']:.0f}px" for i, q in enumerate(P[:72])])
        K = [steps(upright(P[int(i)])[0]) for i in a.pick.split(",")]
        A, W = [z for k in K for z in k[0]], [z for k in K for z in k[1]]
        A, W = (np.vstack([np.hstack(z[i:i + 8] + [np.zeros_like(z[0])] * (8 - len(z[i:i + 8]))) for i in range(0, len(z), 8)]) for z in (A, W))
        g = np.uint8(W * 255)
        Image.fromarray(np.dstack([g, g, g, np.uint8(np.clip(A, 1 / 255, 1) * 255)]), "RGBA").save(a.rest[1])
        return print(f"{a.rest[1]}: {len(K)} mảnh, grid [8, {len(A) // K[0][0][0].shape[0]}], run 6")
    L = next((q for q in spec["layers"] if q["id"] == a.layer), None)
    if not L or L.get("mesh") != "path":
        sys.exit("--layer phải là một lớp mesh path")
    R = Ref(spec, a.rest[1] if a.cmd == "split" else a.rest[0])
    t0, t1 = L.get("delay", 0), L.get("delay", 0) + L["life"]
    at = [int(v) for v in a.at.split(",")] if a.at else [i + 1 for i, t in enumerate(R.t) if t0 <= t <= t1]
    eyes = Eyes(spec, R.size)
    ramp, wide = hexes(a.ramp.split(",")) if a.ramp else hexes(WATER), L["emit"]["points"][0]["wid"]
    if a.cmd == "take":
        K = [read(R, L, f, eyes, a.cols, a.rows, ramp, a.run) for f in at]
        np.savez_compressed(a.rest[1], frames=at, t=[R.t[f - 1] for f in at], cover=np.float16([q[1] for q in K]), tone=np.float16([q[2] for q in K]), sure=np.float16([q[3] for q in K]), length=K[0][4], width=wide)
        for f, q in zip(at, K):
            print(f"ảnh {f:2d}: phủ {100 * (q[1] > .3).mean():.0f}% ô, tin được {100 * q[3].mean():.0f}%")
        return
    if a.cmd == "look":
        C, G = [], []
        for f in at:
            U, m, k, s, _ = read(R, L, f, eyes, a.cols, a.rows, ramp, a.run)
            g = lambda z: Image.fromarray(np.uint8(np.clip(z, 0, 1) * 255)).convert("RGB")
            for n, i in (("ref kéo thẳng", Image.fromarray(np.uint8(np.clip(U, 0, 255)))), ("độ phủ", g(m)), ("tông × phủ (đỏ: không tin)", Image.fromarray(np.uint8(np.clip(np.dstack([m * k + (1 - s) * .6, m * k, m * k]), 0, 1) * 255)))):
                C.append(i), G.append(f"anh {f}  {n}")
        return sheet(C, 1, a.rest[1], G)
    br = Built(a.rest[0], R.size)
    try:
        print("ảnh   số dòng trung bình   phần hở %   cột có từ 3 dòng %   (ref / dựng)")
        A, D = [], []
        for f in at:
            x = streams(dense(*read(R, L, f, eyes, a.cols, a.rows, ramp, a.run)[1:3]), wide)
            keep, R.back = R.back, lambda f, b=np.asarray(br.im(R.t[f - 1], False), np.float32): b
            im, R.im[f - 1] = R.im[f - 1], br.im(R.t[f - 1], lamp=False)
            y = streams(dense(*read(R, L, f, eyes, a.cols, a.rows, ramp, a.run)[1:3]), wide)
            R.back, R.im[f - 1] = keep, im
            if x and y:
                A.append(x), D.append(y)
                print(f"{f:3d}   {x[0]:5.2f} / {y[0]:5.2f}      {x[1]:5.1f} / {y[1]:5.1f}      {x[2]:5.1f} / {y[2]:5.1f}")
        if A:
            x, y = np.mean(A, 0), np.mean(D, 0)
            print(f"trung bình {x[0]:.2f} / {y[0]:.2f}, hở {x[1]:.1f} / {y[1]:.1f}%, từ 3 dòng {x[2]:.0f} / {y[2]:.0f}%")
            if y[0] < .8 * x[0] or y[1] < .6 * x[1]:
                print("XEM LẠI: chất dính thành một tấm, ref tách thành nhiều dòng hơn. Thêm mask cắt (clip), kéo khuôn từ ref (take), hoặc thêm lớp dòng riêng lệch cao độ")
    finally:
        br.b.close()


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
