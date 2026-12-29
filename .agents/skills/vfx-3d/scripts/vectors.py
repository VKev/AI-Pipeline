"""The overall force vectors of an effect. They come first: components, laws and curves are read off them.

A vector says where a force acts, which way, how strong and when. One is the main one, the others answer to it:
  push    from anchor `at` to anchor `to`: beam, shot, slash, thrust
  pull    from all sides into `at`: gathering, implosion
  react   against the vector `of`, at its source: recoil
  hit     what comes back where the vector `of` lands: mirrored on the solid named in `on`, or on `surface`, else straight back
  spread  what runs along the surface of the solid named in `on`, away from the contact: frost, dust ring, splash on a floor
  blast   outward from `at` in every direction: explosion, muzzle pressure
  weight  down: gravity on heavy pieces
  lift    up: heat, smoke, embers
  swirl   round the axis through `at`: tornado, whirlpool, spinning funnel. Positive degrees of its wind turn counter clockwise from above
expand gives an emitter the law, curve, aim and time of its vector. audit measures the built motion against the vectors.
"""
import math
import solids
import space as S

KINDS = ('push', 'pull', 'react', 'hit', 'blast', 'spread', 'weight', 'lift', 'swirl')
MOTION = dict(push=dict(law='along'), pull=dict(law='converge', core=.07, pull=2.4, turn=40), react=dict(law='recoil', drag=4, hollow=22, cone=58), hit=dict(law='burst', drag=3, cone=115),
              blast=dict(law='burst', drag=3), spread=dict(law='burst', drag=3, hollow=74, cone=88, floor='none'), weight=dict(law='burst', gravity=9.8, drag=.5, floor='bounce', cone=55), lift=dict(law='rise', height=1.4), swirl=dict(law='cyclone'))
CURVE = dict(along='đều', converge='chậm rồi nhanh dần', recoil='bật ngay rồi hãm', burst='bật ngay rồi hãm', rise='bốc chậm dần', ring='bung ngay rồi chậm', bolt='chớp', ball='đứng tại chỗ', orbit='xoay quanh', vortex='xoáy vào tâm, chậm rồi nhanh dần', seep='trườn ra, chìm và chậm dần', coat='lan đều trên mặt vật', cyclone='cuốn quanh trục, leo dần, càng gần trục càng nhanh')
WORD = dict(push='đẩy thẳng', pull='hút vào', react='giật ngược', hit='dội lại', blast='bung ra', spread='loang theo mặt', weight='kéo xuống', lift='bốc lên', swirl='xoáy quanh trục')
MOVE = {'burst', 'converge', 'vortex', 'orbit', 'along', 'rise', 'seep', 'recoil', 'cyclone'}
some = lambda v: v if isinstance(v, list) else [v] if v else []

def when(v, V):
    """Time of a vector. react and hit take the time of their parent when they give none."""
    return v.get('time') or when(V[v['of']], V)

def expand(sp):
    """Emitters that name a force and leave things out get them from the vector. What the plan writes always wins."""
    V = {v.get('id'): v for v in sp.get('vectors', [])}
    for c in sp.get('components', []):
        for e in c.get('emitters', []) if c.get('mode') == 'remake' else []:
            v = V.get(e.get('force') or next(iter(some(c.get('force'))), None))
            if not v or v.get('kind') not in KINDS or 'law' in e and 'time' in e: continue
            if 'law' not in e:
                for k, x in MOTION[v['kind']].items(): e.setdefault(k, x)
                if v['kind'] in ('react', 'hit', 'spread', 'weight'): e.setdefault('aim', 'force')
                if v['kind'] == 'swirl': e.setdefault('wind', v.get('wind') or next((w['id'] for w in sp.get('winds', [])), None))
            if 'time' not in e and (v.get('time') or v.get('of') in V):
                a, b = when(v, V); P = v.get('peaks') or (V.get(v.get('of'), {}).get('peaks') if v['kind'] in ('react', 'spread') else None) or [a]; life = max(some(e.get('life')) or [.4])
                e['time'] = [round(P[e['peak']] - .02, 4), round(P[e['peak']] - .002, 4)] if 'peak' in e and e['peak'] < len(P) else [a, round(max(a, b - life), 4)] if v['kind'] in ('push', 'pull') else [round(a + .05, 4), round(max(a + .05, b - .1), 4)]

def validate(sp, comps, num):
    check = S.check; A = sp.get('anchors', {}); L = sp.get('vectors', []); V = {}
    if not L: return
    check(sp.get('clock') == 'seconds', 'space.vectors needs "clock": "seconds"')
    for v in L:
        k = v.get('id'); w = f'vector {k}'; check(k and k not in V and v.get('kind') in KINDS and str(v.get('name', '')).strip() and str(v.get('why', '')).strip(), f'{w}: needs a unique id, a name, why, and a kind ({", ".join(KINDS)})')
        check(num(v.get('strength')) and 0 < v['strength'] <= 10, f'{w}: strength is 0..10, the main vector is 10'); of = v.get('of'); check(of is None or of in V, f'{w}: of names a vector written above it')
        check(v['kind'] not in ('react', 'hit') or of and (V[of]['kind'] == 'push' or v['kind'] == 'hit' and V[of]['kind'] == 'blast' and v.get('on')), f'{w}: {v["kind"]} answers a push, name it in of. A hit may also answer a blast when on names the solid'); check(v['kind'] != 'spread' or of and v.get('on'), f'{w}: spread needs of, the force that lands, and on, the solid it runs along'); check(v['kind'] in ('react', 'hit', 'spread') or v.get('at') in A, f'{w}: at is a known anchor'); check(v['kind'] != 'push' or v.get('to') in A and v['to'] != v['at'], f'{w}: push needs to, another anchor')
        f = v.get('field'); check(f is None or isinstance(f, dict) and num(f.get('radius')) and f['radius'] > 0, f'{w}: field is {{"radius": metres}}, how far this force is felt'); t = v.get('time'); check(t is None and of or isinstance(t, list) and len(t) == 2 and all(map(num, t)) and t[0] < t[1], f'{w}: time is [from, to] in seconds'); V[k] = v
    main = [v for v in L if v.get('main')]; check(len(main) == 1 and main[0] is L[0] and main[0]['strength'] == max(v['strength'] for v in L), 'space.vectors: exactly one main vector, written first, and nothing is stronger than it')
    for c in sp['components']:
        for f in some(c.get('force')) + [e['force'] for e in c.get('emitters', []) if e.get('force')]: check(f in V, f'component {c["id"]}: unknown force {f}')
        for e in c.get('emitters', []) if c.get('mode') == 'remake' else []: check(e.get('aim') != 'force' or e.get('force') or c.get('force'), f'component {c["id"]} emitter {e["id"]}: aim force needs a force')

def resolve(sp, A, SO=(), winds=None):
    """Place and direction of every vector in the scene. A reaction takes its direction from the solid it comes off."""
    V = {}; by = {s.id: s for s in SO}
    for v in sp.get('vectors', []):
        p = V.get(v.get('of')); k = v['kind']; on = by.get(v.get('on')); P = n = None
        at = v.get('at') or (sp_to(p) if k in ('hit', 'spread') else p['anchor'])
        d = S.norm(S.sub(A[v['to']], A[at])) if k == 'push' else S.mul(p['dir'], -1) if k == 'react' or k == 'hit' and p['dir'] else [0, -1, 0] if k == 'weight' else [0, 1, 0] if k == 'lift' else None
        if k == 'hit' and on: P, n, d = solids.answer(p, on, A)
        if k == 'hit' and v.get('surface'): n = S.norm(v['surface']); q = p['dir'] or S.mul(n, -1); d = S.norm(S.sub(q, S.mul(n, 2 * S.dot(q, n))))
        if k == 'spread': _, P, n = on.near(A[at])
        t = v.get('time') or p['time']
        V[v['id']] = dict(id=v['id'], name=v['name'], kind=k, main=bool(v.get('main')), offscreen=bool(v.get('offscreen')), noreact=str(v.get('noreact') or '').strip(), of=v.get('of'), on=v.get('on'), anchor=at, to=v.get('to'), at=[round(x, 3) for x in A[at]], dir=d and [round(x, 4) for x in d], n=n and [round(x, 4) for x in n], contact=P and [round(x, 3) for x in P], time=t,
                          peaks=v.get('peaks') or (p['peaks'] if p and k in ('react', 'spread') else []), strength=v['strength'], why=v['why'], field=v.get('field'), **(dict(about=S.norm(v.get('axis', [0, 1, 0])), **((lambda w: dict(loops=w.loops(), way=1 if sum(q[3] for q in w.K) > 0 else -1) if w else {})((winds or {}).get(v.get('wind'))))) if k == 'swirl' else {}), span=round(S.size(S.sub(A[v['to']], A[at])), 3) if k == 'push' else None)
    return V
def sp_to(p): return p['to'] or p['anchor']

def point(c, e, V):
    """Emitter with its aim turned into the direction of its force."""
    if e['law'] == 'coat':
        v = V[e.get('force') or some(c['force'])[0]]; S.check(v['kind'] == 'spread' and v.get('on'), f'component {c["id"]} emitter {e["id"]}: coat needs a spread force with on, the solid that gets covered'); return dict(e, on=v['on'], start=v['contact'])
    if e.get('aim') != 'force' or e.get('axis'): return e
    v = V[e.get('force') or some(c['force'])[0]]; d = {'weight': [0, 1, 0], 'spread': v.get('n')}.get(v['kind'], v['dir']); q = dict(e, axis=d or [0, 1, 0]); q.pop('aim'); return q

FIELD = dict(push='ống', pull='cầu', blast='cầu', react='nón', hit='nón', spread='đĩa', weight='khắp nơi', lift='cột', swirl='cột xoáy')
def felt(v, q, clk=None):
    """How far from its axis or centre this force really carries things: nine tenths of the pieces stay inside."""
    D = []
    if v['kind'] == 'swirl':
        for t in q:
            P = [S.sub(k[1:4], v['at']) for s, k in t.K if k[5] > .05 and s <= v['time'][1]]; D += [max(S.size(S.sub(p, S.mul(v['about'], S.dot(p, v['about'])))) for p in P)] if P else []
        D.sort(); return round(D[min(len(D) - 1, int(.9 * len(D)))], 2) if D else None
    for t in q:
        P = [S.sub(k[1:4], v['at']) for _, k in t.K if k[5] > .05] or [[0, 0, 0]]
        D.append(max(S.size(S.sub(p, S.mul(v['dir'], S.dot(p, v['dir'])))) for p in P) if v['kind'] in ('push', 'lift') else max(S.size(p) for p in P))
    D.sort(); return round(D[min(len(D) - 1, int(.9 * len(D)))], 2) if D else None

def audit(sp, V, comps, items, clk, cam, Track):
    """Direction of the motion that was built, against the vector that should drive it."""
    if not V: return []
    C = {c['id']: c for c in sp['components']}; over = sp.get('tracks', {}); mine = {k: [] for k in V}; use = {k: {} for k in V}; loose = []
    for it in items:
        c = C[it['comp']]; E = {e['id']: e for e in c.get('emitters', [])}; f = E.get(it.get('emitter'), {}).get('force') or over.get(it.get('src'), {}).get('force') or next(iter(some(c.get('force'))), None)
        if not f: loose.append(c['id']); continue
        it['force'] = f; use[f].setdefault(it['comp'], set()).add(it['law'])
        if it['law'] in MOVE and len(it['path']) > 1: mine[f].append(Track(it, clk))
    out = []; deg = lambda a, b: math.degrees(math.acos(max(-1, min(1, S.dot(a, b))))); calls = [(f['kind'], f['time']) for f in sp.get('forces', []) if f['kind'] in ('fire', 'impact')]
    for k, v in V.items():
        q = mine[k]; P = v['at']; bad, say = [], []; need = lambda ok, good, wrong: say.append(good) if ok else bad.append(wrong); U = []; R = []; J = []; G = []
        for t in q:
            late = 1. if v['kind'] in ('push', 'pull', 'lift') else .4
            if v['kind'] == 'swirl':                                                    # share of the speed across the axis that goes round it, one sign for one way
                a, b = max(t.a, v['time'][0]), min(t.b, v['time'][1])
                for j in range(1, 8) if b - a > .05 else ():
                    s = a + (b - a) * j / 8; w = t.vel(s); w = S.sub(w, S.mul(v['about'], S.dot(w, v['about']))); r = S.sub(t.at(s)[1:4], P); r = S.sub(r, S.mul(v['about'], S.dot(r, v['about'])))
                    if S.size(w) > .05 and S.size(r) > .06: G.append(S.dot(S.norm(w), S.norm(S.cross(v['about'], r))))
                continue
            for j in range(1, 6):
                s = t.a + (t.b - t.a) * late * j / 6; w = t.vel(s); n = S.size(w)
                if n < .03: continue
                w = S.mul(w, 1 / n); r = S.sub(t.at(s)[1:4], P); U.append(w); R.append(S.dot(w, S.norm(r)) if S.size(r) > .02 else 0)
            if v['kind'] == 'weight' and t.b - t.a > .3:
                a, b = t.a + .05, t.a + .3; fly = [p[2] for s, p in t.K if a - .03 <= s <= b + .03]
                if min(fly, default=0) > .06: J.append(S.mul(S.sub(t.vel(b), t.vel(a)), 1 / (b - a)))
        N = max(1, len(U)); m = S.mul([sum(w[i] for w in U) for i in range(3)], 1 / N); co = S.size(m); go = S.norm(m) if co > 1e-3 else None; ang = deg(go, v['dir']) if go and v['dir'] else None; r = sum(R) / N
        if not use[k] and not v['offscreen']: bad.append('no component receives this force')
        elif not q: say.append('acts only on fixed things')
        elif v['kind'] == 'swirl': g = sum(G) / max(1, len(G)); one = max(sum(x > 0 for x in G), sum(x < 0 for x in G)) / max(1, len(G)); need(abs(g) > .7, f'runs round the axis {abs(g):.2f}/1', f'does not run round the axis, only {abs(g):.2f}/1'); need(one > .95, f"{100 * one:.0f}% turn one way, {'counterclockwise' if g > 0 else 'clockwise'} seen from the top", f'only {100 * one:.0f}% turn the same way')
        elif v['kind'] == 'push': need(ang is not None and ang < 12 and co > .8, f'flies {ang:.0f}° off the vector' if ang is not None else '', f'flight is {ang or 0:.0f}° off, coherence {co:.2f}')
        elif v['kind'] == 'pull': need(r < -.8, f'towards the centre {-r:.2f}/1', f'not towards the centre, only {-r:.2f}/1'); need(co < .4, 'comes from all sides', f'comes from one side only ({100 * co:.0f}% off balance)')
        elif v['kind'] == 'react': need(ang is not None and ang < 25 and co > .4, f'against the source force, {ang or 0:.0f}° off', f'not against the source force: {ang or 0:.0f}° off, coherence {co:.2f}')
        elif v['kind'] == 'hit': need(ang is not None and ang < 50, f'comes back to the right side, {ang or 0:.0f}° off', f'comes back to the wrong side, {ang or 0:.0f}° off'); need(r > .7, 'opens from the point of contact', 'does not open from the point of contact')
        elif v['kind'] == 'spread': need(r > .7, f'spreads away from the contact {r:.2f}/1', f'does not spread away from the contact, only {r:.2f}/1'); up = sum(abs(S.dot(w, v['n'])) for w in U) / N; need(up < .4, 'stays on the surface', f'leaves the surface instead of running along it ({up:.2f})')
        elif v['kind'] == 'blast': need(r > .75, f'outwards {r:.2f}/1', f'not outwards, only {r:.2f}/1')
        elif v['kind'] == 'lift': need(ang is not None and ang < 35, f'rises, {ang or 0:.0f}° off', f'does not rise, {ang or 0:.0f}° off')
        else:
            a = S.mul([sum(x[i] for x in J) for i in range(3)], 1 / max(1, len(J))); need(len(J) > 0 and S.size(a) > 1 and deg(S.norm(a), v['dir']) < 25, f'pulled down with {S.size(a):.1f} m/s²', 'is not pulled down')
        if coat := [it['set'] for it in items if it.get('force') == k and it.get('set')]: say.append(f"covers from {min(coat):.2f} to {max(coat):.2f} s, the source force {v['of']} ends at {V[v['of']]['time'][1]:.2f} s")
        a, b = v['time']; stray = [t.it['id'] for t in q if not a - .1 <= t.a <= b + .1]
        if len(stray) > .08 * len(q): bad.append(f'{len(stray)}/{len(q)} particles are born while the force does not act: ' + ', '.join(stray[:4]))
        if sp.get('solids') and v['kind'] in ('react', 'hit') and not v.get('on'): bad.append('on is missing: which solid does this reaction come from')
        R0, R1 = (v.get('field') or {}).get('radius'), felt(v, q) if v['kind'] != 'weight' else None
        if R0 and R1: need(.55 < R1 / R0 < 1.6, f'field {R0:g} m, particles reach {R1:.1f} m', f'field declared {R0:g} m, but particles reach {R1:.1f} m')
        if v['kind'] == 'react' and v['strength'] >= V[v['of']]['strength']: bad.append('a reaction cannot be stronger than its source')
        want = {'push': 'fire', 'hit': 'impact'}.get(v['kind']); gone = [x for x in v['peaks'] if want and calls and not any(a == want and abs(b - x) < .06 for a, b in calls)]
        if gone: bad.append('the peak has no event in forces: ' + ', '.join(f'{x:.2f} s' for x in gone))
        eye = cam.by(next((C[c].get('shot') for c in use[k]), None)) if hasattr(cam, 'by') else cam; a = eye.px(P); b = eye.px(S.add(P, S.mul(v['dir'], .5))) if v['dir'] else None
        out.append(dict(v, field=dict(shape=FIELD[v['kind']], radius=R0, felt=R1), use={c: sorted(x) for c, x in use[k].items()}, curve=[CURVE[x] for x in sorted({t.it['law'] for t in q}, key=lambda x: -sum(t.it['law'] == x for t in q)) if sum(t.it['law'] == x for t in q) >= .2 * len(q)], word=WORD[v['kind']], count=len(q), measured=[round(x, 3) for x in go] if go else None, off=round(ang, 1) if ang is not None else None, same=round(co, 2),
                        screen=round(math.degrees(math.atan2(a[1] - b[1], b[0] - a[0]))) if b else None, bad=bad, say=say))
    if loose: out[0]['bad'].append('tied to no vector: ' + ', '.join(sorted(set(loose))))
    return out
