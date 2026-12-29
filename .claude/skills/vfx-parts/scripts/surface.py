"""What is this bright area on a floor, a wall, a body or a weapon? Light CAST on the surface, an IMAGE of the source mirrored
in it, a GLOW in front of it, or a MARK that glows by itself. And how shiny is the surface?

  python surface.py read INPUT_DIR --on WHERE --from WHERE [--at N] [--bare N] [--out OUT.png]
  python surface.py test                    self test on floors that it lights itself

WHERE is x,y,w,h in pixels, or the ID of a BBox track or of a part, whose box is then followed from picture to picture.
  --on    the bright area on the surface            --from  the thing that should be its source
  --at    picture to judge, default the brightest   --bare  a picture without the light, default the darkest ones of that area

Four measurements:
  texture   where the surface gets n times brighter, does its texture (joints, scratches) get n times stronger too?
            100% light multiplies the surface: cast. 0% something lies on top of it: glow, smoke, or a smooth reflection
  time      does the area follow the brightness of the source, and does it end with it? Light has no delay and no residue
  image     does the source appear again, upside down, below the line where it touches the floor?
  streak    is its bright core higher than wide, straight below the source? Light cast on a floor is a pool: seen at an angle it is
            wide and flat, never higher than wide (unless the camera looks straight down). A half shiny floor draws an upright streak
"""
import argparse, sys
from pathlib import Path

import cv2
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts")]
SAY = {"cast": "light CAST on the surface: part with light.kind cast", "mirror": "IMAGE of the source in the surface: light.kind mirror",
       "glow": "lies IN FRONT of the surface: light.kind glow, or smoke", "mark": "a MARK that glows by itself, no light: a part of its own (sheet or card)",
       "other": "does not follow this source: name another one with --from", "unsure": "not enough evidence: the surface has no texture here, or the light is too weak"}
line = lambda im: (np.float32(im) / 255) ** 2.2                                       # light adds up only in linear values
grey = lambda im: im @ np.float32([.0722, .7152, .2126])


def cut(im, box):
    x, y, w, h = (int(round(v)) for v in box); H, W = im.shape[:2]
    return im[max(0, y):min(H, y + h), max(0, x):min(W, x + w)]


def weave(lit, bare):
    """share of the added light that multiplies the surface, and how much brighter it got. None without texture"""
    fine = lambda a: a - cv2.GaussianBlur(a, (0, 0), 4)
    a, b, A, B, got = fine(bare), fine(lit), cv2.GaussianBlur(bare, (0, 0), 4), cv2.GaussianBlur(lit, (0, 0), 4), []
    for y in range(0, a.shape[0] - 23, 12):
        for x in range(0, a.shape[1] - 23, 12):
            z = np.s_[y:y + 24, x:x + 24]; p, q = a[z], b[z]; g = B[z].mean() / max(A[z].mean(), 1e-3); s = (p * p).mean()
            if s ** .5 < .03 * A[z].mean() + .0008 or g < 1.12 or B[z].max() > .93: continue
            slope = (p * q).mean() / s; sure = (p * q).mean() / ((s * (q * q).mean()) ** .5 + 1e-9)     # the same pattern has to be there, else something covers it
            got.append((float(np.clip((slope - 1) / (g - 1), -.3, 1.4)) if sure > .5 else 0., g, s ** .5 / A[z].mean()))
    if len(got) < 3: return None, float(B.mean() / max(A.mean(), 1e-3))
    return float(np.median([q[0] for q in got])), float(np.median([q[1] for q in got]))


def follow(on, src):
    """(correlation of the two brightness curves without delay, pictures the area stays bright after the source has gone)"""
    on, src = np.array(on, float), np.array(src, float); ok = np.isfinite(on) & np.isfinite(src)
    if ok.sum() < 4 or np.nanstd(on) < 1e-4 or np.nanstd(src) < 1e-4: return None, 0
    low = lambda v: (v - np.nanpercentile(v, 5)) / max(1e-6, np.nanmax(v) - np.nanpercentile(v, 5)); a, b = low(on), low(np.where(np.isfinite(src), src, np.nanmin(src)))
    live = np.nonzero(b > .15)[0]; last = int(live[-1]) if len(live) else 0; k = last + 1
    while k < len(a) and np.isfinite(a[k]) and a[k] > .3: k += 1
    return float(np.corrcoef(a[ok], b[ok])[0, 1]), k - last - 1


def image(lit, bare, on, src):
    """(best match of the upside down source inside the area, height of the area against its width, sideways offset from the source in source widths)"""
    d = np.clip(grey(lit) - grey(bare), 0, None); area = cv2.GaussianBlur(cut(d, on), (0, 0), max(1.2, on[2] / 60)); s = cut(d, src)[::-1]; best = 0.
    if min(area.shape) < 12 or area.max() < .004: return 0., 1., 9.
    y, x = np.mgrid[0:area.shape[0], 0:area.shape[1]]; w = np.clip(area - .55 * np.percentile(area, 99.5), 0, None); t = w.sum() + 1e-9; mx, my = (w * x).sum() / t, (w * y).sum() / t
    tall = float(np.sqrt((w * (y - my) ** 2).sum() / t) / max(.5, np.sqrt((w * (x - mx) ** 2).sum() / t))); off = abs(max(0, on[0]) + mx - src[0] - src[2] / 2) / max(4, src[2])
    if min(s.shape) >= 8 and s.std() > 1e-3:
        edge = lambda v, k: v - cv2.GaussianBlur(v, (0, 0), k); k = max(2., s.shape[1] / 14); z = edge(area, k)
        if z.std() > .04 * area.max():                                                     # an image has outlines. A soft blob has none, whatever its shape
            soft = cv2.GaussianBlur(s, (0, 0), max(.8, s.shape[1] / 40))
            for f in (.45, .6, .8, 1., 1.2):
                q = edge(cv2.resize(soft, (s.shape[1], max(6, round(s.shape[0] * f)))), k); q = q[:z.shape[0], max(0, (q.shape[1] - z.shape[1]) // 2):][:, :z.shape[1]]
                if q.std() > 1e-4: best = max(best, float(cv2.matchTemplate(z.astype(np.float32), q.astype(np.float32), cv2.TM_CCOEFF_NORMED).max()))
    return best, tall, off


def judge(pics, on, src, at=None, bare=None):
    """pics BGR 8 bit; on, src: box per picture or None. Returns the verdict and the numbers behind it"""
    n = len(pics); mean = lambda i, b: float(grey(line(cut(pics[i], b))).mean()) if b and cut(pics[i], b).size else np.nan
    top = max((b for b in on if b), key=lambda b: b[2] * b[3]); still = [mean(i, on[i] or top) for i in range(n)]                                    # the place itself also counts while nobody boxed it
    glow = [mean(i, src[i]) if src[i] else 0. for i in range(n)]; lit = [i for i in range(n) if on[i] and (src[i] or not any(src))]
    if at is None: at = max(lit or [i for i in range(n) if on[i]], key=lambda i: still[i])
    where, origin = on[at] or top, src[at] or next((b for b in src if b), None)
    if bare is None: v = {i: mean(i, where) for i in range(n) if i != at}; cap = min(v.values()) + .15 * max(0, mean(at, where) - min(v.values())) if v else 0; low = sorted((i for i in v if v[i] <= cap), key=v.get)[:5]; clean = np.median(np.stack([pics[i] for i in low]), 0) if low else pics[at]
    else: clean = pics[bare]
    a, b = line(pics[at]), line(clean); share, gain = weave(grey(cut(a, where)), grey(cut(b, where))); same, late = follow(still, glow); match, tall, off = image(a, b, where, origin) if origin else (0., 1., 9.)
    k = "unsure" if gain < 1.08 else "mark" if late >= 3 else "other" if same is not None and same < .35 else "mirror" if match > .62 or tall > 1.2 and off < .8 and (share is None or share < .6) else "unsure" if share is None else "cast" if share > .5 else "glow" if share < .3 else "unsure"
    shine = "gloss or wet" if k == "mirror" and match > .75 else "satin, half shiny" if k == "mirror" else "matte, or the reflection is not in this area" if k == "cast" else ""
    return dict(v=k, at=at + 1, gain=gain, texture=share, follows=same, after=late, image=match, tall=tall, off=off, finish=shine, clean=np.uint8(np.clip(clean, 0, 255)), box=where, source=origin)


def tell(q):
    f = lambda v, s="{:.2f}": "–" if v is None else s.format(v)
    print(f"picture {q['at']}: {q['gain']:.2f} times as bright as without the light")
    print(f"  texture  {f(q['texture'], '{:.0%}')} of the added light multiplies the surface")
    print(f"  time     follows the source {f(q['follows'])} (1 is exactly), stays {q['after']} pictures after it")
    print(f"  image    upside down source found with {q['image']:.2f} (above 0.6 is an image)")
    print(f"  streak   the bright core is {q['tall']:.2f} times as high as wide, {q['off']:.1f} source widths beside the source")
    print(f"→ {q['v']}: {SAY[q['v']]}" + (f". Surface: {q['finish']}" if q["finish"] else ""))
    print("Open the picture before you write it down. One surface can show both: light cast around the contact and an image below it.")


def boxes(b, word, n):
    if word.count(",") == 3: return [[float(v) for v in word.split(",")]] * n
    for t in b.need("bbox")["tracks"]:
        if t["id"] == word: return [q and q[:4] for q in t["boxes"]]
    for p in (b.get("parts") or {}).get("parts", []):
        if p["id"] == word: return [q and q[:4] for q in p["union"]]
    sys.exit(f"error: {word} is no x,y,w,h, no BBox ID and no part ID")


def test():
    n = np.random.default_rng(3); H, W = 360, 480; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); floor = .10 * (1 + .35 * cv2.GaussianBlur(n.normal(size=(H, W)).astype(np.float32), (0, 0), 1.2) / .24); floor[::24] *= .55; floor[:, ::40] *= .55; floor[:200] = .03; floor = np.clip(floor, .004, 1)
    flame = lambda k: np.where((np.abs(X - 240) < 6 + 26 * np.clip((Y - 90) / 100, 0, 1)) & (Y > 90) & (Y < 190), 1., 0.).astype(np.float32) * k
    power = [0, .5, 1, .8, .9, .5, .2, 0, 0, 0, 0, 0]; under = Y > 200; ok = True; pool = np.exp(-(((X - 240) / 90) ** 2 + ((Y - 230) / 34) ** 2)) * under
    def film(kind):
        out = []
        for i, k in enumerate(power):
            im = floor.copy(); hold = max(power[:i + 1]) if kind == "mark" else k
            if kind == "cast": im = im * (1 + 5 * pool * k)
            if kind == "mark": im = im + .35 * pool * hold * (.6 + .4 * np.sin(X / 7) * np.sin(Y / 5))
            if kind == "glow": im = im + .25 * np.exp(-(((X - 240) / 80) ** 2 + ((Y - 215) / 60) ** 2)) * k
            if kind == "image": im = im + under * .5 * cv2.GaussianBlur(np.roll(flame(k)[::-1], 40, 0), (0, 0), 1.5)
            if kind == "streak": im = im + under * .3 * np.exp(-((X - 240) / 16) ** 2) * np.exp(-((Y - 262) / 48) ** 2) * k
            out.append(np.repeat(np.uint8(np.clip(im + flame(k), 0, 1) ** (1 / 2.2) * 255)[..., None], 3, 2))
        return out
    for kind, want in (("cast", "cast"), ("mark", "mark"), ("glow", "glow"), ("image", "mirror"), ("streak", "mirror")):
        q = judge(film(kind), [[130, 204, 220, 150]] * len(power), [[200, 86, 80, 108] if k else None for k in power]); good = q["v"] == want; ok &= good
        print(f"{'PASS' if good else 'FAIL'} {kind:7} → {q['v']:7} texture {q['texture'] if q['texture'] is None else round(q['texture'], 2)}, follows {q['follows']:.2f}, stays {q['after']}, image {q['image']:.2f}, streak {q['tall']:.1f}")
    return ok


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("read"); q.add_argument("folder"); q.add_argument("--on", required=True, help="x,y,w,h or an ID: the bright area on the surface"); q.add_argument("--from", dest="src", required=True, help="x,y,w,h or an ID: the source")
    q.add_argument("--at", type=int, help="picture to judge"); q.add_argument("--bare", type=int, help="picture without the light"); q.add_argument("--out", help="write clean, lit and difference side by side"); sub.add_parser("test"); a = ap.parse_args()
    if a.cmd == "test": sys.exit(0 if test() else 1)
    from book import Book
    from measure import decode
    b = Book(a.folder); im = b.need("bbox")["images"]; n = len(im)
    for v in (a.at, a.bare):
        if v is not None and not 1 <= v <= n: sys.exit(f"error: picture numbers go from 1 to {n}")
    pics = [decode(q["src"]) for q in im]; r = judge(pics, boxes(b, a.on, n), boxes(b, a.src, n), a.at and a.at - 1, a.bare and a.bare - 1); tell(r)
    if a.out:
        lit, clean = pics[r["at"] - 1].copy(), r["clean"].copy(); diff = np.uint8(np.clip((np.float32(lit) - clean) * 2, 0, 255))
        for p in (lit, clean, diff):
            for box, c in ((r["box"], (90, 255, 120)), (r["source"], (60, 160, 255))):
                if box: x, y, w, h = map(int, box); cv2.rectangle(p, (x, y), (x + w, y + h), c, 2)
        cv2.imencode(".png", np.hstack([clean, lit, diff]))[1].tofile(a.out); print(a.out, "| without the light, lit, twice the difference. Green: the area, orange: the source")


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
