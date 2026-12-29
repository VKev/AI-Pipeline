"""Mổ ảnh ref trước khi vẽ và so bản dựng với ref. Cần numpy, opencv-python.

  python look.py stroke ref.png x,y,w,h [thêm vùng …] --out st.png   tách năm bậc tông của từng nét, in mã màu tối → sáng để dán vào brush.PAL
  python look.py cut    ref.png x0,y0 x1,y1 [thêm cặp điểm …]        cắt ngang một nét: độ sáng từ mép này sang mép kia, mép nào sắc, mép nào mất
  python look.py straight ref.png x0,y0 x1,y1 --depth D0,D1 --out s.png   nắn khối dài thành ngang và bỏ phối cảnh, để thấy nó là trụ hay nón
  python look.py detail ref.png shot.png x,y,w,h [thêm vùng …]       độ chi tiết theo cỡ nét, ref so với bản dựng ở cùng vùng
"""
import argparse, sys
import cv2
import numpy as np

nums = lambda s: [float(v) for v in s.split(",")]
lab = lambda im: cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)


def load(p):
    im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        sys.exit(f"không đọc được {p}")
    return im


def stroke(im, boxes, out):
    rows = []
    for k, b in enumerate(boxes):
        x, y, w, h = (int(v) for v in b)
        c = im[y:y + h, x:x + w]
        z = 520 / c.shape[1]
        c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
        L = lab(cv2.bilateralFilter(c, 9, 30, 9))[..., 0]
        step, flat, hexs = np.digitize(L, np.quantile(L, [.2, .45, .7, .88])), np.zeros_like(c), []
        for i in range(5):
            m = np.median(c[step == i], 0) if (step == i).any() else np.zeros(3)
            flat[step == i] = m
            q = cv2.cvtColor(np.uint8([[m]]), cv2.COLOR_BGR2HSV)[0, 0]
            hexs.append(("#%02x%02x%02x" % tuple(int(v) for v in m[::-1]), int(q[0]) * 2, int(q[1]) * 100 // 255))
        rows.append(cv2.copyMakeBorder(np.hstack([c, flat]), 0, 6, 0, 0, cv2.BORDER_CONSTANT))
        print(f"vùng {k + 1}: " + " → ".join(f"{h} sắc {a}° đậm {s}%" for h, a, s in hexs))
        print('  "ten": (' + ", ".join(f'"{h}"' for h, _, _ in hexs) + ")")
    if out:
        cv2.imencode(".png", np.vstack(rows))[1].tofile(out)
        print(out, "| trái: ref phóng to, phải: mỗi bậc tông một màu")


def line(im, p, q, n):
    t = np.linspace(0, 1, n, dtype=np.float32)
    return cv2.remap(im, (p[0] + (q[0] - p[0]) * t)[None].astype(np.float32), (p[1] + (q[1] - p[1]) * t)[None].astype(np.float32), cv2.INTER_CUBIC)


def cut(im, pts):
    for p, q in zip(pts[::2], pts[1::2]):
        n, d = 60, np.hypot(q[0] - p[0], q[1] - p[1])
        L = lab(line(im, p, q, n))[0, :, 0] / 2.55
        g = np.gradient(L) * n / d
        top = L > L.min() + .8 * (L.max() - L.min())
        up, down = float(g.max()), float(-g.min())
        say = lambda v: "sắc" if v > 11 else "mềm" if v > 6 else "mất"
        print("sáng", " ".join(f"{v:.0f}" for v in L[::4]), f"| lòng nét lệch {L[top].std():.1f} (dưới 3 là sạch) | mép vào {up:.0f}/px {say(up)}, mép ra {down:.0f}/px {say(down)}")


def straight(im, p, q, depth, reach, out):
    """Nắn trục thành đường ngang và chia phối cảnh: mép song song trên tờ này là bề ngang thật không đổi."""
    p, q, W, H = np.array(p), np.array(q), 1100, 440
    L = np.hypot(*(q - p))
    n, r, (d0, d1) = np.array([-(q - p)[1], (q - p)[0]]) / L, reach or L * .25, depth
    m = np.linspace(-.03, 1.03, W)                                         # chia đều theo mét, không theo điểm ảnh
    u = m / d1 / ((1 - m) / d0 + m / d1)                                   # vị trí trên ảnh của mét thứ m
    z = (1 - u) / d0 + u / d1                                              # 1 / độ sâu
    v = np.linspace(-1, 1, H)[:, None] * r * z / z.max()
    X, Y = p[0] + (q - p)[0] * u + n[0] * v, p[1] + (q - p)[1] * u + n[1] * v
    o = cv2.remap(im, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    for k in range(1, 8):
        y = H * k // 8
        o[y, ::6] = (0, 255, 255)
        cv2.putText(o, f"{abs(k - 4) / 4 * r:.0f}", (4, y - 3), 0, .4, (0, 255, 255), 1)
    cv2.imencode(".png", o)[1].tofile(out)
    print(out, "| dòng vàng cách đều nhau. Mép khối song song với dòng vàng: hình trụ. Chụm dần: nón. Phình giữa: thoi hoặc cầu.")
    print("Chỉ nhìn mép của chính khối đó, bỏ qua vòng, sét và lóe cắt ngang. Hai đầu: xem khối mờ dần, bị che, hay thật sự thu nhọn.")


def detail(ref, shot, boxes):
    if shot.shape != ref.shape:
        shot = cv2.resize(shot, ref.shape[1::-1], interpolation=cv2.INTER_AREA)
    k = ref.shape[1] / 1672
    size = [(.7, 1.5), (1.5, 3), (3, 6), (6, 12), (12, 24)]
    def bands(im, b):
        A = lab(im)
        x, y, w, h = (int(v) for v in b)
        o = []
        for lo, hi in size:
            d = (cv2.GaussianBlur(A, (0, 0), lo * k) - cv2.GaussianBlur(A, (0, 0), hi * k))[y:y + h, x:x + w]
            o.append((d[..., 0].std(), np.hypot(d[..., 1].std(), d[..., 2].std())))
        return o, A[y:y + h, x:x + w, 0].mean() / 2.55
    print("lệch sáng / lệch màu, theo cỡ nét " + " ".join(f"{2.2 * lo * k * 1.4:.0f}px" for lo, _ in size) + " | độ sáng")
    for i, b in enumerate(boxes):
        r, s = bands(ref, b), bands(shot, b)
        for n, (o, m) in (("ref ", r), ("dựng", s)):
            print(f"vùng {i + 1} {n}", "  ".join(f"{a:4.1f}/{c:3.1f}" for a, c in o), f"| {m:.0f}")
        say = []
        fine, big = (sum(v[0] for v in s[0][j]) / max(1e-3, sum(v[0] for v in r[0][j])) for j in (slice(0, 2), slice(3, 5)))
        if big < .75: say.append("thiếu mảng lớn, hình phẳng: thêm mảng màu và khoảng tối")
        if big > 1.35: say.append("mảng lớn gắt hơn ref: hạ tương phản giữa các mảng")
        if fine > 1.35: say.append("nét nhỏ quá nhiều: bỏ bớt sợi và lông cọ")
        if fine < .65: say.append("thiếu nét nhỏ: thêm điểm nhấn, vụn nét")
        if abs(r[1] - s[1]) > 7: say.append("tối hơn ref" if s[1] < r[1] else "sáng hơn ref")
        print("       ", "; ".join(say) or "gần ref")


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("stroke"); p.add_argument("ref"); p.add_argument("box", nargs="+", type=nums); p.add_argument("--out")
    p = sub.add_parser("cut"); p.add_argument("ref"); p.add_argument("pt", nargs="+", type=nums)
    p = sub.add_parser("straight"); p.add_argument("ref"); p.add_argument("a", type=nums); p.add_argument("b", type=nums); p.add_argument("--depth", type=nums, default=[1, 1]); p.add_argument("--reach", type=float); p.add_argument("--out", required=True)
    p = sub.add_parser("detail"); p.add_argument("ref"); p.add_argument("shot"); p.add_argument("box", nargs="+", type=nums)
    a = ap.parse_args()
    im = load(a.ref)
    if a.cmd == "stroke": stroke(im, a.box, a.out)
    elif a.cmd == "cut": cut(im, a.pt)
    elif a.cmd == "straight": straight(im, a.a, a.b, a.depth, a.reach, a.out)
    else: detail(im, load(a.shot), a.box)


if __name__ == "__main__":
    from pathlib import Path
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
