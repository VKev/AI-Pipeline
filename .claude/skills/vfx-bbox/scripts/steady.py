"""Máy quay của ref có đứng yên không. Chạy ngay sau khi xếp ảnh, trước khi vẽ hộp.

  python steady.py INPUT_DIR [--files 01.png,02.png,…] [--fps 25]                      máy có đi không, đi bao nhiêu
  python steady.py INPUT_DIR --effect effect.json [--wall -11] [--json view.json]      giải máy quay 3D trên sân của effect (cần stage.plate, cameras, refs)

Khớp cảnh nền của từng ảnh với ảnh cuối (thường đã hết effect): phóng to thu nhỏ, dời ngang, dời dọc.
Lệnh sau viết "view": [[giây, [lùi mét, quay ngang độ, quay dọc độ]], …] so với camera đầu tiên của effect.
Nền gần và nền xa phóng khác nhau thì máy quay tiến thật (dolly), không phải zoom ống kính: phải giải trong 3D.
Máy quay lao vào mà đọc nhầm thành vật nở ra thì mọi bước sau sai: vòng "tự to", hạt "tự trôi", và bản dựng mất cú đấm.
Dùng: chép `view` vào effect.json. Runtime cho máy quay chạy theo, còn closeup.py, foam.py, trace.py tự đo bằng đúng máy quay của từng khung.
"""
import argparse, base64, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, zoom

EXT = {".png", ".jpg", ".jpeg", ".webp"}


def edge(a):
    """ảnh cạnh đã chuẩn hóa sáng: ánh effect hắt lên nền không làm lệch phép khớp"""
    g = gaussian_filter(a, .8) - gaussian_filter(a, 5)
    return np.clip(g / (np.sqrt(gaussian_filter(g * g, 12)) + 1.5), -3, 3)


def match(a, b, p, grow=None):
    """tìm p = (log phóng, dx, dy) để b nhìn qua p trùng a. Lặp Gauss-Newton, điểm lệch nhiều (nhân vật, effect) tự mất quyền"""
    H, W = a.shape
    y, x = np.mgrid[3:H - 3:2, 3:W - 3:2].astype(np.float32)
    cx, cy, A = (W - 1) / 2, (H - 1) / 2, a[3:H - 3:2, 3:W - 3:2]
    gy, gx = np.gradient(b)
    w = np.zeros_like(A)
    for _ in range(40):
        k = np.exp(-p[0])
        X, Y = (x - cx - p[1]) * k + cx, (y - cy - p[2]) * k + cy
        f = lambda q: map_coordinates(q, [Y, X], order=1, mode="nearest")
        ok = (X > 2) & (X < W - 3) & (Y > 2) & (Y < H - 3)
        r = A - f(b)
        s = 1.4826 * np.median(np.abs(r[ok])) + 1e-3
        w = ok / (1 + (r / (1.2 * s)) ** 2) ** 2
        Gx, Gy = f(gx), f(gy)
        J = np.stack([-(Gx * (X - cx) + Gy * (Y - cy)), -Gx * k, -Gy * k], -1)
        d = np.linalg.solve(np.einsum("ij,ijk,ijl->kl", w, J, J) + 1e-3 * np.eye(3), np.einsum("ij,ijk,ij->k", w, J, r))
        p = p + d * np.array([1, 1, 1])
        if np.abs(d * [W / 2, 1, 1]).max() < .003:
            break
    return p, float(w[ok].mean())


def track(pics):
    """[(phóng, dời x, dời y)] theo phần ảnh, ảnh cuối là (1, 0, 0). Phóng < 1: khung hình rộng hơn, máy còn ở xa"""
    g = [np.asarray(p.convert("L") if hasattr(p, "convert") else p, np.float32) for p in pics]
    g = [q if q.ndim == 2 else q.mean(-1) for q in g]
    f = max(1, g[0].shape[1] / 480)
    g = [zoom(gaussian_filter(q, .5 * f) if f > 1 else q, 1 / f, order=1) for q in g]
    E = [[edge(zoom(gaussian_filter(q, k / 2), 1 / k, order=1) if k > 1 else q) for k in (4, 2, 1)] for q in g]
    H, W = g[0].shape
    out, p = [None] * len(g), np.zeros(3)
    for i in range(len(g) - 1, -1, -1):
        for lv, k in enumerate((4, 2, 1)):
            p, c = match(E[i][lv], E[-1][lv], p * [1, 1 / k, 1 / k])
            p = p * [1, k, k]
        out[i] = (float(np.exp(p[0])), float(p[1] / W), float(p[2] / H), c)
    return out


def undo(im, v):
    """gỡ máy quay theo phép phóng và dời của track(): ảnh nhìn từ máy đứng yên, và mặt nạ chỗ có dữ liệu"""
    a = np.asarray(im, np.float32)
    H, W = a.shape[:2]
    s, dx, dy = v[:3]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = (x + .5 - W / 2) * s + W / 2 + dx * W - .5, (y + .5 - H / 2) * s + H / 2 + dy * H - .5
    o = np.stack([map_coordinates(a[..., c], [Y, X], order=1, mode="nearest") for c in range(a.shape[2])], -1)
    return Image.fromarray(np.uint8(np.clip(o, 0, 255))), (X > -.5) & (X < W - .5) & (Y > -.5) & (Y < H - .5)


def look(cam, k):
    """camera sau khi lùi k[0] mét, quay ngang k[1] độ, quay dọc k[2] độ. Phải khớp hàm view() trong runtime.js"""
    N = lambda v: np.asarray(v, float) / np.linalg.norm(v)
    p, t = np.array(cam["pos"], float), np.array(cam["target"], float)
    d = np.linalg.norm(t - p)
    f = N(t - p)
    p = p - f * k[0]
    y, q = np.radians(k[1]), np.radians(k[2])
    f = np.array([f[0] * np.cos(y) - f[2] * np.sin(y), f[1], f[0] * np.sin(y) + f[2] * np.cos(y)])
    r = N(np.cross(f, [0, 1, 0]))
    f = f * np.cos(q) + np.cross(r, f) * np.sin(q)
    return dict(cam, pos=p.tolist(), target=(p + f * d).tolist())


def at(view, t):
    x = [q[0] for q in view]
    return [float(np.interp(t, x, [q[1][i] for q in view])) for i in range(3)]


def axes(cam, H):
    N = lambda v: v / np.linalg.norm(v)
    p = np.array(cam["pos"], float)
    f = N(np.array(cam["target"], float) - p)
    r = N(np.cross(f, [0, 1, 0]))
    return p, f, r, np.cross(r, f), H / 2 / np.tan(np.radians(cam["vfov"] / 2))


def solve(spec, plate, pics, wall=None):
    """giải (lùi, ngang, dọc) cho từng ảnh: chiếu nền của effect qua sàn và vách rồi khớp với ảnh"""
    cam = next(iter(spec["cameras"].values()))
    wall = wall if wall is not None else spec["stage"]["walls"][0][1]
    W = 480
    H = round(W * pics[0].size[1] / pics[0].size[0])
    small = lambda p: np.asarray(p.convert("L").resize((W, H), Image.BOX), np.float32)
    B, F = edge(small(plate)), [edge(small(p)) for p in pics]
    B2 = [gaussian_filter(B, k) if k else B for k in (3, 1.2, 0)]
    y, x = np.mgrid[3:H - 3:2, 3:W - 3:2].astype(np.float32)
    P0, f0, r0, u0, K = axes(cam, H)

    def see(q, b):
        p, f, r, u, _ = axes(look(cam, q), H)
        d = f + r * ((x[..., None] + .5 - W / 2) / K) - u * ((y[..., None] + .5 - H / 2) / K)
        a = np.where(d[..., 1] < -1e-4, -p[1] / np.minimum(d[..., 1], -1e-4), 1e9)
        c = np.where(d[..., 2] < -1e-4, (wall - p[2]) / np.minimum(d[..., 2], -1e-4), 1e9)
        G = p + d * np.minimum(np.minimum(a, c), 200)[..., None] - P0
        z = np.maximum(G @ f0, .1)
        X, Y = W / 2 + K * (G @ r0) / z - .5, H / 2 - K * (G @ u0) / z - .5
        return map_coordinates(b, [Y, X], order=1, mode="nearest"), (X > 1) & (X < W - 2) & (Y > 1) & (Y < H - 2)

    out, q, h = [None] * len(F), np.zeros(3), np.array([.02, .05, .05])
    for i in range(len(F) - 1, -1, -1):
        for lv, k in enumerate((3, 1.2, 0)):
            A = (gaussian_filter(F[i], k) if k else F[i])[3:H - 3:2, 3:W - 3:2]
            for _ in range(14):
                m, ok = see(q, B2[lv])
                e = A - m
                s = 1.4826 * np.median(np.abs(e[ok])) + 1e-3
                w = ok / (1 + (e / (1.2 * s)) ** 2) ** 2
                J = np.stack([(see(q + h * np.eye(3)[j], B2[lv])[0] - see(q - h * np.eye(3)[j], B2[lv])[0]) / (2 * h[j]) for j in range(3)], -1)
                d = np.linalg.solve(np.einsum("ij,ijk,ijl->kl", w, J, J) + np.diag([2., .02, .02]), np.einsum("ij,ijk,ij->k", w, J, e))
                q = q + np.clip(d, -.5, .5)
                if np.abs(d).max() < 1e-3:
                    break
        out[i] = (*q, float((np.minimum(np.abs(e), 1)[ok]).mean()))
    return out


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--files"), ap.add_argument("--fps", type=float), ap.add_argument("--json"), ap.add_argument("--effect"), ap.add_argument("--wall", type=float)
    a = ap.parse_args()
    d = Path(a.folder)
    F = [d / n for n in a.files.split(",")] if a.files else sorted((p for p in d.iterdir() if p.suffix.lower() in EXT), key=lambda p: [int(c) if c.isdigit() else c for c in __import__("re").split(r"(\d+)", p.name)])
    if len(F) < 2:
        sys.exit("cần ít nhất hai ảnh")
    P = [Image.open(p).convert("RGB") for p in F]
    if len({p.size for p in P}) > 1:
        sys.exit("ảnh khác cỡ nhau, không khớp được")
    T = track(P)
    W, H = P[0].size
    print("ảnh        phóng    dời x   dời y (điểm ảnh)   khớp")
    for n, (s, x, y, c) in zip(F, T):
        print(f"{n.name:10s} {s:.4f}  {x * W:+7.1f} {y * H:+7.1f}            {c:.2f}" + ("   KHỚP YẾU, xem bằng mắt" if c < .3 else ""))
    S = [q[0] for q in T]
    far = max(np.hypot(q[1] * W, q[2] * H) for q in T)
    if max(abs(s / S[-1] - 1) for s in S) < .006 and far < .004 * W:
        print("\nMáy quay đứng yên. Không cần view.")
    else:
        i = next((i for i, s in enumerate(S) if abs(s - S[-1]) < .25 * max(abs(v - S[-1]) for v in S)), len(S) - 1)
        print(f"\nMÁY QUAY CÓ ĐI: phóng {S[0]:.3f} → {S[-1]:.3f}, dời xa nhất {far:.0f} điểm ảnh, ba phần tư quãng xong ở ảnh {F[i].name}."
              "\nĐây là một phần cảm giác của đòn. Ghi vào Motion là lực của máy quay, đừng gán cho vật thể, và dựng lại bằng `view`.")
    if a.effect:
        E = json.loads(Path(a.effect).read_text(encoding="utf-8"))
        src = E["stage"]["plate"]
        plate = Image.open(io.BytesIO(base64.b64decode(src.split(",", 1)[1])) if src.startswith("data:") else Path(a.effect).parent / src).convert("RGB")
        V = solve(E, plate, P, a.wall)
        print("\nảnh        lùi (m)  ngang°   dọc°    lệch")
        for n, v in zip(F, V):
            print(f"{n.name:10s} {v[0]:+6.3f}  {v[1]:+6.2f}  {v[2]:+6.2f}   {v[3]:.3f}")
        if a.json:
            t = [q["t"] for q in E["refs"]]
            Path(a.json).write_text(json.dumps({"view": [[t[i], [round(float(q), 4) for q in v[:3]]] for i, v in enumerate(V)]}), encoding="utf-8")
            print(a.json)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 1)
    except ImportError:
        pass
    main()
