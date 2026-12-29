"""Look at finished effects of the VFX library: which parts they were built from.

  library.py find  LIB WORD...            list effects whose name or hero contains every word
  library.py sheet LIB OUT.png NAME...    whole effect at five times, then every part alone
"""
import argparse, json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

UTIL = ('T_Base_Color_GridUV', 'TX_Mask_', 'TX_Noise_')

class Library:
    def __init__(self, root):
        self.root = Path(root)
        self.items = {a['name']: a for a in self._js('records/index.js')['items']}
        self.pages, self.records = {}, {}

    def _js(self, path):
        text = (self.root / path).read_text('utf-8')
        return json.loads(text[text.index('=') + 1:].strip().rstrip(';'))

    def record(self, name):
        if name not in self.items: raise ValueError(f'{name} is not in the library')
        if name not in self.records: self.records[name] = self._js(f"records/{self.items[name]['id']}.js")
        return self.records[name]

    def part(self, name, i):
        """Plain facts of one part. Seconds at 30 fps, start is None when it never shows."""
        parts = self.record(name)['parts']
        if not 0 <= i < len(parts): raise ValueError(f'{name} has no part {i}')
        p = parts[i]
        n = [s[0] for s in p['samples']]
        on = [k for k, v in enumerate(n) if v > 0]
        mats = p['materials'] or [{}]
        tex = [t['name'] for t in (mats[0].get('tex') or {}).values()]
        tex = [t for t in tex if not t.startswith(UTIL)] or [mats[0].get('name', '')]
        mode = 'Mesh' if 'esh' in p['mode'] else 'Trail' if p['mode'] == 'None' else p['mode']
        return dict(mode=mode, tex=tex[0], count=int(max(n, default=0)), start=on[0] / 30 if on else None, end=(on[-1] + 1) / 30 if on else None,
                    add=(mats[0].get('props') or {}).get('_DstBlend') == 1, order=p['order'])

    def tile(self, name, strip, frame):
        """strip 0 is the whole effect, strip i+1 is part i alone."""
        at = self.record(name)['atlas']
        rows = at['strips'][strip]
        if not rows: return None
        n = max((r for r in rows if r[0] <= frame), key=lambda r: r[0], default=rows[0])[1]
        w, h, c, r, first = at['sizes'][min(strip, 1)]
        path = self.root / 'images' / at['base'] / f'{first + n // (c * r)}.jpg'
        if path not in self.pages:
            if len(self.pages) > 7: self.pages.clear()
            self.pages[path] = Image.open(path).convert('RGB')
        n %= c * r
        return self.pages[path].crop((n % c * w, n // c * h, n % c * w + w, n // c * h + h))

    def thumb(self, name, i, w=190, h=124):
        """The part at its brightest, cropped and brightened. None when it is not visible."""
        im = self.tile(name, i + 1, self.record(name)['atlas']['peaks'][i + 1][1])
        box = im and bounds([im])
        return fit(im.crop(pad(box, im.size)), w, h, True) if box else None

def bounds(images):
    out = None
    for im in images:
        b = im.convert('L').point(lambda v: 255 if v > 22 else 0).getbbox()
        if b: out = b if not out else (min(out[0], b[0]), min(out[1], b[1]), max(out[2], b[2]), max(out[3], b[3]))
    return out

def pad(b, size): return max(0, b[0] - 6), max(0, b[1] - 6), min(size[0], b[2] + 6), min(size[1], b[3] + 6)

def fit(im, w, h, lift=False):
    if lift:
        top = max(x[1] for x in im.getextrema())
        im = im.point(lambda v: min(255, int(v * min(6, 230 / max(top, 12)))))
    r = min(w / im.width, h / im.height)
    im = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    out = Image.new('RGB', (w, h), '#07090c')
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out

def sheet(lib, name, cols=8, w=200, h=130):
    r = lib.record(name)
    n, pk = r['frames'], r['peak']
    times = sorted({0, pk // 2, pk, min(n - 1, pk + (n - pk) // 4), min(n - 1, (pk + n) // 2)})
    whole = [lib.tile(name, 0, k) for k in times]
    box = pad(bounds(whole) or (0, 0, *whole[0].size), whole[0].size)
    cells = [(fit(im.crop(box), w - 4, h - 2), f'WHOLE t={k / 30:.2f}s', '#9f9') for k, im in zip(times, whole)]
    for i in range(len(r['parts'])):
        p = lib.part(name, i)
        if p['start'] is None: continue
        im = lib.thumb(name, i, w - 4, h - 2) or Image.new('RGB', (w - 4, h - 2), '#222b38')
        cells.append((im, f"{i:02d} {p['mode'][:8]} x{p['count']}{' ADD' if p['add'] else ''} {p['start']:.2f}-{p['end']:.2f}s\n{p['tex'][:27]}", '#fff'))
    out = Image.new('RGB', (cols * w, -(-len(cells) // cols) * (h + 32) + 20), '#181c22')
    d, font = ImageDraw.Draw(out), ImageFont.load_default(12)
    d.text((4, 2), f"{name}   {len(cells) - len(times)} live parts. Flat blue: not visible in the capture.", fill='#fd6', font=font)
    for j, (im, text, c) in enumerate(cells):
        x, y = j % cols * w, 20 + j // cols * (h + 32)
        out.paste(im, (x, y)); d.text((x + 3, y + h - 1), text, fill=c, font=font)
    return out

if __name__ == '__main__':
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='do', required=True)
    a = s.add_parser('find'); a.add_argument('lib', type=Path); a.add_argument('word', nargs='+')
    a = s.add_parser('sheet'); a.add_argument('lib', type=Path); a.add_argument('out', type=Path); a.add_argument('name', nargs='+')
    a = p.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    lib = Library(a.lib)
    if a.do == 'find':
        for n, x in lib.items.items():  # _SG is the Shader Graph copy, one per effect
            if n.endswith('_SG') and all(v.lower() in (n + ' ' + x.get('hero', '')).lower() for v in a.word):
                print(f"{n}  {x.get('hero', '')}  {x['parts']} parts  {x['frames'] / 30:.1f}s{'  loop' if x['loop'] else ''}")
    else:
        rows = [sheet(lib, n) for n in a.name]
        out = Image.new('RGB', (rows[0].width, sum(r.height + 8 for r in rows)))
        y = 0
        for r in rows: out.paste(r, (0, y)); y += r.height + 8
        out.save(a.out); print(a.out, out.size)
