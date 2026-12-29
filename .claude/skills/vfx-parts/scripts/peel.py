"""Peel a reference picture into the layers an artist would build, and measure how each layer changes with time.

  python peel.py sheet INPUT_DIR OUT.jpg --at 5,9,14 [--box x,y,w,h] [--stay 4]    one row per picture, one column per layer
  python peel.py curve INPUT_DIR --from 5 --to 20 [--box x,y,w,h] [--centre x,y] [--only body,dark] [--json OUT.json]
                                                                                  per layer: when it is born, peaks and dies, its size and its strength as ready curves
Pictures come from the shared page (numbers count from 1). For the full frame rate of a video:
  … --frames "DIR/%03d.png" --bare PLATE.png|N [--fps 30]                         numbers are then the numbers of the files

Layers, told apart by what can be measured and not by names:
  core   nearly white, clipped                        → small bright shape, own clock, dies first
  body   coloured and crisp, lighter than the plate   → the drawing people remember
  line   thinner than 1% of the width                 → sparks, needles, strands: particles, not part of the body drawing
  dark   darker than the plate                        → smoke, scorch, gaps: covers, so it is alpha and never additive
  glow   smooth light left when the others are gone   → shader falloff, no texture
  stay   what is still there --stay pictures later    → residue: ground marks, smoke, embers. The rest is flash

Read it like this: a column that shows a complete, simple shape is a layer that can be built alone. A column that shows two unlike
shapes still holds two layers: narrow --box, or look at another moment. The columns are a help to see, not textures: draw the shape anew.
`curve` prints size and strength as [[age 0-1, 0-1], ...]: they go straight into sizeCurve and alphaCurve, so one still drawing can follow the reference.
"""
import argparse
import base64
import io
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
NAMES = ("core", "body", "line", "dark", "glow", "stay")
lum = lambda a: a @ np.float32([.114, .587, .299])                                 # BGR
lin = lambda a: (np.asarray(a, np.float32) / 255) ** 2.2
back = lambda a: (np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
soft = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)


class Source:
    def __init__(s, a):
        s.fps = a.fps
        if a.frames:
            s.get = lambda n: cv2.imdecode(np.fromfile(a.frames % n, np.uint8), 1)
            s.has = lambda n: Path(a.frames % n).is_file()
            s.time = lambda n: n / a.fps
            s.bare = s.get(int(a.bare)) if (a.bare or "").isdigit() else cv2.imdecode(np.fromfile(a.bare, np.uint8), 1) if a.bare else None
        else:
            from book import Book
            b = Book(a.folder)
            pics = [cv2.imdecode(np.frombuffer(base64.b64decode(q["src"].split(",", 1)[1]), np.uint8), 1) for q in b.need("images")]
            when = [q.get("t") for q in ((b.get("creator") or {}).get("spec") or {}).get("refs") or []]
            s.get, s.has = lambda n: pics[n - 1], lambda n: 1 <= n <= len(pics)
            s.time = lambda n: when[n - 1] if len(when) == len(pics) and when[n - 1] is not None else (n - 1) / a.fps
            s.bare = pics[int(a.bare) - 1] if (a.bare or "").isdigit() else np.median(np.stack(pics[:: max(1, len(pics) // 15)]), 0).astype(np.uint8)
        if s.bare is None:
            sys.exit("--frames needs --bare: a clean plate, or the number of a picture without the effect")


def layers(im, bare, later=None):
    """linear light of every layer; dark is the light it takes away"""
    k = im.shape[1] / 1280
    A, B = lin(soft(im, .6 * k)), lin(soft(bare, .6 * k))
    up, down = np.clip(A - B, 0, None), np.clip(B - A, 0, None)
    L, D = lum(up), lum(down)
    r = lambda px: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(px * k)) + 1,) * 2)
    core = step(lum(A), .62, .8) * step(A.min(-1) / (A.max(-1) + 1e-4), .3, .5)
    thin = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, r(6))
    line = step(thin, .03, .1) * step(thin / (L + 1e-4), .35, .6) * (1 - core)
    grad = soft(np.hypot(cv2.Sobel(np.sqrt(L), cv2.CV_32F, 1, 0), cv2.Sobel(np.sqrt(L), cv2.CV_32F, 0, 1)), 2 * k)
    near = cv2.dilate(step(grad, .05, .16), r(5))                                 # a body has a border, light has none
    top = step(L, .05, .16)
    body = np.maximum.reduce([near * top, cv2.erode(cv2.dilate(near * top, r(16)), r(16)) * top, step(L, .3, .5)]) * (1 - line) * (1 - core)
    solid = np.clip(core + body + line, 0, 1)[..., None]
    w = soft(1 - solid[..., 0], 12 * k)[..., None] + .02
    glow = np.where(solid > .3, soft(up * (1 - solid), 12 * k) / w, up)           # bridge the glow under the crisp shapes
    dark = step(D, .006, .03) * step(D / (lum(B) + .01), .12, .35)
    out = {"core": A * core[..., None], "body": up * body[..., None], "line": up * line[..., None], "dark": np.repeat((D * dark)[..., None], 3, -1), "glow": np.minimum(glow, up + .02)}
    if later is not None:
        C = lin(soft(later, .6 * k)) - B
        out["stay"] = np.where(np.abs(C) < np.abs(A - B), np.abs(C), np.abs(A - B)) * step(np.minimum(np.abs(C).max(-1), np.abs(A - B).max(-1)), .01, .04)[..., None]
    return out


def crop(a, box):
    return a if not box else a[box[1]:box[1] + box[3], box[0]:box[0] + box[2]]


def sheet(s, a):
    rows = []
    for n in a.at:
        im = s.get(n)
        P = layers(im, s.bare, s.get(n + a.stay) if s.has(n + a.stay) else None)
        cells = [crop(im, a.box)] + [crop(back(P[k] * (3 if k in ("dark", "glow", "stay") else 1)), a.box) if k in P else None for k in NAMES]
        w = a.w
        h = round(w * cells[0].shape[0] / cells[0].shape[1])
        cells = [np.zeros((h, w, 3), np.uint8) if c is None else cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA) for c in cells]
        for c, t in zip(cells, (f"{n}  {s.time(n):.2f}s", *NAMES)):
            cv2.putText(c, t, (5, 14), 0, .42, (0, 0, 0), 3), cv2.putText(c, t, (5, 14), 0, .42, (200, 255, 200), 1)
        rows.append(np.hstack(cells))
    cv2.imencode(".jpg", np.vstack(rows), [1, 92])[1].tofile(a.out)
    print(f"{a.out}: rows {a.at}, columns picture | {' | '.join(NAMES)} (dark, glow, stay shown three times as strong)")


def measure(P, box, centre):
    out = {}
    for k, v in P.items():
        L = lum(crop(v, box))
        m = L > (.004 if k in ("dark", "glow") else .03)
        if m.sum() < 30:
            out[k] = (0, 0, 0, None)
            continue
        ys, xs = np.nonzero(m)
        cx, cy = centre if centre else (xs.mean(), ys.mean())
        c = crop(v, box)[m]
        c = back(c[lum(c) >= np.percentile(lum(c), 60)].mean(0))[::-1]
        out[k] = (int(m.sum()), float(np.percentile(np.hypot(xs - cx, ys - cy), 85)), float(np.percentile(L[m], 90)), "#%02x%02x%02x" % tuple(int(x) for x in c))
    return out


def knots(pts, most=6):
    """a curve a person can read: single odd pictures smoothed away, at most six knots"""
    y = [p[1] for p in pts]
    pts = [[p[0], float(np.median(y[max(0, i - 1): i + 2])) if 0 < i < len(y) - 1 else y[i]] for i, p in enumerate(pts)]
    return next(q for t in (.05, .08, .12, .18, .26, .4, 2) for q in [slim(pts, t)] if len(q) <= most)


def slim(pts, tol):
    """fewest knots that keep the curve within tol"""
    pts = [tuple(p) for p in pts]
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    d = [abs(y - (y0 + (y1 - y0) * (x - x0) / max(x1 - x0, 1e-6))) for x, y in pts]
    i = int(np.argmax(d))
    return [pts[0], pts[-1]] if d[i] < tol else slim(pts[: i + 1], tol)[:-1] + slim(pts[i:], tol)


def curve(s, a):
    N = [n for n in range(a.first, a.last + 1) if s.has(n)]
    cx = [a.centre[0] - (a.box[0] if a.box else 0), a.centre[1] - (a.box[1] if a.box else 0)] if a.centre else None
    M = [measure(layers(s.get(n), s.bare), a.box, cx) for n in N]
    out, twice = {}, []
    for k in NAMES[:-1]:
        if a.only and k not in a.only:
            continue
        area = np.array([m[k][0] for m in M], float)
        top = area.max()
        if top < 60:
            continue
        on = np.nonzero(area > .06 * top)[0]
        i, j = on[0], on[-1]
        T, R, S = [s.time(N[q]) for q in range(i, j + 1)], [M[q][k][1] for q in range(i, j + 1)], [M[q][k][2] for q in range(i, j + 1)]
        life = max(T[-1] - T[0], 1 / s.fps)
        age = [(t - T[0]) / life for t in T]
        size = knots([[x, r / max(R)] for x, r in zip(age, R)])
        gain = knots([[x, v / max(S)] for x, v in zip(age, S)])
        p = int(np.argmax(area))
        if sum(area[q] > .7 * top and area[q] >= area[max(0, q - 1): q + 2].max() and area[i:q].size and area[i:q].min() < .45 * top for q in range(i, j + 1)):
            twice.append(k)
        out[k] = {"birth": round(T[0], 3), "peak": round(s.time(N[p]), 3), "death": round(T[-1], 3), "life": round(life, 3), "radius_px": round(max(R), 1), "colour": M[p][k][3],
                  "sizeCurve": [[round(x, 2), round(y, 2)] for x, y in size], "alphaCurve": [[round(x, 2), round(y, 2)] for x, y in gain]}
        q = out[k]
        print(f"{k:5} born {q['birth']:.2f}  peak {q['peak']:.2f}  gone {q['death']:.2f} s  radius {q['radius_px']:.0f} px  {q['colour']}\n      size  {q['sizeCurve']}\n      alpha {q['alphaCurve']}")
    if twice:
        print(f"{', '.join(twice)} fades and comes back: more than one event in this range or box, so these curves are no use. Narrow --from, --to or --box to one event")
    if a.json:
        Path(a.json).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if not out:
        print("nothing above the plate in this box")


def main():
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(encoding="utf-8")
    ints = lambda t: [int(float(x)) for x in t.split(",")]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("sheet", "curve")), ap.add_argument("folder"), ap.add_argument("out", nargs="?")
    ap.add_argument("--at", type=ints), ap.add_argument("--box", type=ints), ap.add_argument("--stay", type=int, default=4), ap.add_argument("--w", type=int, default=260)
    ap.add_argument("--from", dest="first", type=int), ap.add_argument("--to", dest="last", type=int), ap.add_argument("--centre", type=ints), ap.add_argument("--only", type=lambda t: t.split(",")), ap.add_argument("--json")
    ap.add_argument("--frames"), ap.add_argument("--bare"), ap.add_argument("--fps", type=float, default=30)
    a = ap.parse_args()
    s = Source(a)
    if a.cmd == "sheet":
        if not a.at or not a.out:
            ap.error("sheet needs OUT.jpg and --at")
        return sheet(s, a)
    if a.first is None or a.last is None:
        ap.error("curve needs --from and --to")
    curve(s, a)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 2)
    except ImportError:
        pass
    main()
