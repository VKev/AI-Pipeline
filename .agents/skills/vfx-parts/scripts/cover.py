"""Which parts lie on top of which, and in which picture each part can be seen alone.

  cover.py table INPUT_DIR [ID ...]              every drawn part: who covers it at its biggest, the picture where it stands alone, what to do when there is none
  cover.py sheet INPUT_DIR OUT.jpg ID [ID ...]   the same place over the life of the parts: picture above, light levels with the outlines of every part below

Uses the boxes and the `order` of the Part step (higher order = in front). Boxes are looser than shapes, so a percentage is an upper bound: the sheet decides.
Read it before vfx-texture. A texture cut from a picture where another part lies on top contains both parts, and then neither can move, cool or die on its own.
"""
import argparse, base64, io, re, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'vfx-pipeline-visualization' / 'scripts'))
from book import Book

STEP = 4                                                                  # boxes are compared on a grid of 4 px


def boxes(d):
    """{part: {picture index: [box, ...]}}"""
    tr = {t['id']: t['boxes'] for t in d['tracks']}; out = {}
    for p in d['parts']:
        q = out.setdefault(p['id'], {})
        if p.get('boxes'):
            for i, b in enumerate(p['boxes']):
                if b: q.setdefault(i, []).append(b[:4])
            continue
        for t, pics in p['members']:
            for i in pics:
                b = tr[t][i] if i < len(tr[t]) else None
                if b: q.setdefault(i, []).append(b[:4])                 # a box may carry a remark in its fifth place
    return out


def fill(bs, w, h):
    m = np.zeros((h // STEP + 1, w // STEP + 1), bool)
    for x, y, bw, bh in bs: m[max(0, int(y / STEP)):int((y + bh) / STEP) + 1, max(0, int(x / STEP)):int((x + bw) / STEP) + 1] = True
    return m


def soft(p):
    """glow and light have no outline: they tint what they cover but do not hide a drawing"""
    return p.get('surface') == 'shader' or bool(re.search(r'quầng|glow|halo|chớp', p['name'].lower()))


def bits(p):
    """needles, crumbs, embers: their box is the box of a whole cloud, the drawing under it is only crossed by thin strokes"""
    return bool(re.search(r'\bkim\b|vụn|than |đốm|hạt|needle|spark|speck|ember|dust|crumb', p['name'].lower()))


def study(d, only=None):
    """[{id, peak, by: [(id, share)], alone, left, who}]: alone = the picture where the part is least covered and still at least 35% of its biggest size"""
    im = d['images'][0]; w, h = im['w'], im['h']; B = boxes(d); P = {p['id']: p for p in d['parts']}; grid = {}
    def g(i, k):
        if (i, k) not in grid: grid[i, k] = fill(B[k][i], w, h)
        return grid[i, k]
    out = []
    for k, p in P.items():
        if only and k not in only or not B[k]: continue
        size = {i: int(g(i, k).sum()) for i in B[k]}; top = max(size.values()); peak = max(size, key=size.get); rows = {}
        for i in B[k]:
            if size[i] < .35 * top: continue
            who = []; dots = []; cov = np.zeros_like(g(i, k))
            for o, q in P.items():
                if o == k or i not in B[o] or soft(q) or (q.get('order') or 0) < (p.get('order') or 0): continue
                x = g(i, k) & g(i, o); s = x.sum() / size[i]
                if s > .04 and bits(q): dots.append(o)
                elif s > .04: who.append((o, round(float(s), 2))); cov |= x
            rows[i] = (float(cov.sum() / size[i]), sorted(who, key=lambda z: -z[1]), dots)
        best = min(rows, key=lambda i: (round(rows[i][0], 1), len(rows[i][2]), -size[i])); out.append(dict(id=k, name=p['name'], peak=peak, cover=rows[peak][0], by=rows[peak][1], alone=best, left=rows[best][0], who=rows[best][1], bits=rows[best][2]))
    return out


def crossing(d, i, box, part, least=.03):
    """[(id, name, share)]: other parts whose box lies inside this window (x0, y0, x1, y1) in picture i and that are drawn in front. For the texture tools"""
    B = boxes(d); P = {p['id']: p for p in d['parts']}; mine = P.get(part, {}); a = max(1., (box[2] - box[0]) * (box[3] - box[1])); out = []
    for k, q in P.items():
        if k == part or soft(q) or i not in B[k] or (q.get('order') or 0) < (mine.get('order') or 0): continue
        s = sum(max(0, min(box[2], x + w) - max(box[0], x)) * max(0, min(box[3], y + h) - max(box[1], y)) for x, y, w, h in B[k][i]) / a
        if s >= least: out.append((k, q['name'], min(1., round(s, 2))))
    return out


def table(d, only):
    f = [Path(x).name for x in d['files']]; bad = 0
    for r in study(d, only):
        by = ', '.join(f"{a} {s:.0%}" for a, s in r['by'][:5]) or 'nobody'
        if r['cover'] < .15: verdict = 'clean at its biggest'
        elif r['left'] < .2: verdict = f"take it from {f[r['alone']]} (covered {r['left']:.0%})"
        else: bad += 1; verdict = f"NEVER ALONE, best {f[r['alone']]} (covered {r['left']:.0%} by {', '.join(a for a, _ in r['who'][:4])}): lift the top layer off (over, thin, heal in warp.py) or draw it"
        if r['bits']: verdict += f"; thin strokes of {', '.join(r['bits'][:4])} cross it: `thin`"
        print(f"{r['id']:7}{r['name'][:34]:36}biggest {f[r['peak']]}, under {by} → {verdict}")
    print(f"\n{bad} parts are never alone. Look at them with `sheet`: the box can overlap while the shapes do not.")


def sheet(d, out, ids, wide=300, cols=6):
    B = boxes(d); P = {p['id']: p for p in d['parts']}
    for k in ids:
        if k not in P: sys.exit(f'no part {k}')
    pics = sorted({i for k in ids for i in B[k]}); a = [b for k in ids for i in B[k] for b in B[k][i]]
    x0, y0, x1, y1 = min(b[0] for b in a) - 12, min(b[1] for b in a) - 12, max(b[0] + b[2] for b in a) + 12, max(b[1] + b[3] for b in a) + 12
    # one attack is enough: the longest run of neighbouring pictures
    runs = [[pics[0]]]
    for i in pics[1:]: runs[-1].append(i) if i - runs[-1][-1] <= 1 else runs.append([i])
    run = max(runs, key=len); a = [b for k in ids for i in B[k] if i in run for b in B[k][i]]
    x0, y0, x1, y1 = [int(v) for v in (max(0, min(b[0] for b in a) - 12), max(0, min(b[1] for b in a) - 12), max(b[0] + b[2] for b in a) + 12, max(b[1] + b[3] for b in a) + 12)]
    run = run if len(run) <= cols * 2 else [run[round(i)] for i in np.linspace(0, len(run) - 1, cols * 2)]; s = wide / (x1 - x0); high = int((y1 - y0) * s)
    pal = np.uint8([[16, 16, 20], [90, 20, 40], [200, 40, 40], [250, 120, 30], [250, 190, 60], [90, 200, 180], [60, 140, 230], [255, 255, 255]]); ink = ['#fff', '#7df', '#fd5', '#f7f', '#7f7', '#fa7', '#aaf', '#f77']
    W = Image.new('RGB', (cols * (wide + 4), ((len(run) + cols - 1) // cols) * (2 * high + 26)), (26, 26, 26))
    for n, i in enumerate(run):
        im = Image.open(io.BytesIO(base64.b64decode(d['images'][i]['src'].split(',', 1)[1]))).convert('RGB').crop((x0, y0, x1, y1)).resize((wide, high), Image.BICUBIC); c = np.float32(im) / 255
        lv = sum((c[..., ch] > t).astype(int) for ch, t in ((0, .6), (1, .35), (1, .55), (1, .72), (2, .5), (2, .68), (2, .85))); q = Image.fromarray(pal[lv]); dr = ImageDraw.Draw(q)
        for m, k in enumerate(ids):
            for b in B[k].get(i, []): dr.rectangle([(b[0] - x0) * s, (b[1] - y0) * s, (b[0] + b[2] - x0) * s, (b[1] + b[3] - y0) * s], outline=ink[m % len(ink)]); dr.text(((b[0] - x0) * s + 2, (b[1] - y0) * s + 1), k, fill=ink[m % len(ink)])
        x, y = n % cols * (wide + 4), n // cols * (2 * high + 26); W.paste(im, (x, y + 18)); W.paste(q, (x, y + 20 + high)); ImageDraw.Draw(W).text((x + 3, y + 3), d['files'][i], fill='#ff0')
    W.save(out, quality=90)
    print(f"{out} {W.size}\nLook: a level that keeps its own outline is a layer of its own. Shapes that move apart, or cool at different times, are different parts.\nPass: every coloured patch belongs to a part in the list. A patch nobody owns is a missed part, go back to the inventory.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = ap.add_subparsers(dest='do', required=True)
    a = s.add_parser('table', help='who covers whom, and the clean picture of every part'); a.add_argument('folder', type=Path); a.add_argument('ids', nargs='*')
    a = s.add_parser('sheet', help='pictures and light levels with the parts outlined'); a.add_argument('folder', type=Path); a.add_argument('out', type=Path); a.add_argument('ids', nargs='+')
    a = ap.parse_args()
    for t in (sys.stdout, sys.stderr): t.reconfigure(encoding='utf-8')
    d = Book(a.folder).need('parts')
    table(d, a.ids) if a.do == 'table' else sheet(d, a.out, a.ids)


if __name__ == '__main__':
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
