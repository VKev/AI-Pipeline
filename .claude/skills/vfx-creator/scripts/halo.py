"""Quầng sáng loang ra theo luật nào, và bản dựng có đúng luật đó không? Đo theo khoảng cách tới MÉP HÌNH.

  python halo.py effect.json RA.html INPUT_DIR [--at 9,12,54]     phần sáng thêm ở 3, 8, 14, 22, 32, 45, 65 px tính từ mép: ref | dựng, theo từng ảnh và trung vị cả đoạn
  python halo.py --test                                           tự kiểm

Đừng đo theo bán kính quanh tâm: gai, tia chạy qua vòng đo bị tính thành quầng, đọc nhầm ra "thiếu quầng tròn" rồi thêm một đĩa sáng không có trong ref.
Ref cùng một đường cong ở mọi cú (chỉ phụ thuộc khoảng cách tới mép): đó là bloom, chỉnh `bloom` của cả effect một lần. Cú nào lệch hẳn khỏi đường chung mới cần lớp quầng riêng.
"""
import argparse, json, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
AT = (3, 8, 14, 22, 32, 45, 65)


def lin(c):
    c = np.asarray(c, np.float32) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def halo(im, bg):
    """im, bg RGB. Hình là chỗ đã sáng và đặc; quầng là phần ánh sáng thêm vào nền ở quanh nó"""
    a, b = lin(im).max(2), lin(bg).max(2); s = np.asarray(im).astype(int); k = sorted(range(3), key=lambda c: -s[..., c].astype(float).mean())
    body = ((s[..., k[0]] > 200) & (s[..., k[1]] > 105)).astype(np.uint8); body = cv2.morphologyEx(body, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if body.sum() < 300:
        return None
    d = cv2.distanceTransform(1 - body, cv2.DIST_L2, 5); return [float(np.median((a - b)[z])) if (z := (d >= r) & (d < r + max(3, r * .12))).sum() > 150 else np.nan for r in AT]


def test():
    Y, X = np.mgrid[0:500, 0:700]; bg = np.full((500, 700, 3), 40, np.uint8); shape = ((np.abs(X - 350) < 90) & (np.abs(Y - 250) < 30)) | (np.hypot(X - 350, Y - 250) < 60); d = cv2.distanceTransform((~shape).astype(np.uint8), cv2.DIST_L2, 5); g = .5 * np.exp(-d / 15)
    v = lin(np.full((500, 700), 40)) + g; s = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055) * 255; im = np.dstack([s, s * .25 + 25, np.full_like(s, 40)]).clip(0, 255); im[shape] = (255, 220, 160)
    r = halo(im.astype(np.uint8), bg); want = [.5 * np.exp(-(a + max(3, a * .12) / 2) / 15) for a in AT]; ok = all(abs(x - y) < .03 for x, y in zip(r, want)); print([round(x, 3) for x in r], [round(x, 3) for x in want], "ĐẠT" if ok else "HỎNG"); return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8"); ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("src", nargs="*"); ap.add_argument("--at"); ap.add_argument("--test", action="store_true"); a = ap.parse_args()
    if a.test:
        sys.exit(0 if test() else 1)
    if len(a.src) != 3:
        ap.error("cần effect.json RA.html INPUT_DIR")
    from likeness import Pair
    f = Path(a.src[0]); spec = json.loads(f.read_text(encoding="utf-8")); P = Pair(spec, a.src[1], a.src[2], f.parent); R = []
    say = lambda v: " ".join("   -" if np.isnan(x) else f"{x * 1000:4.0f}" for x in v)
    try:
        print("ảnh | sáng thêm ×1000 ở " + ", ".join(map(str, AT)) + " px từ mép: ref | dựng")
        for i in [int(x) for x in a.at.split(",")] if a.at else range(1, len(spec["refs"]) + 1):
            t = spec["refs"][i - 1]["t"]; x, y = halo(np.asarray(P.refs[i - 1]), np.asarray(P.back(i))), halo(np.asarray(P.got(t)), np.asarray(P.got(t, False)))
            if x and y:
                R.append((x, y)); print(f"{i:4} | {say(x)} | {say(y)}") if a.at or i % 6 == 0 else None
    finally:
        P.br.close()
    if not R:
        sys.exit("không ảnh nào có hình đủ sáng để đo quầng")
    M = np.nanmedian(np.array(R), 0); q = M[1] / np.maximum(M[0], 1e-3); print(f"GIỮA | {say(M[0])} | {say(M[1])}"); print("dựng/ref " + " ".join(f"{v:.2f}" for v in q))
    g, w = float(np.nanmedian(q[:4])), float(np.nanmedian(q[4:])); print("ĐÚNG LUẬT" if .8 <= g <= 1.25 else f"{'THIẾU' if g < 1 else 'THỪA'} quầng sát mép {g:.2f} lần: dò `bloom` của cả effect từng nấc", "" if .6 <= w <= 1.7 else f"| quầng xa {w:.2f} lần: lớp quầng rộng, sương {'đang thiếu' if w < 1 else 'quá tay'}")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
