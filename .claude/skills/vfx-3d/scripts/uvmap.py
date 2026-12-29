"""UV of every part: how it is unwrapped, what u and v run along, repeat or clamp, how it scrolls. Called by shape.py, not run alone.

  "uv": {"map": "along", "u": "0 at the root of the slash, 1 at the blade", "v": "0 inner edge, 1 outer edge", "wrap": ["clamp", "clamp"], "tile": [1, 1],
         "scroll": {"axis": "u", "way": 1, "once": true}, "ends": "both ends of u fade by vertex colour", "uv2": "0–1 over the whole mesh, for the mask"}
"""
import math

LOOP = {'polar', 'spiral', 'wrap'}                                        # u goes all the way round and meets itself
OPEN = {'strip', 'trail', 'tube', 'cone', 'band', 'arc', 'helix', 'wall', 'vortex'}      # has open ends: a drawing that touches the edge shows a cut
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
text = lambda v: isinstance(v, str) and bool(v.strip())


def draft(form, F, does=()):
    kind = (F.get('uv') or ['card'])[0]
    q = dict(map=kind, u='', v='', wrap=['repeat' if kind in LOOP else 'clamp', 'clamp'], tile=[1, 1])
    if 'sweep' in does: q['scroll'] = dict(axis='u' if kind in ('along', 'card', 'grid') else 'v', way=1, once=True)
    elif 'scroll' in does: q['scroll'] = dict(axis='u', way=1, speed=1.); q['wrap'][0] = 'repeat'
    if form in OPEN: q['ends'] = ''
    return q


def check(i, q, F, MAPS, does=(), against=''):
    """(blocking lines, lines to review) of one part"""
    v, bad, doubt = q.get('uv'), [], []
    allow = F.get('uv') or []
    if isinstance(v, str):
        return [f"{i}: uv is an entry with keys, no longer a sentence: {{\"map\": \"{allow[0] if allow else 'card'}\", \"u\": …, \"v\": …, \"wrap\": [\"clamp\", \"clamp\"]}}. See references/uv.md"], []
    if not isinstance(v, dict):
        return [f'{i}: uv is missing. This geometry is unwrapped as {", ".join(allow)}, see references/uv.md'], []
    if set(v) - {'map', 'u', 'v', 'wrap', 'tile', 'scroll', 'ends', 'uv2', 'warp', 'grid', 'pivot', 'note'}:
        bad.append(f"{i}: uv has unknown keys {', '.join(sorted(set(v) - {'map', 'u', 'v', 'wrap', 'tile', 'scroll', 'ends', 'uv2', 'warp', 'grid', 'pivot', 'note'}))}")
    k = v.get('map')
    if k not in MAPS:
        return [*bad, f"{i}: uv.map is one of {', '.join(MAPS)}"], []
    if k not in allow:
        bad.append(f"{i}: {q['form']} is not unwrapped as {k}. Choose {', '.join(allow)}")
    if not text(v.get('u')) or not text(v.get('v')):
        bad.append(f'{i}: uv.u and uv.v have to say where 0 and where 1 is on the real thing. Pattern for {k}: {MAPS[k][2]}')
    w, t = v.get('wrap'), v.get('tile', [1, 1])
    if not (isinstance(w, list) and len(w) == 2 and all(x in ('repeat', 'clamp', 'mirror') for x in w)):
        return [*bad, f'{i}: uv.wrap is [of u, of v], each repeat, clamp or mirror'], []
    if not (isinstance(t, list) and len(t) == 2 and all(num(x) and x > 0 for x in t)):
        return [*bad, f'{i}: uv.tile is [repeats along u, along v]'], []
    ring = k in LOOP and q['form'] not in ('arc',)
    if ring and w[0] == 'clamp':
        bad.append(f'{i}: u goes all the way round, with clamp a seam cuts through the drawing. Use repeat')
    if ring and w[0] == 'repeat' and abs(t[0] - round(t[0])) > 1e-6:
        bad.append(f'{i}: u closes into a loop, with tile {t[0]:g} the texture breaks at the seam. The number of repeats has to be whole')
    s = v.get('scroll')
    if s is not None:
        a = s.get('axis') if isinstance(s, dict) else None
        if a not in ('u', 'v') or s.get('way') not in (1, -1) or not (s.get('once') or num(s.get('speed')) and s['speed'] > 0):
            bad.append(f'{i}: uv.scroll is {{"axis": "u" or "v", "way": 1 or -1 for the side the texture runs to, "speed": repeats per second}}, or "once": true instead of speed')
        else:
            x = w['uv'.index(a)]
            if s.get('once') and x != 'clamp':
                bad.append(f'{i}: slides through once, but with {a} on {x} its tail comes back at the other end. Use clamp, and leave a clear margin at both ends of the drawing')
            if not s.get('once') and x == 'clamp':
                bad.append(f'{i}: slides forever along {a}, with clamp the texture is pulled into streaks. Use repeat, or once')
    if q['form'] in OPEN and not text(v.get('ends')):
        bad.append(f'{i}: open ends need uv.ends: what hides the cut (clear margin in the drawing, vertex colour fading both ends, a mask on a second UV)')
    if not text(against):
        if 'scroll' in does and not (s and not s.get('once')):
            bad.append(f'{i}: the Motion step measured a texture that slides inside a still outline, uv.scroll needs a speed')
        if 'sweep' in does and not (s or text(v.get('warp'))):
            bad.append(f'{i}: the Motion step saw the shape appear from one end. Write uv.scroll once, or uv.warp as a wipe mask')
        if s and not {'scroll', 'sweep', 'fly', 'move', 'follow'} & set(does) and does:
            doubt.append(f"{i}: uv slides but the Motion step saw only {', '.join(does)}")
    return bad, doubt
