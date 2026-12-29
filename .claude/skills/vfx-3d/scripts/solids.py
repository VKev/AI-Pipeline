"""Hard things in the scene: what blocks a force, and what that force gets back from them.

A push that meets nothing just flies on. A push that meets a body is answered, and that answer is most of what a viewer
reads as weight. So the plan names every hard thing, the script finds where the forces meet them, and each meeting needs its reaction:
  recoil  what fires is pushed back          -> a vector of kind react
  splash  matter comes back off the surface  -> a vector of kind hit
  spread  matter runs along the surface      -> a vector of kind spread
  bounce  loose pieces jump off it           -> an emitter with floor "bounce"
  knock   the thing itself is moved          -> jolt on the solid
  stop    nothing visible gets through       -> measured on every particle
  crack   it breaks or grows marks           -> a component that shows it, named in shows
Light, smoke, magic circles, beams and auras are never solids.
"""
import math
import space as S

SHAPES = ('plane', 'box', 'capsule', 'sphere')
MATTER = dict(hard=(.35, .65), brittle=(.2, .6), soft=(.06, .3))          # bounce, slip of loose pieces
WORD = dict(hard='cứng', brittle='giòn', soft='mềm')
HOLD = dict(fixed='cố định', heavy='nặng, gần như không lùi', held='có người cầm', loose='rời, bị hất đi')
GIVES = dict(recoil='giật ngược', splash='dội lại', spread='loang theo mặt', bounce='nảy', knock='bị đẩy lùi', stop='chặn', crack='nứt vỡ')
ANSWER = dict(recoil='react', splash='hit', spread='spread')
some = lambda v: v if isinstance(v, list) else [v] if v else []

def draft(origin): return [dict(id='SAN', name='Floor', shape='plane', at=origin, matter='hard', hold='fixed', gives=['stop'], why='NOT REVIEWED: add every other hard thing: the body that is hit, the person and the weapon that fire, walls, shields.')]

def validate(sp, comps, num):
    check, A, seen = S.check, sp.get('anchors', {}), set(); vec = lambda v: isinstance(v, list) and len(v) == 3 and all(map(num, v)); spot = lambda v: v in A if isinstance(v, str) else vec(v)
    for q in sp.get('solids', []):
        k = q.get('id'); w = f'solid {k}'; check(k and k not in seen and str(q.get('name', '')).strip() and str(q.get('why', '')).strip(), f'{w}: needs a unique id, a name and why'); seen.add(k)
        check(q.get('shape') in SHAPES, f'{w}: shape is one of {", ".join(SHAPES)}'); check(q.get('matter') in MATTER and q.get('hold') in HOLD, f'{w}: matter is one of {", ".join(MATTER)}, hold one of {", ".join(HOLD)}')
        check(isinstance(q.get('gives'), list) and all(g in GIVES for g in q['gives']), f'{w}: gives is a list of {", ".join(GIVES)}')
        if q['shape'] == 'capsule' and 'from' in q: check(spot(q['from']) and spot(q.get('to')) and num(q.get('radius')), f'{w}: a capsule between two points needs from, to and radius')
        else: check(spot(q.get('at')), f'{w}: at is an anchor or [x,y,z]')
        check(q['shape'] != 'capsule' or 'from' in q or num(q.get('height')) and num(q.get('radius')), f'{w}: a standing capsule needs height and radius'); check(q['shape'] != 'sphere' or num(q.get('radius')), f'{w}: a sphere needs radius'); check(q['shape'] != 'box' or vec(q.get('size')), f'{w}: a box needs size [width, height, depth]')
        check('normal' not in q or vec(q['normal']) and S.size(q['normal']) > 0, f'{w}: normal is [x,y,z]'); check('offset' not in q or vec(q['offset']), f'{w}: offset is [x,y,z] in metres')
        for j in q.get('jolt', []): check(num(j.get('time')) and num(j.get('dist')), f'{w}: jolt needs time and dist')
        for c in some(q.get('shows')): check(c in comps, f'{w}: shows names a component, {c} is unknown')
    for v in sp.get('vectors', []): check(v.get('on') is None or v['on'] in seen, f'vector {v.get("id")}: on names a solid, {v.get("on")} is unknown')
    for c in sp['components']:
        for e in (c, *c.get('emitters', [])):
            for t in some(e.get('through')): check(t in seen, f'component {c["id"]}: through names a solid, {t} is unknown')

class Solid:
    def __init__(s, q, A):
        s.q, s.id, s.shape = q, q['id'], q['shape']; at = lambda v: list(A[v]) if isinstance(v, str) else list(v); s.bounce, s.slip = q.get('bounce', MATTER[q['matter']][0]), q.get('slip', MATTER[q['matter']][1]); s.gives = q['gives']; s.anchor = next((q[k] for k in ('at', 'from') if isinstance(q.get(k), str)), None)
        move = q.get('offset', [0, 0, 0])
        if s.shape == 'capsule':
            s.r = q['radius']
            if 'from' in q: s.a, s.b = S.add(at(q['from']), move), S.add(at(q['to']), move)
            else: p = S.add(at(q['at']), move); y = 0 if 'offset' not in q else p[1] if move[1] else 0; s.a, s.b = [p[0], y + s.r, p[2]], [p[0], max(y + s.r + .01, y + q['height'] - s.r), p[2]]
            s.look = dict(a=s.a, b=s.b, r=s.r)
        elif s.shape == 'sphere': s.c, s.r = S.add(at(q['at']), move), q['radius']; s.look = dict(c=s.c, r=s.r)
        elif s.shape == 'plane':
            s.n = S.norm(q.get('normal', [0, 1, 0])); s.p = S.add(at(q['at']), move)
            if s.n[1] > .99 and 'offset' not in q: s.p[1] = 0.
            s.look = dict(p=s.p, n=s.n, size=q.get('size', 2.5))
        else:
            s.c = S.add(at(q['at']), move); s.half = S.mul(q['size'], .5); w = math.radians(q.get('yaw', 0)); s.x, s.z = [math.cos(w), 0, -math.sin(w)], [math.sin(w), 0, math.cos(w)]
            if q.get('stand', 1) and 'offset' not in q: s.c[1] = s.half[1]
            s.look = dict(c=s.c, half=s.half, x=s.x, z=s.z)
        s.ground = s.shape == 'plane' and s.n[1] > .99 and abs(s.p[1]) < 1e-6
    def sdf(s, P):
        """Distance to the surface, negative inside, and the way out."""
        if s.shape == 'plane': return S.dot(S.sub(P, s.p), s.n), s.n
        if s.shape == 'box':
            d = S.sub(P, s.c); q = [S.dot(d, s.x), d[1], S.dot(d, s.z)]; e = [abs(q[i]) - s.half[i] for i in range(3)]; axis = (s.x, [0, 1, 0], s.z); sg = [1 if v >= 0 else -1 for v in q]
            if max(e) <= 0: i = e.index(max(e)); return e[i], S.mul(axis[i], sg[i])
            o = [max(v, 0) * g for v, g in zip(e, sg)]; v = S.add(S.add(S.mul(axis[0], o[0]), S.mul(axis[1], o[1])), S.mul(axis[2], o[2])); return S.size(v), S.norm(v)
        if s.shape == 'capsule': L = S.sub(s.b, s.a); u = min(1, max(0, S.dot(S.sub(P, s.a), L) / max(S.dot(L, L), 1e-9))); c = S.add(s.a, S.mul(L, u))
        else: c = s.c
        d = S.sub(P, c); n = S.size(d); return n - s.r, S.mul(d, 1 / n) if n > 1e-6 else [0, 1, 0]
    def ray(s, O, d, far):
        """Where a push from O along d meets the surface: distance, point, normal."""
        t = 0.
        for _ in range(160):
            P = S.add(O, S.mul(d, t)); q, n = s.sdf(P)
            if q < .004: return t, P, n
            t += q
            if t > far: return None
    def near(s, O): q, n = s.sdf(O); return q, S.sub(O, S.mul(n, q)), n

def resolve(sp, A): return [Solid(q, A) for q in sp.get('solids', [])]

def meet(v, SO, A):
    """Solids a force reaches: (solid, 'source' or 'target', point, normal, angle of attack in degrees)."""
    out = []; O = v['at']; deg = lambda c: math.degrees(math.acos(max(-1, min(1, c)))); mine = {s.id for s in SO if s.near(O)[0] < .15} if v['kind'] == 'push' else set()
    if v['kind'] == 'push':
        out += [(s, 'source', *s.near(O)[1:], None) for s in SO if s.id in mine and not s.ground]; hits = [(h, s) for s in SO if s.id not in mine and (h := s.ray(O, v['dir'], (v['span'] or 4) * 1.15 + .6))]
        if hits: (_, P, n), s = min(hits, key=lambda x: x[0][0]); out.append((s, 'target', P, n, deg(-S.dot(v['dir'], n))))
    elif v['kind'] == 'blast':
        R = (v.get('field') or {}).get('radius') or .25 * v['strength'] + .5
        for s in SO: q, P, n = s.near(O); out += [(s, 'target', P, n, None)] if q < R and not (q < -.02 and s.shape != 'plane') else []
    elif v['kind'] == 'weight':
        for s in SO: out += [(s, 'target', s.near(O)[1], s.n, None)] if s.ground else []
    return out

def answer(p, s, A):
    """Way back of a push or a blast off solid s: mirrored on the surface. Returns point, normal, direction."""
    if p['kind'] == 'push': h = s.ray(p['at'], p['dir'], 60); d = p['dir']; P, n = h[1:] if h else s.near(A[p['to']] if p.get('to') else p['at'])[1:]
    else: _, P, n = s.near(p['at']); d = S.norm(S.sub(P, p['at'])) if S.size(S.sub(P, p['at'])) > .02 else S.mul(n, -1)
    return P, n, S.norm(S.sub(d, S.mul(n, 2 * S.dot(d, n)))) if S.dot(d, n) < -.02 else n

def walls(SO, *plans):
    """Solids that loose pieces hit. The floor at y = 0 has its own handling."""
    skip = {t for e in plans for t in some(e.get('through'))}; return [s for s in SO if not s.ground and s.id not in skip and set(s.gives) & {'stop', 'bounce', 'splash', 'knock', 'crack', 'spread'}]

def stop(it, W, clk):
    """A stream ends on the first surface it meets. It keeps its speed until then."""
    K = it['path']; free = {w.id: w.sdf(K[0][1:4])[0] > .02 for w in W}
    for i, (a, b) in enumerate(zip(K, K[1:])):
        for w in W:
            if not free[w.id]: free[w.id] = w.sdf(b[1:4])[0] > .02; continue
            if w.sdf(b[1:4])[0] >= .01: continue
            lo, hi = 0., 1.
            for _ in range(12): m = (lo + hi) / 2; lo, hi = (m, hi) if w.sdf([x + (y - x) * m for x, y in zip(a[1:4], b[1:4])])[0] > .01 else (lo, m)
            e = [x + (y - x) * lo for x, y in zip(a, b)]; t = clk.src(clk.sec(e[0]) + .04); it['path'] = K[:i + 1] + ([[round(e[0], 4), *[round(v, 3) for v in e[1:4]], e[4], round(e[5], 2)]] if e[0] - a[0] > 2e-4 else []) + [[round(max(t, e[0] + 4e-4), 4), *[round(v, 3) for v in e[1:4]], round(e[4] * 1.4, 3), 0.]]; it['stopped'] = w.id; return it
    return it

def pierce(items, SO, C):
    """Pieces that go in through a surface while still visible, per solid."""
    out = {s.id: [] for s in SO}
    for it in items:
        c = C[it['comp']]; e = next((e for e in c.get('emitters', []) if e['id'] == it.get('emitter')), {}); skip = {t for q in (c, e) for t in some(q.get('through'))}
        if it.get('shape') in ('ring', 'ball', 'bolt') or len(it['path']) < 2: continue
        P = [(p[1:4], p[4], p[5]) for p in it['path']]; P = [q for a, b in zip(P, P[1:]) for q in (a, ([(x + y) / 2 for x, y in zip(a[0], b[0])], (a[1] + b[1]) / 2, (a[2] + b[2]) / 2))] + P[-1:]
        for s in SO:
            if s.id in skip: continue
            free = False
            for p, r, o in P:
                q = s.sdf(p)[0]; free = free or q > .03
                if free and o > .12 and q < -max(.06, min(r, .15)): out[s.id].append(it['id']); break
    return out

def jolts(q, vectors):
    """Peaks of the pushes that land on this solid and have no jolt near them."""
    return [t for v in vectors for t in v['peaks'] if not any(abs(j['time'] - t) < .3 for j in q.get('jolt', []))]

def audit(sp, SO, V, A, items):
    """One line per solid: which forces reach it, what answers, and does anything pass through."""
    if not SO: return [], []
    C = {c['id']: c for c in sp['components']}; through = pierce(items, SO, C); moving = [it for it in items if it.get('shape') not in ('ring', 'ball', 'bolt')]; out, meets = [], []; hop = {some(e.get('force') or c.get('force'))[0] if some(e.get('force') or c.get('force')) else None for c in sp['components'] for e in (c.get('emitters', []) if c.get('mode') == 'remake' else []) if e.get('floor') == 'bounce'} | {some(c.get('force'))[0] if some(c.get('force')) else None for c in sp['components'] if any(f.get('floor') == 'bounce' or f.get('kind') == 'toss' for f in c.get('fly', {}).values())}
    deep = lambda v, k: v['id'] == k or v.get('of') and deep(V[v['of']], k)
    for v in V.values():
        for s, part, P, n, ang in meet(v, SO, A):
            has = [w for w in V.values() if w.get('on') == s.id and w['id'] != v['id'] and deep(w, v['id'])]; meets.append(dict(force=v['id'], solid=s.id, part=part, at=[round(x, 3) for x in P], n=[round(x, 4) for x in n], angle=ang and round(ang), answers=[w['id'] for w in has], main=v['main']))
    for v in V.values():                                                      # a reaction may come from a force that lands elsewhere: the blow on the body also shakes the floor
        if v.get('on') and v.get('contact') and not any(v['id'] in m['answers'] and m['solid'] == v['on'] for m in meets): meets.append(dict(force=v['of'], solid=v['on'], part='target', at=v['contact'], n=v['n'], angle=None, answers=[v['id']], main=False))
    for s in SO:
        q = s.q; mine = [m for m in meets if m['solid'] == s.id]; bad, say = [], []; kinds = {V[a]['kind'] for m in mine for a in m['answers']}
        for m in mine:
            v = V[m['force']]; word = 'starts here' if m['part'] == 'source' else {'push': 'hits it', 'blast': 'presses on it', 'weight': 'pulls down'}.get(v['kind'], 'reaches it'); say.append(f"{v['id']} {word}" + (f", {m['angle']}° off the normal" if m['angle'] is not None else '') + (f", answered by {', '.join(m['answers'])}" if m['answers'] else ''))
        front = [m for m in mine if m['part'] == 'target' and V[m['force']]['kind'] == 'push']; back = [m for m in mine if m['part'] == 'source']
        if front and not set(s.gives) - {'stop'}: bad.append(f"{front[0]['force']} hits it, but gives does not say how it answers")
        calm = next((V[m['force']]['noreact'] for m in back if V[m['force']].get('noreact')), '')      # the reference shows that the thing that fires stands still: the Motion step wrote down why
        if calm and 'recoil' not in s.gives: say.append('no recoil: ' + calm)
        if back and 'recoil' not in s.gives and any(m['main'] for m in back) and not calm: bad.append(f"{back[0]['force']} starts here but gives has no recoil: what fires is pushed back")
        for g, k in ANSWER.items():
            if g in s.gives and (back if g == 'recoil' else [m for m in mine if m['part'] == 'target']) and k not in kinds: bad.append(f'{g}: no vector of kind {k} with on {s.id}')
        if 'bounce' in s.gives and mine and not hop: bad.append('bounce: no emitter with floor bounce')
        if 'knock' in s.gives and front and (t := jolts(q, [V[m['force']] for m in front])) and not q.get('jolt'): bad.append('knock: no jolt' + (f' at {t[0]:.2f} s' if t else ''))
        if 'crack' in s.gives and front and not q.get('shows'): bad.append('crack: write shows, the component that draws the cracks or the pieces')
        for a in {a for m in mine for a in m['answers']}:
            w = V[a]
            if w['kind'] == 'hit' and q['matter'] == 'soft' and w['strength'] > .5 * V[w['of']]['strength']: bad.append(f'{a} comes back too strongly for something soft: flesh, cloth and snow swallow most of the force')
            if w['kind'] == 'hit' and w.get('contact') and (d := S.size(S.sub(w['at'], w['contact']))) > .25 and s.sdf(w['at'])[0] < -.12: bad.append(f"anchor {w['anchor']} lies {-s.sdf(w['at'])[0]:.2f} m inside it: particles are born in the body. Move the anchor to the surface, near {', '.join(f'{x:.2f}' for x in w['contact'])}")
        hole = through[s.id]
        if set(s.gives) & {'stop', 'splash', 'bounce', 'knock'}:
            if len(hole) > max(2, .02 * len(moving)): g = {}; [g.__setitem__(k, g.get(k, 0) + 1) for k in (x.rsplit('.', 1)[0] for x in hole)]; bad.append(f'{len(hole)} particles pass through: ' + ', '.join(f'{k} {n}' for k, n in sorted(g.items(), key=lambda x: -x[1])[:4]) + '. Change direction or radius, or write through when it is meant')
            else: say.append('no particle passes through' if not hole else f'{len(hole)} particles graze the edge')
        if not mine: say.append('no force reaches it, it only hides things')
        out.append(dict(id=s.id, name=q['name'], **({'shot': q['shot']} if q.get('shot') else {}), shape=s.shape, matter=WORD[q['matter']], hold=HOLD[q['hold']], gives=[GIVES[g] for g in s.gives], why=q['why'], anchor=s.anchor, jolt=q.get('jolt', []), forces=sorted({m['force'] for m in mine}), look={k: [round(x, 3) for x in v] if isinstance(v, list) else v for k, v in s.look.items()}, bad=bad, say=say))
    main = next((v for v in V.values() if v['main']), None)
    if main and main['kind'] == 'push' and not any(m['force'] == main['id'] and m['part'] == 'target' for m in meets): out[0]['bad'].append(f"the main force {main['id']} hits no solid: declare what is hit, or say that it flies into empty space")
    if main and main['kind'] == 'push' and not main.get('offscreen') and not any(m['force'] == main['id'] and m['part'] == 'source' for m in meets): out[0]['bad'].append(f"nothing declared fires {main['id']} (staff, muzzle, hand): without it the recoil has nothing to hang on")
    return out, meets
