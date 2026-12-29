"""A standing whirl: tornado, water spout, spinning funnel. Used by space.py when the plan has space.winds.

One wind drives every band, puff, stone and leaf, so nothing turns against its neighbour and everything speeds up together.
  id       name used by emitters ("wind": "LOC") and by fly entries of kind swirl
  at       anchor of the foot, on the axis
  height   metres from the foot to the mouth
  profile  [[height fraction, wall radius in metres], ...], measured on the picture. Fractions above 1 are the rim that hangs over
  keys     [[second, radius scale, height scale, degrees per second one metre from the axis], ...]. The picture has scale 1
  slow     turning drops with the radius: w = w1 * r ** -slow, and stops rising inside `eye` metres
  tilt     [degrees, [x, y, z]], the mouth leans that way, the foot stays on the floor
  sway     metres of the S bend that travels up the axis
  calm     0..1, how much of the bend is lost at the mouth, for a mouth that stays centred over the foot
  release  second at which the whirl breaks. What it carries flies off along its own tangent, plus the push of the blast
  layers   [{id, name, share, climb, lift, strands, width, start, rip, why}, ...], the body itself, from the inside out. A body that turns as one
           plate looks like a painted cone. share is the part of the wind speed a layer takes on, lift how far it stands off the wall as a
           share of the radius, strands how many the eye counts round the axis, width of one strand in metres, start and rip the seconds at
           which the layer appears and tears. An emitter with "layer": id rides at that speed and climb
Positive degrees turn counter clockwise seen from above. Angles are measured from +z (the camera) towards +x (the right).
"""
import math
import forces
import space as S

UP = [0, 1, 0]
CARRY = dict(keep=.35, out=[2, 4], up=[.5, 2], drag=2.4, gravity=0, life=[.5, 1.1], floor='die')     # what happens to a piece after the release

def smooth(K, s, c):
    """Monotone cubic through column c of the keys, so the whirl never overshoots and never jerks."""
    n = len(K)
    if s <= K[0][0]: return K[0][c]
    if s >= K[-1][0]: return K[-1][c]
    i = next(i for i in range(n - 1) if s <= K[i + 1][0]); h = [b[0] - a[0] for a, b in zip(K, K[1:])]; d = [(b[c] - a[c]) / w for a, b, w in zip(K, K[1:], h)]
    m = lambda j: d[0] if j == 0 else d[-1] if j == n - 1 else 0 if d[j - 1] * d[j] <= 0 else 2 * d[j - 1] * d[j] / (d[j - 1] + d[j])
    u, w = (s - K[i][0]) / h[i], h[i]; return (2 * u**3 - 3 * u**2 + 1) * K[i][c] + (u**3 - 2 * u**2 + u) * w * m(i) + (3 * u**2 - 2 * u**3) * K[i + 1][c] + (u**3 - u**2) * w * m(i + 1)

class Wind:
    STEP = 1 / 120
    def __init__(s, q, A):
        s.anchors = A; s.q, s.id, s.A, s.H, s.P, s.K = q, q['id'], A[q['at']], q['height'], q['profile'], q['keys']; s.slow, s.eye, s.sway, s.release = q.get('slow', .6), q.get('eye', .35), q.get('sway', 0), q.get('release'); s.calm = q.get('calm', 0)
        d, way = q.get('tilt', [0, [0, 0, 1]]); s.lean, s.k = math.radians(d), S.norm(S.cross(UP, S.norm(way))); s.a, s.b = s.K[0][0], s.K[-1][0]; n = int((s.b - s.a) / s.STEP) + 2; s.T = [[smooth(s.K, s.a + i * s.STEP, c) for c in (1, 2, 3)] for i in range(n)]
    def now(s, t): i = min(len(s.T) - 1, max(0, round((t - s.a) / s.STEP))); return s.T[i]
    def wall(s, f):
        P = s.P
        if f <= P[0][0]: return P[0][1]
        i = next((i for i in range(len(P) - 1) if f <= P[i + 1][0]), len(P) - 2); (a, x), (b, y) = P[i], P[i + 1]; return x + (y - x) * (f - a) / (b - a)
    def rate(s, t, r): return math.radians(s.now(t)[2]) * max(r, s.eye) ** -s.slow
    def high(s, f, t): return s.H * s.now(t)[1] * (f if f <= 1 else 1 + .25 * (f - 1))
    def heart(s, f, t):
        """Where the axis is at this height: an S that climbs, still at the foot."""
        g = max(0, min(1, f)); k = s.sway * g ** .8 * (1 - s.calm * g ** 2) * min(1, s.now(t)[1]); w = 2 * math.pi * (.75 * g - .4 * t); return [s.A[0] + k * math.sin(w), 0, s.A[2] + .6 * k * math.cos(w)]
    def point(s, f, r, w, t):
        c = s.heart(f, t); q = S.spin([r * math.sin(w), 0, r * math.cos(w)], s.k, s.lean * min(1.1, max(0, f)) ** 2) if s.lean else [r * math.sin(w), 0, r * math.cos(w)]; return S.add([c[0], s.high(f, t), c[2]], q)
    def away(s, P, src, heart):
        """Unit vector out of the blast: from the anchor or point it bursts from, else straight off the axis."""
        if src: return S.norm(S.sub(P, s.anchors[src] if isinstance(src, str) else src))
        return S.norm([P[0] - heart[0], 0, P[2] - heart[2]])
    def loops(s): return [[round(s.H * f, 3), round(s.wall(f) * 1.12 + .1, 3)] for f in (.04, .42, .94)]

def strata(W):
    """Do the layers of the body slide over each other, and can the eye follow them? Returns (bad, hint, rows for the table)."""
    L, bad, hint, rows = W.q.get('layers') or [], [], [], []
    if not L: return bad, hint, rows
    a, b = W.a + .35 * (W.b - W.a), W.release if W.release is not None else W.b; mid = min(b - .1, (W.a + b) / 2 + .15 * (b - W.a)); r = W.wall(.5) * W.now(mid)[0]; spin = math.degrees(abs(W.rate(mid, r)))
    for q in L:
        d = spin * q['share']; step, room = d / 60, 360 / max(1, q.get('strands', 6)); rows.append([q['id'], q['name'], q['share'], round(d), round(360 / d, 2) if d else 0])
        if step > .5 * room: bad.append(f'{q["id"]}: {q.get("strands", 6)} strands turn {d:.0f}°/s, {step:.0f}° per frame while two strands are {room:.0f}° apart: the eye sees it turn backwards like a wheel. Fewer strands, or slower')
        elif step > .33 * room: hint.append(f'{q["id"]}: moves {100 * step / room:.0f}% of the gap between two strands per frame, close to standing still or turning backwards for the eye')
    v = [q['share'] for q in L]
    if max(v) / min(v) < 1.6: bad.append(f'the fastest is only {max(v) / min(v):.2f} times the slowest, the whole body goes like one sheet. At least 1.6 times'.replace('.', ',', 1))
    for p, q in zip(L, L[1:]):
        k = q['share'] / p['share']
        if .87 < k < 1.15: bad.append(f'{p["id"]} and {q["id"]} differ by {100 * abs(k - 1):.0f}%, the eye sees no sliding. At least 20%')
        elif k > 2.2: hint.append(f'{q["id"]} is {k:.1f} times as fast as the layer right inside it, they read as two separate things')
        if k > 1 and q.get('width', 0) > p.get('width', 9e9): hint.append(f'{q["id"]} is faster but its strands are larger than those of {p["id"]}. Large is heavy and slow, thin is fast')
        if q.get('lift', 0) <= p.get('lift', 0): hint.append(f'{q["id"]} does not lie outside {p["id"]}: lift has to rise, or both layers share a place and flicker')
    if len({q.get('climb', 0) for q in L}) == 1: hint.append('all layers climb at one speed and only slide sideways. When the fast one climbs faster the spirals differ')
    if len(L) > 5: hint.append(f'{len(L)} layers: the eye separates about 3 to 5')
    if W.release is not None and len({q.get('rip') for q in L}) == 1: hint.append('all layers tear at the same moment. The thin outer one tears first, the base last')
    return bad, hint, rows

def resolve(sp, A): return {q['id']: Wind(q, A) for q in sp.get('winds', [])}

def validate(sp, num):
    check, A, seen = S.check, sp.get('anchors', {}), set()
    for q in sp.get('winds', []):
        k = q.get('id'); w = f'wind {k}'; check(k and k not in seen and q.get('at') in A and num(q.get('height')) and q['height'] > 0 and str(q.get('why', '')).strip(), f'{w}: needs a unique id, a known anchor at, height in metres and why'); seen.add(k)
        for name, m in (('profile', 2), ('keys', 4)):
            L = q.get(name); check(isinstance(L, list) and len(L) > 1 and all(isinstance(p, list) and len(p) == m and all(map(num, p)) for p in L) and all(a[0] < b[0] for a, b in zip(L, L[1:])), f'{w}: {name} is a rising list of {m} numbers each')
        for l in q.get('layers', []):
            check(set(l) <= {'id', 'name', 'share', 'climb', 'lift', 'strands', 'width', 'start', 'rip', 'why'} and l.get('id') and str(l.get('name', '')).strip() and str(l.get('why', '')).strip() and all(num(l.get(x, 0)) for x in ('climb', 'lift', 'strands', 'width', 'start', 'rip')), f'{w}: a layer has id, name, share, why and optional climb, lift, strands, width, start, rip')
            check(num(l.get('share')) and l['share'] > 0, f'{w} layer {l.get("id")}: share is above 0. A strand that turns against the wind breaks the whole body')
        check(len({l['id'] for l in q.get('layers', [])}) == len(q.get('layers', [])), f'{w}: layer ids repeat')
        check(all(k[1] > 0 and k[2] >= 0 for k in q['keys']), f'{w}: radius scale and height scale are positive'); check(len({k[3] > 0 for k in q['keys'] if k[3]}) == 1, f'{w}: a whirl turns one way from start to end')
    check(not seen or sp.get('clock') == 'seconds', 'space.winds needs "clock": "seconds"')
    for c in sp.get('components', []):
        for e in c.get('emitters', []) if c.get('mode') == 'remake' else []:
            w = f'component {c["id"]} emitter {e["id"]}'; check(e.get('wind') in seen or e['law'] != 'cyclone' and 'wind' not in e, f'{w}: wind names an entry of space.winds'); check('wind' not in e or e['law'] in ('cyclone', 'bolt'), f'{w}: only cyclone and bolt ride a wind')
            if 'layer' in e: check(any(l['id'] == e['layer'] for q in sp['winds'] if q['id'] == e.get('wind') for l in q.get('layers', [])) and e['law'] == 'cyclone', f'{w}: layer names an entry of the layers of its wind')
            if 'wind' in e: check(isinstance(e.get('f'), list) and len(e['f']) == 2 and all(map(num, e['f'])), f'{w}: f is [lowest, highest] height fraction of birth'); check(set(e.get('release') or {}) <= set(CARRY) | {'turn', 'flutter', 'from'}, f'{w}: release takes {", ".join(CARRY)}, turn, flutter')
        for k, q in c.get('fly', {}).items(): check(q.get('kind') != 'swirl' or q.get('wind') in seen, f'component {c["id"]} fly {k}: swirl needs wind')

def between(v, rnd): a, b = v if isinstance(v, list) else (v, v); return a + (b - a) * rnd.random()

def carry(R, P, v, out, dying, rnd, s0, tail, room=1e9):
    """Free flight after the whirl has let go: tangent speed that is left, blast, then drag, weight and the floor."""
    q = dict(CARRY, **R); T = max(.12, min(room, between(q['life'], rnd))); v = S.add(S.add(S.mul(v, q['keep']), S.mul(out, between(q['out'], rnd))), [0, between(q['up'], rnd), 0]); mode = q['floor']
    path, hit = forces.simulate(P, v, T, q['drag'], q['gravity'], mode, q.get('bounce', .3), q.get('slip', .55), max(.015, s0 * .8) if mode == 'bounce' else .02, marks=[.03, .06, .1, .16, .24, .34], turn=math.radians(q.get('turn', 0)), about=UP); K = []; sway = q.get('flutter', 0); w1, w2, sp = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(.8, 1.3)
    for s, X in path[1:]:
        u = s / T; a = min(1, (1 - u) / tail)
        if hit is not None and mode == 'die': a *= max(0, 1 - max(0, s - hit) / .25)
        if sway: k = sway * min(1, s / .6) * min(1, X[1] / .3); X = [X[0] + k * (math.sin(7 * sp * s + w1) - math.sin(w1)), X[1], X[2] + k * (math.sin(5.3 * sp * s + w2) - math.sin(w2))]
        K.append((s, X, s0 * (1 if mode == 'bounce' else dying(u)), a))
    return K

def emit(c, e, W, clk):
    """Pieces that ride the wall. arms: births gather on that many spiral arms, and the arms turn with the wind.
    bundle: 0..1, how much of height and distance the pieces of one arm share, so that an arm is one band and not a cloud.
    dish: [[place, height fraction, radius], ...] another surface in the same wind, such as the inside of the mouth. f and climb then run along it."""
    if e['law'] == 'bolt': return bolts(c, e, W, clk)
    if e.get('layer'): q = next(l for l in W.q['layers'] if l['id'] == e['layer']); e = dict(dict(climb=q.get('climb', 0), size=[.7 * q['width'], 1.3 * q['width']] if q.get('width') else e.get('size', .06), arms=q.get('strands')), **e, grip=q['share']); e['off'] = e.get('off', 0) if e.get('off') else W.wall(sum(e['f']) / 2) * q.get('lift', 0)
    n, (t0, t1), life, out = e.get('count', 1), e['time'], e.get('life', [.6, 1.1]), []; end = W.release if W.release is not None and t0 < W.release else 1e9; shape = e.get('shape', 'ribbon'); last = clk.sec(clk.t[-1]); dish = e.get('dish'); share = e.get('bundle', 0)
    def on(f, c): i = next((i for i in range(len(dish) - 1) if f <= dish[i + 1][0]), len(dish) - 2); a, z = dish[i], dish[i + 1]; return a[c] + (z[c] - a[c]) * (f - a[0]) / (z[0] - a[0])
    wall = (lambda f: on(f, 2)) if dish else W.wall; high = (lambda f: on(f, 1)) if dish else (lambda f: f)
    for i in range(n):
        rnd = forces.rnd_of(c['id'], e['id'], i); T = between(life, rnd); b = t0 + (t1 - t0) * (0 if n < 2 else forces.gust(i, e, rnd) if e.get('gusts') else S.frac(i * forces.PLASTIC + .3)); f = between(e['f'], rnd); up = between(e.get('climb', 0), rnd); off = between(e.get('off', 0), rnd); far = between(e.get('from', 0), rnd); grip = between(e.get('grip', 1), rnd) * rnd.uniform(.9, 1.1)
        s0 = (e.get('size', .06) if not isinstance(e.get('size'), list) else between(e['size'], rnd)) * (1 if isinstance(e.get('size'), list) else rnd.uniform(.7, 1.3)); h = 1 / 240; top = e.get('top', 1.12); m = e.get('arms')
        if m and share: k1, k2 = S.frac((i % m) * S.GOLD + .21), S.frac((i % m) * forces.PLASTIC + .4); f += share * (e['f'][0] + (e['f'][1] - e['f'][0]) * k1 - f); lo, hi = forces.pair(e.get('off', 0)); off += share * (lo + (hi - lo) * k2 - off)
        if m: own = forces.rnd_of(c['id'], e['id'], 'arm', i % m); w = 2 * math.pi * (i % m + own.uniform(-.2, .2)) / m - math.radians(e.get('pitch', 150)) * f + rnd.gauss(0, 1) * e.get('loose', .22) + turned(W, wall(sum(e['f']) / 2), b, sum(forces.pair(e.get('grip', 1))) / 2)
        else: w = 2 * math.pi * S.frac(i * S.GOLD) + rnd.uniform(-.3, .3)
        K, s, mark, v = [], b, None, [0, 0, 0]; low = e.get('low', .02); die = min(b + T, end)
        def spot(s, f, w): u = (s - b) / T; r = max(.02, wall(f) * W.now(s)[0] + off * min(1.2, .4 + .6 * W.now(s)[0]) + far * (1 - min(1, u / .45)) ** 2); P = W.point(high(f), r, w, s); P[1] = max(P[1], low, s0 * e.get('sit', 0)); return P, r
        while True:
            u = (s - b) / T; P, r = spot(s, f, w); a = min(1, u / e.get('fade_in', .18)) * (1 if end < b + T else min(1, (1 - u) / e.get('fade_out', .3)))
            if mark is None or abs(w - mark[0]) > .3 or s - mark[1] > .1 or s >= die - 1e-9: K.append((s, P, s0 * (.55 + .45 * min(1, u / .3)) * (1 + e.get('swell', 0) * u), max(0, a))); mark = (w, s)
            if s >= die - 1e-9: break
            d = min(h, die - s); w += W.rate(s + d / 2, r) * grip * d; f = min(top, f + up * d * W.now(s)[1]); s += d
        if end < b + T:                                                                    # still on the wall when it breaks
            if e.get('release') is None: K = [(x, P, q, a * max(0, min(1, (end - x) / .08))) for x, P, q, a in K]
            elif end - b > .02:
                q = dict(CARRY, **e['release']); P, r = spot(end, f, w); P2, _ = spot(end - h, f, w - W.rate(end, r) * grip * h); v = S.mul(S.sub(P, P2), 1 / h); o = W.away(P, q.get('from'), W.heart(high(f), end))
                a0 = K[-1][3]; K += [(end + x, X, z, a0 * a) for x, X, z, a in carry(q, P, v, o, lambda u: 1 - .5 * u, rnd, K[-1][2], .75, last - .04 - end)]
        if len(K) < 3 or max(k[3] for k in K) < .05: continue
        out.append(dict(id=f'{e["id"]}.{i + 1}', shape=shape, law='cyclone', path=forces.tidy([[round(clk.src(s), 4), *[round(x, 3) for x in P], round(z, 3), round(a, 2)] for s, P, z, a in K])))
    return out

def turned(W, r, t, grip):
    """How far a wall of this radius has turned since the start: keeps births of one arm on that arm."""
    w, s = 0., W.a
    while s < t: d = min(1 / 60, t - s); w += W.rate(s, r * W.now(s)[0]) * grip * d; s += d
    return w

def bolts(c, e, W, clk):
    """Lightning that crawls over the wall: appears whole, stays where it struck, the next one strikes elsewhere."""
    n, (t0, t1), out = e.get('count', 1), e['time'], []; R = forces.rnd_of(c['id'], e['id'], 'clock'); at = sorted(R.random() for _ in range(n))
    for i in range(n):
        rnd = forces.rnd_of(c['id'], e['id'], i); b = t0 + (t1 - t0) * at[i]; T = between(e.get('life', [.08, .2]), rnd); f = between(e['f'], rnd); tall, wide = between(e.get('span', [.2, .45]), rnd), math.radians(between(e.get('wrap', [40, 110]), rnd)); w = 2 * math.pi * S.frac(i * S.GOLD + .1) + rnd.uniform(-.4, .4); off = e.get('off', .05); m = max(3, round(6 * (tall / .4 + wide) / 1.6)); L = []
        for j in range(m + 1): u = j / m; g = min(1.05, f + tall * u); L.append(W.point(g, max(.05, W.wall(g) * W.now(b)[0] + between(off, rnd)) * rnd.uniform(.95, 1.08), w + wide * (u + rnd.uniform(-.5, .5) / m), b))
        for p in L: p[1] = max(p[1], .02)
        line = [L[0]]
        for a, z in zip(L, L[1:]): line += S.zigzag(a, z, rnd, .16, 2)[1:]
        P = L[m // 2]; sz = e.get('size', .03); K = [(0, .0), (.012, 1), (T * .35, 1), (T * .45, .35), (T * .55, .9), (T, 0)] if T > .1 else [(0, 0), (.012, 1), (T * .5, .9), (T, 0)]
        out.append(dict(id=f'{e["id"]}.{i + 1}', shape='bolt', law='bolt', line=[[round(max(x, .01) if j == 1 else x, 3) for j, x in enumerate(p)] for p in line], path=forces.tidy([[round(clk.src(b + s), 4), *[round(x, 3) for x in P], sz, a] for s, a in K])))
    return out

def fly(P1, s1, q, W, clk, size, key):
    """A measured piece that the whirl carries. It is at P1 at second s1. Before: lifted off the floor and swept in. After: rides on, and is thrown at the release.
    grip: how much of the wind speed it takes on. A stone lags far behind the air, a leaf hardly."""
    rnd = forces.rnd_of('swirl', key); b = q['born'] + rnd.uniform(-1, 1) * q.get('jitter', .3); S.check(b < s1 - .05, f'fly {key}: born must come before the picture'); A = W.A; x, z = P1[0] - A[0], P1[2] - A[2]; r1, w1, y1 = math.hypot(x, z), math.atan2(x, z), P1[1]; grip = q.get('grip', .5) * rnd.uniform(.85, 1.15); base = max(.02, size * .8); R1 = W.now(s1)[0]; end = W.release if W.release is not None else 1e9
    bob, f1, f2, reach = q.get('bob', .12) * rnd.uniform(.5, 1.3), rnd.uniform(.35, .7), rnd.uniform(0, 1), q.get('sweep', 1.35)
    def rad(s): u = min(1, max(0, (s - b) / (s1 - b))); k = q.get('squeeze', .5); return max(.06, r1 * (1 + (reach - 1) * (1 - u) ** 2) * (1 + k * (W.now(s)[0] / R1 - 1) if s > s1 else 1))
    def tall(s):
        if s < s1: u = max(0, (s - b) / (s1 - b)); return base + (y1 - base) * (u * u * (3 - 2 * u)) if y1 > base else y1
        return max(base, y1 * (1 + .5 * (W.now(s)[1] / W.now(s1)[1] - 1)) + bob * (math.sin(2 * math.pi * (f1 * (s - s1) + f2)) - math.sin(2 * math.pi * f2)) * min(1, (s - s1) / .3))
    def rate(s): return W.rate(s, rad(s)) * grip * min(1, max(0, (s - b) / .35))
    def spot(s, w): r = rad(s); return [A[0] + r * math.sin(w), tall(s), A[2] + r * math.cos(w)]
    def walk(s, w, to):
        h = 1 / 240 * (1 if to > s else -1); K, mw, ms = [], w, s
        while abs(to - s) > 1e-9:
            d = h if abs(to - s) > abs(h) else to - s; w += rate(s + d / 2) * d; s += d
            if abs(w - mw) > .28 or abs(s - ms) > .1 or abs(to - s) < 1e-9: K.append((s, w)); mw, ms = w, s
        return K
    last = clk.sec(clk.t[-1]); stop = min(end, last - .04); back = walk(s1, w1, b)[::-1]; on = walk(s1, w1, stop); K = [[s, *spot(s, w), size * (.6 + .4 * min(1, (s - b) / .3)), min(1, (s - b) / q.get('fade_in', .15))] for s, w in back]; K.append([1e9, *P1, size, 1]); K += [[s, *spot(s, w), size, 1] for s, w in on]
    if end < last and q.get('release') is not None:
        w = on[-1][1]; P = spot(end, w); v = S.mul([math.cos(w), 0, -math.sin(w)], rate(end) * rad(end)); o = W.away(P, q['release'].get('from'), A)
        K += [[end + s, *X, z, a] for s, X, z, a in carry(q['release'], P, v, o, lambda u: 1 - .35 * u, rnd, size, q.get('fade_out', .3), last - .04 - end)]
    i1 = round(clk.src(s1), 4); return forces.tidy([[i1 if k[0] == 1e9 else round(clk.src(k[0]), 4), *[round(v, 3) for v in k[1:4]], round(max(k[4], .002), 4), round(k[5], 2)] for k in K], i1)

def gap(e, items, W, clk):
    """Widest open side in degrees while the whirl runs. Seen from the top a whirl has to close."""
    a, b, hole = max(e['time'][0] + .5, W.a), min(e['time'][1], W.release or W.b), 0.; T = [forces.Track(it, clk) for it in items]
    for j in range(7) if b > a else ():
        w = sorted(math.atan2(p[1] - W.A[0], p[3] - W.A[2]) for t in T if (p := t.at(a + (b - a) * j / 6)) and p[5] > .08)
        if len(w) > 5: hole = max(hole, max(y - x for x, y in zip(w, w[1:] + [w[0] + 2 * math.pi])))
    return math.degrees(hole)
