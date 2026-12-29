"""Forces on the picture, and nothing behind it. Imported by motion.py.

Everything here is in pixels of the picture and in picture numbers from 1. Angles: 0 right, 90 up, 180 left, 270 down.
No metres, no camera, no depth: vfx-3d puts these forces into space.

What the plan says             what is measured against it
  points   named spots          they lie inside the picture
  forces   who pushes whom      the parts that follow a force really go that way
  bodies   what stops a force   a push that lands on something is answered
  laws     what each part does  boxes and pixels of that part, and what vfx-parts found out about its texture
"""
import math, statistics

KINDS = {   # code: (word, what it looks like on the picture, needs)
    'push':   ('đẩy thẳng', 'từ một điểm tới một điểm: beam, đạn, nhát chém, cú đâm'),
    'pull':   ('hút vào', 'từ mọi phía chụm về một điểm: tụ lực, hố đen'),
    'blast':  ('bung ra', 'từ một điểm ra mọi phía: nổ, chớp nòng'),
    'react':  ('giật ngược', 'ngược chiều lực `of`, ngay tại nguồn: phản lực của phát bắn'),
    'hit':    ('dội lại', 'chỗ lực `of` đập vào vật `on`, vật chất văng ngược hoặc văng sang bên'),
    'spread': ('loang theo mặt', 'chạy dọc mặt vật `on` ra khỏi chỗ chạm: sóng sàn, bụi vòng, băng lan'),
    'weight': ('kéo xuống', 'trọng lực lên mảnh nặng: đường bay cong xuống'),
    'lift':   ('bốc lên', 'hơi nóng, khói, tàn'),
    'swirl':  ('xoáy quanh', 'quay quanh một điểm hoặc một trục'),
}
DOES = {    # what a part does. The first three are done by the quad, the next four by the texture or the shader
    'move':   'cả tấm dời chỗ', 'grow': 'to lên hoặc thu lại', 'turn': 'cả hình xoay',
    'scroll': 'đường bao đứng yên, vân chạy bên trong', 'sweep': 'lộ dần từ đầu này sang đầu kia', 'erode': 'thủng, rách, mờ dần tại chỗ', 'flash': 'hiện rồi tắt trong một hai ảnh',
    'fly':    'mỗi hạt một đường', 'follow': 'bám theo vật đang chạy', 'still': 'đứng yên',
}
BODY = {'floor': 'sàn', 'wall': 'tường', 'person': 'người, thân bị trúng hoặc người ra đòn', 'weapon': 'vũ khí, nòng, gậy', 'block': 'khối, đá, hòm', 'shield': 'khiên, cầu chắn'}
MATTER, HOLD = ('hard', 'brittle', 'soft'), ('fixed', 'heavy', 'held', 'loose')
GIVES = ('recoil', 'splash', 'spread', 'bounce', 'knock', 'stop', 'crack')
RAW = 'NOT REVIEWED'

text = lambda v: isinstance(v, str) and bool(v.strip())
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
some = lambda v: v if isinstance(v, list) else [v] if v else []
mid = lambda b: (b[0] + b[2] / 2, b[1] + b[3] / 2)
deg = lambda x, y: math.degrees(math.atan2(-y, x)) % 360          # y of a picture points down
apart = lambda a, b: abs((a - b + 180) % 360 - 180)
ARROW = '→↗↑↖←↙↓↘'
say_way = lambda d: f'{ARROW[round(d / 45) % 8]} {d:.0f}°'
vi = lambda v, n=1: f'{v:.{n}f}'.rstrip('0').rstrip('.') if n else f'{v:.0f}'


def mean_way(V):
    """Common direction of many steps, and how much they agree (1 all the same, 0 every way)."""
    L = [math.hypot(*v) for v in V]
    if not sum(L): return None, 0.
    x, y = sum(v[0] for v in V), sum(v[1] for v in V)
    return deg(x, y), math.hypot(x, y) / sum(L)


# ---- one part
def measure(p, boxes, n, shift=None, crowd=()):
    """What the boxes of one part do between the pictures. p is a part of the Part step."""
    slide = lambda b, i: [b[0] - shift[i][0], b[1] - shift[i][1], *b[2:4]] if shift else list(b[:4])
    u = [b and slide(b, i) for i, b in enumerate(p.get('union') or [None] * n)]; on = [i for i, b in enumerate(u) if b]; got = dict(seen=[on[0] + 1, on[-1] + 1] if on else None, pictures=len(on))
    if not on: return got
    pairs = [(i, j) for i, j in zip(on, on[1:]) if j == i + 1]; side = lambda b: math.sqrt(b[2] * b[3]); big = max(on, key=lambda i: u[i][2] * u[i][3]); S = side(u[big])
    if pairs:
        V = [(mid(u[j])[0] - mid(u[i])[0], mid(u[j])[1] - mid(u[i])[1]) for i, j in pairs]; way, keep = mean_way(V); total = math.hypot(sum(v[0] for v in V), sum(v[1] for v in V))
        got.update(way=way and round(way), keep=round(keep, 2), px=round(statistics.median(math.hypot(*v) for v in V), 1), total=round(total / S, 2), grow=round(side(u[big]) / side(u[on[0]]), 2), shrink=round(side(u[on[-1]]) / S, 2))
        a, b = u[on[0]], u[big]; edge = dict(l=a[0] - b[0], r=b[0] + b[2] - a[0] - a[2], t=a[1] - b[1], b=b[1] + b[3] - a[1] - a[3])   # how far each side went from birth to peak
        for go, back, long, w in (('r', 'l', b[2], 0), ('l', 'r', b[2], 180), ('t', 'b', b[3], 90), ('b', 't', b[3], 270)):       # one end advances and the other stays: the shape is uncovered, not blown up
            if edge[go] > .35 * long and abs(edge[back]) < .12 * long and edge[go] > (got.get('swept') or [0])[0]: got['swept'], got['sweep'] = [edge[go]], w
        got.pop('swept', None)
    # single marks, where the same ID is seen twice
    M = {}
    for k, fr in p['members']:
        if k in crowd: continue                                               # one box round many marks: its centre jumps with whoever is lit
        fr = set(fr)
        for i in range(n - 1):
            if i in fr and i + 1 in fr and boxes[k][i] and boxes[k][i + 1]: a, b = mid(slide(boxes[k][i], i)), mid(slide(boxes[k][i + 1], i + 1)); M.setdefault(k, []).append((i, a, (b[0] - a[0], b[1] - a[1])))
    def rocks(q):
        """A disc that flickers on the spot: many steps, no way made."""
        L = sum(math.hypot(*v) for *_, v in q); return len(q) >= 5 and L > 0 and math.hypot(sum(v[0] for *_, v in q), sum(v[1] for *_, v in q)) < .3 * L
    M = {k: q for k, q in M.items() if not rocks(q)}
    go = [(k, i, a, v) for k, q in M.items() for i, a, v in q if math.hypot(*v) >= 1.5]
    if len(M) > 1 and len(go) >= 3:
        w, same = mean_way([v for *_, v in go]); got.update(marks=len(M), steps=len(go), mark_way=w and round(w), mark_same=round(same, 2), mark_px=round(statistics.median(math.hypot(*v) for *_, v in go), 1)); got['go'] = go
        bend = [(q[t + 1][2][0] - q[t][2][0], q[t + 1][2][1] - q[t][2][1]) for q in M.values() for t in range(len(q) - 1) if q[t + 1][0] == q[t][0] + 1]
        if len(bend) >= 3:                                                    # pull = change of speed that is left once drag is taken out: a spark that brakes on its way up is not falling
            now = [q[t][2] for q in M.values() for t in range(len(q) - 1) if q[t + 1][0] == q[t][0] + 1]; mean = lambda s: sum(s) / len(s); mv, ma = [mean([v[c] for v in now]) for c in (0, 1)], [mean([v[c] for v in bend]) for c in (0, 1)]
            var = sum((v[c] - mv[c]) ** 2 for v in now for c in (0, 1)); cov = sum((v[c] - mv[c]) * (w[c] - ma[c]) for v, w in zip(now, bend) for c in (0, 1)); k = min(.9, max(0., -cov / var)) if var > 1 else 0.
            pull = [w[1] + k * v[1] for v, w in zip(now, bend)]; mid_ = statistics.median(pull); noise = 1.86 * statistics.median(abs(x - mid_) for x in pull) / math.sqrt(len(pull)); got['fall'] = round(mid_, 2) if abs(mid_) > 2 * noise else 0.
            got['brake'] = round(statistics.median(math.hypot(*q[t + 1][2]) / max(1, math.hypot(*q[t][2])) for q in M.values() for t in range(len(q) - 1) if q[t + 1][0] == q[t][0] + 1), 2)
    one = p.get('one') or {}; px = one.get('pixels') or {}; got['one'] = one.get('v')
    if px.get('v') == 'slide' and one.get('v') == 'slide': got['scroll'] = round(deg(*px['way']))
    if px.get('v') == 'card' and abs(px.get('turn') or 0) > 1.5: got['turn'] = round(-px['turn'], 1)                       # per picture, positive turns left
    return got


def guess(p, g):
    """First reading of what a part does. Only a draft."""
    if not g['seen']: return ['still']
    if 'scroll' in g: return ['scroll']
    if p.get('carrier') in ('grains', 'solid') and len(p['members']) > 3 or g.get('one') == 'grains': return ['fly']
    if g['pictures'] <= 2: return ['flash']
    out = ['sweep'] if 'sweep' in g else []
    if g.get('total', 0) > .3 and g.get('keep', 0) > .6 and not out: out.append('move')
    if 'turn' in g: out.append('turn')
    if g.get('grow', 1) > 1.25 and 'sweep' not in out: out.append('grow')
    return out[:3] or ['erode' if g['pictures'] > 3 else 'still']


def flows(g, does):
    """Direction in which this part shows its force, in degrees, with its weight, or None when it shows none."""
    if 'scroll' in does and 'scroll' in g: return g['scroll'], 1.
    if 'sweep' in does and 'sweep' in g: return g['sweep'], 1.
    if 'move' in does and g.get('way') is not None and g.get('keep', 0) > .5 and g.get('total', 0) > .15: return g['way'], g['keep']
    if 'fly' in does and g.get('mark_same', 0) > .55: return g['mark_way'], g['mark_same']
    return None


def around(g, at):
    """Marks against a centre: radial 1 all outward, -1 all inward. turning 1 all counter clockwise."""
    R, T = [], []
    for *_, a, v in g.get('go') or []:
        r = (a[0] - at[0], a[1] - at[1]); d, s = math.hypot(*r), math.hypot(*v)
        if d > 4: R.append((r[0] * v[0] + r[1] * v[1]) / d / s); T.append((r[1] * v[0] - r[0] * v[1]) / d / s)
    return (sum(R) / len(R), sum(T) / len(T), len(R)) if len(R) >= 3 else None


# ---- plan
many = lambda data: {t['id'] for t in data['tracks'] if (t.get('count') or 1) > 1}


def draft(data, plan, parts, shift=None):
    boxes, n = {t['id']: t['boxes'] for t in data['tracks']}, len(data['files']); laws = {}
    for p in parts: g = measure(p, boxes, n, shift, many(data)); laws[p['id']] = dict(does=guess(p, g), force='F0', why=f'{RAW}: guessed from the boxes.')
    return dict(points={'TAM': [round(v) for v in plan['origin']]}, forces=[dict(id='F0', main=1, kind='blast', name='Main force', at='TAM', time=[1, n], peak=1, strength=10, parts=[p['id'] for p in parts], why=f'{RAW}: from where to where does the main force go, on which picture does it peak? Write the other forces after it.')],
                bodies=[dict(id='SAN', name='Floor', what='floor', at='TAM', matter='hard', hold='fixed', gives=['stop'], why=f'{RAW}: add the attacker, the weapon, the body that is hit, walls, shields. Delete this when there is no floor.')], laws=laws)


def validate(data, plan, parts, check):
    """Structure only. What contradicts the picture is reported by audit."""
    P, n, ids = plan.get('points') or {}, len(data['files']), {p['id'] for p in parts}; w0, h0 = data['images'][0]['w'], data['images'][0]['h']
    check(P and all(isinstance(v, list) and len(v) == 2 and all(map(num, v)) for v in P.values()), 'points names the spots on the picture: {"TAY": [x, y], "DICH": [x, y]}, pixels')
    check(all(-w0 <= v[0] <= 2 * w0 and -h0 <= v[1] <= 2 * h0 for v in P.values()), 'a point lies far outside the picture')
    B = {}
    for q in plan.get('bodies') or []:
        k = q.get('id'); check(text(k) and k not in B and text(q.get('name')) and text(q.get('why')) and q.get('what') in BODY, f'body {k}: needs a unique id, a name, why, and what ({", ".join(BODY)})'); B[k] = q
        check(q.get('at') in P and q.get('matter') in MATTER and q.get('hold') in HOLD, f'body {k}: at is a named point, matter one of {", ".join(MATTER)}, hold one of {", ".join(HOLD)}')
        check(isinstance(q.get('gives'), list) and all(g in GIVES for g in q['gives']), f'body {k}: gives is a list of {", ".join(GIVES)}'); b = q.get('box'); check(b is None or isinstance(b, list) and len(b) == 4 and all(map(num, b)) and min(b[2:]) > 0, f'body {k}: box is [left, top, width, height]')
        for f in ('from', 'to'): check(f not in q or q[f] in P, f'body {k}: {f} is a named point')
    F = {}
    for v in plan.get('forces') or []:
        k = v.get('id'); w = f'force {k}'; check(text(k) and k not in F and v.get('kind') in KINDS and text(v.get('name')) and text(v.get('why')), f'{w}: needs a unique id, a name, why, and a kind ({", ".join(KINDS)})')
        check(num(v.get('strength')) and 0 < v['strength'] <= 10, f'{w}: strength is 0..10, the main force is 10'); of = v.get('of'); check(of is None or of in F, f'{w}: of names a force written above it'); check(v.get('on') is None or v['on'] in B, f'{w}: on names a body')
        check(v['kind'] not in ('react', 'hit', 'spread') or of, f'{w}: {v["kind"]} answers another force, name it in of'); check(v['kind'] != 'react' or F[of]['kind'] == 'push', f'{w}: react is the kick of a push. Matter thrown back by a blast is part of the blast'); check(v['kind'] != 'hit' or F[of]['kind'] in ('push', 'blast'), f'{w}: hit answers a push or a blast'); check(v['kind'] not in ('hit', 'spread') or v.get('on'), f'{w}: {v["kind"]} comes off a body, name it in on')
        check(v.get('at') in P or v['kind'] in ('react', 'hit', 'spread') and v.get('at') is None, f'{w}: at is a named point'); check(v['kind'] != 'push' or v.get('to') in P and v['to'] != v['at'], f'{w}: a push needs to, another named point')
        t = v.get('time'); check(isinstance(t, list) and len(t) == 2 and all(map(num, t)) and t[0] <= t[1], f'{w}: time is [first, last] picture, counted from 1'); check(v.get('peak') is None or num(v['peak']), f'{w}: peak is a picture number'); F[k] = v
    main = [v for v in F.values() if v.get('main')]; check(len(main) == 1 and main[0] is next(iter(F.values())) and main[0]['strength'] == max(v['strength'] for v in F.values()), 'forces: exactly one main force, written first, and nothing is stronger than it')
    L = plan.get('laws') or {}; check(set(L) == ids, f'laws has one entry per part of the Part step. Different: {", ".join(sorted(set(L) ^ ids)[:12])}')
    for k, q in L.items():
        check(set(some(q.get('does'))) <= set(DOES) and 1 <= len(some(q.get('does'))) <= 4, f'law {k}: does is one to four of {", ".join(DOES)}'); check(q.get('force') in F or q.get('force') == 'none', f'law {k}: force is the id of a force, or "none"'); check(text(q.get('why')), f'law {k}: needs why'); check('with' not in q or q['with'] in ids, f'law {k}: with names the part it rides on')


def spot(v, F, P):
    """Where a force acts. An answer acts where the force it answers starts (react) or lands (hit, spread)."""
    if v.get('at'): return P[v['at']]
    q = F[v['of']]; return spot(q, F, P) if v['kind'] == 'react' else P[q['to']] if q.get('to') else spot(q, F, P)


def aim(v, F, P):
    """Direction on the picture, or None for forces without one."""
    k = v['kind']
    if num(v.get('dir')): return v['dir'] % 360
    if k == 'push': a, b = P[v['at']], P[v['to']]; return deg(b[0] - a[0], b[1] - a[1])
    if k in ('weight', 'lift'): return 270. if k == 'weight' else 90.
    if k in ('react', 'hit'): d = aim(F[v['of']], F, P); return None if d is None else (d + 180) % 360
    return None


def audit(data, plan, parts, shift=None):
    boxes, n = {t['id']: t['boxes'] for t in data['tracks']}, len(data['files']); P, F, L = plan['points'], {v['id']: v for v in plan['forces']}, plan['laws']; B = {q['id']: q for q in plan.get('bodies') or []}
    M, laws = {p['id']: measure(p, boxes, n, shift, many(data)) for p in parts}, []
    for p in parts:
        k, q, g = p['id'], L[p['id']], M[p['id']]; does = some(q['does']); bad, say = [], []; ok = text(q.get('against')); wrong = (lambda s: say.append(s + ' (explained)')) if ok else bad.append
        if RAW in q['why']: bad.append('law is still a draft of the machine, nobody reviewed it')
        if g['seen']:
            if g.get('one') == 'slide' and 'scroll' not in does: wrong('the texture slides inside a still outline, but does has no scroll')
            if 'scroll' in does and g.get('one') in ('card', 'grains'): wrong(f"does says scroll, the Part step measured {'one card that moves as a whole' if g['one'] == 'card' else 'separate pieces with their own paths'}")
            if 'move' in does and g['pictures'] > 2 and (g.get('total', 0) < .1): wrong(f"does says move, but the centre shifts by only {vi(100 * g.get('total', 0), 0)}% of its size")
            if 'still' in does and len(does) == 1 and g['pictures'] > 2 and (g.get('total', 0) > .5 or g.get('grow', 1) > 1.8): wrong(f"does says still, but the box shifts by {vi(100 * g.get('total', 0), 0)}% of its size and grows {vi(g.get('grow', 1))} times")
            if 'fly' in does and p.get('carrier') in ('card', 'sheet'): wrong('does says fly, but the Part step says this is one card or one mesh. Marks on one card do not fly by themselves')
            if 'flash' in does and g['pictures'] > 6: wrong(f"does says flash, but it is seen in {g['pictures']} pictures")
        elif q['force'] == 'none': say.append('not seen on the picture, inferred')
        w = flows(g, does); laws.append(dict(id=k, name=p['name'], does=does, force=q['force'], why=q['why'], way=q.get('way', w[0] if w else None), measured={a: b for a, b in g.items() if a != 'go'}, bad=bad, say=say, **{a: q[a] for a in ('with', 'against', 'curve') if a in q}))
    out = []
    for k, v in F.items():
        at, want = spot(v, F, P), aim(v, F, P); mine = [q for q in laws if q['force'] == k]; bad, say, ways, ring = [], [], [], []; ok = text(v.get('against')); wrong = (lambda s: say.append(s + ' (explained)')) if ok else bad.append
        if RAW in v['why']: bad.append('this force is still a draft of the machine, nobody reviewed it')
        if not mine and not text(v.get('unseen')): bad.append('no part answers to this force. Attach one, or write unseen: why it exists although the reference does not show it')
        for q in mine:
            g = M[q['id']]; f = flows(g, q['does'])
            if f and want is not None: ways.append((apart(f[0], want), f[1], q['id'], f[0]))
            if (r := around(g, at)): ring.append((*r, q['id'], g))
            born = g['seen'] and g['seen'][0]
            if born and not v['time'][0] - 1.01 <= born <= v['time'][1] + 1.01: wrong(f"{q['id']} appears in picture {born}, while the force does not act ({vi(v['time'][0])}–{vi(v['time'][1])})")
        lim = {'push': 35, 'lift': 45, 'weight': 60, 'react': 60, 'hit': 100}.get(v['kind'], 40)
        if ways:
            off = [w for w in ways if w[0] > lim]; good = [w for w in ways if w[0] <= lim]
            if good: say.append(f"{len(good)} parts go the right way, {vi(statistics.median(w[0] for w in good), 0)}° off the arrow")
            for w in off: wrong(f'{w[2]} measured {say_way(w[3])}, {vi(w[0], 0)}° off the force ({say_way(want)})')
        if ring and v['kind'] in ('pull', 'blast', 'spread', 'swirl', 'hit'):
            m = sum(r[2] for r in ring); R, T = (sum(r[i] * r[2] for r in ring) / m for i in (0, 1)); who = ', '.join(r[3] for r in ring)
            if v['kind'] == 'swirl': (say.append if abs(T) > .3 else wrong)(f"{who}: turns round the centre {vi(abs(T), 2)}/1, {'counterclockwise' if T > 0 else 'clockwise'}")
            else: (say.append if (R < -.3 if v['kind'] == 'pull' else R > (.2 if v['kind'] == 'hit' else .3)) else wrong)(f"{who}: goes {'in' if R < 0 else 'out'} {vi(abs(R), 2)}/1 from the centre of the force")
        if v['kind'] == 'weight':
            fall = [r['measured']['fall'] for r in mine if 'fall' in r['measured']]
            if fall: (say.append if statistics.median(fall) > .1 else wrong)(f'the path bends down by {vi(statistics.median(fall), 2)} px per picture²' if statistics.median(fall) > .1 else 'the path does not bend down')
        if mine and not ways and not ring: say.append('too few boxes to measure a direction, read it by eye')
        if not all(1 <= t <= n for t in v['time']) and not text(v.get('unseen')): bad.append(f'time leaves the {n} pictures, write unseen: the pictures do not show when')
        # who answers this force
        if v['kind'] == 'push' or v['kind'] == 'blast' and v.get('main'):
            back = [q for q in F.values() if q.get('of') == k]
            if v['kind'] == 'push' and not any(q['kind'] in ('hit', 'spread') for q in back) and not text(v.get('lands')): bad.append('the push arrives and nothing answers (hit, spread). What does it hit? If nothing, write lands')
            if v['kind'] == 'push' and not any(q['kind'] == 'react' for q in back) and not text(v.get('noreact')): bad.append('what fires is not pushed back (react). If the reference shows none, write noreact')
        out.append(dict(id=k, name=v['name'], kind=v['kind'], word=KINDS[v['kind']][0], main=bool(v.get('main')), of=v.get('of'), on=v.get('on'), at=at, spot=v.get('at'), to=P[v['to']] if v.get('to') else None, toward=v.get('to'), dir=want, time=v['time'], peak=v.get('peak'), strength=v['strength'], why=v['why'], parts=[q['id'] for q in mine], bad=bad, say=say, reach=v.get('reach'), **{a: v[a] for a in ('unseen', 'lands', 'noreact', 'against') if a in v}))
    hard = []
    for k, q in B.items():
        on = [v for v in F.values() if v.get('on') == k]; bad = [f"{RAW.lower()}"] if RAW in q['why'] else []
        for give, kind in (('recoil', 'react'), ('splash', 'hit'), ('spread', 'spread')):
            if give in q['gives'] and not any(v['kind'] == kind for v in on): bad.append(f'gives says {give}, but no force {kind} has it as on: {k}')
        hard.append(dict(q, px=P[q['at']], word=BODY[q['what']], bad=bad, answers=[v['id'] for v in on]))
    if not B and not text(plan.get('nobody')): out[0]['bad'].append('no solid is named (floor, person, weapon, target). If there really is none, write nobody')
    return dict(points=P, forces=out, bodies=hard, laws=laws, fps=plan.get('fps'), camera=plan.get('camera', ''))


def selftest():
    """Known answers: a beam that is uncovered to the right, sparks from a centre, a fall, a slide."""
    n, box = 6, lambda x, y, r=5: [round(x - r), round(y - r), 2 * r, 2 * r]
    beam = [[100, 90, 60 + 80 * i, 20] for i in range(n)]; ang = [2 * math.pi * i / 9 for i in range(9)]
    out = {f'S{i}': [box(300 + (20 + 18 * j) * math.cos(a), 200 + (20 + 18 * j) * math.sin(a)) for j in range(n)] for i, a in enumerate(ang)}
    drop = {f'R{i}': [box(200 + 20 * i + 6 * j, 100 - 14 * j + 5 * j * j) for j in range(n)] for i in range(5)}
    hull = lambda q: [[min(b[j][0] for b in q), min(b[j][1] for b in q), max(b[j][0] + b[j][2] for b in q) - min(b[j][0] for b in q), max(b[j][1] + b[j][3] for b in q) - min(b[j][1] for b in q)] for j in range(n)]
    B = {'B': beam, **out, **drop}; every = list(range(n)); P = lambda i, u, ids, **k: dict(id=i, name=i, union=u, members=[[m, every] for m in ids], **k)
    parts = [P('BEAM', beam, ['B'], carrier='sheet'), P('SPARK', hull(out.values()), out, carrier='grains', one=dict(v='grains')), P('ROCK', hull(drop.values()), drop, carrier='grains', one=dict(v='grains')), P('SLASH', [[50, 50, 200, 60]] * n, ['B'], carrier='sheet', one=dict(v='slide', pixels=dict(v='slide', way=[-1, 0])))]
    data = dict(tracks=[dict(id=k, boxes=v) for k, v in B.items()], files=['x'] * n, images=[dict(w=800, h=400)] * n); f = lambda **k: dict(dict(name='x', why='x', strength=5, time=[1, n]), **k)
    plan = dict(points=dict(A=[100, 100], B=[600, 100], C=[300, 200], D=[230, 100]), bodies=[dict(id='W', name='x', why='x', what='wall', at='B', matter='hard', hold='fixed', gives=['splash'])],
                forces=[f(id='F0', main=1, kind='push', at='A', to='B', strength=10, noreact='x'), f(id='F1', kind='hit', of='F0', on='W', unseen='x'), f(id='F2', kind='blast', at='C'), f(id='F3', kind='weight', at='D'), f(id='F4', kind='push', at='B', to='A', lands='x', noreact='x')],
                laws=dict(BEAM=dict(does='sweep', force='F0', why='x'), SPARK=dict(does='fly', force='F2', why='x'), ROCK=dict(does='fly', force='F3', why='x'), SLASH=dict(does='scroll', force='F4', why='x')))
    def check(ok, m): assert ok, m
    validate(data, plan, parts, check); r = audit(data, plan, parts); bad = [b for k in ('forces', 'bodies', 'laws') for q in r[k] for b in q['bad']]; assert not bad, bad
    assert [guess(p, measure(p, B, n))[0] for p in parts] == ['sweep', 'fly', 'fly', 'scroll']
    plan['forces'][0].update(at='B', to='A'); plan['forces'][2]['kind'] = 'pull'; plan['laws']['SLASH']['does'] = 'move'; r = audit(data, plan, parts); got = {q['id'] for k in ('forces', 'laws') for q in r[k] if q['bad']}; assert {'F0', 'F2', 'SLASH'} <= got, got
    up = {f'U{i}': [box(400 + (i - 4) * 12 * (1 - .75 ** j) * 4, 300 - (30 + 5 * i) * (1 - .75 ** j) * 4) for j in range(n)] for i in range(9)}       # sparks that brake on the way up: drag, no gravity
    g = measure(P('UP', hull(up.values()), up, carrier='grains'), up, n); assert g['fall'] < .8, g['fall']; assert measure(parts[2], B, n)['fall'] > 5
    sit = {'D': [box(300 + (4 if j % 2 else -4), 200, 30) for j in range(8)], 'C': [box(300 + 9 * j, 200) for j in range(8)], **{f'E{i}': [box(300 + (12 + 9 * j) * math.cos(i), 200 + (12 + 9 * j) * math.sin(i)) for j in range(8)] for i in range(4)}}
    g = measure(dict(id='S', name='S', union=[[200, 100, 200, 200]] * 8, members=[[k, list(range(8))] for k in sit], carrier='grains'), sit, 8, crowd={'C'}); assert {q[0] for q in g['go']} == {'E0', 'E1', 'E2', 'E3'}, g['go']
    print('PASS: wiped in, bursting, falling, braking is not read as falling, a disc that flickers in place does not count as flying, sliding texture; a force declared the wrong way is caught')


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8'); selftest()
