"""Splits a reference video into all of its frames. Run it before steady.py when the user gives a video.

  python frames.py CLIP.mp4 INPUT_DIR [--from SECOND] [--to SECOND]

Takes every frame, never every other one: the head of a strip, the end of a life and flight paths are measured between neighbours.
Cut what lies before and after the attack with --from and --to. Files are numbered from 000 inside that stretch: frame n is at second n / fps.
Never overwrites: it stops when INPUT_DIR already has pictures.
"""
import argparse, sys
from pathlib import Path

EXT = {".png", ".jpg", ".jpeg", ".webp"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip", type=Path), ap.add_argument("out", type=Path)
    ap.add_argument("--from", dest="a", type=float, default=0, metavar="SECOND"), ap.add_argument("--to", dest="b", type=float, metavar="SECOND")
    v = ap.parse_args()
    try: import cv2
    except ImportError: sys.exit("Needs opencv-python: pip install opencv-python")
    if not v.clip.is_file(): sys.exit(f"No such video: {v.clip}")
    if v.out.is_dir() and any(p.suffix.lower() in EXT for p in v.out.iterdir()): sys.exit(f"{v.out} already has pictures. Choose another folder, one per effect.")
    c = cv2.VideoCapture(str(v.clip)); fps = c.get(cv2.CAP_PROP_FPS)
    if not c.isOpened() or fps <= 0: sys.exit(f"Cannot read the video: {v.clip}")
    v.out.mkdir(parents=True, exist_ok=True); first = round(v.a * fps); last = round(v.b * fps) if v.b is not None else None
    i = n = 0; size = None
    while last is None or i <= last:
        ok, f = c.read()
        if not ok: break
        if i >= first:
            cv2.imencode(".png", f)[1].tofile(v.out / f"{n:03d}.png"); size = f.shape[1::-1]; n += 1      # imwrite fails on paths with accents
        i += 1
    if not n: sys.exit("No frame lies in the chosen stretch.")
    print(f"{n} khung {size[0]}x{size[1]}, {fps:.3f} fps, {n / fps:.2f} s | {v.out}")
    print(f"Frame n is at second n / {fps:.3f}. Write this fps into notes, the later steps need it.")


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 2)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    main()
