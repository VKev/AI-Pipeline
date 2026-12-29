"""Turns a texture as a test: which drawing survives facing the camera all the time, which one is wrong from another angle?

  python turn.py TEXTURE.png --grid 4,2                        measures every cell as a camera facing sprite
  python turn.py TEXTURE.png --grid 1,4 --form strip           as a strip: only straight drawings, the path does the bending
  python turn.py TEXTURE.png --grid 4,2 --out SCRATCH/turn.png puts the drawings round a ring on the floor and turns the camera through 5 angles

A camera facing card is right only when its drawing carries no view of its own. Four things are often painted in and show when the camera turns:
  bend   sickle, hook, flicked tail: the bend belongs to the PATH in space, not to the sheet
  tail   heavy at one end, drawn out to one side: a tail points along the wind, and the wind changes its side when the camera turns
  flat   ring or disc drawn as an ellipse: the perspective of exactly one view
  long   it has an axis: lock that axis to a real direction (streak, spike, strip, upright)
Needs numpy and Pillow.
"""
import argparse, math, sys
from pathlib import Path
import numpy as np
from PIL import Image

AXIS = ("strip", "trail", "streak", "spike", "upright", "plume", "path", "velocity", "radial")   # one axis is already locked to a real direction
LIMIT = dict(low=2.4, long=1.7, soft=1.55, bend=.09, skew=.42, axis_bend=.07)
SHARE = .3                                    # more bad cells than this and the sheet is bad; a few torn cells at the end do not count


def cells(src, grid=(1, 1), size=128):
    """Alpha of every cell, left to right, top to bottom. A picture without alpha uses its brightness."""
    im = src if isinstance(src, Image.Image) else Image.open(src)
    a = np.asarray((im.getchannel("A") if "A" in im.getbands() else im.convert("L")), np.float32) / 255
    w, h = a.shape[1] // grid[0], a.shape[0] // grid[1]
    out = []
    for j in range(grid[1]):
        for i in range(grid[0]):
            c = Image.fromarray((a[j * h:j * h + h, i * w:i * w + w] * 255).astype(np.uint8))
            k = size / max(w, h)
            out.append(np.asarray(c.resize((max(8, round(w * k)), max(8, round(h * k)))), np.float32) / 255)
    return out


def measure(a, aspect=None):
    """long: length over width. bend: sag of the middle axis over its length. skew: weight at one end. hole: empty in the centre.
    aspect: real width / height of the card when built, if it differs from the cell."""
    m = np.where(a > .2, a, 0)
    if m.sum() < 12:
        return None
    y, x = np.nonzero(m)
    w = m[y, x]
    x = x.astype(float) * ((aspect * a.shape[0] / a.shape[1]) if aspect else 1)
    x, y = x - np.average(x, weights=w), y - np.average(y, weights=w)
    c = np.cov(np.vstack([x, y]), aweights=w)
    e, v = np.linalg.eigh(c)
    u, s = x * v[0, 1] + y * v[1, 1], x * v[0, 0] + y * v[1, 0]
    long = math.sqrt(max(e[1], 1e-6) / max(e[0], 1e-6))
    lo, hi = np.percentile(u, 2), np.percentile(u, 98)
    L = max(hi - lo, 1e-6)
    b = np.clip(((u - lo) / L * 24).astype(int), 0, 23)
    t = np.bincount(b, w, 24)
    mid = np.bincount(b, w * s, 24) / np.maximum(t, 1e-6)
    ok = t > .06 * t.max()
    q = (np.arange(24)[ok] + .5) / 24 - .5
    bend = abs(np.polyfit(q, mid[ok] / L, 2, w=np.sqrt(t[ok]))[0]) / 4 if ok.sum() > 5 else 0
    skew = abs(np.average(u ** 3, weights=w)) / max(np.average(u ** 2, weights=w) ** 1.5, 1e-6)
    r = np.hypot(u / max(u.std(), 1e-6), s / max(s.std(), 1e-6))
    core = (r < .45).sum() / max(1, math.pi * (.45 * u.std()) * (.45 * s.std()))
    lie = "up" if abs(v[1, 1]) > .9 else "flat" if abs(v[0, 1]) > .9 else ""           # long axis upright, flat or slanted
    return dict(lie=lie, long=round(long, 2), bend=round(float(bend), 3), skew=round(float(skew), 2), hole=bool(core < .35))


def verdict(q, form="sprite", mirror=False):
    """What is wrong when this drawing faces the camera. Empty: it survives every angle.
    form "stand": faces the camera but no card is rolled, so up and down of the cell are up and down for real.
    mirror: half of the cards are flipped, so tails do not all lean to one side."""
    if not q:
        return []
    low = form == "stand" and q["lie"] == "flat"                      # a low heap lying flat: turned round the upright axis it is still a low heap
    if form in AXIS or form == "stand" and q["lie"] == "up":
        return [f"bent by {q['bend'] * 100:.0f}% of its length"] if q["long"] > 1.4 and q["bend"] > LIMIT["axis_bend"] else []
    out = []
    if q["hole"] and q["long"] > 1.25:
        out.append(f"a ring drawn {q['long']:.1f} times flatter, the perspective of one view")
    elif q["long"] > LIMIT["low" if low else "long"]:
        out.append(f"{q['long']:.1f} times as long as wide without a locked axis")
    if q["long"] > LIMIT["soft"] and q["bend"] > LIMIT["bend"]:
        out.append(f"bent by {q['bend'] * 100:.0f}% of its length")
    if q["long"] > 1.4 and q["skew"] > LIMIT["skew"] and not (low and mirror):
        out.append("heavy at one end, tail drawn out to one side")
    return out


def judge(src, grid=(1, 1), form="sprite", aspect=None, use=None, mirror=False):
    """(share of bad cells, most common reasons). use: look at these cells only."""
    C = cells(src, grid)
    R = [verdict(q, form, mirror) for i, c in enumerate(C) if (use is None or i in use) and (q := measure(c, aspect))]
    said = {}
    for w in (w for r in R for w in r):
        said.setdefault(" ".join(w.split()[:2]), []).append(w)
    top = sorted(said.values(), key=len, reverse=True)
    return sum(map(bool, R)) / max(1, len(R)), [v[len(v) // 2] for v in top[:2]]


def ring(src, grid, out, count=9, S=300):
    """Puts the cells round a ring on the floor, seen from 5 angles. A drawing that survives still forms a ring, a bent one leans its own way on every card."""
    im = src if isinstance(src, Image.Image) else Image.open(src)
    im = im.convert("RGBA")
    w, h = im.width // grid[0], im.height // grid[1]
    C = [im.crop((i * w, j * h, i * w + w, j * h + h)) for j in range(grid[1]) for i in range(grid[0])]
    C = [c.crop(c.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox()) for c in C if np.asarray(c)[..., 3].mean() > 2] or C
    C = [c for c in C if max(c.size) > .35 * max(w, h)] or C                        # leave out the nearly dissolved cells
    views = [(0, 16), (60, 16), (120, 8), (200, 16), (0, 50)]
    sheet = Image.new("RGB", (len(views) * (S + 4), S), (24, 26, 32))
    from PIL import ImageDraw
    for n, (yaw, pitch) in enumerate(views):
        pic = Image.new("RGBA", (S, S), (24, 26, 32, 255))
        d, Y, P = ImageDraw.Draw(pic), math.radians(yaw), math.radians(pitch)
        spot = lambda r, k: (S / 2 + S * .36 * r * math.sin(k - Y), S * .56 + S * .36 * r * math.cos(k - Y) * math.sin(P), math.cos(k - Y))
        d.line([spot(1, k / 40 * 2 * math.pi)[:2] for k in range(41)], fill=(90, 120, 150, 255), width=1)
        for (x, y, z), i in sorted(((spot(1, i / count * 2 * math.pi), i) for i in range(count)), key=lambda q: q[0][2]):
            c = C[i % len(C)]
            k = S * .24 * (1 + .18 * z) / max(c.size)
            c = c.resize((max(1, round(c.width * k)), max(1, round(c.height * k))))
            pic.alpha_composite(c, (int(max(0, min(S - c.width, x - c.width / 2))), int(max(0, min(S - c.height, y - c.height * .75)))))
        d.text((6, 5), f"xoay {yaw}, cao {pitch}", fill=(255, 255, 0, 255))
        sheet.paste(pic.convert("RGB"), (n * (S + 4), 0))
    sheet.save(out)
    print(out)


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--grid", default="1,1")
    ap.add_argument("--form", default="sprite", help="sprite, stand (faces the camera, no card is rolled), or a form with a locked axis: strip, streak, spike, upright, plume")
    ap.add_argument("--aspect", type=float, help="width / height of the card when built")
    ap.add_argument("--out")
    a = ap.parse_args()
    grid, bad, n = tuple(int(v) for v in a.grid.split(",")), 0, 0
    for i, c in enumerate(cells(a.src, grid)):
        q = measure(c, a.aspect)
        if not q:
            print(f"cell {i}: empty")
            continue
        e = verdict(q, a.form)
        n, bad = n + 1, bad + bool(e)
        print(f"cell {i}: {'WRONG WHEN TURNED' if e else 'SURVIVES'} | long {q['long']} | bend {q['bend'] * 100:.0f}% | skew {q['skew']} | {'; '.join(e) or 'carries no view of its own'}")
    if a.out:
        ring(a.src, grid, a.out)
    bad = bad > SHARE * n
    if bad:
        print("Split the drawing: the round mass faces the camera, bend and tail are drawn STRAIGHT and run on a `band` or `path` that follows the real course.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
