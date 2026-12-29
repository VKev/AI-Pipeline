"""3D motion of vfx-3d. Pure Python, imported by room.py.

A picture gives direction on the screen and never gives depth. This module puts a camera behind the picture,
places every big component on one anchor in metres, and then either
  ref     keeps the measured screen path and gives it a believable depth, or
  remake  ignores the measured path and builds a new one from a motion law, when the picture is flat, wrong or ugly.
Everything ends as items with keys [sourceTime, x, y, z, size, opacity]. Metres, y up, floor at y = 0.
"""
import fnmatch, math, random, zlib
import cyclone, forces, pin, solids, vectors

LAWS = {'burst', 'converge', 'vortex', 'orbit', 'wrap', 'along', 'ring', 'rise', 'seep', 'ball', 'bolt', 'fixed', 'ground', 'recoil', 'coat', 'cyclone'}
BY_ROLE = {'burst': 'burst', 'debris': 'burst', 'drift': 'burst', 'ray': 'burst', 'ring': 'ring', 'smoke': 'burst', 'mass': 'ball', 'static': 'fixed'}
VOLUME = {'burst', 'converge', 'orbit', 'wrap', 'bolt', 'rise', 'recoil', 'seep'}   # laws that must fill space, not a sheet. A vortex is a dish and a cyclone a wall round an axis on purpose: both are checked on their own
GOLD = .6180339887

def check(ok, msg):
    if not ok: raise ValueError(msg)

add = lambda a, b: [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
sub = lambda a, b: [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
mul = lambda a, k: [a[0] * k, a[1] * k, a[2] * k]
dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
size = lambda a: math.sqrt(dot(a, a))
norm = lambda a: mul(a, 1 / (size(a) or 1))
frac = lambda x: x - math.floor(x)

def spin(v, k, a):
    c, s = math.cos(a), math.sin(a)
    return add(add(mul(v, c), mul(cross(k, v), s)), mul(k, dot(k, v) * (1 - c)))

def basis(axis):
    a = norm(axis); b = norm(cross(a, [1, 0, 0] if abs(a[1]) > .9 else [0, 1, 0]))
    return a, b, cross(a, b)

class Camera:
    """No roll. Horizon gives the pitch, one figure of known height gives the camera height."""
    def __init__(s, W, H, q):
        s.W, s.H = W, H
        s.F = q.get('focal_px') or H / 2 / math.tan(math.radians(q.get('vfov', 35)) / 2)
        if 'pos' in q: # one shot of a film that cuts: place, yaw (0 looks along -z, positive turns left) and pitch (positive looks down) are given
            s.pitch, y = math.radians(q['pitch']), math.radians(q.get('yaw', 0)); s.shift = [-q['pos'][0], 0, -q['pos'][2]]; s.h = q['pos'][1]; c, n = math.cos(s.pitch), math.sin(s.pitch); a, b = math.cos(y), math.sin(y)
            s.f, s.r, s.u = [-c * b, -n, -c * a], [a, 0, -b], [-n * b, c, -n * a]; return
        hz = q['horizon_y']; s.pitch = math.atan((H / 2 - hz) / s.F); s.shift = [0, 0, 0]
        if 'height_m' in q: s.h = q['height_m']
        else:
            foot, head, m = q['person']; check(foot > head and foot > hz, 'camera.person is [foot_y, head_y, metres], foot below head and below the horizon')
            s.h = m * (foot - hz) / (foot - head)
        c, n = math.cos(s.pitch), math.sin(s.pitch)
        s.f, s.r, s.u = [0, -n, -c], [1, 0, 0], [0, c, -n]
    @property
    def pos(s): return sub([0, s.h, 0], s.shift)
    def ray(s, x, y): return add(s.f, add(mul(s.r, (x - s.W / 2) / s.F), mul(s.u, (s.H / 2 - y) / s.F)))
    def at(s, x, y, d): return add(s.pos, mul(s.ray(x, y), d))
    def floor(s, x, y):
        q = s.ray(x, y); check(q[1] < -1e-6, f'pixel {x},{y} is above the horizon and cannot lie on the floor')
        return add(s.pos, mul(q, -s.pos[1] / q[1]))
    def depth(s, P): return dot(sub(P, s.pos), s.f)
    def px(s, P):
        q = sub(P, s.pos); d = max(dot(q, s.f), 1e-3)
        return [s.W / 2 + s.F * dot(q, s.r) / d, s.H / 2 - s.F * dot(q, s.u) / d]

class Shots:
    """A film that cuts: one camera per shot, all in the same metres. Without `camera.shots` there is one camera for everything."""
    def __init__(s, W, H, q):
        s.list = [(k, Camera(W, H, dict(q, **k))) for k in q.get('shots', [])]; s.one = s.list[0][1] if s.list else Camera(W, H, q)
    def by(s, id): return next((c for k, c in s.list if k['id'] == id), s.one)
    def page(s): return [dict(id=k['id'], name=k.get('name', k['id']), time=k['time'], pos=[round(v, 4) for v in c.pos], target=[round(v, 4) for v in add(c.pos, c.f)], vfov=round(2 * math.degrees(math.atan(c.H / 2 / c.F)), 3), focal_px=round(c.F, 2), pitch_deg=round(math.degrees(c.pitch), 3), height_m=round(c.h, 3), f=c.f, r=c.r, u=c.u, size=[c.W, c.H], **({'grid': k['grid']} if 'grid' in k else {})) for k, c in s.list]

def eig(C):
    """Eigenvalues of a symmetric 3x3 matrix, small to large."""
    p = C[0][1] ** 2 + C[0][2] ** 2 + C[1][2] ** 2; q = (C[0][0] + C[1][1] + C[2][2]) / 3
    if p < 1e-18: return sorted(C[i][i] for i in range(3))
    k = math.sqrt((sum((C[i][i] - q) ** 2 for i in range(3)) + 2 * p) / 6)
    B = [[(C[i][j] - (q if i == j else 0)) / k for j in range(3)] for i in range(3)]
    d = (B[0][0] * (B[1][1] * B[2][2] - B[1][2] * B[2][1]) - B[0][1] * (B[1][0] * B[2][2] - B[1][2] * B[2][0]) + B[0][2] * (B[1][0] * B[2][1] - B[1][1] * B[2][0])) / 2
    a = math.acos(min(1, max(-1, d))) / 3
    return sorted(max(0, q + 2 * k * math.cos(a + 2 * math.pi * i / 3)) for i in range(3))

def spread(pts):
    """flat: thickness against the middle side (0 is a sheet). line: middle against the longest side (0 is a line)."""
    n = len(pts); m = [sum(p[i] for p in pts) / n for i in range(3)]
    C = [[sum((p[i] - m[i]) * (p[j] - m[j]) for p in pts) / n for j in range(3)] for i in range(3)]
    a, b, c = eig(C)
    return dict(flat=math.sqrt(a / b) if b > 1e-9 else 0, line=math.sqrt(b / c) if c > 1e-9 else 0, mean=m, rms=math.sqrt(max(a + b + c, 1e-12)))

# ---- plan
def draft(data, plan):
    """First guess: one component on the burst origin, an ordinary camera. Every number here has to be reviewed."""
    W, H = data['images'][0]['w'], data['images'][0]['h']
    parted = [dict(id=g['id'], name=g['name'], anchor='HIT', axis='up', members=sorted(set(g['members'])), mode='ref', force=['F0'], why='NOT REVIEWED: ' + g.get('why', '')) for g in data.get('groups') or []]
    return dict(camera=dict(horizon_y=round(H * .4), vfov=35, person=[round(H * .8), round(H * .45), 1.75], why='NOT REVIEWED: horizon and size of the person are guesses.'),
                anchors={'HIT': dict(px=list(plan['origin']), depth=8, why='NOT REVIEWED')}, origin='HIT',
                components=parted or [dict(id='MAIN', name='Main effect', anchor='HIT', axis='up', members=['*'], mode='ref', force=['F0'], why='NOT REVIEWED: split into the big components, one per place it hangs on.')], tracks={}, clock='seconds', fps=12,
                vectors=[dict(id='F0', main=1, kind='blast', at='HIT', time=[.08, 60], strength=10, name='Main force', why='NOT REVIEWED: from where to where does the main force go, when does it peak? Write the other vectors after it.')], solids=solids.draft('HIT'), forces=[])

def owners(data, plan):
    """Component of every simulated track. Exact IDs win over patterns, earlier components win over later ones."""
    sp = plan['space']; out = {}
    for t in data['tracks']:
        k = t['id']
        for exact in (True, False):
            for c in sp['components']:
                if k in out: break
                for m in c.get('members', []):
                    if (m == k) if exact else (m != k and (fnmatch.fnmatchcase(k, m) or m == 'type:' + t['type'])): out[k] = c['id']; break
    return out

def validate(data, plan):
    sp = plan['space']; vectors.expand(sp); ids = {t['id'] for t in data['tracks']}
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    vec = lambda v: isinstance(v, list) and len(v) == 3 and all(map(num, v)) and size(v) > 1e-6
    cam = sp.get('camera', {}); check(cam.get('shots') or num(cam.get('horizon_y')) and ('person' in cam or num(cam.get('height_m'))), 'space.camera needs horizon_y and person or height_m, or shots')
    for q in cam.get('shots', []): check(q.get('id') and vec(q.get('pos')) and num(q.get('pitch')) and len(q.get('time', [])) == 2, 'space.camera.shots: every shot needs id, time [from, to], pos [x, y, z], yaw and pitch in degrees')
    known = {q['id'] for q in cam.get('shots', [])}
    for k, a in list(sp.get('anchors', {}).items()) + [(c.get('id'), c) for c in sp.get('components', [])]: check(a.get('shot') in known if known else 'shot' not in a, f'{k}: with camera.shots every anchor and component names its shot')
    A = sp.get('anchors', {}); check(A and sp.get('origin', next(iter(A))) in A, 'space.anchors is empty or space.origin is unknown')
    for k, a in A.items(): check(len(a.get('px', [])) == 2 and ('depth' in a or 'ground_y' in a), f'anchor {k}: give px and depth or ground_y')
    seen = set()
    for c in sp.get('components', []):
        k = c.get('id'); check(k and k not in seen and c.get('name') and c.get('anchor') in A, f'component {k}: needs a unique id, a name and a known anchor'); seen.add(k)
        check('toward' not in c or c['toward'] in A, f'component {k}: unknown toward')
        check(c.get('axis', 'up') == 'up' or vec(c['axis']), f'component {k}: axis is "up" or [x,y,z]')
        check(c.get('mode', 'ref') in ('ref', 'remake'), f'component {k}: mode is ref or remake')
        check(c.get('law') in LAWS | {None}, f'component {k}: law is one of {", ".join(sorted(LAWS))}')
        for m in c.get('members', []): check(m in ids or any(x in m for x in '*?[') or m.startswith('type:'), f'component {k}: unknown member {m}')
        if c.get('mode') == 'remake':
            check(c.get('emitters') and str(c.get('why', '')).strip(), f'component {k}: remake needs emitters and why, saying what the picture got wrong'); check(str(c.get('keep', '')).strip(), f'component {k}: remake needs keep: which structure of the picture survives (number of arms, direction of turn, thick and thin, gaps, reach)')
            for e in c['emitters']:
                w = f'component {k} emitter {e.get("id")}'; check(e.get('id') and e.get('law') in LAWS - {'fixed', 'ground', 'wrap'}, f'{w}: needs id and law'); check(e.get('at', c['anchor']) in A, f'{w}: at is a known anchor')
                check(e.get('shape', 'dot') in ('dot', 'ribbon', 'ring', 'ball', 'bolt'), f'{w}: shape is dot, ribbon, ring, ball or bolt')
                check(len(e.get('time', [])) == 2 and e['time'][0] <= e['time'][1] and 1 <= e.get('count', 1) <= 400 and num(e.get('radius', 1)), f'{w}: needs time [first birth, last birth], count 1..400, radius in metres')
                check(e['law'] != 'along' or 'toward' in c, f'{w}: along needs toward on the component'); check(e['law'] not in ('vortex', 'seep') or sp.get('clock') == 'seconds', f'{w}: {e["law"]} needs "clock": "seconds"'); check(e['law'] != 'vortex' or type(e.get('arms')) == int and e['arms'] >= 1, f'{w}: vortex needs arms, the number of arms counted in the picture')
    apart = {g['id'] for g in data.get('groups') or []} ^ seen
    check(not data.get('groups') or not apart, f'space.components must be the components of the Part step, same IDs. Different: {", ".join(sorted(apart))}. Wrong split: fix it in vfx-parts first')
    check(seen, 'space.components is empty'); forces.validate(sp, seen, num); vectors.validate(sp, seen, num); solids.validate(sp, seen, num); cyclone.validate(sp, num)
    for k, t in sp.get('tracks', {}).items():
        check(k in ids, f'space.tracks: unknown ID {k}'); check(t.get('law') in LAWS | {None}, f'space.tracks.{k}: unknown law')
        for p in t.get('path', []): check(len(p) == 6 and all(map(num, p)), f'space.tracks.{k}: path keys are [time,x,y,z,size,opacity]')
        check('path' not in t or str(t.get('why', '')).strip(), f'space.tracks.{k}: a hand-made path needs why')
    lost = sorted(ids - set(owners(data, plan)) - set(data.get('loose') or ()))
    check(not lost, f'space: tracks without a component: {", ".join(lost[:12])}{" …" if len(lost) > 12 else ""}')

# ---- remade motion
def sphere(i, n, axis, cone, jitter):
    """Even directions, inside a cone around the axis when cone < 180. Fibonacci lattice, slightly shaken so it does not look combed."""
    a, b, c = basis(axis); lo = math.cos(math.radians(cone)); z = 1 - (1 - lo) * (i + .5) / n; w = 2 * math.pi * frac(i * GOLD) + jitter
    s = math.sqrt(max(0, 1 - z * z)); return add(mul(a, z), add(mul(b, s * math.cos(w)), mul(c, s * math.sin(w))))

def zigzag(a, b, rnd, k=.2, depth=4):
    """Lightning between two points. The kink direction is random around the segment, so it is never flat."""
    q = [a, b]
    for _ in range(depth):
        o = [q[0]]
        for x, y in zip(q, q[1:]):
            d = sub(y, x); L = size(d); _, e1, e2 = basis(d); w = rnd.uniform(0, 2 * math.pi)
            o += [add(add(x, mul(d, rnd.uniform(.35, .65))), mul(add(mul(e1, math.cos(w)), mul(e2, math.sin(w))), L * k * rnd.uniform(.4, 1.2))), y]
        q = o; k *= .9
    return q

def emit(c, e, A, B, axis, steps=14):
    """Keys of every particle of one remade emitter. Time is source time, like the rest of the plan."""
    law, n, R, core = e['law'], e.get('count', 1), e.get('radius', 1.), e.get('core', .05); t0, t1 = e['time']; life = e.get('life', [.5, .8]); life = life if isinstance(life, list) else [life, life]
    turn, sz, cone = math.radians(e.get('turn', 0)), e.get('size', .06), e.get('cone', 180); shape = e.get('shape', {'ring': 'ring', 'ball': 'ball', 'bolt': 'bolt'}.get(law, 'dot'))
    ax = basis(e['axis'] if isinstance(e.get('axis'), list) else [0, 1, 0] if e.get('axis') == 'up' else axis)[0]; out = []
    for i in range(n):
        rnd = random.Random(zlib.crc32(f'{c["id"]}{e["id"]}{i}'.encode())); T = life[0] + (life[1] - life[0]) * rnd.random(); b = t0 + (t1 - t0) * ((frac(i * GOLD + .3)) if n > 1 else 0)
        d = sphere(i, n, ax, cone, rnd.uniform(-.25, .25)); far = R * rnd.uniform(.8, 1.12); s0 = sz * rnd.uniform(.75, 1.25); tilt = spin(ax, basis(d)[1], rnd.uniform(-.35, .35)); lane = rnd.uniform(.85, 1.1); it = dict(id=f'{e["id"]}.{i + 1}', shape=shape, law=law)
        if law == 'bolt': it['line'] = [[round(v, 3) for v in p] for p in zigzag(add(A, mul(d, core)), add(A, mul(d, far)), rnd)]
        if shape == 'ring': it['n'] = [round(v, 4) for v in ax]
        keys = []
        for j in range(steps + 1):
            u = j / steps; a = min(1, u / .15) * min(1, (1 - u) / .25); s = s0
            if law == 'converge': r = core + (far - core) * (1 - u ** 1.7); P = add(A, mul(spin(d, tilt, turn * u ** 1.3), r)); s = s0 * (1 - .55 * u)
            elif law == 'burst': k = (1 - math.exp(-3 * u)) / (1 - math.exp(-3)); r = core + (far - core) * k; P = add(A, mul(spin(d, tilt, turn * k), r)); P[1] -= e.get('drop', 0) * u * u; a = min(1, (1 - u) / .5); s = s0 * (1 - .5 * u)
            elif law == 'orbit': P = add(A, mul(spin(d, tilt, turn * u), far)); P = add(P, mul(ax, e.get('height', 0) * u))
            elif law == 'along':
                L = sub(B, A); _, e1, e2 = basis(L); w = 2 * math.pi * frac(i * GOLD) + turn * u; P = add(add(A, mul(L, u)), mul(add(mul(e1, math.cos(w)), mul(e2, math.sin(w))), R * lane * math.sin(math.pi * min(1, u * 4) / 2)))
            elif law == 'rise': _, e1, e2 = basis([0, 1, 0]); w = 2 * math.pi * frac(i * GOLD) + turn * u; P = add(A, add(mul(add(mul(e1, math.cos(w)), mul(e2, math.sin(w))), far * math.sqrt(frac(i * .7548) * .9 + .1)), [0, e.get('height', 1.5) * u ** .8, 0]))
            elif law == 'ring': P = list(A); k = 1 - (1 - u) ** 2.4; s = core + (R - core) * k; a = min(1, u / .08) * (1 - u) ** .7
            else: P = list(A); s = R * (1 + .06 * math.sin(9 * u))
            if law == 'bolt': P = add(A, mul(d, far / 2)); s = sz
            keys.append([round(b + T * u, 4), *[round(v, 3) for v in P], round(s, 3), round(a, 2)])
        it['path'] = keys; out.append(it)
    return out

# ---- measured motion with a depth
def slot(i): return 2 * frac(.5 + i * GOLD) - 1

def cot(i, side, axis, cone, f):
    """Depth per metre of screen offset. Directions stay even over the sphere, or inside the cone around the axis."""
    pool = [k / 20 * .86 for k in range(-20, 21)]
    if cone < 180:
        lim = math.cos(math.radians(cone)); ok = [z for z in pool if dot(norm(add(mul(side, math.sqrt(1 - z * z)), mul(f, z))), axis) >= lim]
        pool = ok or [max(pool, key=lambda z: dot(norm(add(mul(side, math.sqrt(1 - z * z)), mul(f, z))), axis))]
    z = pool[min(len(pool) - 1, int((slot(i) + 1) / 2 * len(pool)))]; return z / math.sqrt(1 - z * z)

def tilted(box, cam, axis):
    """Normal of the circle whose picture has the aspect of this box. A wide box leans back like a floor ring, a tall one turns sideways."""
    a = min(box[2:4]) / max(box[2:4]); t = math.acos(min(1, a)); v = mul(cam.f, -1)
    e = cam.u if box[3] < box[2] else cam.r; both = [add(mul(v, math.cos(t)), mul(e, s * math.sin(t))) for s in (1, -1)]
    return max(both, key=lambda n: abs(dot(n, axis)))

def build(data, plan, model, times):
    """Items, anchors and checks for the page. model.at gives the reviewed 2D path."""
    sp = plan['space']; W, H = data['images'][0]['w'], data['images'][0]['h']; rig = Shots(W, H, sp['camera']); cam = rig.one; A = {}
    def place(q):
        cam = rig.by(q.get('shot'))
        return cam.at(*q['px'], q['depth']) if 'depth' in q else cam.at(*q['px'], cam.depth(cam.floor(q['px'][0], q['ground_y'])))
    first = place(sp['anchors'][sp.get('origin', next(iter(sp['anchors'])))])
    if not rig.list: cam.shift = [first[0], 0, first[2]]
    for k, q in sp['anchors'].items(): A[k] = place(q)
    SO = solids.resolve(sp, A); winds = cyclone.resolve(sp, A); V = vectors.resolve(sp, A, SO, winds); own = owners(data, plan); over = sp.get('tracks', {}); comps, items = [], []; clk = forces.Clock(times, sp.get('fps', 12)) if sp.get('clock') == 'seconds' else None
    for c in sp['components']:
        cam = rig.by(c.get('shot')); P0 = A[c['anchor']]; B = A.get(c.get('toward')); axis = norm(sub(B, P0)) if B else norm(c['axis']) if isinstance(c.get('axis'), list) else [0, 1, 0]
        mode = c.get('mode', 'ref'); D = cam.depth(P0); pm = cam.F / D; o2 = cam.px(P0); mine = [t for t in data['tracks'] if own.get(t['id']) == c['id'] and model.role[t['id']] != 'ignore']; got, err, dirs = [], [], []
        for i, t in enumerate(mine):
            k = t['id']; q = over.get(k, {}); law = q.get('law') or c.get('law') or BY_ROLE[model.role[k]]
            if model.role[k] == 'ring' and not q.get('law'): law = 'ring'
            seen = [(x, r) for x in times if (r := model.at(k, x))]
            if not seen: continue
            mid = max(seen, key=lambda s: s[1][0][2] * s[1][0][3])[1][0]; ctr = lambda b: (b[0] + b[2] / 2, b[1] + b[3] / 2); off = lambda b: [(ctr(b)[0] - o2[0]) / pm, (o2[1] - ctr(b)[1]) / pm]
            w = off(mid); rr = math.hypot(*w); dirs += [(math.atan2(w[1], w[0]), law)] if rr > .05 else []
            if q.get('path'): got.append(dict(id=k, comp=c['id'], src=k, law=law, shape=q.get('shape', 'dot'), path=q['path'], remade=1, **({'n': [0, 1, 0] if q.get('normal', 'up') == 'up' else [round(v, 4) for v in norm(axis if q['normal'] == 'axis' else q['normal'])]} if q.get('shape') == 'ring' else {}))); continue
            jet = q.get('fly') or next((v for m, v in c.get('fly', {}).items() if fnmatch.fnmatchcase(k, m)), None)
            if mode == 'remake' and not q.get('law') and not jet: continue
            side = norm(add(mul(cam.r, w[0]), mul(cam.u, w[1]))) if rr > .02 else cam.r; ct = cot(i, side, axis, c.get('cone', 180), cam.f); top = max(math.hypot(*off(r[0])) for _, r in seen); R = q.get('radius') or c.get('radius') or max(top * 1.12, .1)
            if jet: # a force drives it, and it still passes through its box
                whirl = jet.get('kind') == 'swirl'; j = next(j for j, b in enumerate(t['boxes']) if b); b = t['boxes'][j]; v = off(b); P = cam.at(*ctr(b), max(D * .25, D + (slot(i) * jet.get('depth', 1.6) if whirl else ct * math.hypot(*v))))
                if P[1] < .03 and cam.ray(*ctr(b))[1] < 0: P = cam.at(*ctr(b), cam.depth(cam.floor(*ctr(b))) * .97)
                if whirl: got.append(dict(id=k, comp=c['id'], src=k, law='cyclone', shape='dot', remade=1, path=cyclone.fly(P, clk.sec(j), jet, winds[jet['wind']], clk, min(max(b[2:4]) / 2, 9) / cam.F * cam.depth(P), k))); continue
                got.append(dict(id=k, comp=c['id'], src=k, law='converge' if jet.get('kind') == 'pull' else 'burst', shape='dot', remade=1, path=forces.fly(P0, P, clk.sec(j), jet, clk, min(max(b[2:4]) / 2, 6) / cam.F * cam.depth(P), k))); continue
            it = dict(id=k, comp=c['id'], src=k, law=law, shape={'ring': 'ring', 'ball': 'ball'}.get(law, 'ribbon' if model.role[k] == 'ray' else 'dot'))
            n = None
            if law == 'ring':
                want = q.get('normal', c.get('normal', 'auto')); n = axis if want == 'axis' else [0, 1, 0] if want == 'up' else mul(cam.f, -1) if want == 'view' else norm(want) if isinstance(want, list) else tilted(mid, cam, axis); it['n'] = [round(v, 4) for v in n]
            keys = []
            for x, (b, op, _) in seen:
                cx, cy = ctr(b); v = off(b); r = math.hypot(*v); m = max(b[2:4]) / 2 / pm
                if law == 'ring': big = max(b[2:4]); P = list(P0) if math.hypot(cx - o2[0], cy - o2[1]) < .35 * big else cam.at(cx, cy, D)
                elif law == 'ground': P = cam.floor(cx, max(cy, cam.H / 2 - cam.F * math.tan(cam.pitch) + 2))
                elif law == 'along' and B: # nearest point of the pixel ray to the axis
                    d = cam.ray(cx, cy); g = sub(cam.pos, P0); a, e, h = dot(d, d), dot(d, axis), dot(g, axis); P = add(cam.pos, mul(d, max(.2, (e * h - dot(d, g)) / max(a - e * e, 1e-6))))
                else:
                    z = 0 if law == 'fixed' else slot(i) * m * .5 if law == 'ball' else (1 if slot(i) > 0 else -1) * math.sqrt(max(R * R - r * r, 0)) if law in ('wrap', 'orbit') else ct * r
                    P = cam.at(cx, cy, max(D * .25, D + z))
                    if P[1] < .02 and cam.ray(cx, cy)[1] < 0 and law != 'fixed': P = cam.floor(cx, cy)
                keys.append([round(x, 4), *[round(z, 3) for z in P], round(m if law in ('ring', 'ball') else max(b[2:4]) / 2 / cam.F * cam.depth(P), 3), round(op, 2)])
                if float(x).is_integer() and t['boxes'][int(x)]:
                    p = cam.px(P); e = math.hypot(p[0] - cx, p[1] - cy)
                    if law == 'ring': # box of the projected circle against the measured box
                        _, e1, e2 = basis(n); L = [cam.px(add(P, add(mul(e1, m * math.cos(a / 5)), mul(e2, m * math.sin(a / 5))))) for a in range(32)]; xs, ys = [p[0] for p in L], [p[1] for p in L]; e = max(abs(max(xs) - min(xs) - b[2]), abs(max(ys) - min(ys) - b[3]), e)
                    err.append((round(e, 1), k))
            it['path'] = keys; got.append(it)
        home, pins = {}, {}
        if mode == 'remake':
            for e in c['emitters']:
                v = V.get(e.get('force') or next(iter(vectors.some(c.get('force'))), None)) or {}; q0 = A[e['at']] if e.get('at') else P0; B1 = A[e['to']] if e.get('to') else A[v['to']] if v.get('to') and v['kind'] == 'push' else B; ax1 = norm(sub(B1, q0)) if B1 and B1 is not B else axis
                home[e['id']] = (q0, e['axis'] if isinstance(e.get('axis'), list) else [0, 1, 0] if e.get('axis') == 'up' else ax1)
                for it in cyclone.emit(c, e, winds[e['wind']], clk) if e.get('wind') else forces.emit(c, vectors.point(c, e, V), q0, B1, ax1, clk, SO) if clk else emit(c, e, P0, B, axis): got.append(dict(it, comp=c['id'], emitter=e['id'], remade=1))
                if e.get('like') and not e.get('wind') and e.get('pin', True):       # the law gives the way of moving and the depth, the boxes give the place and the width
                    pins[e['id']] = pin.hold([it for it in got if it.get('emitter') == e['id']], e, {t['id']: t['boxes'] for t in data['tracks']}, lambda k: data.get('kin', {}).get(k, []), cam, *home[e['id']]) if e['law'] != 'coat' else None
        if c.get('kick'): forces.kick(got, c, axis, clk, [i for i in range(len(data['images'])) if times[0] <= i <= times[-1]])
        # ---- does it hold up from another angle?
        cloud = [p[1:4] for it in got if it['law'] in VOLUME for p in it['path'] if p[5] > .05] + [p for it in got for p in it.get('line', [])]; s = spread(cloud) if len(cloud) > 3 else None; bad, hint = [], []
        sheet = s and s['flat'] < .4 and s['line'] > .2
        if sheet: bad.append(f'flat: only {s["flat"] * 100:.0f}% as thick as wide')
        far = [it['id'] for it in got if it['shape'] == 'ring' and it['path'] and not pins.get(it.get('emitter')) and size(cross(sub(it['path'][-1 if over.get(it['id'], {}).get('path') else 0][1:4], home.get(it.get('emitter'), (P0, axis))[0]), norm(home.get(it.get('emitter'), (P0, axis))[1]))) > .35 * max(p[4] for p in it['path'])] if len(got) > 1 else []
        if far: bad.append('off the centre of the anchor: ' + ', '.join(far[:6]))
        if B: # pieces of a beam: on the line in the picture, so they must be on the line in space too, not beside it at the depth of the anchor
            L = size(sub(B, P0)); a, b = cam.px(P0), cam.px(B); n = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; wrong = []
            for it in got:
                if it['law'] not in ('fixed', 'ball') or it.get('emitter') or not it['path']: continue
                p = max(it['path'], key=lambda q: q[4]); P = p[1:4]; x, y = cam.px(P); u = ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / n / n; aside = abs((x - a[0]) * (b[1] - a[1]) - (y - a[1]) * (b[0] - a[0])) / n
                t = dot(sub(P, P0), axis); away = size(sub(sub(P, P0), mul(axis, t)))
                if .15 < u < .9 and aside < .8 * p[4] * cam.F / cam.depth(P) and away > max(.4, .1 * L): wrong.append((away, it['id']))
            if len(wrong) > 1: bad.append(f'{len(wrong)} pieces lie on the path to {c["toward"]} on the picture, but up to {max(wrong)[0]:.1f} m off that path in space ({", ".join(k for _, k in wrong[:5])}): they stand at the depth of the anchor. Set tracks.ID.law to along')
        off = max((e for e in err), default=(0, ''))
        if off[0] > .12 * H: bad.append(f'{off[1]} is {off[0]:.0f} px off the reference')
        ang = sorted(a for a, l in dirs if l in VOLUME)
        if len(ang) > 3:
            gap = max(b - a for a, b in zip(ang, ang[1:] + [ang[0] + 2 * math.pi]))
            if gap > math.radians(130) and mode == 'ref': hint.append(f'the reference leaves {math.degrees(gap):.0f}° round the centre empty, consider remake')
        move = [math.hypot(*off2(b, a)) for t in mine for a, b in zip(t['boxes'], t['boxes'][1:]) if a and b and model.role[t['id']] in ('burst', 'debris', 'ray', 'smoke')]
        if move and sorted(move)[len(move) // 2] < 2 and mode == 'ref': hint.append('the reference shows hardly any movement, consider remake')
        for e in c.get('emitters', []) if mode == 'remake' else []:
            q = [it for it in got if it.get('emitter') == e['id']]
            if e['law'] == 'vortex': # seen along the axis the arms must still be countable, seen from the side the dish must not be a line
                z = [abs(dot(sub(p[1:4], P0), basis(e['axis'] if isinstance(e.get('axis'), list) else axis)[0])) for it in q for p in it['path'] if p[5] > .05]; r = max((size(sub(p[1:4], P0)) for it in q for p in it['path']), default=1)
                if z and max(z) < .18 * r: bad.append(f'{e["id"]}: the whirl is as flat as a paper plate, add depth')
            if e['law'] == 'cyclone' and len(q) >= 40 and e.get('arms', 9) > 3 and (hole := cyclone.gap(e, q, winds[e['wind']], clk)) > 175: bad.append(f'{e["id"]}: at times a gap of {hole:.0f}° round the axis, from the top it is no ring')
            if (w := even(e, q, clk)): hint.append(f'{e["id"]} is as regular as a machine: {w}')
        for k, q in pins.items():
            if q and q.get('dead'): bad.append(f'{k}: no particle is alive on the pictures that show its boxes, change time or life')
            elif q and q.get('off', 0) > .6 and next(e['law'] for e in c['emitters'] if e['id'] == k) not in ('along', 'rise'): hint.append(f'{k}: its boxes lie {q["off"]} half boxes to one side of the source. A cloud that flies to that side: tilt axis, narrow cone, or set at to the right source. Do not move the source')
            elif q and not .4 < q['grow'] < 2.5 and next(e['law'] for e in c['emitters'] if e['id'] == k) != 'along': hint.append(f'{k}: declared {q["grow"]} times off the width of its boxes, change radius')
        rows, E = [], c.get('emitters', []) if mode == 'remake' else []
        for w in {e['wind'] for e in E if e.get('layer')}: # the body in layers: they must slide over each other, and the eye must be able to follow
            b, h, rows = cyclone.strata(winds[w]); bad += b; hint += h; idle = [l['id'] for l in winds[w].q['layers'] if l['id'] not in {e.get('layer') for e in E}]
            if idle: bad.append(f'layer {", ".join(idle)} is declared in wind {w} but no emitter follows it')
        for e in E: # a wall that turns in one piece
            if e['law'] == 'cyclone' and not e.get('dish') and e.get('count', 0) >= 90 and max(map(abs, forces.pair(e.get('off', 0)))) < .12 and not winds[e['wind']].q.get('layers'): hint.append(f'{e["id"]}: the wall of {e["wind"]} turns at one speed like a painted cone. Give the wind layers: slow base, large strands in between, thin fast threads')
        comps.append(dict(id=c['id'], pins={k: q for k, q in pins.items() if q}, name=c['name'], **({'shot': c['shot']} if c.get('shot') else {}), mode=mode, strata=rows, keep=c.get('keep', ''), anchor=c['anchor'], at=[round(v, 3) for v in P0], axis=[round(v, 4) for v in axis], toward=c.get('toward'), why=c.get('why', ''), emitters=c.get('emitters', []) if mode == 'remake' else [],
                          members=[t['id'] for t in data['tracks'] if own.get(t['id']) == c['id']], count=len(got), replaced=len(mine) if mode == 'remake' else 0, flat=round(s['flat'], 2) if s else None, radius=round(s['rms'], 2) if s else None, err=off[0], bad=bad, hint=hint))
        items += got
    cam = rig.one; hard, meets = solids.audit(sp, SO, V, A, items); look = add(cam.pos, mul(cam.f, 10)); more = dict(clock=[[i, round(max(0, clk.sec(i)), 4) + 0.] for i in ([-1] if times[0] < 0 else []) + [t for t in times if t == int(t)] + ([times[-1]] if times[-1] > len(data['images']) - 1 else [])], fps=clk.fps, end=round(len(times) / clk.fps, 3), vectors=vectors.audit(sp, V, comps, items, clk, rig, forces.Track), forces=forces.audit(sp, items, A, clk) if sp.get('forces') else [], curves=forces.curves(comps, items, clk, len(times) / clk.fps)) if clk else {}
    return dict(camera=dict(pos=[round(v, 4) for v in cam.pos], target=[round(v, 4) for v in look], vfov=round(2 * math.degrees(math.atan(H / 2 / cam.F)), 3), focal_px=round(cam.F, 2), pitch_deg=round(math.degrees(cam.pitch), 3), height_m=round(cam.h, 3), f=cam.f, r=cam.r, u=cam.u, size=[W, H], why=sp['camera'].get('why', ''), **({'shots': rig.page()} if rig.list else {})),
                anchors={k: [round(v, 3) for v in p] for k, p in A.items()}, components=comps, items=items, solids=hard, contacts=meets, **more)

def even(e, q, clk=None):
    """What makes a crowd read as one flat stamp: births on a metronome, one life, one speed, one size. Returns the reasons, or ''."""
    if len(q) < 6 or e['law'] in ('coat', 'ring', 'ball', 'bolt', 'fixed') or e.get('even'): return ''
    T = [[clk.sec(p[0]) if clk else p[0] for p in it['path']] for it in q]
    cv = lambda v: (lambda m: math.sqrt(sum((x - m) ** 2 for x in v) / len(v)) / m if m > 1e-9 else 0)(sum(v) / len(v)); born = sorted(t[0] for t in T); gap = [b - a for a, b in zip(born, born[1:])]
    way = [sum(size(sub(b[1:4], a[1:4])) for a, b in zip(it['path'], it['path'][1:])) / max(1e-6, t[-1] - t[0]) for it, t in zip(q, T)]; soft = e.get('kind') in ('plume', 'haze') or e['law'] in ('rise', 'seep'); lim = (.6, .22, .22, .22) if soft else (.35, .08, .1, .1)
    got = (cv(gap), cv([t[-1] - t[0] for t in T]), cv(way), cv([max(p[4] for p in it['path']) for it in q])); say = ('birth rhythm', 'life', 'speed', 'size')
    return ', '.join(f'{n} differs by only {100 * g:.0f}%' for n, g, l in zip(say, got, lim) if g < l and (l != lim[0] or born[-1] - born[0] > .2))

def off2(b, a): return b[0] + b[2] / 2 - a[0] - a[2] / 2, b[1] + b[3] / 2 - a[1] - a[3] / 2
