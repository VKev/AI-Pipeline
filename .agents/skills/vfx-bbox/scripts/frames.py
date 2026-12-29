"""Tách hết khung của một video ref thành ảnh. Chạy trước steady.py khi người dùng đưa video.

  python frames.py CLIP.mp4 INPUT_DIR [--from GIÂY] [--to GIÂY]

Lấy đủ mọi khung, không lấy thưa: đầu dải, giờ tan, đường bay đều đo từ khung liền nhau.
Đoạn thừa trước và sau đòn thì cắt bằng --from, --to. Tệp đánh số từ 000 trong đoạn đã cắt: khung n ở giây n / fps.
Không ghi đè: INPUT_DIR đã có ảnh thì dừng.
"""
import argparse, sys
from pathlib import Path

EXT = {".png", ".jpg", ".jpeg", ".webp"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip", type=Path), ap.add_argument("out", type=Path)
    ap.add_argument("--from", dest="a", type=float, default=0, metavar="GIÂY"), ap.add_argument("--to", dest="b", type=float, metavar="GIÂY")
    v = ap.parse_args()
    try: import cv2
    except ImportError: sys.exit("Cần opencv-python: pip install opencv-python")
    if not v.clip.is_file(): sys.exit(f"Không thấy video: {v.clip}")
    if v.out.is_dir() and any(p.suffix.lower() in EXT for p in v.out.iterdir()): sys.exit(f"{v.out} đã có ảnh. Chọn thư mục khác, mỗi effect một thư mục.")
    c = cv2.VideoCapture(str(v.clip)); fps = c.get(cv2.CAP_PROP_FPS)
    if not c.isOpened() or fps <= 0: sys.exit(f"Không đọc được video: {v.clip}")
    v.out.mkdir(parents=True, exist_ok=True); first = round(v.a * fps); last = round(v.b * fps) if v.b is not None else None
    i = n = 0; size = None
    while last is None or i <= last:
        ok, f = c.read()
        if not ok: break
        if i >= first:
            cv2.imencode(".png", f)[1].tofile(v.out / f"{n:03d}.png"); size = f.shape[1::-1]; n += 1      # imwrite hỏng với đường dẫn có dấu
        i += 1
    if not n: sys.exit("Không có khung nào trong đoạn đã chọn.")
    print(f"{n} khung {size[0]}x{size[1]}, {fps:.3f} fps, {n / fps:.2f} s | {v.out}")
    print(f"Khung n ở giây n / {fps:.3f}. Ghi số fps này vào notes: các bước sau cần nó.")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 2)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    main()
