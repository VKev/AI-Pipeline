"""Find what the boxes missed. Needs Pillow and numpy.

  python sweep.py gaps  INPUT_DIR MANIFEST.json [--image N] [--sheet OUT.png] [--top 40]
      Lists busy, bright spots that no box describes. A container (a big box, or one that other tracks name in "in")
      does not count: a box around the beam says nothing about the lightning painted inside it.
  python sweep.py soft  INPUT_DIR MANIFEST.json [--image N] [--base N] [--sheet OUT.png]
      The same question for smoke, mist, frost and films, which never have enough contrast for gaps. With --base N the pictures
      are compared with image N, the one without the effect (camera must stand still), so even a faint veil shows up.
      Also prints every description that says nothing: masses without anatomy, copied looks.
  python sweep.py tiles INPUT_DIR MANIFEST.json OUT_DIR --image N [--rect X Y W H] [--tile 160] [--scale 4]
      Overlapping enlarged tiles with a pixel ruler, plain on the left, current boxes on the right.
  python sweep.py lines INPUT_DIR MANIFEST.json [--sheet OUT.png]
      Small strokes by family: measured width and colours, families that mix two kinds, strokes without a family.
      The sheet enlarges members of every family next to each other, so the odd one out is easy to see.
  python sweep.py count INPUT_DIR MANIFEST.json [--base N]
      Two numbers nobody sees by looking at boxes. Specks: how many small lights the picture holds and how many the boxes account for
      (one box is one speck unless the track says "count": 40). Edges: how many pixels the edge of every large shape needs to go from
      dark to light, to be written in the family as "edge". An edge of 4 and more is painted soft, whatever the style of the game is.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from families import MASSES, check_families, doubts


def load(folder, manifest):
    d = json.loads(Path(manifest).read_text('utf-8-sig'))
    return d, [ImageOps.exif_transpose(Image.open(Path(folder) / f)).convert('RGB') for f in d['files']]


def scale(pics):
    """Pictures that were enlarged after recording: a strand of one source pixel shows as a soft smear, and every width measured on the file is too large."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'vfx-animation' / 'scripts'))
    try: import life
    except ImportError: return
    k = life.native(pics)
    if k > 1: print(f'NOTE these pictures are enlarged {k:g} times, the source is about {round(pics[0].width / k)} x {round(pics[0].height / k)}. One source pixel covers {k:g} pixels here: give widths of thin strands in source pixels, a soft grey line is one thin crisp strand, not a wide soft one')


def split(d, i, size):
    """Boxes of image i as (describing boxes, containers)."""
    named = {t.get('in') for t in d['tracks']} - {None}
    boxes = [(t, t['boxes'][i][:4]) for t in d['tracks'] if t['boxes'][i]]
    leaf, big = [], []
    for t, b in boxes:
        x, y, w, h = b
        inside = sum(x < q[0] + q[2] / 2 < x + w and y < q[1] + q[3] / 2 < y + h for u, q in boxes if u is not t)
        solid = t.get('solid') or b[2] * b[3] < 2.5e-4 * size[0] * size[1]        # "solid": one plain shape, nothing more to see inside
        (big if not solid and (t['id'] in named or w * h > .012 * size[0] * size[1] or inside >= 3) else leaf).append((t['id'], b))
    return leaf, big


def busy(im, cell):
    """Per cell: how much medium and fine contrast it holds, and how bright its brightest part is."""
    L = im.convert('L')
    a = lambda r: np.asarray(L.filter(ImageFilter.GaussianBlur(r)), np.float32)
    k = im.width / 1672
    d = np.abs(a(1.2 * k) - a(4 * k)) + .7 * np.abs(a(3 * k) - a(9 * k))
    h, w = d.shape[0] // cell, d.shape[1] // cell
    fold = lambda m: m[:h * cell, :w * cell].reshape(h, cell, w, cell)
    return fold(d).mean((1, 3)), fold(np.asarray(L, np.float32)).max((1, 3))


def regions(mask):
    seen, out = np.zeros(mask.shape, bool), []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]: continue
        todo, got = [(y, x)], []
        seen[y, x] = True
        while todo:
            a, b = todo.pop()
            got.append((a, b))
            for c, e in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= c < mask.shape[0] and 0 <= e < mask.shape[1] and mask[c, e] and not seen[c, e]:
                    seen[c, e] = True
                    todo.append((c, e))
        out.append(got)
    return out


FAINT = 5.                                                                  # grey levels of contrast below which there is no edge to point at: glow and noise of the video


def gaps(d, pics, i):
    im = pics[i]
    cell = max(4, round(im.width / 160))
    leaf, big = split(d, i, im.size)
    if not big: return [], leaf, big
    e, top = busy(im, cell)
    area, told = np.zeros(e.shape, bool), np.zeros(e.shape, bool)
    def mark(m, b, grow):
        x, y, w, h = b
        m[max(0, math.floor((y - grow) / cell)):math.ceil((y + h + grow) / cell), max(0, math.floor((x - grow) / cell)):math.ceil((x + w + grow) / cell)] = True
    for _, b in big: mark(area, b, 0)
    for _, b in leaf: mark(told, b, 0)
    for s in d.get('skip', []):
        if s['image'] == i + 1: mark(told, s['box'], 0)
    inside = e[area]
    level, light = max(FAINT, np.percentile(inside, 62)), np.percentile(top[area], 45)      # a share alone always finds something, even in a plain glow
    hit = area & ~told & (e > level) & (top > light)
    out = []
    for g in regions(hit):
        if len(g) < 3: continue
        ys, xs = zip(*g)
        # a large connected spot is cut into tiles, because it never is one detail
        n = 9
        for ty in range(min(ys), max(ys) + 1, n):
            for tx in range(min(xs), max(xs) + 1, n):
                q = [(a, b) for a, b in g if ty <= a < ty + n and tx <= b < tx + n]
                if len(q) < 3: continue
                y0, x0, y1, x1 = (int(v) for v in (min(a for a, _ in q), min(b for _, b in q), max(a for a, _ in q) + 1, max(b for _, b in q) + 1))
                box = [x0 * cell, y0 * cell, (x1 - x0) * cell, (y1 - y0) * cell]
                at = [k for k, b in big if b[0] < box[0] + box[2] / 2 < b[0] + b[2] and b[1] < box[1] + box[3] / 2 < b[1] + b[3]]
                out.append((float(sum(e[a, b] for a, b in q)), box, at))
    return sorted(out, key=lambda v: -v[0]), leaf, big


def soft(d, pics, i, base=None):
    """Regions that a viewer reads as smoke, frost or haze and that no mass family or detail box describes."""
    im = pics[i]; k = im.width / 1672; cell = max(6, round(im.width / 110)); blur = lambda q, r: np.asarray(q.convert('RGB').filter(ImageFilter.GaussianBlur(r * k)), np.float32)
    # with a base picture: what changed. Without: what is brighter than its wide surroundings, too smooth for gaps
    e = np.abs(blur(im, 3) - blur(pics[base], 3)).max(2) if base is not None and base != i else (blur(im, 4) - blur(im, 34)).max(2)
    h, w = e.shape[0] // cell, e.shape[1] // cell; m = e[:h * cell, :w * cell].reshape(h, cell, w, cell).mean((1, 3)); told = np.zeros(m.shape, bool)
    _, own = check_families(d); kind = {f['id']: f['kind'] for f in d.get('families', [])}; W, H = im.size; named = {t.get('in') for t in d['tracks']}
    for t in d['tracks']:
        b = t['boxes'][i]
        if b and (kind.get(own.get(t['id'])) in MASSES or (t['id'] not in named and b[2] * b[3] < .01 * W * H)): told[max(0, b[1] // cell):-(-(b[1] + b[3]) // cell), max(0, b[0] // cell):-(-(b[0] + b[2]) // cell)] = True
    for s in d.get('skip', []):
        if s['image'] == i + 1: b = s['box']; told[max(0, b[1] // cell):-(-(b[1] + b[3]) // cell), max(0, b[0] // cell):-(-(b[0] + b[2]) // cell)] = True
    lim = max(7., 2.2 * float(np.median(m))); hit = m > lim; out = []
    for g in regions(hit & ~told):
        if len(g) < 5: continue
        ys, xs = zip(*g); out.append((float(sum(m[a, b] for a, b in g)), [int(v) * cell for v in (min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)], ['-']))
    return sorted(out, key=lambda v: -v[0]), 100 * float((hit & told).sum()) / max(1, int(hit.sum()))


def draw_tile(im, r, s, boxes=(), step=20):
    x, y, w, h = r
    a = im.crop((x, y, x + w, y + h)).resize((round(w * s), round(h * s)), Image.LANCZOS)
    g = ImageDraw.Draw(a)
    for v in range(-(-x // step) * step, x + w, step):
        g.line(((v - x) * s, 0, (v - x) * s, 5), 'yellow'); g.text(((v - x) * s + 2, 4), str(v), 'yellow')
    for v in range(-(-y // step) * step, y + h, step):
        g.line((0, (v - y) * s, 5, (v - y) * s), 'yellow'); g.text((7, (v - y) * s - 5), str(v), 'yellow')
    for k, b, c in boxes:
        q = [(b[0] - x) * s, (b[1] - y) * s, (b[0] + b[2] - x) * s, (b[1] + b[3] - y) * s]
        if q[2] > 0 and q[3] > 0 and q[0] < a.width and q[1] < a.height:
            g.rectangle(q, outline=c); g.text((max(0, q[0]) + 2, max(0, q[1]) + 1), k, c)
    return a


def stroke(im, b):
    """Width in pixels (mean, thickest) and colours (core, rim) of the bright stroke inside a box."""
    x, y, w, h = b[:4]
    a = np.asarray(im.crop((x - 4, y - 4, x + w + 4, y + h + 4)), np.float32)
    L = a @ np.float32((.3, .59, .11))
    lo, hi = np.percentile(L, 30), np.percentile(L, 99)
    if hi - lo < 14: return None
    m = L > lo + .55 * (hi - lo)
    near = lambda q: q[1:-1, 1:-1] & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
    q, n = np.pad(m, 1), 0
    edge = int((m & ~near(q)).sum())
    while q[1:-1, 1:-1].any() and n < 40:
        q, n = np.pad(near(q), 1), n + 1
    rim = (L > lo + .3 * (hi - lo)) & ~m
    tone = lambda k: tuple(int(v) for v in np.median(a[k], 0)) if k.any() else None
    return 2 * m.sum() / max(edge, 1), 2 * n - 1, tone(L > lo + .85 * (hi - lo)), tone(rim)


def hue(c):
    r, g, b = (v / 255 for v in c)
    d = max(r, g, b) - min(r, g, b)
    if d < .07: return None
    return 60 * (((g - b) / d) % 6 if max(r, g, b) == r else (b - r) / d + 2 if max(r, g, b) == g else (r - g) / d + 4)


def lines(d, pics, out):
    loose, own = check_families(d)
    by, rows, bad = {t['id']: t for t in d['tracks']}, [], 0
    for f in d.get('families', []):
        got = []
        for k in f['ids']:
            i, b = max(((i, b) for i, b in enumerate(by[k]['boxes']) if b), key=lambda q: q[1][2] * q[1][3])
            s = stroke(pics[i], b)
            if s: got.append((k, i, b, s))
        if f['kind'] in MASSES: rows.append((f, [(k, *max(((i, b) for i, b in enumerate(by[k]['boxes']) if b), key=lambda q: q[1][2] * q[1][3]), 0) for k in f['ids'][:9]])); print(f"OK   {f['id']:12} {f['kind']:8} {f['count']:3} shapes in {len(f['ids'])} boxes | {f['rhythm'][:90]}"); continue
        if not got: print(f"{f['id']:12} {f['kind']:8} no stroke stands out from its surroundings"); continue
        w, top = np.array([g[3][0] for g in got]), np.array([g[3][1] for g in got])
        hues = [h for g in got if g[3][0] >= 3 and g[3][3] and (h := hue(g[3][3])) is not None]            # thinner strokes show the background, not their rim
        say = []
        lo, hi = np.percentile(w, (10, 90))
        if len(got) >= 4 and hi > 3 * max(lo, 1): say.append(f'width differs {hi / max(lo, 1):.1f} times')
        if len(hues) >= 4:
            v = np.exp(1j * np.radians(hues)); off = np.abs(np.degrees(np.angle(v / v.mean())))
            if np.percentile(off, 85) > 60: say.append('two hues in one family')
        bad += bool(say)
        rim = [g[3][3] for g in got if g[3][3]]
        print(f"{'LOOK' if say else 'OK  '} {f['id']:12} {f['kind']:8} {len(got):3} strokes, width {np.median(w):.1f} px, thickest {np.median(top):.0f} px, core #{'%02x%02x%02x' % tuple(int(v) for v in np.median([g[3][2] for g in got], 0))}, rim {'#%02x%02x%02x' % tuple(int(v) for v in np.median(rim, 0)) if rim else '-'}", *say, sep=' | ' if say else ' ')
        rows.append((f, sorted(got, key=lambda g: -g[2][2] * g[2][3])[:9]))
    if loose: print(f'{len(loose)} strokes without a family:', ', '.join(f"{k} {by[k]['name'][:28]}" for k in loose[:40]))
    if out and rows:
        S = 170; sheet = Image.new('RGB', (9 * S, len(rows) * (S + 14)), '#181818'); g = ImageDraw.Draw(sheet)
        for r, (f, got) in enumerate(rows):
            for c, (k, i, b, _) in enumerate(got):
                m = max(b[2], b[3], 14) // 2 + 6; x, y = b[0] + b[2] // 2, b[1] + b[3] // 2
                sheet.paste(pics[i].crop((x - m, y - m, x + m, y + m)).resize((S - 4, S - 4), Image.LANCZOS), (c * S, r * (S + 14) + 13)); g.text((c * S + 3, r * (S + 14) + 14), k, 'yellow')
            g.text((2, r * (S + 14)), f"{f['id']} {f['kind']}", 'white')
        sheet.save(out); print(out, sheet.size)
    return len(loose) + bad


def count(d, pics, base=None):
    """Specks per picture against what the boxes account for, and the edge width of every large shape."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'vfx-creator' / 'scripts'))
    try: from alike import dots, edge
    except ImportError: sys.exit('Needs the skill vfx-creator next to vfx-bbox (scripts/alike.py) and opencv-python')
    A, bad, k = [np.asarray(p) for p in pics], 0, pics[0].width / 1280
    still = dots(A[base], k) if base is not None else 0
    for i, a in enumerate(A):
        have = max(0, dots(a, k) - still)
        told = sum(t.get('count', 1) for t in d['tracks'] if (b := t['boxes'][i]) and (t.get('count') or max(b[2:4]) <= 26 * k))
        if have >= 12 and told < .6 * have: bad += 1; print(f'LOOK | image {i + 1} | about {have} specks, the boxes account for {told}. Box the ones a viewer can follow, give the rest one track with "count" and a look that says where they are dense')
    _, own = check_families(d); fam = {f['id']: f for f in d.get('families', [])}; seen = {}
    for t in d['tracks']:
        i = max((i for i, b in enumerate(t['boxes']) if b), key=lambda i: t['boxes'][i][2] * t['boxes'][i][3]); b = t['boxes'][i]
        if min(b[2:4]) < 40 * k: continue
        x, y, w, h = b[:4]; m = round(8 * k); e = edge(A[i][max(0, y - m):y + h + m, max(0, x - m):x + w + m])
        if e: seen.setdefault(own.get(t['id'], '-'), []).append((e, t['id'], i + 1))
    for f, v in sorted(seen.items()):
        e = float(np.median([q[0] for q in v])); said = fam.get(f, {}).get('edge')
        off = f != '-' and not (isinstance(said, (int, float)) and .6 < said / e < 1.65); bad += off
        print(f"{'LOOK | ' if off else ''}family {f}: edge {e:.1f} px ({', '.join(f'{i}@{n} {q:.1f}' for q, i, n in v[:4])})" + (f', written {said}' if said is not None else ', not written') + (' SOFT' if e >= 3.5 else ''))
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest='do', required=True)
    g = s.add_parser('gaps'); f = s.add_parser('soft'); t = s.add_parser('tiles'); n = s.add_parser('lines'); c = s.add_parser('count')
    c.add_argument('folder', type=Path); c.add_argument('manifest', type=Path); c.add_argument('--base', type=int)
    n.add_argument('folder', type=Path); n.add_argument('manifest', type=Path); n.add_argument('--sheet', type=Path)
    f.add_argument('--base', type=int); f.add_argument('--sheet', type=Path); f.add_argument('--top', type=int, default=30)
    for p in (g, f, t): p.add_argument('folder', type=Path); p.add_argument('manifest', type=Path); p.add_argument('--image', type=int)
    g.add_argument('--sheet', type=Path); g.add_argument('--top', type=int, default=40)
    g.add_argument('--hold', type=int, default=1, help='list only spots that are there in this many pictures in a row. 3 for a video: what flickers for one frame is a texture that slides'); t.add_argument('out', type=Path); t.add_argument('--rect', nargs=4, type=int); t.add_argument('--tile', type=int, default=160); t.add_argument('--scale', type=float, default=4)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    d, pics = load(a.folder, a.manifest)
    scale(pics)
    if a.do == 'count': sys.exit(1 if count(d, pics, a.base - 1 if a.base else None) else 0)
    if a.do == 'lines': sys.exit(1 if lines(d, pics, a.sheet) else 0)
    which = [a.image - 1] if a.image else range(len(pics))
    if a.do == 'tiles':
        a.out.mkdir(parents=True, exist_ok=True)
        for i in which:
            im, (leaf, big) = pics[i], split(d, i, pics[i].size)
            x, y, w, h = a.rect or (0, 0, *im.size)
            hop = round(a.tile * .8)                                  # 20% overlap, so nothing hides on a cut
            for ty in range(y, max(y + 1, y + h - a.tile // 5), hop):
                for tx in range(x, max(x + 1, x + w - a.tile // 5), hop):
                    r = (tx, ty, min(a.tile, im.width - tx), min(a.tile, im.height - ty))
                    l, m = draw_tile(im, r, a.scale), draw_tile(im, r, a.scale, [(k, b, 'cyan') for k, b in big] + [(k, b, 'lime') for k, b in leaf])
                    q = Image.new('RGB', (l.width * 2 + 6, l.height)); q.paste(l, (0, 0)); q.paste(m, (l.width + 6, 0))
                    q.save(a.out / f'{i + 1}-{tx}-{ty}.png')
        return print(a.out, len(list(a.out.glob('*.png'))), 'tiles')
    left, cards = 0, []
    if a.do == 'soft':
        for i in which:
            out, share = soft(d, pics, i, a.base - 1 if a.base else None); left += len(out)
            print(f'image {i + 1}: {share:.0f}% of the soft area belongs to a described shape, {len(out)} soft regions without a description')
            for e, b, _ in out[:a.top]: print(f'  {b}  strength {e:.0f}')
            cards += [(i, b, [(t['id'], t['boxes'][i][:4]) for t in d['tracks'] if t['boxes'][i] and t['boxes'][i][2] * t['boxes'][i][3] > 900]) for _, b, _ in out[:a.top]]
        for q in (say := doubts(d, pics[0].size)): print('LOOK', *q, sep=' | ')
        left += len(say)
    found = {i: gaps(d, pics, i) for i in which} if a.do == 'gaps' else {}
    lies = lambda b, i: any(abs(b[0] + b[2] / 2 - q[0] - q[2] / 2) < .6 * max(b[2], q[2]) and abs(b[1] + b[3] / 2 - q[1] - q[3] / 2) < .6 * max(b[3], q[3]) for _, q, _ in found.get(i, ((),))[0])
    def held(b, i):
        n = 1
        for s in (-1, 1):
            j = i + s
            while n < a.hold and lies(b, j): n += 1; j += s
        return n >= a.hold
    for i in found:
        out, leaf, big = found[i]; out = [q for q in out if a.hold < 2 or held(q[1], i)]
        left += len(out)
        print(f'image {i + 1}: {len(leaf)} describing boxes, containers {", ".join(k for k, _ in big) or "none"}, {len(out)} spots without a description')
        for e, b, at in out[:a.top]: print(f'  {b}  strength {e:.0f}  in {", ".join(at)}')
        cards += [(i, b, leaf) for _, b, _ in out[:a.top]]
    if a.sheet and len(cards) > 600: print(f'{len(cards)} spots, the sheet shows the 600 strongest per picture first. Box or skip the families, then run again'); cards = [c for k in range(a.top) for c in cards[k::a.top]][:600]
    if a.sheet and cards:
        S, C = 220, 6
        sheet = Image.new('RGB', (C * S, -(-len(cards) // C) * (S + 14)), '#222')
        for n, (i, b, leaf) in enumerate(cards):
            m = round(max(b[2], b[3]) * .3) + 8
            z = max(b[2], b[3]) + 2 * m
            r = (b[0] + b[2] // 2 - z // 2, b[1] + b[3] // 2 - z // 2, z, z)
            at = (n % C * S, n // C * (S + 14))
            sheet.paste(draw_tile(pics[i], r, (S - 4) / z, [('', b, 'red')] + [(k, q, 'lime') for k, q in leaf], step=10 ** 6), at)
            ImageDraw.Draw(sheet).text((at[0] + 2, at[1] + S - 2), f'{i + 1}: {b}', 'white')
        sheet.save(a.sheet); print(a.sheet, sheet.size)
    sys.exit(1 if left else 0)


if __name__ == '__main__':
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 2)
    except ImportError:
        pass
    main()
