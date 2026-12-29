"""Brings forces and movement read on the picture (vfx-motion, 2D) into space and simulates them. Called by shape.py, not run alone.

  draft    points on the picture → anchors with a depth, arrows → vectors in metres and seconds, hard things → solids, the law of every part → an emitter or its measured path
  simulate builds the whole effect in 3D with space.py, prints OK/BAD, projects it back and compares it with the 2D arrows
  play     cards and meshes that do not fly: size, place, share uncovered, opacity and turn per picture, so that the page can play them too

The draft is an estimate from measurements. Depth and camera are not in the picture and have to be reviewed: references/space.md, references/physics.md.
"""
import math, re, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'vfx-motion' / 'scripts'))
import force2d, motion, small, space
import forces as seconds
import vectors

RAW = 'NOT REVIEWED'
some = force2d.some
r3 = lambda v, n=3: [round(x, n) for x in v]


def source(b):
    """(bbox with groups and families, parts, Motion step, 2D plan, model of the paths on the picture, frame beats)"""
    data, parts = motion.source(b)
    m = b.need('motion')
    plan = {**m['plan'], 'title': m['plan'].get('title', data['title'])}
    return data, parts, m, plan, motion.Model(data, plan), m['times']


def own(m):
    """the 3D part that exists: from the 3D step, or from an old page where vfx-motion still did 3D"""
    return (m.get('plan') or {}).get('space') or m.get('space')


# ---------------------------------------------------------------- draft
def draft(b):
    data, parts, m, plan, model, times = source(b)
    if not m.get('flat'):                                                  # a page made before Motion became 2D: the 3D part sits inside it
        old = plan.get('space')
        if not old:
            sys.exit('error: the Motion step has no forces. Run vfx-motion again first')
        print('Took the 3D space of the old Motion step, nothing drafted.')
        return old
    flat, n = m['flat'], len(data['files'])
    fps = flat.get('fps') or 12
    clk = seconds.Clock(times, fps)
    sec = lambda k: round(clk.sec(max(times[0], min(times[-1], k - 1))), 4)
    W, H = data['images'][0]['w'], data['images'][0]['h']
    B, F = {q['id']: q for q in flat['bodies']}, {v['id']: v for v in flat['forces']}
    who = next((q for q in B.values() if q['what'] == 'person' and q.get('box')), None)
    box = who and who['box']
    foot, head = (box[1] + box[3], box[1]) if box else (H * .8, H * .45)
    horizon = min(H * .4, foot - 2)
    cam = dict(horizon_y=round(horizon), vfov=35, person=[round(foot), round(head), 1.75],
               why=f'{RAW}: the horizon is a guess' + (f", size of the person from the box of {who['name']}" if who else ', size of the person is a guess too') + '. Extend two parallel floor edges until they meet to find the horizon.')
    focal = H / 2 / math.tan(math.radians(35) / 2)
    D = round(focal * 1.75 / max(1, foot - head), 2)                         # a person of 1.75 m that is so many pixels tall stands this far away
    A = {}
    for k, p in flat['points'].items():
        q = next((q for q in B.values() if q['at'] == k and q.get('box') and q['what'] in ('person', 'block')), None)
        ground = q and q['box'][1] + q['box'][3]
        A[k] = dict(px=list(p), **(dict(ground_y=round(ground)) if ground and ground > horizon + 4 else dict(depth=D)), why=f'{RAW}: ' + (f"feet of {q['name']} at y={ground:.0f}" if ground and ground > horizon + 4 else 'nothing shows the depth yet, level with the person for now'))
    main = next(v for v in F.values() if v['main'])
    spot = lambda v: v['spot'] or (F[v['of']]['toward'] if v['kind'] != 'react' and F[v['of']].get('toward') else spot(F[v['of']]))
    V, said = [], {v['id']: v for v in plan.get('forces') or []}
    for v in F.values():
        a, z = sec(v['time'][0]), sec(v['time'][1])
        q = dict(id=v['id'], kind=v['kind'], name=v['name'], strength=v['strength'], time=[a, max(z, a + 1 / fps)], why=v['why'])
        q.update({'main': 1} if v['main'] else {}, **({'offscreen': 1} if v.get('unseen') and not v['parts'] else {}), **({'peaks': [sec(v['peak'])]} if v.get('peak') else {}), **({'noreact': said[v['id']]['noreact']} if said.get(v['id'], {}).get('noreact') else {}))
        for x, y in (('of', v.get('of')), ('on', v.get('on')), ('to', v.get('toward')), ('at', v.get('spot'))):
            if y:
                q[x] = y
        V.append(q)
    side = 1 if main['to'] is None or main['to'][0] >= main['at'][0] else -1
    S = []
    for q in B.values():
        s = dict(id=q['id'], name=q['name'], at=q['at'], matter=q['matter'], hold=q['hold'], gives=q['gives'], why=q['why'])
        px = lambda k: round((q.get('box') or [0, 0, 60, 60])[k] * D / focal, 2)
        if q['what'] == 'floor': s.update(shape='plane')
        elif q['what'] == 'wall': s.update(shape='plane', normal=[-side, 0, 0])
        elif q['what'] == 'person': s.update(shape='capsule', height=1.75, radius=.3)
        elif q['what'] == 'weapon' and q.get('from') and q.get('to'): s.update({'shape': 'capsule', 'from': q['from'], 'to': q['to'], 'radius': .04}); s.pop('at')
        elif q['what'] == 'weapon': s.update(shape='sphere', radius=.08)
        elif q['what'] == 'block': s.update(shape='box', size=[max(.1, px(2)), max(.1, px(3)), max(.1, px(2))])
        else: s.update(shape='sphere', radius=max(.2, round(max(px(2), px(3)) / 2, 2)))
        if s.get('shape') == 'sphere' and main['to'] is not None and q['at'] == main['toward']:       # the point of contact lies ON the surface, not in the centre: move the body back along the blow
            x, y = main['to'][0] - main['at'][0], main['at'][1] - main['to'][1]; n = math.hypot(x, y) or 1; s['offset'] = [round(s['radius'] * x / n, 2), round(s['radius'] * y / n, 2), 0]
        S.append(s)
    L = {q['id']: q for q in flat['laws']}
    root = lambda v: root(F[v['of']]) if v.get('of') else v
    C, T = [], {}
    for g in data['groups']:
        mine = [p for p in parts if p['group'] == g['id']]
        use = [L[p['id']]['force'] for p in mine if L[p['id']]['force'] in F]
        f = F[max(dict.fromkeys(use), key=lambda k: (use.count(k), F[k]['strength']))] if use else main
        c = dict(id=g['id'], name=g['name'], force=list(dict.fromkeys(use)) or [main['id']], anchor=spot(f), members=sorted(set(g['members'])))
        shot = next((v for v in [f, *(F[k] for k in use)] for v in [root(v)] if v['kind'] == 'push' and v['spot'] == c['anchor']), None)
        if shot: c['toward'] = shot['toward']
        fly = [p for p in mine if 'fly' in L[p['id']]['does'] and L[p['id']]['force'] in F]
        for p in mine:
            if p in fly:
                continue
            does = L[p['id']]['does']
            long = p.get('carrier') == 'sheet' and c.get('toward')                # the pieces of one beam lie along the path of the blow, each at its own depth
            flat_ = p.get('carrier') == 'light' and re.search(r'\bsàn\b|mặt đất|ground|floor', f"{p['name']} {p.get('shape') or ''}".lower())
            for k, _ in p['members']: T[k] = dict(law='along' if long else 'ground' if flat_ else 'fixed' if 'move' not in does and 'follow' not in does else 'ball')
        E = [emitter(c, data, p, L[p['id']], F[L[p['id']]['force']], A, spot, clk, D / focal, fps, horizon) for p in fly]
        c.update(mode='remake', emitters=E, keep=f"{RAW}: " + '; '.join(f"{p['id']} {p.get('holds') or p['name']}" for p in fly), why=f"{RAW}: the picture shows directions on a plane only, particles follow the force in space.") if E else c.update(mode='ref', why=f'{RAW}: cards and meshes stay in place and only change size or slide their texture. Sizes are those of the picture.')
        C.append(c)
    if any(v['kind'] == 'swirl' for v in F.values()):
        print('There is a swirl: for a tornado, a waterspout or a standing funnel write winds and layers after references/whirl.md instead of the drafted law orbit.')
    print(f"Drafted space: {len(A)} anchors at a provisional depth of {D} m, {len(V)} vectors, {len(S)} solids, {sum(len(c.get('emitters', [])) for c in C)} emitters. Review everything marked {RAW}.")
    return dict(clock='seconds', fps=fps, camera=cam, origin=next(iter(A)), anchors=A, vectors=V, solids=S, components=C, tracks=T, forces=[])


def emitter(c, data, p, law, f, A, spot, clk, m, fps, horizon):
    """Emitter of a part whose particles fly, numbers from the boxes: m is metres per pixel at the provisional depth."""
    by, n = {t['id']: t['boxes'] for t in data['tracks']}, len(data['files'])
    g = law['measured']
    O = A[spot(f)]['px']
    runs, far, big, long = [], [], [], []
    for k, fr in p['members']:
        fr = sorted(i for i in fr if by[k][i])
        if not fr:
            continue
        runs.append((fr[0], fr[-1]))
        for i in fr:
            x, y, w, h = by[k][i][:4]
            far.append(math.hypot(x + w / 2 - O[0], y + h / 2 - O[1])); big.append(math.sqrt(w * h)); long.append(max(w, h) / max(1, min(w, h)))
    if not runs:
        runs, far, big, long = [(0, n - 1)], [60], [12], [1]
    far.sort()
    crowd = {t['id'] for t in data['tracks'] if (t.get('count') or 1) > 1}                 # one box that holds many particles: the box lives long, a single particle does not
    alone = [r for r, (k, fr) in zip(runs, [m for m in p['members'] if any(by[m[0]][i] for i in m[1])]) if k not in crowd]
    span = sorted(clk.sec(min(b + .9, clk.t[-1])) - clk.sec(a) for a, b in alone) or [.25, .5]
    q = lambda v, u: v[min(len(v) - 1, int(u * len(v)))]
    life = [round(max(1.5 / fps, q(span, .25)), 3), round(max(3 / fps, q(span, .75)), 3)]
    if life[1] < 1.3 * life[0]: life = [round(.8 * life[0], 3), round(1.2 * life[1], 3)]         # few pictures give equal lives: spread them, or all go out together
    seen = [clk.sec(a) for a, _ in runs]                                      # the picture caught the piece in flight: it was born earlier, at the latest after the picture before
    birth = [max(0, t - min(.5 * life[0], t - clk.sec(a - 1) if a else .5 * life[0])) for t, (a, _) in zip(seen, runs)]
    kind = f['kind']
    e = dict(id=p['id'], force=f['id'], law=vectors.MOTION[kind]['law'], **{k: v for k, v in vectors.MOTION[kind].items() if k != 'law'}, shape='ribbon' if statistics.median(long) > 2.5 else 'dot',
             count=max(1, min(400, p.get('copies') if isinstance(p.get('copies'), int) else len(runs))), time=[round(min(birth), 3), round(max(min(birth) + .001, max(birth)), 3)], life=life,
             radius=round(max(.05, q(far, .9) * m), 2), size=round(max(.01, statistics.median(big) * m / 2), 3), like=[k for k, _ in p['members']])
    if kind in ('react', 'hit', 'spread', 'weight'): e['aim'] = 'force'
    if kind == 'react' and not c.get('toward'): e['law'] = 'burst'             # a recoil needs the axis of the shot; a group elsewhere takes the direction straight from the vector
    if spot(f) != c['anchor']: e['at'] = spot(f)
    if kind == 'push' and not c.get('toward'): c['toward'] = f['toward']
    if kind == 'swirl': e.update(law='orbit', turn=300)
    if kind == 'push': e['radius'] = round(max(.02, statistics.median(big) * m), 2)
    if 'brake' in g and e['law'] in ('burst', 'recoil'): e['drag'] = round(min(8, max(.3, -math.log(min(.98, max(.05, g['brake']))) * fps * sum(life) / 2)), 1)
    if g.get('fall', 0) > .1 and e['law'] in ('burst', 'recoil'): e['gravity'] = round(min(20, g['fall'] * fps * fps * m), 1)
    return e


# ---------------------------------------------------------------- simulation
def simulate(b, plan):
    """(the built space, blocking lines, lines to review)"""
    data, parts, m, base, model, times = source(b)
    P = {**base, 'space': plan}
    bad, doubt = [], []
    try:
        space.validate(data, P)
        room = space.build(data, P, model, times)
    except ValueError as e:
        return None, [f'space: {e}'], []
    raw = [f'{k} {i}' for k, q in (('anchor', plan['anchors'].items()), *((w, [(x['id'], x) for x in plan.get(s) or []]) for w, s in (('vector', 'vectors'), ('solid', 'solids'), ('component', 'components')))) for i, x in q if RAW in f"{x.get('why', '')}{x.get('keep', '')}"]
    raw += ['camera'] if RAW in str(plan['camera'].get('why', '')) else []
    if raw:
        bad.append(f"space has {len(raw)} entries drafted by the machine, review them and rewrite why or keep: {', '.join(raw[:9])}")
    out = lambda ok, *w: print('OK ' if ok else 'BAD', *w, sep=' | ')
    print('Camera', {k: room['camera'][k] for k in ('focal_px', 'pitch_deg', 'height_m')}, 'anchors', room['anchors'])
    for c in room['components']:
        out(not c['bad'], 'component', c['id'], c['mode'], f"{c['count']} pieces", f"depth {c['flat']}", f"radius {c['radius']}", f"{c['err']} px off the reference", *c['bad'], *('? ' + h for h in c['hint']))
    for v in room.get('vectors', []):
        out(not v['bad'], 'vector', v['id'] + ('*' if v['main'] else ''), v['kind'], v['name'], 'direction', v['dir'], '→ ' + ' '.join(v['use']), *v['bad'], *('✓ ' + x for x in v['say']))
    for q in room['solids']:
        out(not q['bad'], 'solid', q['id'], q['name'], q['shape'], 'gives ' + ', '.join(next((x['gives'] for x in plan.get('solids') or [] if x['id'] == q['id']), [])), *q['bad'], *('✓ ' + x for x in q['say']))
    for f in room.get('forces', []):
        out(not f['bad'], 'event', f['id'], f['kind'], f['time'], *f['bad'], *('✓ ' + x for x in f['say']))
    if 'curves' in room and not room['vectors']: doubt.append('space has no force vector yet')
    if data.get('families') and plan.get('small'):
        room['small'] = small.audit(plan, data['families'])
        for q in room['small']: out(not q['bad'], 'small stroke', q['id'], q['kind'], q['count'], *q['bad'])
    for q in room['components'] + room.get('vectors', []) + room['solids'] + room.get('forces', []) + room.get('small', []):
        doubt += [f"space {q['id']}: {x}" for x in q['bad']]
    if m.get('flat'):
        room['agree'] = agree(room, m['flat'])
        for q in room['agree']:
            out(q['ok'], 'against the 2D arrow', q['id'], q['say'])
            if not q['ok']:
                (bad if not q.get('soft') else doubt).append(f"space {q['id']}: {q['say']}")
    return room, bad, doubt


def look(cam):
    """projects a point to a pixel of the reference"""
    W, H = cam['size']
    dot = lambda a, c: sum(x * y for x, y in zip(a, c))
    def to(P):
        q = [x - y for x, y in zip(P, cam['pos'])]
        d = max(.05, dot(q, cam['f']))
        return W / 2 + cam['focal_px'] * dot(q, cam['r']) / d, H / 2 - cam['focal_px'] * dot(q, cam['u']) / d
    return to


def agree(room, flat):
    """Is the 3D simulation, seen from the reference camera, still the movement read on the picture?"""
    out, V = [], {v['id']: v for v in room.get('vectors', [])}
    shots = {q['id']: q for q in room['camera'].get('shots') or []}
    of = {c['id']: shots.get(c.get('shot'), room['camera']) for c in room['components']}
    to = look(room['camera'])
    for f in flat['forces']:
        v = V.get(f['id'])
        if not v:
            out.append(dict(id=f['id'], ok=False, say=f"force {f['name']} is on the picture, but space has no vector with this ID")); continue
        if v['kind'] != f['kind']:
            out.append(dict(id=f['id'], ok=False, say=f"on the picture it is {f['kind']}, in space {v['kind']}")); continue
        if f['dir'] is None or not v['dir'] or f['kind'] not in ('push', 'weight', 'lift'):
            continue                                                       # splash and recoil: the real direction comes from the surface, it is not forced to match the picture
        (x0, y0), (x1, y1) = to(v['at']), to([p + .2 * d for p, d in zip(v['at'], v['dir'])])
        if math.hypot(x1 - x0, y1 - y0) < 3:
            continue
        a = force2d.apart(force2d.deg(x1 - x0, y1 - y0), f['dir'])
        out.append(dict(id=f['id'], ok=a <= 25, off=round(a), say=f"the projected vector is {a:.0f}° off the measured arrow"))
    laws = {q['id']: q for q in flat['laws']}
    for c in room['components']:
        for e in c['emitters']:
            L = laws.get(e['id']); g = (L or {}).get('measured') or {}
            if not L or g.get('mark_same', 0) < .55:
                continue
            eye, S = look(of[c['id']]), []
            for it in room['items']:
                if it.get('emitter') != e['id'] or it['comp'] != c['id']:
                    continue
                k = [p for p in it['path'] if p[5] > .1]
                if len(k) > 2:
                    a, z = eye(k[0][1:4]), eye(k[len(k) // 2][1:4]); S.append((z[0] - a[0], z[1] - a[1]))
            way, same = force2d.mean_way(S) if S else (None, 0)
            if way is None or same < .3:
                continue
            a = force2d.apart(way, g['mark_way'])
            out.append(dict(id=e['id'], ok=a <= 45, soft=1, off=round(a), say=f"the projected cloud flies {force2d.say_way(way)}, the picture says {force2d.say_way(g['mark_way'])}"))
    return out


# ---------------------------------------------------------------- cards and meshes that do not fly
def play(p, law, cam, D, way=None, floor=False):
    """[[picture beat, size against its largest, right, up, share uncovered, opacity, turn in degrees, away]] for every picture that shows this part.
    The picture gives only the shift on its plane. way (3D direction of the force) gives the rest: the shift runs along it and still projects to the same place. floor: the shift stays on the floor."""
    see = way and [sum(a * b for a, b in zip(way, cam[k])) for k in ('r', 'u', 'f')]
    def deep(x, y):
        if floor and abs(cam['f'][1]) > .05: return x, y, -(x * cam['r'][1] + y * cam['u'][1]) / cam['f'][1]
        n = see and see[0] ** 2 + see[1] ** 2
        if not n or n < .06: return x, y, 0.
        k = (x * see[0] + y * see[1]) / n; return k * see[0], k * see[1], k * see[2]
    u = p.get('union') or []
    on = [i for i, x in enumerate(u) if x]
    if not on or not law:
        return []
    does, g = law['does'], law['measured']
    area = lambda x: x[2] * x[3]
    top = max(on, key=lambda i: max(u[i][2:]))
    c0, S = force2d.mid(u[top]), math.sqrt(area(u[top]))
    K, m = [], D / cam['focal_px']
    for i in on:
        x, y = force2d.mid(u[i])
        s = math.sqrt(area(u[i])) / S if 'grow' in does and 'sweep' not in does else 1
        go = 'move' in does or 'follow' in does
        long = 1.
        if 'sweep' in does and i <= top:
            k = 2 if (law.get('way') or 0) % 180 < 45 or (law.get('way') or 0) % 180 > 135 else 3
            long = min(1., u[i][k] / max(1, u[top][k]))
        a = 1. if 'erode' not in does or i <= top else 1 - .85 * (i - top) / max(1, on[-1] - top)
        X, Y, Z = deep((x - c0[0]) * m, (c0[1] - y) * m) if go else (0, 0, 0)
        K.append([i, round(s, 3), round(X, 3), round(Y, 3), round(long, 3), round(a, 2), round((g.get('turn') or 0) * (i - top), 1) if 'turn' in does else 0, round(Z, 3)])
    return K
