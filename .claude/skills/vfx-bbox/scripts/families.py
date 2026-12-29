"""Kinds of strokes and masses, and what the manifest must say about each. Module of render.py and sweep.py; run alone it prints the questions.

  python families.py                 every kind, how to tell it
  python families.py spray bolt      what each piece of these kinds asks. Answer them in "anatomy" of the manifest
"""
import re

# ---- strokes. kind: what makes it different from its neighbours
KINDS = {
    'bolt':    'lightning with sharp bends: thick at bends, webs, spurs, side branches',
    'bend':    'soft lightning: long curves with a few sharp bends, hooked branches',
    'thread':  'hairline lightning, one or two pixels, straight pieces, no glow of its own',
    'fork':    'hot stroke with a split root and a swollen tip, coloured rim',
    'thorn':   'single spike on a source: wide root, needle tip',
    'ray':     'soft energy ray: a film that opens out, no crisp edge, a few bright strands',
    'silk':    'ribbon or strand along a curve: thick and thin, one crisp edge, loose strands',
    'spindle': 'detached needle or spark: bright core, one blunt end, one long tail',
    'mark':    'small drawn sign: glyph, tick, dash, gem, engraved line',
}
PIECES = ('root', 'body', 'kink', 'branch', 'tip', 'halo')
ASKS = dict(root='what it hangs on, how it starts', body='thick to thin ratio, straight or curved', kink='what a bend looks like', branch='side strokes: where they leave, how thick', tip='how it ends', halo='glow around it, and how wide')
# how the marks of one family move from one picture to the next. Evidence for vfx-parts, which decides how many quads draw them
MOVES = {
    'whole':  'they keep their arrangement: the bunch grows, turns or shifts as one, and every mark grows with it',
    'slides': 'the outline that holds them stays, the marks run along inside it, born at one end and gone at the other',
    'own':    'each goes its own way, at its own speed, or dies at its own moment',
    'unsure': 'too few pictures, or too fast to follow',
}

# ---- masses. kind: (how to tell it, the pieces to describe). A mass is what the eye remembers, and the first thing that gets lost behind the word "smoke" or "ice"
MASSES = {
    'plume':   ('one wisp of smoke, steam or cold air with its own silhouette', dict(root='where it leaves its source, thick or thin', body='width along the way, where it swells', twist='S bends, curls, folds', holes='gaps and tears inside', tip='forked, torn, dissolving', films='how many translucent films overlap, which one is crisp', grain='dust, flakes or sparks inside')),
    'haze':    ('formless veil of air or light around something', dict(extent='from where to where', density='where it is thickest', edge='how it ends', grain='anything floating in it')),
    'spray':   ('water, foam, mud, blood or lava torn off a body: every piece has its own ragged outline and tears further while it flies', dict(root='which edge it leaves, at which moment, still joined or already free', sheet='the solid patch: where it is, how large a share of the piece', film='see-through skin between the ribs, or none', strands='thinnest and usual strand in SOURCE pixels (life.py scale), which way they run', holes='number and shape, along the flight or across', necks='where it is about to snap', tip='leading end: needle, claw, blunt', bits='crumbs around it: number, distance, size')),
    'swirl':   ('a turning shape with countable arms', dict(arms='how many large arms, how many thin followers', pitch='how far one arm turns, which way', body='width from outside to centre', centre='what the arms run into', tip='outer end', gaps='empty space between arms')),
    'shell':   ('a coat on a body: ice, stone, armour, slime', dict(outline='silhouette against the body', cells='number, size, shape of the panes', rim='line between panes: thickness, colours, order from outside in', joint='what happens where three panes meet', window='inside of a pane: clear, frosted from one side, dust', thick='where it is thick, lips, shelves, overhangs', bare='share of the body that stays visible, from top to bottom')),
    'crystal': ('a solid block with faces', dict(outline='silhouette, straight and broken edges', facets='how many faces, light and dark side', edge='bright edges and their width', root='what it grows from, how it is joined', tip='pointed, cut, split')),
    'hang':    ('something that hangs or drips: icicles, drips, roots', dict(clusters='how many groups and where', lengths='shortest and longest, their order', root='what joins them at the top', body='thick to thin, straight or bent', tip='needle, drop, broken', gaps='where there are none')),
    'plate':   ('a layer on the ground: frost, scorch, puddle, dust', dict(outline='edge shape and how far it reaches on each side', ridges='large lines from the centre: number, width at the root', branch='how they divide and thin out', grain='texture between the ridges', rim='how it ends', join='how it meets what stands on it')),
    'dust':    ('many small specks that belong together: snow, powder, glitter', dict(grain='sizes and shapes', density='where dense, where thin', layers='near and far layer', carrier='what they drift with')),
    'prop':    ('an object the effect hangs on: staff head, hand, weapon tip, crystal holder', dict(outline='silhouette', hold='how it holds or touches the effect', glow='light it receives or gives')),
}
STROKE = re.compile(r'\bsét|điện|\btia\b|\bgai\b|thớ|sợi|vệt|dải|lụa|kim|thoi|lưỡi|móc|spark|streak|bolt|lightning|\barc|\bray|thorn|needle|strand|ribbon|filament', re.I)
MASS = re.compile(r'bọt|nước văng|nước tóe|foam|splash|spray|splat|khói|hơi|sương|mù|bụi|tuyết|băng|tinh thể|vỏ|đá|tấm|sàn|nhũ|trụ|mây|smoke|mist|fog|cloud|ice|frost|crystal|shell|dust|plate|steam', re.I)
SPRAY = re.compile(r'bọt|văng|tóe|foam|splash|spray|splat', re.I)
BESIDE = re.compile(r'\b(?:quanh|bọc|ở|của|trên|dưới|từ|theo|sau|trước|cạnh|dọc|trong|ngoài|around|of|on|at|from|behind|along|near|inside)\b', re.I)


def head(t):
    """What the mark IS. 'Smoke round the beam' and 'glow around the beam' name a second thing after the joining word."""
    return ' '.join(BESIDE.split(s)[0].strip() or s for s in (t['type'], t['name']))


none = lambda v: str(v).strip().lower() in ('none', 'không có', 'không')


def pieces(kind): return PIECES if kind in KINDS else tuple(MASSES[kind][1])


def area(t): return max(b[2] * b[3] for b in t['boxes'] if b)


def stroke_like(t):
    if t.get('solid'): return False
    if STROKE.search(head(t)): return True
    b = max((b for b in t['boxes'] if b), key=lambda b: b[2] * b[3])
    return max(b[2], b[3]) / min(b[2], b[3]) >= 4


def check_families(data):
    """Raise on a broken entry. Return the strokes that no family describes."""
    ids, own, seen = {t['id'] for t in data['tracks']}, {}, set()
    for f in data.get('families', []):
        k = f.get('id')
        if not k or k in seen or not str(f.get('name', '')).strip(): raise ValueError(f'Family {k}: needs a unique id and a name')
        seen.add(k)
        if f.get('kind') not in KINDS and f.get('kind') not in MASSES: raise ValueError(f'Family {k}: kind is one of {", ".join([*KINDS, *MASSES])}')
        lost = [i for i in f.get('ids', []) if i not in ids]
        if lost or not f.get('ids'): raise ValueError(f'Family {k}: unknown or missing ids {lost[:6]}')
        a = f.get('anatomy') or {}
        empty = [p for p in pieces(f['kind']) if not str(a.get(p, '')).strip()]
        if empty: raise ValueError(f'Family {k}: describe {", ".join(empty)}. Write "none" when the picture has no such piece')
        if f['kind'] in MASSES:
            if type(f.get('count')) != int or f['count'] < 1: raise ValueError(f'Family {k}: count is how many separate shapes the picture shows, a whole number')
            if not str(f.get('rhythm', '')).strip(): raise ValueError(f'Family {k}: rhythm says how sizes, lengths and gaps are spread, and where there is nothing')
            if not isinstance(f.get('joins'), list): raise ValueError(f'Family {k}: joins is a list of {{"to": family or track id, "how": ...}}, empty when it touches nothing')
        m = f.get('moves')
        if m is not None and not (isinstance(m, list) and len(m) == 2 and m[0] in MOVES and str(m[1]).strip()): raise ValueError(f'Family {k}: moves is [{"|".join(MOVES)}, what was seen in which pictures]')
        for i in f['ids']:
            if i in own: raise ValueError(f'{i} is in both family {own[i]} and {k}')
            own[i] = k
    for f in data.get('families', []):
        for j in f.get('joins', []):
            if j.get('to') not in seen and j.get('to') not in ids or not str(j.get('how', '')).strip(): raise ValueError(f"Family {f['id']}: joins needs a known id in to, and how: {j}")
    boxes = {t.get('in') for t in data['tracks']}                              # a container is described by what lies inside it
    return [t['id'] for t in data['tracks'] if t['id'] not in own and t['id'] not in boxes and stroke_like(t)], own


def doubts(data, size):
    """Descriptions that exist but say nothing: masses without anatomy, copied looks, shapes that differ and share one line."""
    _, own = check_families(data); by = {f['id']: f for f in data.get('families', [])}; out, W, H = [], *size
    inside = {}
    for t in data['tracks']: inside.setdefault(t.get('in'), []).append(t['id'])
    for t in data['tracks']:
        big = area(t) > .004 * W * H; f = by.get(own.get(t['id']))
        if big and MASS.search(head(t)) and not (f and f['kind'] != 'mark') and not (STROKE.search(t['name']) and len(inside.get(t['id'], [])) > 4): out.append(('mass', t['id'], f"{t['name']}: large soft or solid shape without a mass family. Describe its pieces ({', '.join(MASSES)})"))
        elif big and not f and len(inside.get(t['id'], [])) < 2 and not t.get('solid'): out.append(('mass', t['id'], f"{t['name']}: large box, nothing described inside it"))
        if big and not str(t.get('look', '')).strip() and not (f and f['kind'] in MASSES): out.append(('look', t['id'], f"{t['name']}: large box without look"))
    if len(data['files']) > 1:                                                 # a crowd has to be followable, or nobody can tell one painted card from many particles
        at = {t['id']: {i for i, b in enumerate(t['boxes']) if b} for t in data['tracks']}
        for f in by.values():
            if len(f['ids']) < 5: continue
            if not f.get('moves'): out.append(('moves', f['id'], f"{f['name']}: {len(f['ids'])} marks and no word on how they move together. Write moves: [{'|'.join(MOVES)}, what was seen]"))
            both = max(sum(1 for i in f['ids'] if {n, n + 1} <= at[i]) for n in range(len(data['files']) - 1)); most = max(sum(1 for i in f['ids'] if n in at[i]) for n in range(len(data['files'])))
            if both < 4 and most >= 5: out.append(('moves', f['id'], f"{f['name']}: up to {most} marks in one picture but only {both} keep their ID into the next one. Follow at least six, spread over the bunch, or write in moves why it cannot be done"))
    same = {}
    for t in data['tracks']:
        q = ' '.join(str(t.get('look', '')).lower().split())
        if q and max(area(t), 0) > 400: same.setdefault(q, []).append(t['id'])
    for q, k in same.items():
        if len(k) > 3: out.append(('copy', k[0], f'{len(k)} tracks share one copied look: "{q[:60]}". Say what differs, or give them one family with count and rhythm'))
    names = {t['id']: t for t in data['tracks']}
    for f in by.values():
        wet = [i for i in f['ids'] if SPRAY.search(names[i]['type'] + ' ' + names[i]['name'])]
        if f['kind'] in KINDS and f['kind'] != 'silk' and len(wet) > max(3, len(f['ids']) / 2): out.append(('kind', f['id'], f"{f['name']}: {len(wet)} pieces of thrown water or foam filed as {f['kind']}. A {f['kind']} keeps one outline all its life, foam tears: use spray, or later steps will build sparks"))
        if f['kind'] == 'spray':
            large = sorted((i for i in f['ids'] if area(names[i]) > .002 * W * H), key=lambda i: -area(names[i]))[:16]
            lack = [i for i in large if not str(names[i].get('look', '')).strip()]
            if lack: out.append(('shape', f['id'], f"{f['name']}: large pieces without a look of their own: {', '.join(lack)}"))
            if len(data['files']) > 7 and not any(sum(bool(b) for b in names[i]['boxes']) > 1 for i in f['ids']): out.append(('life', f['id'], f"{f['name']}: no piece keeps its id over two pictures. Follow the same piece from picture to picture, otherwise nobody can read how it tears"))
        if f['kind'] in ('spray', 'dust', 'spindle') and len(data['files']) > 7:
            dead = [i for i in f['ids'] if len(q := [b for b in names[i]['boxes'] if b]) >= .8 * len(data['files']) and max(abs(b[0] + b[2] / 2 - q[0][0] - q[0][2] / 2) + abs(b[1] + b[3] / 2 - q[0][1] - q[0][3] / 2) for b in q) < 2]
            if dead: out.append(('still', f['id'], f"{f['name']}: {', '.join(dead[:8])} stand on the same pixels in nearly every picture. That is scenery (flowers, pebbles), not effect"))
        if f['kind'] in ('plume', 'shell', 'plate', 'swirl') and len(f['ids']) > 1:
            looks = {' '.join(str(t.get('look', '')).lower().split()) for t in data['tracks'] if t['id'] in f['ids']} - {''}
            if len(looks) < len(f['ids']): out.append(('shape', f['id'], f"{f['name']}: {len(f['ids'])} shapes but only {len(looks)} different looks. The eye tells them apart by silhouette, so write one look each"))
    return out


if __name__ == '__main__':
    import argparse, sys
    sys.stdout.reconfigure(encoding='utf-8')
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('kind', nargs='*', help='one or more of: ' + ', '.join([*KINDS, *MASSES]))
    want = a.parse_args().kind
    wrong = [k for k in want if k not in KINDS and k not in MASSES]
    if wrong: a.error(f'unknown kind {", ".join(wrong)}. Known: {", ".join([*KINDS, *MASSES])}')
    if not want:
        for title, rows in (('strokes', KINDS), ('masses', {k: v[0] for k, v in MASSES.items()})):
            print(title); [print(f'  {k:8} {v}') for k, v in rows.items()]
    for k in want:
        print(f'{k}: {KINDS.get(k) or MASSES[k][0]}')
        for q, v in (ASKS if k in KINDS else MASSES[k][1]).items(): print(f'  {q:8} {v}')
        if k in MASSES: print('  also     count, rhythm, joins')
