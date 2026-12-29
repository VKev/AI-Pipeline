"""Forces, collisions and curves of the 3D simulation. Used by space.py when the plan says "clock": "seconds".

Real seconds are needed because gravity, drag and bounces are per second, while the source clock stretches between pictures.
  emit   particles of one emitter, integrated with drag, gravity and the floor
  fly    one measured particle: a physical path that passes exactly through its box
  (cyclone.py carries what rides a whirl, for emitters with wind and fly entries of kind swirl)
  kick   recoil of whatever is mounted on an anchor
  audit  (vectors.py checks directions first) does each declared force really behave like one? Prints OK or BAD with numbers
Curves follow references/physics.md.
"""
import math, random, zlib
import solids
import space as S

PLASTIC = .7548776662          # births must not follow the golden angle of the directions, or particles line up on a screw
KINDS = {'gather', 'fire', 'impact', 'stop', 'fall', 'spin'}
AIMS = {'toward', 'away', 'up', 'down', 'reflect', 'force'}
FLOORS = {'die', 'bounce', 'none'}

class Clock:
    """Seconds as the page shows them: the first black frame reads 1/fps."""
    def __init__(s, times, fps): s.t, s.fps = times, fps
    def sec(s, t):
        q = s.t; i = 0
        while i < len(q) - 2 and q[i + 1] < t: i += 1
        return (i + (t - q[i]) / (q[i + 1] - q[i]) + 1) / s.fps
    def src(s, v):
        q = s.t; r = v * s.fps - 1; i = min(len(q) - 2, max(0, math.floor(r))); return q[i] + (q[i + 1] - q[i]) * (r - i)

# ---- curves, u from 0 to 1
drag = lambda u, k=3.: (1 - math.exp(-k * u)) / (1 - math.exp(-k))       # thrown, then braked by air
pull = lambda u, p=2.4: u ** p                                           # attracted: slow start, fastest on arrival
blast = lambda u, k=3.: 1 - (1 - u) ** k                                 # pressure ring: most of the way at once
plume = lambda u: u ** .75                                               # hot smoke, slows as it mixes with air

def thrust(s, up=1 / 24, settle=.3, hold=0.):
    """Recoil: full kick within a frame, then a damped return. `hold` is the part that stays while the thrust lasts."""
    if s <= 0: return 0.
    if s < up: return s / up
    x = (s - up) / settle * 4; return hold + (1 - hold) * (1 + x) * math.exp(-x) if hold else (1 + x) * math.exp(-1.35 * x) * math.cos(.9 * x)

def tidy(K, keep=None):
    """Drops keys that fall on the same source time after rounding. `keep` is the time of a picture and always stays."""
    out = []
    for k in K:
        if out and k[0] - out[-1][0] < 2e-4:
            if k[0] == keep: out[-1] = k
            continue
        out.append(k)
    return out

def rnd_of(*k): return random.Random(zlib.crc32(''.join(map(str, k)).encode()))
def pair(v): return v if isinstance(v, list) else [v, v]

def aim(c, e, axis):
    a = e.get('axis')
    if a == 'up': return [0, 1, 0]
    if a: return S.norm(a)
    k = e.get('aim', 'away' if e['law'] == 'recoil' else 'toward')
    if k == 'reflect': d, n = S.mul(axis, -1), S.norm(c['surface']); return S.norm(S.sub(d, S.mul(n, 2 * S.dot(d, n))))
    return {'toward': axis, 'away': S.mul(axis, -1), 'up': [0, 1, 0], 'down': [0, -1, 0]}[k]

def cone(i, n, ax, hollow, wide, jitter):
    """Even directions between two half angles. A hollow cone leaves room for the body standing in the middle."""
    a, b, c = S.basis(ax); hi, lo = math.cos(math.radians(hollow)), math.cos(math.radians(wide)); z = hi - (hi - lo) * (i + .5) / n; w = 2 * math.pi * S.frac(i * S.GOLD) + jitter; r = math.sqrt(max(0, 1 - z * z))
    return S.add(S.mul(a, z), S.add(S.mul(b, r * math.cos(w)), S.mul(c, r * math.sin(w))))

def simulate(P, v, life, k, g, floor='die', e=.3, slip=.6, r=.02, marks=(), turn=0., about=None, walls=()):
    """Drag and gravity in small steps, against the floor and the hard things in walls. Returns [(second, position)], the second of the first landing or None."""
    n = max(48, math.ceil(life * 240)); h = life / n; P, v = list(P), list(v); out, hit, rest = [(0., list(P))], None, False; want = sorted({min(life, round(life * j / 16, 6)) for j in range(1, 17)} | {round(m, 6) for m in marks if 0 < m < life}); w = 0; free = [q.sdf(P)[0] > r for q in walls]
    for i in range(1, n + 1):
        s0, s1, P0 = h * (i - 1), h * i, list(P)
        if not rest:
            if turn: v = S.spin(v, about, turn / life * h * math.exp(-k * s0))
            f = math.exp(-k * h); q = (1 - f) / k if k > 1e-6 else h                 # exact step, so the path does not depend on h
            P = S.add(P, S.mul(v, q)); P[1] -= g * (h - q) / k if k > 1e-6 else .5 * g * h * h; v = S.mul(v, f); v[1] -= g * q
            if P[1] < r and floor != 'none' and v[1] < 0:
                hit = s1 if hit is None else hit; P[1] = r
                if floor == 'die': v = [v[0] * .2, 0, v[2] * .2]; g = 0
                elif -v[1] * e < .25: v = [v[0] * slip, 0, v[2] * slip]; g = 0; k = max(k, 14)          # too slow to jump again: slides and stops
                else: v = [v[0] * slip, -v[1] * e, v[2] * slip]
                out.append((s1, list(P)))
            for j, q in enumerate(walls):                                                    # born inside or on it: ignored until it has left
                d, nn = q.sdf(P)
                if not free[j]: free[j] = d > r + .01; continue
                if d >= r or (vn := S.dot(v, nn)) >= 0: continue
                hit = s1 if hit is None else hit; P = S.add(P, S.mul(nn, r - d)); v = S.add(S.mul(S.sub(v, S.mul(nn, vn)), q.slip), S.mul(nn, -vn * q.bounce)); out.append((s1, list(P)))
        while w < len(want) and want[w] <= s1 + 1e-9:
            u = (want[w] - s0) / h
            if want[w] > out[-1][0] + 1e-6: out.append((want[w], S.add(P0, S.mul(S.sub(P, P0), u))))
            w += 1
    return out, hit

def coat(c, e, clk, SO):
    """A layer that covers a solid from the contact outwards: frost, fire, stone, mud. Every patch appears when the front reaches it, creeps the last bit and stays.
    Births follow the covered area, so the front needs from time[0] to time[1] to close over everything within `radius` metres of surface."""
    q = next(s for s in SO if s.id == e['on']); O = e['start']; n, R, sz, grow = e.get('count', 60), e.get('radius', 2.), e.get('size', .06), e.get('grow', .45); t0, t1 = e['time']; end = clk.sec(clk.t[-1]); until = e.get('until', 1e9); rnd = rnd_of(c['id'], e['id']); X = []
    def walk(P, m=24):
        L = [q.near(S.add(O, S.mul(S.sub(P, O), j / m)))[1] for j in range(m + 1)]; l = [0.]
        for a, b in zip(L, L[1:]): l.append(l[-1] + S.size(S.sub(b, a)))
        return L, l
    def spot():
        for _ in range(4000):
            P = S.add(O, [rnd.uniform(-R, R) for _ in range(3)]); d, N, _ = q.near(P)
            if abs(d) < .15 and (q.ground or N[1] > .03) and S.size(S.sub(N, O)) < R: return N
        S.check(False, f'component {c["id"]} emitter {e["id"]}: no surface within radius')
    while len(X) < n: X.append(max((spot() for _ in range(6)), key=lambda P: min((S.size(S.sub(P, Z)) for Z in X), default=0)))       # evenly scattered, not on a grid
    out = []; row = sorted((walk(P) for P in X), key=lambda w: w[1][-1])
    for i, (L, l) in enumerate(row):
        far = l[-1]; back = min(.35, .5 * far); b = t0 + (t1 - t0) * i / max(1, n - 1); g = grow * rnd.uniform(.8, 1.2) if i < n - 1 else grow; s0 = sz * rnd.uniform(.7, 1.3); K = []
        for j in range(7):
            u = j / 6; x = far - back * (1 - drag(u)); k = next((k for k in range(len(l) - 1) if x <= l[k + 1]), len(l) - 2); w = (x - l[k]) / max(1e-9, l[k + 1] - l[k]); P = S.add(L[k], S.mul(S.sub(L[k + 1], L[k]), w)); _, N, m = q.near(P); K.append((b + g * u, S.add(N, S.mul(m, .02)), s0 * (.2 + .8 * drag(u)), min(1, 1.5 * u)))
        K += [(s, K[-1][1], s0, a) for s, a in (((until, 1), (until + .4, 0)) if until + .4 < end else ((end, 1),)) if s > K[-1][0] + .02]
        out.append(dict(id=f'{e["id"]}.{i + 1}', shape=e.get('shape', 'dot'), law='coat', set=round(b + g, 3), path=tidy([[round(clk.src(s), 4), *[round(v, 3) for v in P], round(r, 3), round(a, 2)] for s, P, r, a in K])))
    return out

def gust(i, e, rnd):
    """Births in uneven puffs, the way breath, steam and dust leave a source: gusts = how many. Big puffs carry more pieces, each puff thins out."""
    G = e['gusts']; r = rnd_of('gust', e['id'], G); w = [r.uniform(.4, 1.6) for _ in range(G)]; at = sorted(min(.9, max(0, (g + r.uniform(-.38, .38)) / G)) for g in range(G)); at[0] = 0
    g = rnd.choices(range(G), w)[0]; room = ((at[g + 1] if g + 1 < G else 1) - at[g]); return min(1, at[g] + room * min(1, rnd.expovariate(3.2)))

def wander(key, u, k):
    """Smooth sideways drift in three axes, zero at birth: the curl that keeps two wisps from taking the same way."""
    r = rnd_of('wander', *key); return [k * u * sum(a * math.sin(2 * math.pi * f * u + p) for a, f, p in ((.6, r.uniform(.35, .7), r.uniform(0, 6.3)), (.4, r.uniform(.9, 1.6), r.uniform(0, 6.3)))) for _ in range(3)]

def emit(c, e, A, B, axis, clk, SO=()):
    if e['law'] == 'coat': return coat(c, e, clk, SO)
    W = solids.walls(SO, c, e); land = next((q for q in SO if q.ground), None)
    law, n, R, core = e['law'], e.get('count', 1), e.get('radius', 1.), e.get('core', .05); t0, t1 = e['time']; lf = pair(e.get('life', [.3, .5])); turn = math.radians(e.get('turn', 0)); sz = e.get('size', .06); span = sz if isinstance(sz, list) else None; sz = sum(sz) / 2 if span else sz; wide, hollow = e.get('cone', 180), e.get('hollow', 0)
    shape = e.get('shape', {'ring': 'ring', 'ball': 'ball', 'bolt': 'bolt'}.get(law, 'dot')); ax = aim(c, e, axis); out = []; soft = e.get('fade_in', 0 if law in ('burst', 'recoil') else .15); low = lambda P: P if e.get('floor') == 'none' else [P[0], max(P[1], .02), P[2]]
    if law == 'along' and e.get('aim') == 'away': B = S.add(A, S.mul(ax, e.get('reach', 2.)))
    for i in range(n):
        rnd = rnd_of(c['id'], e['id'], i); T = lf[0] + (lf[1] - lf[0]) * rnd.random(); b = t0 + (t1 - t0) * (0 if n < 2 else (i + rnd.uniform(0, .5)) / n if shape == 'ring' else gust(i, e, rnd) if e.get('gusts') else S.frac(i * PLASTIC + .3)); d = cone(i, n, ax, hollow, wide, rnd.uniform(-.25, .25))
        far = R * rnd.uniform(.8, 1.12); s0 = rnd.uniform(*span) if span else sz * rnd.uniform(.75, 1.25); tilt = S.spin(ax, S.basis(d)[1], rnd.uniform(-.35, .35)); lane = rnd.uniform(.85, 1.1); it = dict(id=f'{e["id"]}.{i + 1}', shape=shape, law=law); K = []
        if shape == 'ring': it['n'] = [round(v, 4) for v in ax]
        fade = lambda u, a: a * (min(1, u / soft) if soft else 1)
        if law in ('burst', 'recoil'):
            k = e.get('drag', 4 if law == 'recoil' else 3) * rnd.uniform(.85, 1.15); g = e.get('gravity', 0); way = max(.02, far - core); v = S.mul(d, way * (k / T) / (1 - math.exp(-k)))
            path, hit = simulate(S.add(A, S.mul(d, core)), v, T, k / T, g, e.get('floor', 'die'), e.get('bounce', land.bounce if land else .3), e.get('slip', land.slip if land else .6), max(.02, s0 if e.get('floor') == 'bounce' else .02), turn=turn, about=tilt, walls=W)
            for s, P in path:
                u = s / T; a = fade(u, min(1, (1 - u) / .5))
                if hit is not None and e.get('floor', 'die') == 'die': a *= max(0, 1 - max(0, s - hit) / .08)
                K.append((s, P, s0 * (1 - .5 * u) if shape != 'dot' or not e.get('swell') else s0 * (1 + e['swell'] * blast(u)), a))
        elif law == 'converge':
            if A[1] + d[1] * far < .05 and d[1] < 0 and e.get('floor') != 'none': far = max(core * 1.5, (A[1] - .05) / -d[1])
            p = e.get('pull', 2.4); r = lambda u: core + (far - core) * (1 - pull(u, p)); M = 48; Q = [0.]
            for j in range(M): Q.append(Q[-1] + 1 / max(r((j + .5) / M), far * .12))                     # turns faster as it gets closer, like a skater pulling the arms in
            for j in range(17):
                u = j / 16; K.append((T * u, low(S.add(A, S.mul(S.spin(d, tilt, turn * Q[round(u * M)] / Q[-1]), r(u)))), s0 * (1 - .55 * u), fade(u, min(1, (1 - u) / e.get('fade_out', .1)))))
        elif law == 'vortex': # arms stay countable: every piece belongs to one arm, turns the same way, winds up faster near the centre
            arm, lane2 = i % e['arms'], i // e['arms']; per = max(1, math.ceil(n / e['arms'])); own = rnd_of(c['id'], e['id'], 'arm', arm); p = e.get('pull', 2.1); _, e1, e2 = S.basis(ax); trail = math.radians(e.get('trail', 30)); M = 48; Q = [0.]
            w0 = 2 * math.pi * (arm + own.uniform(-.16, .16)) / e['arms'] - trail * lane2 / per - rnd.uniform(0, .06); far = R * own.uniform(.8, 1.15) * rnd.uniform(.93, 1.04); r = lambda u: core + (far - core) * (1 - pull(u, p)); dep = e.get('depth', .45 * R) * own.uniform(.75, 1.2)
            for j in range(M): Q.append(Q[-1] + 1 / max(r((j + .5) / M), far * .18))
            for j in range(25):
                u = j / 24; x = r(u); w = w0 + turn * Q[round(u * M)] / Q[-1]; h = dep * ((x / R) ** 1.5) + .06 * R * math.sin(w * 1.7 + arm)
                K.append((T * u, low(S.add(A, S.add(S.mul(S.add(S.mul(e1, math.cos(w)), S.mul(e2, math.sin(w))), x), S.mul(ax, -h)))), s0 * (.55 + .6 * math.sin(math.pi * min(1, .15 + u)) ) * (1 - .4 * u), fade(u, min(1, (1 - u) / e.get('fade_out', .15)))))
        elif law == 'seep': # cold vapour: slides off a cold surface, spreads, sinks and creeps along the floor, torn by the air
            _, e1, e2 = S.basis([0, 1, 0]); w0 = 2 * math.pi * S.frac(i * S.GOLD) + rnd.uniform(-.3, .3); d = S.add(S.mul(e1, math.cos(w0)), S.mul(e2, math.sin(w0))); h0, h1 = pair(e.get('height', [0, .3]))[0], pair(e.get('height', [0, .3]))[-1]; h = h0 + (h1 - h0) * rnd.random(); sink, lift, curl = e.get('sink', .25) * rnd.uniform(.6, 1.4), e.get('lift', 0) * rnd.uniform(.4, 1.6), e.get('curl', .18 * R)
            for j in range(17):
                u = j / 16; g = drag(u, 2.2); z = wander((c['id'], e['id'], i), u, curl); y = A[1] + h + lift * T * plume(u) - sink * T * u * u; P = S.add([A[0], y, A[2]], S.add(S.mul(d, core + (far - core) * g), z)); P[1] = max(P[1], max(.03, .4 * s0) * (1 - .3 * u))
                K.append((T * u, P, s0 * (.45 + (1 + e.get('swell', .8)) * u ** .6 * .7), fade(u, min(1, (1 - u) / .55))))
        else:
            if law == 'bolt': it['line'] = [[round(v, 3) for v in low(p)] for p in S.zigzag(S.add(A, S.mul(d, core)), S.add(A, S.mul(d, far)), rnd)]
            w0 = 2 * math.pi * S.frac(i * S.GOLD)
            for j in range(17):
                u = j / 16; a = fade(u, min(1, (1 - u) / e.get('fade_out', .85 if law == 'bolt' else .25))); s = s0; P = list(A)
                if law == 'orbit': P = low(S.add(S.add(A, S.mul(S.spin(d, tilt, turn * u), far)), S.mul(ax, e.get('height', 0) * u)))
                elif law == 'along': L = S.sub(B, A); _, e1, e2 = S.basis(L); w = w0 + turn * u; P = low(S.add(S.add(A, S.mul(L, u)), S.mul(S.add(S.mul(e1, math.cos(w)), S.mul(e2, math.sin(w))), R * lane * math.sin(math.pi * min(1, u * 4) / 2))))
                elif law == 'rise': w = w0 + turn * u; q = far * math.sqrt(S.frac(i * .5698402910) * .9 + .1) * (1 + .6 * u); P = [A[0] + q * math.cos(w), A[1] + e.get('height', 1.5) * lane * plume(u), A[2] + q * math.sin(w)]; s = s0 * (1 + e.get('swell', .5) * u); a = fade(u, min(1, (1 - u) / .6))
                elif law == 'ring': s = core + (R - core) * blast(u); a = min(1, u / .06) * (1 - u) ** .7
                elif law == 'bolt': P = S.add(A, S.mul(d, far / 2)); s = sz
                else: s = R * (1 + .06 * math.sin(9 * u))
                K.append((T * u, P, s, a))
        it['path'] = tidy([[round(clk.src(b + s), 4), *[round(v, 3) for v in P], round(r, 3), round(a, 2)] for s, P, r, a in K]); out.append(solids.stop(it, W, clk) if W and law == 'along' else it)
    return out

def fly(P0, P1, s1, q, clk, size=.02, key=''):
    """Path of a measured particle. It is at P1 at second s1, whatever the force. P0 is the source, or the sink for a pull.
    burst: born, life, drag, gravity, floor. toss: the same without drag, for stones. pull: born, end, pull, turn."""
    r = rnd_of('fly', key); kind = q.get('kind', 'burst'); b = q['born'] + r.uniform(-1, 1) * q.get('jitter', 0); a = s1 - b; S.check(a > .01, f'fly {key}: born must come before the picture')
    if kind == 'pull':
        end = q['end'] + r.uniform(-1, 1) * q.get('jitter', 0) * .5; S.check(end > s1, f'fly {key}: end must come after the picture'); T = end - b; p = q.get('pull', 2.4); d = S.sub(P1, P0); L = S.size(d); u1 = a / T; far = L / (1 - pull(u1, p)); w = S.norm(q.get('about', [0, 1, 0])); th = math.radians(q.get('turn', 0)); K = []
        for u in sorted({j / 14 for j in range(15)} | {u1}):
            x = far * (1 - pull(u, p)); P = S.add(P0, S.mul(S.spin(S.norm(d), w, th * (pull(u, p) - pull(u1, p))), x)); P[1] = max(P[1], .02)
            K.append([1e9 if abs(u - u1) < 1e-9 else b + T * u, *(P1 if abs(u - u1) < 1e-9 else P), size * (1 if u <= u1 else 1 - .5 * (u - u1) / (1 - u1)), min(1, u / .15) if u <= u1 else min(1, (1 - u) / .12)])
    else:
        life = max(a + .06, q.get('life', a * 2) * r.uniform(.8, 1.2)); g = q.get('gravity', 9.8 if kind == 'toss' else 0); k = 0 if kind == 'toss' else q.get('drag', 3) / life
        f = (1 - math.exp(-k * a)) / k if k > 1e-6 else a; fall = g * (a - f) / k if k > 1e-6 else .5 * g * a * a; v = S.mul(S.sub(S.add(P1, [0, fall, 0]), P0), 1 / f); mode = q.get('floor', 'bounce' if kind == 'toss' else 'die')
        path, hit = simulate(P0, v, life, k, g, mode, q.get('bounce', .3), q.get('slip', .6), max(.015, size * .8) if mode == 'bounce' else .015, marks=[a]); K = []
        for s, P in path:
            here = abs(s - a) < 1e-5; u = s / life; op = min(1, s / q['fade_in'] if q.get('fade_in') else .35 + s / .03) if s < a else 1 if here else min(1, (1 - u) / (.18 if kind == 'toss' else .5 * (1 - a / life) + 1e-6))
            if hit is not None and mode == 'die' and s > a: op *= max(0, 1 - max(0, s - hit) / .08)
            K.append([1e9 if here else b + s, *(P1 if here else P), size * (.5 + .5 * s / a if s < a else 1 if kind == 'toss' else 1 - .5 * (s - a) / (life - a)), op])
    i1 = round(clk.src(s1), 4); return tidy([[i1 if k[0] == 1e9 else round(clk.src(k[0]), 4), *[round(v, 3) for v in k[1:4]], round(max(k[4], .002), 4), round(k[5], 2)] for k in K], i1)

def kick(items, c, axis, clk, shots):
    """Moves what is mounted on the anchor along the recoil. The pictures already show the result, so their moments stay exact."""
    def off(s):
        x = 0.
        for q in c['kick']:
            t, end = q['time'], q.get('until'); x += q['dist'] * thrust(s - t, settle=q.get('settle', .3), hold=q.get('hold', 0) if end is None or s < end else 0)
            if end and q.get('hold') and s >= end: z = (s - end) / q.get('settle', .3) * 4; x += q['dist'] * q['hold'] * math.exp(-z) * math.cos(1.2 * z)      # thrust gone: springs forward past rest, then settles
        return x
    fix = [(clk.sec(i), off(clk.sec(i))) for i in shots]
    def base(s):
        if s <= fix[0][0]: return fix[0][1] * max(0, 1 - (fix[0][0] - s) / .1)
        for (a, x), (b, y) in zip(fix, fix[1:]):
            if s <= b: return x * max(0, 1 - (s - a) / .1) + y * max(0, 1 - (b - s) / .1)
        return fix[-1][1]
    back = S.mul(axis, -1)
    for it in items:
        if not (it.get('src') and it['law'] in ('ball', 'ring', 'fixed') or it.get('emitter') and it['law'] == 'ball'): continue
        K = [(clk.sec(p[0]), p) for p in it['path']]; T = sorted({s for s, _ in K} | {q['time'] + j / 24 for q in c['kick'] for j in range(0, 16) if K[0][0] < q['time'] + j / 24 < K[-1][0]}); out = []
        for s in T: p = lerp(K, s); out.append([round(clk.src(s), 4), *[round(v, 3) for v in S.add(p[1:4], S.mul(back, off(s) - base(s)))], p[4], round(p[5], 2)])
        it['path'] = out

def lerp(K, s):
    for (a, p), (b, q) in zip(K, K[1:]):
        if s <= b: u = (s - a) / (b - a) if b > a else 1; return [x + (y - x) * u for x, y in zip(p, q)]
    return K[-1][1]

# ---- does the force behave like one?
class Track:
    def __init__(s, it, clk): s.it, s.K = it, [(clk.sec(p[0]), p) for p in it['path']]; s.a, s.b = s.K[0][0], s.K[-1][0]
    def at(s, t): return lerp(s.K, t) if s.a - 1e-6 <= t <= s.b + 1e-6 else None
    def vel(s, t, h=1 / 60):
        a, b = max(s.a, t - h / 2), min(s.b, t + h / 2)
        return S.mul(S.sub(lerp(s.K, b)[1:4], lerp(s.K, a)[1:4]), 1 / (b - a)) if b - a > 1e-4 else [0, 0, 0]

def curves(comps, items, clk, end):
    """Per component, 24 samples a second: how much is visible, and how fast it moves."""
    out = {}
    for c in comps:
        q = [Track(it, clk) for it in items if it['comp'] == c['id'] and len(it['path']) > 1]; A, V = [], []
        for j in range(int(end * 24) + 1):
            t = j / 24; n = w = v = 0
            for k in q:
                p = k.at(t)
                if not p or p[5] < .03: continue
                n += p[5]
                if k.it['law'] in MOVE: w += p[5]; v += p[5] * S.size(k.vel(t))
            A.append(round(n, 1)); V.append(round(v / w, 2) if w > .5 else 0)
        out[c['id']] = dict(amount=A, speed=V)
    return out
MOVE = {'burst', 'converge', 'vortex', 'orbit', 'along', 'rise', 'seep', 'recoil', 'cyclone'}

def validate(sp, comps, num):
    check, A = S.check, sp.get('anchors', {}); check(sp.get('clock') in (None, 'seconds'), 'space.clock is "seconds" or left out'); check(num(sp.get('fps', 12)) and sp.get('fps', 12) > 0, 'space.fps is a positive number'); live = sp.get('clock') == 'seconds'
    for c in sp['components']:
        w = f'component {c["id"]}'; check(live or not (c.get('fly') or c.get('kick')), f'{w}: fly and kick need "clock": "seconds"'); check(not c.get('kick') or 'toward' in c or 'axis' in c, f'{w}: kick needs a direction')
        for q in c.get('kick', []): check(num(q.get('time')) and num(q.get('dist')), f'{w}: kick needs time and dist')
        for k, q in c.get('fly', {}).items(): check(q.get('kind', 'burst') in ('burst', 'toss', 'pull', 'swirl') and num(q.get('born')) and (q.get('kind') != 'pull' or num(q.get('end'))), f'{w} fly {k}: kind burst, toss, pull or swirl, born in seconds, and end for a pull')
        for e in c.get('emitters', []) if c.get('mode') == 'remake' else []:
            v = f'{w} emitter {e["id"]}'; check(live or not (set(e) & {'gravity', 'floor', 'aim', 'hollow', 'drag', 'pull', 'swell', 'reach'} or e['law'] in ('recoil', 'coat')), f'{v}: forces need "clock": "seconds"')
            check(e.get('aim', 'away') in AIMS and e.get('floor', 'die') in FLOORS and 0 <= e.get('hollow', 0) < e.get('cone', 180), f'{v}: aim is one of {sorted(AIMS)}, floor one of {sorted(FLOORS)}, hollow smaller than cone'); check(e.get('aim') != 'reflect' or c.get('surface'), f'{v}: reflect needs surface, the normal of what was hit, on the component. With solids use aim force and a hit vector with on'); check(e['law'] != 'recoil' or 'toward' in c or 'axis' in c, f'{v}: recoil needs the direction of the shot, toward or axis')
    seen = set()
    for f in sp.get('forces', []):
        k = f.get('id'); check(live, 'space.forces needs "clock": "seconds"'); check(k and k not in seen and f.get('kind') in KINDS and f.get('at') in A, f'force {k}: needs a unique id, a kind ({", ".join(sorted(KINDS))}) and a known anchor'); seen.add(k)
        t = f.get('time'); check(isinstance(t, list) and len(t) == 2 and all(map(num, t)) if f['kind'] in ('gather', 'fall', 'spin') else num(t), f'force {k}: time is [from, to] for gather, spin and fall, one second for the others')
        for n in (*f.get('comp', []), *f.get('recoil', []), *([f['while']] if 'while' in f else [])): check(n in comps, f'force {k}: unknown component {n}')
        check(f.get('comp'), f'force {k}: comp lists the components it drives'); check(f['kind'] != 'fire' or f.get('toward') in A, f'force {k}: fire needs toward')

def audit(sp, items, A, clk):
    fr = 1 / clk.fps; T = {}
    for it in items:
        if len(it['path']) > 1: T.setdefault(it['comp'], []).append(Track(it, clk))
    of = lambda ids: [k for c in ids for k in T.get(c, [])]; seen = lambda q, t: sum(p[5] for k in q if (p := k.at(t))); mean = lambda v: sum(v) / len(v) if v else 0; out = []; shots = [f for f in sp['forces'] if f['kind'] == 'impact']
    for f in sp['forces']:
        q = of(f['comp']); P = A[f['at']]; bad, say = [], []; need = lambda ok, good, wrong: say.append(good) if ok else bad.append(wrong); mv = [k for k in q if k.it['law'] in MOVE]
        if f['kind'] == 'gather':
            a, b = f['time']; pullers = [k for k in mv if k.a < b and k.b > a and k.it['law'] in ('converge', 'vortex', 'burst')]; inn = tot = 0; early, late = [], []
            for k in pullers:
                r = [S.size(S.sub(k.at(k.a + (k.b - k.a) * j / 10)[1:4], P)) for j in range(11)]
                for x, y in zip(r, r[1:]): tot += 1; inn += y <= x + .004
                early.append((r[0] - r[3]) / 3); late.append((r[7] - r[10]) / 3)
            need(tot and inn >= .93 * tot, f'{100 * inn / max(1, tot):.0f}% of the way goes inwards', f'only {100 * inn / max(1, tot):.0f}% of the way goes inwards'); need(mean(late) > 1.4 * max(mean(early), 1e-6), f'speeds up {mean(late) / max(mean(early), 1e-6):.1f} times', 'does not speed up towards the centre')
            left = [k.it['id'] for k in pullers if (p := k.at(b + fr)) and p[5] > .1 and S.size(S.sub(p[1:4], P)) > .3]; need(len(left) <= .03 * len(pullers), 'all gathered before the release', f'{len(left)} particles are still outside at the release: ' + ', '.join(left[:4]))
            ring = [k.it['id'] for k in mv if k.it['law'] == 'orbit']; need(not ring, 'nothing runs in circles', f'{len(ring)} particles only circle and never arrive')
        elif f['kind'] == 'fire':
            t = f['time']; d = S.norm(S.sub(A[f['toward']], P)); beam = [k for k in q if k.it['law'] in ('along', 'burst')]; first = min((k.a for k in beam), default=9e9)
            if f.get('again'): born = lambda x: sum(1 for k in beam if x - fr <= k.a < x + fr); usual = mean([born(t - j * 2 * fr) for j in range(1, 6)]); need(born(t) > 1.6 * max(1, usual), f'the beam gets {born(t) / max(1, usual):.1f} times denser', 'the beam does not get stronger at the added pulse')
            else: need(abs(first - t) <= 1.05 * fr, 'the beam leaves the muzzle on the right frame', f'the beam starts at {first:.2f} s, not on the frame of the shot at {t:.2f} s')
            r = [k for k in of(f.get('recoil', [])) if k.it['law'] in MOVE]
            if f.get('recoil'):
                go = [k for k in r if t - 1.05 * fr <= k.a <= t + fr]; need(bool(go), f'{len(go)} particles jerk back on the frame of the shot', 'the recoil does not start on the frame of the shot'); V = [S.norm(k.vel(k.a + .02)) for k in r]; c = mean([S.dot(v, d) for v in V]); need(c < -.5, f'recoil runs against the beam (cos {c:.2f})', f'recoil does not run against the beam (cos {c:.2f})')
                v0, v1 = mean([S.size(k.vel(k.a + .1 * (k.b - k.a))) for k in go]), mean([S.size(k.vel(k.a + .7 * (k.b - k.a))) for k in go]); need(v0 > 2.5 * v1, f'strongest at the start, {v0:.0f} m/s down to {v1:.1f}', f'the recoil does not brake: {v0:.1f} to {v1:.1f} m/s')
        elif f['kind'] == 'impact':
            t = f['time']; new = [k for k in mv if k.it['law'] == 'burst' and t - 1.05 * fr <= k.a <= t + 1.05 * fr]; span = [sum(1 for k in mv if x <= k.a < x + 2 * fr) for x in (t + j * 2 * fr for j in range(-7, 8) if abs(j) > 1)]
            need(len(new) > 2 * max(1, mean(span)), f'{len(new)} particles are born exactly on contact', f'only {len(new)} particles on contact, no more than usual'); v0, v1 = mean([S.size(k.vel(k.a + .08 * (k.b - k.a))) for k in new]), mean([S.size(k.vel(k.a + .6 * (k.b - k.a))) for k in new]); need(v0 > 2.5 * v1, f'opens with {v0:.0f} m/s and brakes to {v1:.1f}', f'no force on contact: {v0:.1f} then {v1:.1f} m/s')
            if 'while' in f:
                w = of([f['while']]); near = [k for k in w if k.it['law'] == 'along' and k.a <= t + fr and k.b >= t - 1.6 * fr and any((p := k.at(t + j * fr / 3)) and S.size(S.sub(p[1:4], P)) < .9 for j in range(-4, 5))]; need(bool(near), 'the force reaches the target in time', f'{f["while"]} has not reached the target at {t:.2f} s')
                n0 = seen(w, t); hold = f.get('linger', 0); lo = min(seen(w, t + hold * j / 8) for j in range(9)); need(n0 > 1 and lo > .45 * n0, f'{f["while"]} is still there {hold:.1f} s after contact'.replace('.', ',') if hold else f'{f["while"]} is there on contact', f'{f["while"]} goes out too early after contact')
            if f.get('strongest'): m = {g['id']: sum(1 for k in of(g['comp']) if g['time'] - 1.05 * fr <= k.a <= g['time'] + 1.05 * fr) for g in shots}; need(m[f['id']] >= max(m.values()), 'is the hardest hit', 'weaker than another hit: ' + ', '.join(f'{a} {b}' for a, b in m.items()))
        elif f['kind'] == 'spin':
            a, b = f['time']; w = [k for k in mv if k.it['law'] in ('cyclone', 'orbit')]
            def turn(t):                                                       # degrees per second round the axis, weighted by what is visible, the share that turns the main way, and how much there is
                L = []
                for k in w:
                    p = k.at(t)
                    if not p or p[5] < .05: continue
                    x, z = p[1] - P[0], p[3] - P[2]; r = x * x + z * z; v = k.vel(t)
                    if r > .004: L.append((math.degrees((z * v[0] - x * v[2]) / r), p[5]))
                m = sum(o for _, o in L); g = sum(d * o for d, o in L) / m if m else 0; return g, sum(o for d, o in L if d * g > 0) / m if m else 0, m
            n = max(6, round((b - a) * 6)); Q = [turn(a + (b - a) * (j + .5) / n) for j in range(n)]; one = min(q[1] for q in Q); amount = [q[2] for q in Q]; need(one >= .95, f'whirls one way, at worst {100 * one:.0f}% together', f'at times only {100 * one:.0f}% go the same way'); need(min(amount) >= .6 * mean(amount), f'stays dense for all {b - a:.1f} s', f'at times only {100 * min(amount) / max(1e-6, mean(amount)):.0f}% of the particles are left')
            mid, late, after = mean([abs(q[0]) for q in Q[n // 4:n * 2 // 3]]), abs(turn(b - fr)[0]), turn(min(b + .6, clk.sec(clk.t[-1]))); say.append(f'{mid:.0f}°/s in the middle'); need(late > 1.15 * mid, f'rises to {late:.0f}°/s before the release', f'does not speed up before the release: {late:.0f}°/s'); need(abs(after[0]) * after[2] < .35 * late * amount[-1], f'0.6 s later {100 * abs(after[0]) * after[2] / max(1e-6, late * amount[-1]):.0f}% of the whirl is left', 'still whirls as before after the release')
        elif f['kind'] == 'stop':
            t = f['time']; g = [k for k in q if k.it['law'] in ('along', 'bolt') and not k.it.get('emitter', '').startswith(tuple(f.get('residue', ['\0'])))]; before = mean([seen(g, t - x * fr) for x in (3, 5, 7, 9)]); after = seen(g, t + f.get('within', .3)); need(before > 0 and after < .3 * before, 'ends cleanly', f'{100 * after / max(before, 1e-6):.0f}% is left after the end'); late = [h['id'] for h in shots if h['time'] > t]; need(not late, 'all hits are over before the end', 'hits after the end: ' + ', '.join(late))
        else:
            G = []
            for k in q:
                if k.it['id'].split('.')[0] not in f.get('match', []) and not any(S.fnmatch.fnmatchcase(k.it['id'], m) for m in f.get('match', ['*'])): continue
                y = [(s, p[2]) for s, p in k.K if f['time'][0] <= s <= f['time'][1]]
                for (a, p), (b, r), (c, s) in zip(y, y[1:], y[2:]):
                    if min(p, r, s) > .06 and b - a > .015 and c - b > .015: G.append(-2 * ((s - r) / (c - b) - (r - p) / (b - a)) / (c - a))
            G.sort(); m = G[len(G) // 2] if G else 0; want = f.get('g', 9.8); need(G and .7 * want < m < 1.3 * want, f'falls with {m:.1f} m/s²', f'falls with {m:.1f} m/s², should be about {want}')
            low = [k.it['id'] for k in q if any(p[2] < -.03 and p[5] > .1 for _, p in k.K)]; need(not low, 'does not pass the floor', f'{len(low)} particles pass the floor: {", ".join(low[:4])}')
        out.append(dict(id=f['id'], kind=f['kind'], name=f.get('name', ''), at=f['at'], time=f['time'], comp=f['comp'], bad=bad, say=say))
    return out
