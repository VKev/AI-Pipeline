"""Read the forces of a VFX off its pictures, in 2D: who pushes, what is hit, what comes back, and what each part does.

  motion.py init   INPUT_DIR PLAN.json   draft a plan to review: tracks, forces, one law per part
  motion.py check  INPUT_DIR PLAN.json   measure the plan against the pictures, write nothing
  motion.py render INPUT_DIR PLAN.json   the same, and write the Motion step of the shared page
  motion.py plan   INPUT_DIR PLAN.json   recover the plan of the current page

Pixels and picture numbers only. Metres, camera and depth belong to vfx-3d, which simulates this motion in space.
The shared page is INPUT_DIR/.output/vfx-pipeline-visualization.html.
"""
import argparse, base64, io, json, math, re, statistics, sys, zlib
from pathlib import Path
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import force2d
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'vfx-pipeline-visualization' / 'scripts'))
try:
    from book import Book
except ImportError:
    sys.exit('The skill vfx-pipeline-visualization must sit next to vfx-motion: every VFX skill writes into its page.')

ROLES = {'burst', 'ray', 'ring', 'mass', 'smoke', 'static', 'ignore', 'debris', 'drift'}
# First match wins. Types are free text from vfx-bbox, so init only drafts these.
HINTS = [('ignore', 'nền nghi|background|doubt'), ('ring', 'vòng|ring|shock|wave'), ('ray', 'tia gắn|attached|streak|ray'),
         ('mass', 'khối|lõi|lửa|fire|flame|core|blast|explosion'), ('smoke', 'khói|bụi|smoke|dust'),
         ('debris','mảnh vụn|đá|debris|stone|rock|shard'), ('burst', 'spark|tàn|mảnh|ember|particle|hạt'), ('static', '')]
OBS, INTERP, GUESS, LINK, FIX, GAP = range(6)
MAX_INSERT, AUTO_INSERT = 60, 8  # a held beam or loop needs many; the draft never goes past 8 on its own

def check(ok, msg):
    if not ok: raise ValueError(msg)

# ---- geometry
def center(b): return (b[0] + b[2] / 2, b[1] + b[3] / 2)
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def size(v): return math.hypot(*v)
def around(c, w, h): return [c[0] - w / 2, c[1] - h / 2, w, h]
def lerp(a, b, u): return [p + (q - p) * u for p, q in zip(a, b)]
def far_corner(b, o):
    return max(((b[0] + i * b[2], b[1] + j * b[3]) for i in (0, 1) for j in (0, 1)), key=lambda p: size(sub(p, o)))
def near_point(b, o):
    return (min(max(o[0], b[0]), b[0] + b[2]), min(max(o[1], b[1]), b[1] + b[3]))
def jitter(key): return zlib.crc32(key.encode()) % 1000 / 1000

def estimate_origin(tracks, roles):
    """Point closest to the motion lines of burst tracks, reweighted against outliers."""
    lines = []
    for t in tracks:
        if roles[t['type']] != 'burst': continue
        for a, b in zip(t['boxes'], t['boxes'][1:]):
            if a and b:
                p, d = center(a), sub(center(b), center(a))
                if size(d) >= 4: lines.append((p, (d[0] / size(d), d[1] / size(d)), size(d)))
    core = [b for t in tracks if roles[t['type']] == 'mass' for b in t['boxes'] if b]
    fallback = center(min(core, key=lambda b: b[2] * b[3])) if core else None
    if len(lines) < 4: return fallback, len(lines)
    o = fallback or tuple(statistics.median(p[i] for p, _, _ in lines) for i in (0, 1))
    for _ in range(40):
        a = b = c = x = y = 0
        for p, d, s in lines:
            off = abs((o[0] - p[0]) * d[1] - (o[1] - p[1]) * d[0])
            w = min(s, 40) / (1 + (off / 15) ** 2)
            m11, m12, m22 = 1 - d[0] ** 2, -d[0] * d[1], 1 - d[1] ** 2
            a += w * m11; b += w * m12; c += w * m22
            x += w * (m11 * p[0] + m12 * p[1]); y += w * (m12 * p[0] + m22 * p[1])
        det = a * c - b * b
        if abs(det) < 1e-6: return fallback, len(lines)
        o = ((c * x - b * y) / det, (a * y - b * x) / det)
    return o, len(lines)

def drop_keys(boxes, role, o):
    """Frames where a burst object falls back toward the origin or a ring shrinks."""
    out, last = [], None
    for i, b in enumerate(boxes):
        if not b:
            last = None
            continue
        moving = role in ('burst','debris')
        v = size(sub(center(b), o)) if moving else b[2]
        if (moving or role == 'ring') and last is not None and v < (last - 2.5 if moving else last * .8): out.append(i)
        else: last = v
    return out

def soft_links(tracks, role, drops, o, taken):
    """Pair objects that vanish with objects that appear on the same outward line. Hypotheses only."""
    n = len(tracks[0]['boxes']); out = []
    for i in range(n - 1):
        ratios = []
        for t in tracks:
            a, b = t['boxes'][i], t['boxes'][i + 1]
            if role[t['id']] == 'burst' and a and b and i + 1 not in drops[t['id']]:
                ratios.append(size(sub(center(b), o)) / max(size(sub(center(a), o)), 1))
        expect = math.log(min(max(statistics.median(ratios), 1), 2)) if ratios else math.log(1.2)
        gone = [t for t in tracks if role[t['id']] == 'burst' and t['boxes'][i] and i not in drops[t['id']] and not any(t['boxes'][i + 1:])]
        came = [t for t in tracks if role[t['id']] == 'burst' and t['boxes'][i + 1] and not any(t['boxes'][:i + 1])]
        pairs = []
        for a in gone:
            for b in came:
                if a['type'] != b['type']: continue
                va, vb = sub(center(a['boxes'][i]), o), sub(center(b['boxes'][i + 1]), o)
                ra, rb = size(va), size(vb)
                if ra < 12 or not .97 < rb / ra < 2.6: continue
                angle = abs((math.atan2(vb[1], vb[0]) - math.atan2(va[1], va[0]) + math.pi) % (2 * math.pi) - math.pi)
                if angle > math.radians(8) or angle * rb > 20: continue
                area = abs(math.log(b['boxes'][i + 1][2] * b['boxes'][i + 1][3] / (a['boxes'][i][2] * a['boxes'][i][3])))
                cost = angle / math.radians(8) + 1.5 * abs(math.log(rb / ra) - expect) + .3 * area
                if cost < 1.5: pairs.append((cost, a['id'], b['id']))
        used = set(taken)
        for _, a, b in sorted(pairs):
            if a in used or b in used: continue
            used |= {a, b}; out.append([a, b])
        taken = taken | {x for p in out for x in p}
    return out

# ---- expected motion
class Model:
    def __init__(self, data, plan):
        self.tracks, self.plan = data['tracks'], plan
        self.n, self.o = len(data['files']), tuple(plan['origin'])
        over = plan.get('tracks', {})
        self.over = over
        self.unit = data['images'][0]['w']/1344
        self.role = {t['id']: over.get(t['id'], {}).get('role', plan['roles'][t['type']]) for t in self.tracks}
        self.drop = {t['id']: set(over.get(t['id'], {}).get('drop', [])) for t in self.tracks}
        self.by = {t['id']: t for t in self.tracks}
        self.next = {a: b for a, b in plan.get('links', [])}
        self.prev = {b: a for a, b in plan.get('links', [])}
        self.seen, self.good, steps = {}, {}, []
        for t in self.tracks:
            k = t['id']
            self.seen[k] = [i for i, b in enumerate(t['boxes']) if b]
            self.good[k] = [i for i in self.seen[k] if i not in self.drop[k]]
            if self.role[k] in ('burst','debris'):
                g = self.good[k]
                steps += [size(sub(center(t['boxes'][j]), center(t['boxes'][i]))) / (j - i) for i, j in zip(g, g[1:])]
        self.step = statistics.median(steps) if steps else 12

    def pchip(self, keys, vals, t):
        """Monotone cubic, so fast-then-slow motion shows without overshooting any observed box."""
        i = next(i for i in range(len(keys) - 1) if keys[i] <= t <= keys[i + 1])
        out = []
        for c in range(4):
            h = [b - a for a, b in zip(keys, keys[1:])]
            d = [(vals[j + 1][c] - vals[j][c]) / h[j] for j in range(len(h))]
            def slope(j):
                if j == 0: return d[0]
                if j == len(h): return d[-1]
                return 0 if d[j - 1] * d[j] <= 0 else 2 * d[j - 1] * d[j] / (d[j - 1] + d[j])
            u, s = (t - keys[i]) / h[i], h[i]
            out.append((2 * u**3 - 3 * u**2 + 1) * vals[i][c] + (u**3 - 2 * u**2 + u) * s * slope(i)
                       + (3 * u**2 - 2 * u**3) * vals[i + 1][c] + (u**3 - u**2) * s * slope(i + 1))
        return out

    def velocity(self, k):
        """Pixels per source interval after the last trusted key."""
        g, bx = self.good[k], self.by[k]['boxes']
        if len(g) > 1 and all(bx[g[-2]:g[-1]+1]):
            d = sub(center(bx[g[-1]]), center(bx[g[-2]])); s = .75 / (g[-1] - g[-2])
            return (d[0] * s, d[1] * s)
        r = sub(center(bx[g[-1]]), self.o); L = size(r)
        if L < 4: return (0, 0)
        s = min(self.step, .35 * L) / L
        return (r[0] * s, r[1] * s)

    def beyond(self, k, t):
        """Position after the last trusted key, slowed by drag."""
        g, bx, role = self.good[k], self.by[k]['boxes'], self.role[k]
        b, tau = bx[g[-1]], t - g[-1]
        ease = 1 - math.exp(-tau)
        if role == 'debris':
            # A screen-space proposal with ballistic vertical motion. Ground height
            # requires art direction, so use explicit poses for bounce / settlement.
            vx, vy = self.velocity(k)
            x, y = center(b)
            return around((x+vx*1.7*(1-math.exp(-tau/1.7)), y+vy*tau+7*self.unit*tau*tau),b[2],b[3])
        if role == 'drift':
            x,y=center(b)
            return around((x,y-6*tau*self.unit),b[2],b[3])
        if role == 'burst':
            v, c = self.velocity(k), center(b)
            w, h = b[2:4]
            later = [i for i in self.seen[k] if i > g[-1]]
            if later:  # keep the observed fade in size even though the position is replaced
                ks = [g[-1]] + later; j = min(t, ks[-1])
                w, h = self.pchip(ks, [bx[i][:4] for i in ks], j)[2:]
            f = 1 - .5 * min(max(t - self.seen[k][-1], 0), 1)
            return around((c[0] + v[0] * ease, c[1] + v[1] * ease), w * f, h * f)
        if role == 'ring':
            r = 1.12
            if len(g) > 1: r = min(max(bx[g[-1]][2] / bx[g[-2]][2], 1.03), 1.5)
            f = 1 + (r - 1) * ease
            return around(center(b), b[2] * f, b[3] * f)
        if role == 'ray':
            tip, base = far_corner(b, self.o), near_point(b, self.o)
            q = (base[0] + (tip[0] - base[0]) * .75 * ease, base[1] + (tip[1] - base[1]) * .75 * ease)
            return [min(tip[0], q[0]), min(tip[1], q[1]), max(abs(tip[0] - q[0]), 1), max(abs(tip[1] - q[1]), 1)]
        if role in ('mass', 'smoke'):
            f, c = 1 + .12 * ease, center(b)
            return around((c[0], c[1] - .12 * b[3] * ease), b[2] * f, b[3] * f)
        return list(b[:4])

    def birth(self, k, u):
        """Unseen travel before the first trusted key. u runs 0..1 across the interval."""
        g, bx, role = self.good[k], self.by[k]['boxes'], self.role[k]
        b = bx[g[0]][:4]
        if role in ('debris','drift') or (role=='burst' and g[0]>1):
            # Newly revealed debris/embers in the tail are local, not a fresh blast.
            c=center(b)
            early=g[0]<=1
            velocity=sub(c,self.o)
            L=max(1,size(velocity))
            reach=min(L*.42,72*self.unit) if early else min(L*.08,9*self.unit)
            dx=velocity[0]/L*reach
            dy=velocity[1]/L*reach if early else (12 if role=='debris' else -6)*self.unit
            f=.62+.38*u
            return around((c[0]-dx*(1-u),c[1]-dy*(1-u)),b[2]*f,b[3]*f),u
        if role=='ring':
            f=.45+.55*u
            return around(center(b),b[2]*f,b[3]*f),u
        if role in ('static', 'ignore', 'smoke'):
            f = 1 if role != 'smoke' else .6 + .4 * u
            x,y=center(b)
            return around((x,y+(1-u)*b[3]*.18 if role=='smoke' else y), b[2] * f, b[3] * f), u
        if role != 'burst':
            e, p = 1 - (1 - u) ** 2, near_point(b, self.o)
            q = lerp([p[0], p[1], 1, 1], b, e)
            return q, min(1, u * 3)
        s = .3 * jitter(k)
        if u <= s: return None
        u = (u - s) / (1 - s); c, o = center(b), self.o
        v = None
        if len(g) > 1 and all(bx[g[0]:g[1]+1]):
            d = sub(center(bx[g[1]]), c); v = (d[0] / (g[1] - g[0]), d[1] / (g[1] - g[0]))
            r = sub(c, o)
            if size(v) > 4 and size(r) > 4 and (v[0] * r[0] + v[1] * r[1]) < .5 * size(v) * size(r):
                f = 1 - u  # clearly not radial, so trace the observed velocity back
                return around((c[0] - v[0] * f, c[1] - v[1] * f), b[2], b[3]), u
        R, target, lo, hi = size(sub(c, o)), size(v) * (1 - s) if v else None, .05, 4
        drag = 1.8
        if target is not None and R > 1:  # arrival speed equals the next observed speed
            for _ in range(30):
                drag = (lo + hi) / 2
                if R * drag * math.exp(-drag) / (1 - math.exp(-drag)) > target: lo = drag
                else: hi = drag
        e = (1 - math.exp(-drag * u)) / (1 - math.exp(-drag)); z = .5 + .5 * u
        # Limit the extrapolated length of a previously invisible path.
        steps = self.plan['preroll']+1 if g[0]==0 else self.plan['inserts'][g[0]-1]+1
        limit = self.plan.get('step',32*self.unit)
        if R*drag/(1-math.exp(-drag))>limit*steps*(1-s):
            reach=min(R,.96*limit*steps*(1-s)/1.5)
            e=1-(1-u*(1+.5*(1-u)))*reach/max(R,1)
        return around((o[0]+(c[0]-o[0])*e,o[1]+(c[1]-o[1])*e),b[2]*z,b[3]*z),min(1,u*2.5)

    def at(self, k, t):
        """(box, opacity, kind) at source time t, or None. Integers are the source frames."""
        g, seen, bx = self.good[k], self.seen[k], self.by[k]['boxes']
        opts=self.over.get(k,{})
        if 'poses' in opts:
            poses=opts['poses']
            if not poses or t<poses[0][0]-1e-7 or t>poses[-1][0]+1e-7: return None
            keys=[p[0] for p in poses]
            values=[p[1:5] for p in poses]
            if len(keys)==1 or t<=keys[0]:
                x,y,w,h=values[0];opacity=poses[0][5]
            else:
                t=min(t,keys[-1])
                x,y,w,h=self.pchip(keys,values,t)
                j=next(j for j in range(1,len(keys)) if t<=keys[j])
                frac=(t-keys[j-1])/(keys[j]-keys[j-1])
                opacity=poses[j-1][5]*(1-frac)+poses[j][5]*frac
            if opacity<=.001:return None
            result=around((x,y),w,h)
            exact=int(t)==t and 0<=t<self.n and bx[int(t)]
            same=exact and abs(opacity-1)<.001 and all(abs(c-v)<.001 for c,v in zip(result,exact[:4]))
            return result,opacity,OBS if same else FIX if exact else GUESS
        if t < g[0]:
            if t <= g[0] - 1 or k in self.prev: return None
            r = self.birth(k, t - g[0] + 1)
            return r and (*r, GUESS)
        if self.role[k]=='static' and t!=g[0] and t<=g[-1]:
            sample=bx[int(t)] if int(t)==t else None
            if (not sample and int(t)==t and not opts.get('fill',False)):return None
            if not opts.get('fill',False) and not (bx[int(t)] and bx[math.ceil(t)]):
                alpha=(1-t%1 if bx[int(t)] else t%1 if bx[math.ceil(t)] else 0)
                return (bx[g[0]][:4],alpha,GUESS) if alpha else None
            return bx[g[0]][:4],1,OBS if sample and sample[:4]==bx[g[0]][:4] else GAP if int(t)==t and not sample else FIX
        if t <= g[-1]:
            if t in g: return bx[int(t)][:4], 1, OBS
            a, z = max(i for i in g if i <= t), min(i for i in g if i >= t)
            if z-a>1 and any(not bx[j] for j in range(a+1,z)) and not opts.get('fill',False):
                if a<t<a+1:return bx[a][:4],1-(t-a),GUESS
                if z-1<t<z:return bx[z][:4],t-z+1,GUESS
                return None
            # Do not let an unfilled absence affect tangent estimates in other runs.
            run=g
            if not opts.get('fill',False):
                lo=max((j+1 for j in range(a) if not bx[j]),default=0)
                hi=min((j for j in range(z+1,len(bx)) if not bx[j]),default=len(bx))
                run=[j for j in g if lo<=j<hi]
            b = self.pchip(run,[bx[i][:4] for i in run],t)
            return b, 1, INTERP if z - a == 1 else FIX if any(a < i < z for i in seen) else GAP
        if k in self.next:
            b = self.by[self.next[k]]['boxes'][g[-1] + 1]
            return (lerp(bx[g[-1]][:4], b[:4], t - g[-1]), 1, LINK) if t < g[-1] + 1 else None
        if self.role[k]=='debris' and len(g)==1 and g[0]>1:
            if t>=g[0]+1:return None
            b=bx[g[0]];x,y=center(b);u=t-g[0]
            return around((x,y+12*u*u*self.unit),b[2],b[3]),1-u,GUESS
        if self.role[k] in ('burst','ray') and g[-1]<seen[-1]:
            # Do not keep a reversed spark alive just because the source kept it.
            tau=t-g[-1]
            if tau>=1:return None
            return self.beyond(k,t),1-tau,FIX
        if t <= seen[-1]: return self.beyond(k, t), .85, FIX
        if self.role[k]=='debris' and t<=seen[-1]+1:return self.beyond(k,t),max(.1,1-(t-seen[-1])*.9),GUESS
        a = 1 - (t - seen[-1])
        return (self.beyond(k, t), a, GUESS) if a > 0 else None

    def travel(self, i):
        """Per-object path length over interval i -> i+1, including unseen starts."""
        out = []
        for k, role in self.role.items():
            if role not in ('burst','debris'): continue
            pts = [center(r[0]) for u in range(9) if (r := self.at(k, i + u / 8))]
            if len(pts) > 1: out.append(sum(size(sub(b, a)) for a, b in zip(pts, pts[1:])))
        return out

    def segments(self, k, a, b):
        role = self.role[k]
        if role in ('ring', 'mass'):
            m = lambda q: [(q[0], q[1] + q[3] / 2), (q[0] + q[2], q[1] + q[3] / 2), (q[0] + q[2] / 2, q[1]), (q[0] + q[2] / 2, q[1] + q[3])]
            pairs = list(zip(m(a), m(b)))
        elif role == 'ray': pairs = [(far_corner(a, self.o), far_corner(b, self.o))]
        else: pairs = [(center(a), center(b))]
        return [[round(v, 1) for v in (*p, *q)] for p, q in pairs if size(sub(p, q)) >= 1]

    def arrows(self, i):
        """Measured arrows only. Never draw an inferred destination on a source."""
        out=[]
        if self.n<2:return out
        a=min(i,self.n-2); b=a+1
        for t in self.tracks:
            k=t['id']; boxes=t['boxes']
            if self.role[k]=='ignore' or not (boxes[a] and boxes[b]):continue
            # A partial rim is not the full ellipse. Its center is not a motion vector.
            if self.role[k]=='ring' and min(boxes[a][2],boxes[b][2])<.6*max(boxes[a][2],boxes[b][2]):continue
            segs=self.segments(k,boxes[a],boxes[b])
            if not segs:continue
            reverse=self.role[k] in ('burst','debris') and size(sub(center(boxes[b]),self.o))+1<size(sub(center(boxes[a]),self.o))
            out.append([k,'rev' if reverse else 'obs',segs])
        return out

# ---- commands
def source(book):
    """BBox data with the components of the Part step, and the parts themselves. Also used by vfx-3d."""
    data, p = book.need('bbox'), book.need('parts')
    data['groups'] = [dict(g, members=[m[0] for q in p['parts'] if q['group'] == g['id'] for m in q['members']]) for g in p['groups']]
    data['kin'] = {m[0]: [x[0] for x in q['members']] for q in p['parts'] for m in q['members']}
    held = {m[0] for q in p['parts'] for m in q['members']}; data['loose'] = [t['id'] for t in data['tracks'] if t['id'] not in held]          # background and figures, left out by the Part step
    return data, p['parts']

def suggest_inserts(model, step):
    out = []
    for i in range(-1, model.n - 1):
        d = sorted(model.travel(i))
        p90 = d[int(.9 * (len(d) - 1))] if d else 0
        k = max(0, math.ceil(p90 / step) - 1)
        if i >= 0:  # objects popping in or out also need room to fade
            both = [(bool(t['boxes'][i]), bool(t['boxes'][i + 1])) for t in model.tracks]
            if sum(x != y for x, y in both) > .4 * sum(x or y for x, y in both): k = max(k, 2)
        out.append(min(6, k))
    return out[0], out[1:]

def init(data, path, step, parts, fps=0):
    check(not path.exists(), f'{path} exists. Delete it or choose another name.')
    tracks = data['tracks']
    roles = {t: next(r for r, p in HINTS if re.search(p, t, re.I)) for t in dict.fromkeys(t['type'] for t in tracks)}
    o, lines = estimate_origin(tracks, roles)
    if o is None: o = (data['images'][0]['w'] / 2, data['images'][0]['h'] / 2)
    o = [round(v) for v in o]
    role = {t['id']: roles[t['type']] for t in tracks}
    drops = {t['id']: drop_keys(t['boxes'], role[t['id']], o) for t in tracks}
    plan = dict(title=data['title'], notes='', origin=o, preroll=0, inserts=[0] * (len(data['files']) - 1), roles=roles,
                tracks={k: {'drop': v} for k, v in drops.items() if v}, links=soft_links(tracks, role, drops, o, set()))
    plan['step']=step
    # Only reviewed pairs can affect the simulation.
    plan['candidates'],plan['links']=plan['links'],[]
    plan['preroll'], plan['inserts'] = suggest_inserts(Model(data, plan), step)
    # The percentile draft can miss a few fast streaks. Inspect actual discrete
    # steps after sampling, increasing only the interval that exceeds the target.
    model=Model(data,plan)
    for i in range(-1,model.n-1):
        extra=plan['preroll'] if i<0 else plan['inserts'][i]
        while extra<AUTO_INSERT:
            worst=0
            for k,role_name in model.role.items():
                if role_name=='ignore':continue
                last=None
                for j in range(extra+2):
                    cur=model.at(k,i+j/(extra+1))
                    if cur and last:worst=max(worst,size(sub(center(cur[0]),center(last[0]))))
                    last=cur
            if worst<=step:break
            extra+=1
            if i<0:plan['preroll']=extra
            else:plan['inserts'][i]=extra
    if fps: plan['preroll'], plan['inserts'], plan['fps'] = 0, [0] * (len(data['files']) - 1), fps                       # a video already has every frame: nothing to invent between two of them
    if len(data['files']) == 1: plan['preroll'], plan['tail'] = max(6, plan['preroll']), 6      # one picture: everything before and after it is a proposal
    plan.update(force2d.draft(data, plan, parts))
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), 'utf-8')
    print('origin', o, f'from {lines} motion lines'); print('roles', roles)
    print('preroll', plan['preroll'], 'inserts', plan['inserts'])
    names = {t['id']: t for t in tracks}
    print('dropped keys (0-based frame index):')
    for k, v in drops.items():
        if v: print(' ', k, names[k]['name'], v, [b and [round(c) for c in center(b)] for b in names[k]['boxes']])
    print('hypothetical links:')
    for a, b in plan['candidates']:
        i = max(i for i, x in enumerate(names[a]['boxes']) if x)
        print(' ', a, '->', b, f'frame {i}->{i+1}', center(names[a]['boxes'][i]), center(names[b]['boxes'][i + 1]))

def validate(data, plan, parts=()):
    n, ids = len(data['files']), {t['id']: t for t in data['tracks']}
    check(n>=1 and len(data['images'])==n and len(ids)==len(data['tracks']), 'Require aligned images and unique IDs')
    check(len({(x['w'],x['h']) for x in data['images']})==1,'Align dimensions before measuring motion')
    check(all(re.fullmatch(r'[a-zA-Z0-9_-]{1,24}',k) and len(t['boxes'])==n and any(t['boxes']) for k,t in ids.items()),'Invalid ID or box sequence')
    check(0<plan.get('step',32)<1e6,'Invalid step')
    whole = lambda v, m: type(v) is int and 0 <= v <= m
    check(isinstance(plan.get('title'), str) and isinstance(plan.get('notes', ''), str), 'Invalid title or notes')
    check(len(plan['origin']) == 2 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in plan['origin']), 'Invalid origin')
    check(whole(plan['preroll'], MAX_INSERT) and len(plan['inserts']) == n - 1 and all(whole(v, MAX_INSERT) for v in plan['inserts']), f'inserts needs {n-1} whole numbers up to {MAX_INSERT}')
    check(whole(plan.get('tail', 0), MAX_INSERT) and (n > 1 or plan['preroll'] + plan.get('tail', 0) > 0), f'tail, the frames after the last image, is 0..{MAX_INSERT}. One image alone needs preroll or tail')
    for t in ids.values():
        check(plan['roles'].get(t['type']) in ROLES, f'Missing or invalid role for type {t["type"]}')
        for i,b in enumerate(t['boxes']):
            if b is None: continue
            im=data['images'][i]
            check(len(b) in (4,5) and b[0]>=0 and b[1]>=0 and min(b[2:4])>0 and b[0]+b[2]<=im['w'] and b[1]+b[3]<=im['h'],f'Invalid box {t["id"]} frame {i+1}')
    for k, v in plan.get('tracks', {}).items():
        check(k in ids, f'Unknown ID {k}')
        check('fill' not in v or type(v['fill']) is bool, 'Use a Boolean for fill')
        check(set(v) <= {'role', 'drop', 'note','poses','fill'} and v.get('role', 'static') in ROLES, f'Invalid override {k}')
        if 'poses' in v:
            last=-2
            for pt in v['poses']:
                check(len(pt)==6 and all(type(f) in (float,int) and math.isfinite(f) for f in pt) and -1<=pt[0]<=n-1+(1 if plan.get('tail') else 0) and last<pt[0] and min(pt[3:5])>0 and 0<=pt[5]<=1,f'Invalid pose for {k}')
                last=pt[0]
        seen = {i for i, b in enumerate(ids[k]['boxes']) if b}
        check(set(v.get('drop', [])) < seen, f'{k} must drop observed frames and keep at least one')
    a_side, b_side = set(), set()
    for a, b in plan.get('links', []):
        check(a in ids and b in ids and a != b and a not in a_side and b not in b_side, f'Invalid or repeated link {a} {b}')
        check(not any('poses' in plan.get('tracks',{}).get(k,{}) for k in [a,b]),'Do not link custom paths')
        a_side.add(a); b_side.add(b)
        end = max(i for i, x in enumerate(ids[a]['boxes']) if x); start = min(i for i, x in enumerate(ids[b]['boxes']) if x)
        check(start == end + 1 and end not in plan.get('tracks', {}).get(a, {}).get('drop', []) and start not in plan.get('tracks', {}).get(b, {}).get('drop', []),
              f'Link {a} {b} must join a last trusted frame to a first trusted frame right after it')
    if parts:
        check('space' not in plan, 'This plan is from before motion became 2D: move its `space` to the plan of vfx-3d (shape.py init does it), then delete it here')
        force2d.validate(data, plan, parts, check)
        q = plan.get('shift'); check(q is None or len(q) == n and all(len(v) == 2 for v in q), f'shift is one [x, y] per picture: how far the camera had moved the scenery, in pixels')

def shrink(src, quality):
    raw = base64.b64decode(src.split(',', 1)[1])
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
    buf = io.BytesIO(); im.save(buf, 'WEBP', quality=quality)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()

def render(book, data, plan, quality, parts, write=True):
    validate(data, plan, parts)
    check(0<=quality<=100,"Use quality 0..100")
    m, n = Model(data, plan), len(data['files'])
    times = [(j / (plan['preroll'] + 1) - 1) for j in range(1, plan['preroll'] + 1)]
    for i in range(n):
        times.append(i)
        if i < n - 1: times += [i + j / (plan['inserts'][i] + 1) for j in range(1, plan['inserts'][i] + 1)]
    times += [n - 1 + j / (plan.get('tail', 0) + 1) for j in range(1, plan.get('tail', 0) + 1)]          # what happens after the last picture, all of it hypothesis
    tracks = []
    for t in data['tracks']:
        k = t['id']; frames = []
        for x in times:
            r = m.at(k, x) if m.role[k] != 'ignore' else None
            frames.append(r and [round(v, 1) for v in r[0]] + [round(r[1], 2), r[2]])
        tracks.append(dict(id=k, type=t['type'], name=t['name'], role=m.role[k], frames=frames, boxes=t['boxes'], drop=sorted(m.drop[k]),
                           next=m.next.get(k), prev=m.prev.get(k), note=plan.get('tracks', {}).get(k, {}).get('note', '')))
    stats = []
    for i in range(n - 1):
        moving = [k for k in m.role if m.role[k]!='ignore']
        pair = [k for k in moving if m.by[k]['boxes'][i] and m.by[k]['boxes'][i + 1]]
        dist = [size(sub(center(m.by[k]['boxes'][i + 1]), center(m.by[k]['boxes'][i]))) for k in pair if m.role[k] in ('burst','debris')]
        rad = [size(sub(center(m.by[k]['boxes'][i + 1]), m.o)) - size(sub(center(m.by[k]['boxes'][i]), m.o)) for k in pair if m.role[k] in ('burst','debris')]
        gone = [k for k in moving if m.by[k]['boxes'][i] and not m.by[k]['boxes'][i + 1]]
        came = [k for k in moving if m.by[k]['boxes'][i + 1] and not m.by[k]['boxes'][i]]
        stats.append(dict(pairs=len(pair), burst=len(dist), median=round(statistics.median(dist), 1) if dist else None,
                          out=sum(r > 1 for r in rad), back=sum(r < -1 for r in rad), gone=len(gone), came=len(came),
                          links=sum(k in m.next and m.good[k][-1] == i for k in gone), fixed=sum(bool(m.by[k]['boxes'][i+1]) and (not (r:=m.at(k,i+1)) or r[2]!=OBS) for k in moving), inserts=plan['inserts'][i]))
    # Check the rendered poses, including the first visible step of each birth.
    issues=[]
    for t in tracks:
        for j,(a,b) in enumerate(zip(t['frames'],t['frames'][1:])):
            if not a:continue
            if not b and t['next']:b=next(q for q in tracks if q['id']==t['next'])['frames'][j+1]
            if not b:continue
            jump=size(sub(center(a),center(b)))
            dr=size(sub(center(b),m.o))-size(sub(center(a),m.o))
            if jump>plan.get('step',32)+.1 or (t['role']=='burst' and dr<-2.5):
                issues.append(dict(id=t['id'],step=j+1,px=round(jump,1),radial=round(dr,1)))
    if not plan.get('fps') or plan['preroll'] or any(plan['inserts']): print('Check large steps or returning sparks:',len(issues),issues[:8])
    flat = force2d.audit(data, plan, parts, plan.get('shift')); line = lambda q, *w: print('OK ' if not q['bad'] else 'BAD', *w, *q['bad'], *('✓ ' + x for x in q['say']) if 'say' in q else '', sep=' | ')
    for v in flat['forces']: line(v, 'force', v['id'] + ('*' if v['main'] else ''), v['kind'], v['name'], force2d.say_way(v['dir']) if v['dir'] is not None else 'all directions', '→ ' + ' '.join(v['parts']))
    for q in flat['bodies']: line(q, 'body', q['id'], q['what'], q['name'], 'gives ' + ', '.join(q['gives']))
    for q in flat['laws']:
        g = q['measured']; line(q, 'law', q['id'], '+'.join(q['does']), q['force'], ' '.join(f'{k} {g[k]:g}' if force2d.num(g[k]) else f'{k} {g[k]}' for k in ('one', 'way', 'keep', 'total', 'grow', 'sweep', 'scroll', 'turn', 'mark_way', 'mark_same', 'fall', 'brake') if g.get(k) is not None))
    wrong = sum(len(q['bad']) for k in ('forces', 'bodies', 'laws') for q in flat[k]); print(f"{len(flat['forces'])} forces, {len(flat['bodies'])} bodies, {len(flat['laws'])} parts, {wrong} BAD")
    if not write: return
    images = data['images'] if quality==0 else [dict(w=x['w'], h=x['h'], src=shrink(x['src'], quality)) for x in data['images']]
    payload = dict(title=plan['title'], notes=plan.get('notes', ''), files=data['files'], images=images, origin=plan['origin'], times=times,
                   tracks=tracks, arrows=[m.arrows(i) for i in range(n)], stats=stats, plan=plan, issues=issues, flat=flat)
    json.dumps(payload, allow_nan=False)
    book.put('motion', payload)
    print('sources', n, 'black frames', len(times), 'inserted', len(times) - n)
    for i, s in enumerate(stats): print(f'{i+1}->{i+2}', s)
    book.save()

if __name__ == '__main__':
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['init', 'check', 'render', 'plan']); p.add_argument('folder', type=Path); p.add_argument('plan', type=Path)
    p.add_argument('--step', type=float, default=32, help='init: longest comfortable jump in pixels between two frames')
    p.add_argument('--fps', type=float, default=0, help='init: the pictures are consecutive frames of a video at this rate, so no in-betweens are added')
    p.add_argument('--quality', type=int, default=0, help='render: 0 keeps the exact source, 1..100 uses WebP')
    a = p.parse_args()
    try:
        book = Book(a.folder)
        if a.command in ('init', 'plan'): check(not a.plan.exists(), f'{a.plan} exists. Delete it or choose another name.')
        if a.command == 'plan':
            a.plan.write_text(json.dumps(book.need('motion')['plan'], ensure_ascii=False, indent=1), 'utf-8'); print(a.plan)
        else:
            data, parts = source(book)
            check(len(data['files']) >= 1, 'Need a source image')
            if a.command == 'init':
                check(a.step > 0 and a.fps >= 0, 'Use a positive step and fps'); init(data, a.plan, a.step, parts, a.fps)
            else: render(book, data, json.loads(a.plan.read_text('utf-8-sig')), a.quality, parts, a.command == 'render')
    except (ValueError, KeyError) as e: sys.exit(f'Error: {e}')
