"""Cùng một part ở nhiều lần, nhiều khung mà lần nào cũng cong khác: là nhiều hình vẽ, hay MỘT hình bị nhiễu bẻ? Nếu một hình thì gỡ ra hình sạch.

  python straighten.py read KHUNG_DIR so.json RA_DIR     khớp chỗ và cỡ, duỗi phần bẻ, lấy trung vị
  python straighten.py test                              tự kiểm: tự bẻ, tự che một hình biết trước rồi gỡ lại

so.json   {"id": "HIT1", "size": 220, "take": [{"f": 30, "at": [1053, 265]}, {"f": 31, "at": [1053, 265]}, …], "back": 45}
  f     số trong tên tệp khung;  at  tâm ước chừng, px;  size  cạnh ô vuông trùm hết hình, px;  back  độ sáng nền (0–255)
  Lấy 4 tới 12 khung lúc hình đã đủ, từ mọi lần nó xuất hiện. Khung có vật khác đè lên cứ lấy: mỗi lần nó đè một chỗ nên trung vị tự bỏ.
Ra RA_DIR/ID-sach.png (màu, để lấy dải màu), ID-xam.png (xám, để làm texture), ID-so.png (từng khung đã duỗi, để nhìn).

Đọc kết quả
  khớp sau khi chỉ dời và co giãn từ .90     cùng một hình. Phần còn lệch là nhiễu bẻ: bao nhiêu px ở thân, bao nhiêu ở đầu mũi thì đưa đúng chừng đó vào params.flow, warp
  .82 tới .90, duỗi xong lên từ .95          vẫn là một hình, bẻ mạnh
  còn lại                                    nhiều hình thật (nhiều ô), hoặc hình sinh từ nhiễu: sang noisefit.py
Đừng chỉ nhìn điểm sau khi duỗi: phép duỗi kéo được cả hình KHÁC nhau lên .94 (đo ở `test`), nên điểm trước khi duỗi mới là chứng cứ.
"""
import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np


def lum(im, back):
    """độ sáng 0..1, chưa cháy ở lõi: kênh lục nặng nhất vì đỏ bão hòa sớm"""
    return np.clip((.25 * (im[..., 2] - back) + .45 * (im[..., 1] - back) + .3 * (im[..., 0] - back)) / (250 - back), 0, .985)


def cut(im, x, y, s, S):
    k = 256 / S * s
    return cv2.warpAffine(im, np.float32([[k, 0, 128 - k * x], [0, k, 128 - k * y]]), (256, 256), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)


def match(a, b, w):
    return float(np.corrcoef(a[w], b[w])[0, 1])


def settle(im, x, y, S, T, w, back):
    """tâm và cỡ cho khung này trùng mẫu T nhất, từ thô tới mịn"""
    X, best, soft = [x, y, 1.], -9, lambda q: cv2.GaussianBlur(lum(cut(im, *q, S), back), (0, 0), 2)
    for step, sp, n in ((S * .04, .09, 3), (S * .014, .04, 2), (S * .005, .015, 2)):
        G = [(X[0] + i * step, X[1] + j * step, X[2] + k * sp) for i in range(-n, n + 1) for j in range(-n, n + 1) for k in range(-n, n + 1)]
        V = [match(soft(q), T, w) for q in G]; k = int(np.argmax(V)); X, best = list(G[k]), V[k]
    return best, X


def straighten(ims, at, S, back=45):
    Y, X = np.mgrid[0:256, 0:256].astype(np.float32); r = np.hypot(X - 128, Y - 128); w = r < 118
    M = np.median(np.stack([cut(i, *p, 1., S) for i, p in zip(ims, at)]), 0).astype(np.float32)
    for _ in range(2):
        T = cv2.GaussianBlur(lum(M, back), (0, 0), 2)
        with ThreadPoolExecutor(8) as ex:
            R = list(ex.map(lambda q: settle(q[0], *q[1], S, T, w, back), zip(ims, at)))
        C = [cut(i, *q[1], S) for i, q in zip(ims, R)]; M = np.percentile(np.stack(C), 52, 0).astype(np.float32)
    # duỗi: trường dời MỀM (làm nhòe rộng) nên chỉ gỡ được phần bẻ sóng dài; vật lạ đè lên thì không kéo theo được, trung vị bỏ
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1); dis.setVariationalRefinementAlpha(60.)
    g = lambda im: cv2.GaussianBlur(lum(im, back) * 255, (0, 0), 1.5).astype(np.uint8)
    for it in range(4):
        U = [cv2.GaussianBlur(dis.calc(g(M), g(c), None), (0, 0), 7 if it < 2 else 4.5) for c in C]
        Z = [cv2.remap(c, X + u[..., 0], Y + u[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for c, u in zip(C, U)]
        M = np.percentile(np.stack(Z), 50, 0).astype(np.float32)
    T = lum(M, back); after = [match(cv2.GaussianBlur(lum(z, back), (0, 0), 2), cv2.GaussianBlur(T, (0, 0), 2), w) for z in Z]
    on = T > .3; q = np.percentile(r[on], (35, 80)) if on.sum() > 200 else (40, 90)
    bend = [[float(np.median(np.hypot(*(u[m] - np.median(u[on], 0)).T))) * S / 256 for u in U] for m in (on & (r < q[0]), on & (r > q[1]))]
    return M.clip(0, 255), T, R, after, bend, Z


def say(ids, R, after, bend):
    b, a = float(np.median([q[0] for q in R])), float(np.median(after))
    for n, q, z in zip(ids, R, after):
        print(f"  {n}: khớp {q[0]:.2f}, duỗi xong {z:.2f}, tâm {q[1][0]:.0f},{q[1][1]:.0f}, cỡ ×{1 / q[1][2]:.2f}")
    v = ("MỘT hình" if b >= .9 else "MỘT hình, bị bẻ mạnh") if b >= .9 or (b >= .82 and a >= .95) else "NHIỀU hình, hoặc hình sinh từ nhiễu: chạy noisefit.py"
    one = v.startswith("MỘT")
    print(f"KẾT LUẬN {v}. Khớp giữa {b:.2f} → {a:.2f}. Nhiễu bẻ {np.median(bend[0]):.1f} px ở thân, {np.median(bend[1]):.1f} px ở đầu mũi")
    return one


def test():
    """một hình bẻ chín kiểu thì gỡ lại được; chín hình khác nhau thì phải nói là nhiều hình"""
    Y, X = np.mgrid[0:400, 0:400].astype(np.float32); disc = np.hypot(*np.mgrid[-128:128, -128:128]) < 118; ok = True
    def star(cx, cy, k, bend, seed, own=None):
        n = np.random.default_rng(seed); a, b = (cv2.resize(n.normal(size=(5, 5)).astype(np.float32), (400, 400), interpolation=cv2.INTER_CUBIC) * bend for _ in range(2))
        x, y = (X + a - cx) / k, (Y + b - cy) / k; t, r = np.arctan2(y, x), np.hypot(x, y); d = 34 + 62 * np.abs(np.cos(2 * t)) ** 7 * (1.25 + .35 * np.cos(t + 1.3))
        if own is not None:
            q = np.random.default_rng(100 + own); d = 34 + sum(q.uniform(25, 75) * np.exp(-(np.angle(np.exp(1j * (t - c))) / q.uniform(.12, .3)) ** 2) for c in q.uniform(-3.14, 3.14, 5))
        return np.clip((d - r) / 14, 0, 1)
    for name, many in (("một hình", False), ("nhiều hình", True)):
        rng, ims = np.random.default_rng(3), []
        for i in range(9):
            im = 45 + star(200 + rng.uniform(-9, 9), 200 + rng.uniform(-9, 9), rng.uniform(.9, 1.1), 7, i, i if many else None)[..., None] * np.float32([120, 180, 205])
            for _ in range(5):                               # kim lạc đè lên, mỗi khung một chỗ
                u = rng.uniform(80, 320, 2); v = u + rng.uniform(-50, 50, 2); cv2.line(im, tuple(int(q) for q in u), tuple(int(q) for q in v), (255, 255, 255), 3)
            ims.append(im.astype(np.float32))
        print("Đưa vào", name); M, T, R, after, bend, _ = straighten(ims, [(200, 200)] * 9, 240); one = say(range(9), R, after, bend); ok &= one != many
        if not many:                                         # căn hình thật vào hình gỡ được, từ thô tới mịn, rồi so
            true = cut(star(200, 200, 1, 0, 0), 200, 200, 1., 240); g = lambda k, i, j: match(T, cv2.warpAffine(true, np.float32([[k, 0, 128 * (1 - k) + i], [0, k, 128 * (1 - k) + j]]), (256, 256)), disc)
            b = max((g(k, i, j), k, i, j) for k in np.arange(.9, 1.11, .025) for i in range(-9, 10, 3) for j in range(-9, 10, 3)); b = max((g(b[1] + a, b[2] + i, b[3] + j), 0) for a in (-.012, 0, .012) for i in (-1.5, 0, 1.5) for j in (-1.5, 0, 1.5))
            print(f"  so với hình thật: {b[0]:.3f}"); ok &= b[0] > .965
    print("ĐẠT" if ok else "HỎNG")
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=("read", "test")); ap.add_argument("rest", nargs="*"); a = ap.parse_args()
    if a.cmd == "test":
        sys.exit(0 if test() else 1)
    if len(a.rest) != 3:
        ap.error("read cần KHUNG_DIR so.json RA_DIR")
    F = {int(re.findall(r"\d+", p.stem)[-1]): p for p in sorted(Path(a.rest[0]).iterdir()) if p.suffix.lower() in (".png", ".jpg", ".webp") and re.search(r"\d", p.stem)}
    q = json.loads(Path(a.rest[1]).read_text(encoding="utf-8")); out = Path(a.rest[2]); out.mkdir(parents=True, exist_ok=True)
    gone = [t["f"] for t in q["take"] if t["f"] not in F]
    if gone or len(q["take"]) < 4:
        sys.exit(f"không có khung {gone}" if gone else "cần ít nhất 4 khung, lấy từ nhiều lần xuất hiện")
    ims = [cv2.imdecode(np.fromfile(F[t["f"]], np.uint8), 1).astype(np.float32) for t in q["take"]]
    M, T, R, after, bend, Z = straighten(ims, [t["at"] for t in q["take"]], q["size"], q.get("back", 45)); say([f"khung {t['f']}" for t in q["take"]], R, after, bend)
    save = lambda n, im: cv2.imencode(".png", im.astype(np.uint8))[1].tofile(out / f"{q['id']}-{n}.png"); save("sach", M); save("xam", T * 255); save("so", np.hstack([M] + Z[:6]).clip(0, 255)); print(out / f"{q['id']}-xam.png")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
