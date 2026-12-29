"""Measure the traces of screen effects on the reference pictures or on a whole video. screen.py calls it, it also runs alone.

  python measure.py INPUT_DIR OUT.json                               the reference pictures of the page
  python measure.py INPUT_DIR OUT.json --video CLIP.mp4 --first 13   every frame of the video; --first is the video frame of picture 1
  python measure.py INPUT_DIR OUT.json --video CLIP.mp4 --first 13 --range 80 215

One row of numbers per frame: brightness, saturation, red and blue pulled apart, colour noise at the rim, likeness to the
frame before, camera shift. The signs it finds are printed last. A sign is a hint: open that picture before you believe it.
"""

import argparse, base64, json, math, re, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "vfx-pipeline-visualization" / "scripts"))
from book import Book, stop

WIDE = 640                                                    # working width: fine enough for half a pixel of shift, fast enough for hundreds of frames
KEYS = ("lum", "corner", "sat", "bright", "mid", "sepIn", "sepMid", "sepOut", "noise", "near", "sharp", "move")


def decode(src):
    return cv2.imdecode(np.frombuffer(base64.b64decode(src.split(",", 1)[1]), np.uint8), cv2.IMREAD_COLOR)


def shrink(im):
    h, w = im.shape[:2]
    return cv2.resize(im, (WIDE, round(h * WIDE / w)), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def radius(shape, centre=(.5, .5)):
    """distance from the centre, 1 is the corner of the frame, and the outward direction"""

    h, w = shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = x - centre[0] * w, y - centre[1] * h
    r = np.hypot(dx, dy)
    return r / (math.hypot(w, h) / 2), dx / np.maximum(r, 1), dy / np.maximum(r, 1)


def split(im, centre=(.5, .5), tile=40):
    """How much further out the blue channel sits than the red one, per tile: [(radius, shift in frame heights, weight)].
    Negative means red is outside. Only tiles with clear detail where both channels show the same shape."""

    h, w = im.shape[:2]
    R, B = cv2.GaussianBlur(im[..., 2], (0, 0), 1), cv2.GaussianBlur(im[..., 0], (0, 0), 1)
    rad, ox, oy = radius(im.shape, centre)
    out = []
    for y in range(0, h - tile + 1, tile // 2):
        for x in range(0, w - tile + 1, tile // 2):
            cy, cx = y + tile // 2, x + tile // 2
            o = np.array([ox[cy, cx], oy[cy, cx]], np.float64)
            a, s, ok = R[y:y + tile, x:x + tile], np.zeros(2), False
            sa = a.std()
            if sa < .035:
                continue
            a = (a - a.mean()) / sa
            for turn in range(4):                             # move blue by the estimate and measure what is left, or a large shift is measured short
                b = cv2.getRectSubPix(B, (tile, tile), (x + (tile - 1) / 2 + s[0], y + (tile - 1) / 2 + s[1]))
                sb = b.std()
                if sb < .035:
                    break
                b = (b - b.mean()) / sb
                ok = (a * b).mean() > (.45 if not turn else .7)
                m = (a + b) / 2
                gx, gy = cv2.Sobel(m, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(m, cv2.CV_32F, 0, 1, scale=.125)
                A = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]], np.float64)
                hold = o @ A @ o                              # enough detail across the outward direction to show a shift?
                if not ok or hold < tile * tile * .004:
                    ok = False
                    break
                step = np.linalg.solve(A + np.eye(2) * hold * .02, np.array([(gx * (a - b)).sum(), (gy * (a - b)).sum()], np.float64))      # b(x) = F(x − s), so a − b ≈ s·∇F
                s = s + step
                if np.hypot(*s) > tile * .4:
                    ok = False
                    break
                if np.hypot(*step) < .05:
                    break
            if ok:
                out.append((float(rad[cy, cx]), float(s @ o) / h, float(hold)))
    return out


def ring(tiles, lo, hi):
    q = sorted((s, k) for r, s, k in tiles if lo <= r < hi)
    if len(q) < 3:
        return None
    tot, acc = sum(k for _, k in q), 0
    for s, k in q:
        acc += k
        if acc >= tot / 2:
            return s


def drift(a, b, n=64):
    """How far the camera moved between two frames, in frame heights. Believed only when many tiles at the rim move alike:
    an effect moving in the middle is no camera shake. None: the background has too little detail to tell."""

    h, w = a.shape
    a, b = (q - cv2.GaussianBlur(q, (0, 0), 8) for q in (a, b))
    win, got = cv2.createHanningWindow((n, n), cv2.CV_32F), []
    for y in (0, (h - n) // 2, h - n):
        for x in range(0, w - n + 1, (w - n) // 4):
            if y == (h - n) // 2 and n // 2 < x < w - n * 1.5:
                continue
            p, q = a[y:y + n, x:x + n], b[y:y + n, x:x + n]
            if min(p.std(), q.std()) < .006:
                continue
            (dx, dy), sure = cv2.phaseCorrelate(p, q, win)
            if sure > .25:
                got.append((dx, dy))
    if len(got) < 5:
        return None
    mid = np.median(got, axis=0)
    same = np.hypot(*(np.array(got) - mid).T) < 1
    return float(np.hypot(*mid) / h) if same.mean() > .6 else 0.0


def row(im, prev=None, centre=(.5, .5)):
    """the numbers of one frame (BGR 0–1)"""

    L = im @ np.array([.0722, .7152, .2126], np.float32)
    rad, _, _ = radius(im.shape)
    hi, lo = im.max(2), im.min(2)
    t = split(im, centre)
    rb = im[..., 2] - im[..., 0]
    band = cv2.GaussianBlur(rb, (0, 0), 4) - cv2.GaussianBlur(rb, (0, 0), 28)
    out = {"lum": float(L.mean()), "corner": float(L[rad > .82].mean()), "sat": float(((hi - lo) / (hi + .02)).mean()), "bright": float((L > .7).mean()), "mid": float(((L > .2) & (L < .75)).mean()),
           "sepIn": ring(t, 0, .35), "sepMid": ring(t, .35, .65), "sepOut": ring(t, .65, 1.01), "noise": float(band[rad > .72].std()),
           "sharp": float(cv2.Laplacian(L, cv2.CV_32F).std() / (L.std() + .02)), "near": None, "move": None}
    small = cv2.resize(L, (48, 27), interpolation=cv2.INTER_AREA)
    grey = cv2.resize(L, (320, round(320 * L.shape[0] / L.shape[1])), interpolation=cv2.INTER_AREA)
    if prev is not None:
        a, b = small - small.mean(), prev[0] - prev[0].mean()
        out["near"] = float((a * b).sum() / (math.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
        out["move"] = drift(prev[1], grey)
    return out, (small, grey)


def measure(frames, times, names, centre=(.5, .5)):
    """frames: iterable of 8 bit BGR pictures. Returns {t, name, one list per column}."""

    out, prev = {"t": [], "name": [], **{k: [] for k in KEYS}}, None
    for im, t, n in zip(frames, times, names):
        r, prev = row(shrink(im), prev, centre)
        out["t"].append(round(t, 4))
        out["name"].append(n)
        for k in KEYS:
            out[k].append(None if r[k] is None else round(r[k], 5))
    return out


def runs(on, gap=1):
    """runs of True, holes up to gap are skipped"""

    out = []
    for i, v in enumerate(on):
        if v:
            if out and i - out[-1][1] <= gap + 1:
                out[-1][1] = i
            else:
                out.append([i, i])
    return out


def signals(m):
    """Signs read from the rows: [{kind, i0, i1, top, t, value, text}]"""

    n, out = len(m["t"]), []
    if n < 3:
        return out
    col = lambda k: np.array([np.nan if v is None else v for v in m[k]], float)
    lum, corner, bright, mid, near, noise, sharp = (col(k) for k in ("lum", "corner", "bright", "mid", "near", "noise", "sharp"))
    name = lambda i: m["name"][i]

    def say(kind, a, b, top, value, text):
        out.append({"kind": kind, "i0": int(a), "i1": int(b), "top": int(top), "t": [m["t"][a], m["t"][b]], "value": round(float(value), 4), "text": text})
    for i in range(1, n - 1):
        c0, c1 = corner[i - 1], corner[i + 1]
        lone = min(corner[i] - max(c0, c1), (lum[i] - max(lum[i - 1], lum[i + 1])) * .6)
        if lone > .12 and max(c0, c1) < .35:                                          # a dark background lights up for exactly one frame: flash or negative
            flip = near[i] < .65 or near[i + 1] < .65                                  # a flash keeps the picture underneath, so it still resembles its neighbours; a negative does not
            say("invert" if flip else "flash", i, i, i, lum[i], f"frame {name(i)}: the whole frame is {lum[i]:.2f} bright, its neighbours {lum[i - 1]:.2f} and {lum[i + 1]:.2f}; corners {corner[i]:.2f} against {max(c0, c1):.2f}" + (f". It does not resemble its neighbours (correlation {np.nanmin(near[i:i + 2]):.2f}): did the dark background turn light and the light strokes dark?" if flip else ""))
        elif near[i] < -.25 and near[i + 1] < .3 and lum[i] > .12:
            say("invert", i, i, i, near[i], f"frame {name(i)}: light and dark swapped against the frame before (correlation {near[i]:.2f})")
        if mid[i] < .06 and bright[i] > .12:
            say("twotone", i, i, i, mid[i], f"frame {name(i)}: almost only two tones, {mid[i] * 100:.0f}% mid tones left")
    for a, b in runs(bright > .5):
        i = a + int(np.nanargmax(bright[a:b + 1]))
        if a > 0 and bright[a - 1] < .25:
            say("flash", a, b, i, bright[i], f"frames {name(a)} to {name(b)}: {bright[i] * 100:.0f}% of the frame nearly white")
    far = np.array([np.nan if a is None else a for a in m["sepOut"]], float)
    inn = np.array([np.nan if a is None else a for a in m["sepIn"]], float)
    grow = np.abs(far) - np.nan_to_num(np.abs(inn))
    for a, b in runs((np.abs(far) > .004) & (grow > .002), 2):
        i = a + int(np.nanargmax(np.abs(far[a:b + 1])))
        say("chroma", a, b, i, far[i], f"frames {name(a)} to {name(b)}: near the rim blue sits {'outside' if far[i] > 0 else 'inside'} red by up to {abs(far[i]) * 100:.2f}% of the frame height, near the centre {0 if np.isnan(inn[i]) else abs(inn[i]) * 100:.2f}%")
    base = np.nanpercentile(noise, 20)
    for a, b in runs(noise > max(.012, base * 2.5), 2):
        i = a + int(np.nanargmax(noise[a:b + 1]))
        say("edge", a, b, i, noise[i], f"frames {name(a)} to {name(b)}: red and blue patches at the rim vary by {noise[i]:.3f}, at rest {base:.3f}")
    calm = np.nanpercentile(corner, 20)
    for a, b in runs((corner > calm + .06) | (corner < calm - .06), 1):
        if b - a >= 2:
            i = a + int(np.nanargmax(np.abs(corner[a:b + 1] - calm)))
            say("grade", a, b, i, corner[i] - calm, f"frames {name(a)} to {name(b)}: the four corners are {abs(corner[i] - calm):.2f} {'lighter' if corner[i] > calm else 'darker'} than at rest")
    mv = col("move")
    for a, b in runs(np.nan_to_num(mv) > .008, 1):
        i = a + int(np.nanargmax(np.nan_to_num(mv[a:b + 1])))
        say("shake", a, b, i, mv[i], f"frames {name(a)} to {name(b)}: the whole frame jumps by up to {mv[i] * 100:.2f}% of its height between two frames")
    side = np.array([np.nanmedian(np.r_[sharp[max(0, i - 3):i], sharp[i + 1:i + 4]]) for i in range(n)])
    for a, b in runs(sharp < side * .55):
        i = a + int(np.nanargmin(sharp[a:b + 1] / side[a:b + 1]))
        say("radial", a, b, i, sharp[i] / side[i], f"frame {name(i)}: only {sharp[i] / side[i] * 100:.0f}% of the sharpness of its neighbours. Blurred from a centre, along one direction, or all over?")
    return sorted(out, key=lambda q: (q["i0"], q["kind"]))


class Axis:
    """Picture number (1 is the first, decimals allowed) <-> the time axis of the page. The page counts seconds once the 3D
    step has a clock, before that pictures from 0. fps: the pictures are consecutive frames of a video at that rate."""

    def __init__(s, b, fps=0):
        k = (b.space() or {}).get("clock")
        s.clock = k if k and len(k) > 1 else None
        s.fps = fps or ((b.get("motion") or {}).get("flat") or {}).get("fps") or 0

    def line(s, v, a, z):
        x, y = [q[a] for q in s.clock], [q[z] for q in s.clock]
        if v < x[0] or v > x[-1]:                             # beyond the clock: go on at the pace of its end
            i = 0 if v < x[0] else len(x) - 2
            return y[i] + (v - x[i]) * (y[i + 1] - y[i]) / ((x[i + 1] - x[i]) or 1)
        return float(np.interp(v, x, y))

    def t(s, pic):
        return s.line(pic - 1, 0, 1) if s.clock else pic - 1.

    def pic(s, t):
        return s.line(t, 1, 0) + 1 if s.clock else t + 1.

    def lasts(s, a, z):
        """seconds between two picture numbers, None while nobody knows"""
        return s.t(z) - s.t(a) if s.clock else (z - a) / s.fps if s.fps else None


def seconds(b, n):
    """the place of every reference picture on the page's time axis, and whether that axis is seconds"""
    x = Axis(b)
    return [float(x.t(i + 1)) for i in range(n)], bool(x.clock)


def pictures(b, centre=(.5, .5)):
    pics = b.get("images") or []
    if not pics:
        stop("the page has no reference pictures, run vfx-bbox first")
    t, _ = seconds(b, len(pics))
    m = measure((decode(q["src"]) for q in pics), t, [str(i + 1) for i in range(len(pics))], centre)
    return {"source": "reference pictures", "pic": [i + 1 for i in range(len(pics))], **m}


def places(b, first):
    """the video frame of every reference picture: the numbers in the file names when they rise, else one frame per picture"""
    num = [re.findall(r"\d+", Path(f).stem) for f in b.need("bbox")["files"]]
    num = [int(q[-1]) for q in num if q]
    ok = len(num) == len(b.need("bbox")["files"]) and all(a < z for a, z in zip(num, num[1:]))
    return [first + (q - num[0] if ok else i) for i, q in enumerate(num if ok else b.need("bbox")["files"])]


def video(b, path, first=0, span=None, centre=(.5, .5)):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    a, z = span or (0, 10 ** 9)

    def frames():
        i = 0
        while i <= z:
            ok, im = cap.read()
            if not ok:
                return
            if i >= a:
                yield i, im
            i += 1
    got = [(i, shrink(im)) for i, im in frames()]
    if not got:
        stop(f"no frame could be read from {path}")
    at, axis = places(b, first), Axis(b)

    def number(i):
        """video frame -> picture number, going on at one picture per step beyond both ends"""
        if len(at) < 2:
            return 1 + i - at[0]
        k = max(0, min(len(at) - 2, sum(q <= i for q in at) - 1))
        return 1 + k + (i - at[k]) / (at[k + 1] - at[k])
    pic = [round(number(i), 4) for i, _ in got]
    m = measure(((q * 255).astype(np.uint8) for _, q in got), [axis.t(p) for p in pic], [f"f{i:03d}" for i, _ in got], centre)
    return {"source": f"video {Path(path).name}, {len(got)} frames", "fps": round(fps, 3), "pic": pic, **m}


def tell(m):
    f = lambda v, k=100, d=2: "   –  " if v is None else f"{v * k:6.{d}f}"
    print(f"{m['source']}\n(blue − red is how far blue sits outside red, % of the frame height)\n{'frame':>6} {'picture':>7}   lum% corner%  sat% white%  mid%  | blue − red: inner middle outer | rim  alike  shift%")
    for i in range(len(m["t"])):
        print(f"{m['name'][i]:>6} {m['pic'][i]:7.2f} {f(m['lum'][i], d=1)} {f(m['corner'][i], d=1)} {f(m['sat'][i], d=0)} {f(m['bright'][i], d=1)} {f(m['mid'][i], d=1)} | {f(m['sepIn'][i])} {f(m['sepMid'][i])} {f(m['sepOut'][i])} | {f(m['noise'][i])} {f(m['near'][i], 1)} {f(m['move'][i])}")
    print("\nSigns. Open the picture before you believe one:")
    for q in signals(m):
        print(f"  {q['kind']:9} {q['text']}")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("out", type=Path)
    ap.add_argument("--video", type=Path)
    ap.add_argument("--first", type=int, default=0, help="the video frame that is picture 1. The other pictures follow the numbers in their file names")
    ap.add_argument("--range", type=int, nargs=2, metavar=("FIRST", "LAST"), help="only these video frames")
    ap.add_argument("--centre", type=float, nargs=2, default=(.5, .5), help="where the colour shift spreads from, 0–1 from the top left")
    a = ap.parse_args()
    b = Book(a.folder)
    m = video(b, a.video, a.first, a.range, a.centre) if a.video else pictures(b, a.centre)
    a.out.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    tell(m)
    print(a.out)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 1)
    except ImportError:
        pass
    main()
