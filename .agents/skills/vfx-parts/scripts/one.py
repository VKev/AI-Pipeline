"""How many quads or meshes would draw this? Measured between pictures, on the boxes and on the pixels.

  one.py test  INPUT_DIR [PLAN.json] [--only V01,V02]   per part: one card, one mesh with a sliding texture, or separate pieces
  one.py find  INPUT_DIR [--only S01,S02,...]           which bbox IDs travel together as if painted on one card
  one.py sheet INPUT_DIR OUT.jpg V01,V02 [PLAN.json]    the earlier picture laid over the later one with the move that was found
  one.py scroll INPUT_DIR 437,421 826,247 [--wide 40] [--from 23 --to 95] [--out K.png]
                 a texture sliding inside a still outline, along the line from A to B: pixels per picture, repeat period, tile
                 length, faster near or far. These are the numbers uv.scroll of vfx-3d needs. Pictures are counted from 1
  one.py selftest

Many marks are not many parts. Three things tell them apart, all on the picture alone:
  card    the marks keep their arrangement under ONE scale + turn + shift, and each mark grows by the same factor
  slide   the outline stays where it is while the marks run along inside it: one mesh, the texture scrolls
  grains  the marks go their own ways, or the gaps grow while the marks keep their size: particles, still ONE part
A burst of particles with one drag also opens like a card. Only the size of the marks settles it: painted marks grow with the
card, a particle does not. Fewer than four marks in two pictures and no texture to follow: the answer is "few", never a guess.
"""
import argparse, base64, json, math, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'vfx-pipeline-visualization' / 'scripts'))
from book import Book

SAY = {'card': 'one card', 'slide': 'one mesh, sliding texture', 'grains': 'separate pieces', 'still': 'stands still', 'redrawn': 'redrawn, cannot be followed', 'few': 'not enough evidence'}
vi = lambda v, n=2: f'{v:.{n}f}'.rstrip('0').rstrip('.') if n else f'{v:.0f}'


# ---- on the boxes
def similarity(P, Q):
    """One scale, turn and shift that best carries P to Q, least squares. Returns (complex factor, shift, rms residual)."""
    p, q = P[:, 0] + 1j * P[:, 1], Q[:, 0] + 1j * Q[:, 1]
    a = np.vdot(p - p.mean(), q - q.mean()) / max(np.vdot(p - p.mean(), p - p.mean()).real, 1e-9)
    b = q.mean() - a * p.mean()
    return a, b, float(np.sqrt(np.mean(np.abs(q - a * p - b) ** 2)))


def pairs(boxes, ids, i, j):
    """Marks seen in both pictures: centres and sizes. A box that holds the others is their outline, not a mark."""
    ks = [k for k in ids if boxes[k][i] and boxes[k][j]]
    if len(ks) < 4: return ks, None
    A, B = (np.array([boxes[k][n][:4] for k in ks], float) for n in (i, j))
    hull = lambda M: (M[:, 0] + M[:, 2]).max() - M[:, 0].min(), lambda M: (M[:, 1] + M[:, 3]).max() - M[:, 1].min()
    big = A[:, 2] * A[:, 3] > .35 * hull[0](A) * hull[1](A)
    ks, A, B = [k for k, w in zip(ks, big) if not w], A[~big], B[~big]
    if len(ks) < 4: return ks, None
    c = lambda M: M[:, :2] + M[:, 2:] / 2
    return ks, (c(A), c(B), np.sqrt(A[:, 2] * A[:, 3]), np.sqrt(B[:, 2] * B[:, 3]))


def judge(P, Q, a, b):
    """card, grains or still for one pair of pictures, with the numbers behind it."""
    f, t, res = similarity(P, Q)
    keep = np.abs(Q[:, 0] + 1j * Q[:, 1] - f * (P[:, 0] + 1j * P[:, 1]) - t) <= 2.2 * res + 1e-6
    if 4 <= keep.sum() < len(P): f, t, res = similarity(P[keep], Q[keep])
    wide = float(np.sqrt(((P - P.mean(0)) ** 2).sum(1).mean())); go = float(np.sqrt(((Q - P) ** 2).sum(1).mean()))
    s, g = abs(f), float(np.median(b / np.maximum(a, 1)))
    r = dict(n=len(P), s=s, g=g, turn=math.degrees(np.angle(f)), off=res / max(wide, 1), told=1 - (res / max(go, 1e-6)) ** 2, go=go / max(wide, 1))
    if r['go'] < .03: return dict(r, v='still')
    if r['off'] > .35: return dict(r, v='weak', why='unlinked')                      # so far apart that the IDs do not name the same marks
    if r['off'] > .18 or r['told'] < .5 and r['off'] > .06: return dict(r, v='grains', why='own')
    if r['off'] > .12 or r['told'] < .75: return dict(r, v='weak')
    if abs(math.log(s)) < .04: return dict(r, v='card' if abs(math.log(max(g, .01))) < .15 else 'weak', why='rigid')
    if abs(math.log(s)) < .08: return dict(r, v='weak')                                # too little growth to tell a card from a crowd
    return dict(r, v='card' if math.log(max(g, .01)) / math.log(s) > .5 else 'grains', why='grow' if math.log(max(g, .01)) / math.log(s) > .5 else 'size')


def on_boxes(boxes, ids, n, far=6):
    """Votes over all pictures. Where little moves between two pictures, a later one is compared."""
    votes, rows = {}, []
    for i in range(n - 1):
        best = None
        for j in range(i + 1, min(n, i + 1 + far)):
            ks, q = pairs(boxes, ids, i, j)
            if q is None: break
            best = dict(judge(*q), i=i, j=j)
            if best['go'] >= .06: break
        if best: rows.append(best); votes[best['v']] = votes.get(best['v'], 0) + best['n']
    real = {k: v for k, v in votes.items() if k in ('card', 'grains')}
    if not real: return dict(v='still' if votes.get('still') else 'few', rows=rows)
    top = max(real, key=real.get); mine = [r for r in rows if r['v'] == top]
    if real[top] < .65 * sum(real.values()) or len(mine) < 2 and mine[0]['n'] < 5: return dict(v='few', rows=rows, split=real)
    m = lambda k: float(np.median([r[k] for r in mine]))
    out = dict(v=top, rows=rows, pairs=len(mine), n=int(m('n')), s=m('s'), g=m('g'), off=m('off'), told=m('told'))
    if top == 'card': out['say'] = f"{out['n']} marks share one movement over {len(mine)} picture pairs, {vi(100 * out['off'], 0)}% off" + (f": the bunch grows {vi(out['s'])} times and every mark {vi(out['g'])} times" if abs(math.log(out['s'])) >= .08 else ', the bunch keeps its arrangement')
    else: out['say'] = f"the bunch grows {vi(out['s'])} times but every mark only {vi(out['g'])} times over {len(mine)} picture pairs: separate pieces" if mine[0].get('why') == 'size' else f"{out['n']} marks drift apart by {vi(100 * out['off'], 0)}% of the bunch over {len(mine)} picture pairs: every mark goes its own way"
    return out


# ---- on the pixels
def patch(im, box, side=176):
    """Brightness of one region, 0..1, and the scale it was shrunk by."""
    x0, y0 = max(0, int(box[0])), max(0, int(box[1])); q = im[y0:int(box[1] + box[3]), x0:int(box[0] + box[2])].max(-1)
    k = side / max(q.shape); q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
    return q.astype(np.float32) / 255, k


def hull(bs):
    x0, y0 = min(b[0] for b in bs), min(b[1] for b in bs)
    return [x0, y0, max(b[0] + b[2] for b in bs) - x0, max(b[1] + b[3] for b in bs) - y0]


def iou(a, b): return float((a & b).sum() / max((a | b).sum(), 1))


def on_pixels(get, spans, n):
    """spans: {picture: [boxes]} of one part. The region is fixed over a run, so a sliding texture and a moving outline can be told apart."""
    ks, runs = sorted(spans), []
    for k in ks:
        if runs and k == runs[-1][-1] + 1 and len(runs[-1]) < 7: runs[-1].append(k)
        else: runs.append([k])
    out = []
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    for run in runs:
        if len(run) < 2: continue
        R = hull([b for k in run for b in spans[k]]); pad = .08 * max(R[2:]); R = [R[0] - pad, R[1] - pad, R[2] + 2 * pad, R[3] + 2 * pad]
        if min(R[2:]) < 34: continue
        P = [patch(get(k), R) for k in run]; f = P[0][1]; P = [p for p, _ in P]; h, w = P[0].shape
        if min(h, w) < 16 or any(p.shape != (h, w) for p in P): continue
        side = math.hypot(h, w); y, x = np.mgrid[:h, :w].astype(np.float32); M = []
        for p in P:                                                                  # lit part of the region, against its own rim
            rim = np.concatenate([p[0], p[-1], p[:, 0], p[:, -1]]); m = p > min(.92, max(float(np.median(rim)) + .16, .3)); M.append(m)
        path, move, rows = np.zeros((h, w, 2), np.float32), np.zeros((h, w), np.float32), []
        for a, b, ma, mb in zip(P, P[1:], M, M[1:]):
            q = [np.uint8(255 * v) for v in (a, b)]; F = dis.calc(q[0], q[1], None)
            back = cv2.remap(b, x + F[..., 0], y + F[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            grain = np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0), cv2.Sobel(a, cv2.CV_32F, 0, 1)); use = ma & (grain > .12)
            if use.sum() < 60: continue
            u, v = a[use] - a[use].mean(), back[use] - back[use].mean(); hold = float((u * v).sum() / max(np.sqrt((u ** 2).sum() * (v ** 2).sum()), 1e-9))
            A = np.stack([x[use], y[use]], 1); D = F[use]; W = np.ones(len(A)); W0 = None
            for _ in range(5):                                                       # similarity under the flow, wild vectors lose weight
                p0, q0 = A[:, 0] + 1j * A[:, 1], (A + D)[:, 0] + 1j * (A + D)[:, 1]; c0, c1 = (W * p0).sum() / W.sum(), (W * q0).sum() / W.sum()
                z = (W * np.conj(p0 - c0) * (q0 - c1)).sum() / max((W * np.abs(p0 - c0) ** 2).sum(), 1e-9); r = np.abs(q0 - c1 - z * (p0 - c0)); W0 = r; W = 1 / (1 + (r / max(np.median(r), .3)) ** 2)
            go = np.hypot(*D.T); told = 1 - float(np.median(W0) / max(np.median(go), .25)); b0 = c1 - z * c0
            T = np.float32([[z.real, -z.imag, b0.real], [z.imag, z.real, b0.imag]]); mw = cv2.warpAffine(np.uint8(ma), T, (w, h)) > 0
            rows.append(dict(hold=hold, go=float(np.median(go)) / side, told=told, s=abs(z), turn=math.degrees(np.angle(z)), same=iou(ma, mb), carried=iou(mw, mb)))
            if hold > .5: path[use] += F[use]; move[use] += np.hypot(F[..., 0], F[..., 1])[use]
        if not rows: continue
        m = lambda k: float(np.median([r[k] for r in rows])); r = dict(run=[run[0], run[-1]], **{k: m(k) for k in ('hold', 'go', 'told', 's', 'turn', 'same', 'carried')}, scale=f)
        cells = [(slice(j * h // 6, (j + 1) * h // 6), slice(i * w // 6, (i + 1) * w // 6)) for j in range(6) for i in range(6)]
        C = [(path[c].reshape(-1, 2).sum(0), move[c].sum(), (move[c] > 0).sum()) for c in cells]; C = [q for q in C if q[2] > .08 * (h * w / 36) and q[1] > 0]
        r['one_way'] = float(np.median([np.hypot(*q[0]) / q[1] for q in C])) if C else 0.; r['ran'] = float(np.median([q[1] / q[2] for q in C])) / side if C else 0.
        v = np.sum([q[0] for q in C], 0) if C else np.zeros(2); r['way'] = [float(q) for q in v / max(np.hypot(*v), 1e-6)]
        still = iou(M[0], M[-1])                                                      # outline of the first picture against the last one
        r['outline'] = still
        r['v'] = ('redrawn' if r['hold'] < .55 else 'still' if r['go'] < .006 and r['ran'] < .03 else
                  'slide' if still > .72 and r['ran'] > .035 and r['one_way'] > .6 and r['same'] > r['carried'] - .01 and abs(math.log(max(r['s'], .05))) < .07 else
                  'card' if r['told'] > .55 and r['carried'] > .66 else 'grains' if r['told'] < .3 else 'weak')
        out.append(r)
    if not out: return dict(v='few', rows=[])
    votes = {}
    for r in out: votes[r['v']] = votes.get(r['v'], 0) + r['run'][1] - r['run'][0]
    top = max(votes, key=votes.get); mine = [r for r in out if r['v'] == top]; m = lambda k: float(np.median([r[k] for r in mine]))
    if top == 'weak' or votes[top] < .5 * sum(votes.values()): return dict(v='few', rows=out)
    q = dict(v=top, rows=out, s=m('s'), turn=m('turn'), way=[round(m_, 2) for m_ in np.mean([r['way'] for r in mine], 0)], ran=m('ran'), outline=m('outline'), told=m('told'))
    if top == 'slide': q['say'] = f"the outline stays {vi(100 * q['outline'], 0)}% the same while the marks inside run one way over {vi(100 * q['ran'], 0)}% of the length: the mesh stands still, the texture slides"
    if top == 'card': q['say'] = f"the whole drawing shares one movement, {vi(q['s'])} times the size per picture" + (f", turned by {vi(q['turn'], 0)}°" if abs(q['turn']) > 1 else '') + ', the outline goes along: one card'
    if top == 'grains': q['say'] = 'the patches inside go every way'
    if top == 'redrawn': q['say'] = 'two neighbouring pictures cannot be connected: redrawn, or several layers over each other'
    return q


# ---- both
def settle(boxes, pixels, marks):
    """One answer from two measurements. Boxes know the size of each mark, pixels know the outline."""
    b, p = boxes['v'], pixels['v']
    if p == 'slide' and b != 'grains': v, say = 'slide', pixels['say']
    elif p == 'slide': v, say = ('slide', pixels['say']) if pixels['outline'] > .85 else ('few', f"the boxes say separate pieces, the pixels say a sliding texture: look at it with one.py sheet")
    elif b in ('card', 'grains'): v, say = b, boxes['say']
    elif p == 'card' and (marks < 6 or b == 'still'): v, say = p, pixels['say']
    elif p in ('still',) or b == 'still': v, say = 'still', 'outline and marks stand still, only the brightness changes: one card or one mesh'
    else: v, say = 'few', pixels.get('say') or 'too few pictures or marks could be connected, judge by eye'
    return dict(v=v, say=say, boxes={k: q for k, q in boxes.items() if k != 'rows'}, pixels={k: q for k, q in pixels.items() if k != 'rows'})


def reader(images):
    got = {}
    def get(i):
        if i not in got:
            if len(got) > 24: got.pop(next(iter(got)))
            got[i] = cv2.imdecode(np.frombuffer(base64.b64decode(images[i]['src'].split(',', 1)[1]), np.uint8), 1)
        return got[i]
    return get


def measure(tracks, images, members, get=None):
    """members: [[id, [picture, ...]], ...] of one part."""
    boxes, n = {t['id']: t['boxes'] for t in tracks}, len(images); own = {k: [boxes[k][i] if i in fr else None for i in range(n)] for k, fr in members}
    spans = {}
    for k, fr in members:
        for i in fr: spans.setdefault(i, []).append(own[k][i][:4])
    return settle(on_boxes(own, list(own), n), on_pixels(get or reader(images), spans, n), len(own)) if spans else dict(v='few', say='the part has no boxes', boxes=dict(v='few'), pixels=dict(v='few'))


def groups(boxes, ids, n, least=5):
    """Sets of marks that one similarity carries, growth included. Two marks give the move, the rest must follow it."""
    tie = {}
    for i in range(n - 1):
        ks, q = pairs(boxes, ids, i, i + 1)
        if q is None: continue
        P, Q, a, b = q; left = list(range(len(ks))); p, z = P[:, 0] + 1j * P[:, 1], Q[:, 0] + 1j * Q[:, 1]
        while len(left) >= least:
            best = []
            L = np.array(left); wide = np.abs(p[L] - p[L].mean()).mean()
            for m, u in enumerate(left[:40]):
                for w in left[m + 1:41]:
                    if abs(p[u] - p[w]) < .3 * wide: continue
                    f = (z[u] - z[w]) / (p[u] - p[w])
                    if not .4 < abs(f) < 2.6 or abs(np.angle(f)) > .6: continue
                    ok = L[(np.abs(z[L] - f * (p[L] - p[u]) - z[u]) < np.maximum(2.5, .05 * wide)) & (np.abs(np.log(b[L] / np.maximum(a[L], 1) / abs(f))) < max(.1, .5 * abs(math.log(abs(f)))))]          # half way to 'kept its size'
                    if len(ok) > len(best): best = list(ok)
            if len(best) < least: break
            j = judge(P[best], Q[best], a[best], b[best])
            if j['v'] == 'card':
                for u in best:
                    for w in best:
                        if u < w: tie[ks[u], ks[w]] = tie.get((ks[u], ks[w]), 0) + 1
            left = [u for u in left if u not in best]
    out, used = [], set()
    near = {}
    # among dozens of marks five always fit one move by chance. Two pairs of pictures in a row do not lie
    for (u, w), c in tie.items():
        if c < (2 if n > 3 else 1): continue
        near.setdefault(u, {})[w] = c; near.setdefault(w, {})[u] = c
    for k in sorted(near, key=lambda k: -sum(near[k].values())):
        if k in used: continue
        g = {k, *[w for w in near[k] if w not in used]}
        if len(g) >= least: out.append(sorted(g)); used |= g
    return out


def lay(get, spans, r, box, side=300):
    """red: earlier picture carried by the found move. green + blue: later picture. White or grey means they agree."""
    i, j = r['i'], r['j']; a, k = patch(get(i), box, side); b, _ = patch(get(j), box, side); h, w = b.shape; f = r['f']; x0, y0 = max(0, int(box[0])), max(0, int(box[1])); t = r['t'] + f * (x0 + 1j * y0) - (x0 + 1j * y0)
    T = np.float32([[f.real, -f.imag, t.real * k], [f.imag, f.real, t.imag * k]]); q = cv2.warpAffine(a, T, (w, h))
    return [np.dstack([v, v, v]) for v in (a, b)] + [np.dstack([b, b, a]), np.dstack([b, b, q])]


def sheet(get, parts, tracks, n, out):
    rows = []
    B = {t['id']: t['boxes'] for t in tracks}
    for p in parts:
        own = {k: [B[k][i] if i in fr else None for i in range(n)] for k, fr in p['members']}; q = on_boxes(own, list(own), n)['rows'] or []
        spans = {i: [b[i][:4] for b in own.values() if b[i]] for i in range(n)}; spans = {i: v for i, v in spans.items() if v}
        best = max(q, key=lambda r: r['go'] * r['n'], default=None)
        if best:
            ks, z = pairs(own, list(own), best['i'], best['j']); best['f'], best['t'], _ = similarity(z[0], z[1])
        else:
            ks = sorted(spans)
            if len(ks) < 2: continue
            i = ks[len(ks) // 3]; j = next((k for k in ks if k > i), None)
            if j is None: continue
            a, b = hull(spans[i]), hull(spans[j]); f = math.sqrt(b[2] * b[3] / (a[2] * a[3])); best = dict(i=i, j=j, f=f + 0j, t=(b[0] + b[2] / 2 + 1j * (b[1] + b[3] / 2)) - f * (a[0] + a[2] / 2 + 1j * (a[1] + a[3] / 2)))
        R = hull(spans[best['i']] + spans[best['j']]); pad = .1 * max(R[2:]); T = lay(get, spans, best, [R[0] - pad, R[1] - pad, R[2] + 2 * pad, R[3] + 2 * pad])
        row = np.zeros((300, 1224, 3), np.uint8)
        for m, (im, say) in enumerate(zip(T, (f"{p['id']} anh {best['i'] + 1}", f"anh {best['j'] + 1}", 'chong thang', f"chong sau khi doi x{abs(best['f']):.2f}"))):
            im = np.uint8(np.clip(im, 0, 1) * 255); im = cv2.resize(im, None, fx=min(1, 300 / im.shape[1]), fy=min(1, 300 / im.shape[1])); row[:im.shape[0], m * 306:m * 306 + im.shape[1]] = im[:300]; cv2.putText(row, say, (m * 306 + 5, 292), 0, .5, (90, 255, 90), 1, cv2.LINE_AA)
        rows.append(row)
    if not rows: sys.exit('error: no part has two pictures to lay over each other')
    cv2.imencode(Path(out).suffix or '.jpg', np.vstack(rows))[1].tofile(str(out)); print(out, 'column 4: white and grey fit, red and cyan apart do not')


# ---- a texture that slides inside an outline: how fast, how often it repeats
def straight(im, A, B, half):
    """the band around the line A to B laid flat, one column per pixel of the way"""
    A, B = np.array(A, float), np.array(B, float); L = float(np.hypot(*(B - A))); u = (B - A) / L; m = np.array([-u[1], u[0]]); o = A - m * half
    return cv2.warpAffine(im, np.float32([[u[0], m[0], o[0]], [u[1], m[1], o[1]]]), (int(L), int(2 * half)), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)


def corr(X, Y):
    q = float(np.sqrt((X ** 2).sum() * (Y ** 2).sum())); return float((X * Y).sum()) / q if q > 1e-9 else 0.


def speed(X, most):
    """pixels per picture. Lags of 1 to 4 pictures must agree, so a repeating tile cannot pass for a slower one"""
    W = X.shape[1]; best = (-1., 0.)
    for v in np.arange(-most, most + .01, .5):
        got = []
        for k in (1, 2, 3, 4):
            d = int(round(v * k))
            if len(X) <= k + 2 or abs(d) > .6 * W: continue
            got.append(corr(X[:-k, max(0, -d):W - max(0, d)], X[k:, max(0, d):W - max(0, -d)]))
        if len(got) > 1 and np.mean(got) > best[0]: best = (float(np.mean(got)), float(v))
    return best


def first_peak(c, least=.25):
    """first lag where the likeness has fallen and come back nearly as high as it ever does: a small bump inside one tile is not a repeat"""
    low, top = 1., []
    for k in range(1, len(c) - 1):
        low = min(low, c[k])
        if c[k] > max(least, low + .2) and c[k] >= c[k - 1] and c[k] >= c[k + 1]: top.append((k, c[k]))
    return next((k for k, v in top if v > .8 * max(q[1] for q in top)), None)


def scroll(rows):
    """rows: picture by position along the line, brightness of the band. Only what moves is kept: the still outline is subtracted."""
    K = np.asarray(rows, np.float32); n, W = K.shape
    if n < 6 or W < 40: return dict(v='few', say='needs at least 6 pictures in a row and a stretch of 40 px')
    X = K - cv2.GaussianBlur(K, (0, 0), sigmaX=max(8, W / 10), sigmaY=.01); whole = float((X ** 2).mean()); X = X - X.mean(0); left = float((X ** 2).mean())
    if left < max(.6, .04 * whole): return dict(v='still', say='the texture does not change between the pictures: it stands still')
    c, v = speed(X, min(90, .35 * W))
    if c < .3: return dict(v='redrawn', score=round(c, 2), say=f'no shift fits better than {vi(c)}: redrawn, flickering, or more than half a repeat per picture')
    if abs(v) < .75: return dict(v='still', score=round(c, 2), say='the texture stays in place, only the brightness changes')
    ends = [speed(X[:, a:b], min(90, .5 * (b - a))) for a, b in ((0, W // 2), (W // 2, W))]; ends = [q[1] if q[0] > .3 else None for q in ends]
    tile = first_peak([1.] + [corr(X[:, :-d], X[:, d:]) for d in range(1, int(.7 * W))]); beat = first_peak([1.] + [corr(X[:-k], X[k:]) for k in range(1, max(2, 2 * n // 3))])
    out = dict(v='slide', score=round(c, 2), speed=v, near=ends[0], far=ends[1], tile=tile, period=beat, long=W)
    if not tile and beat and abs(v) * beat < 3 * W: out['tile'] = tile = round(abs(v) * beat)
    out['say'] = f"the texture slides {'from A to B' if v > 0 else 'from B to A'}, {vi(abs(v), 1)} px per picture (fit {vi(c)})" + (f"; one repeat is {tile} px, AB holds {vi(W / tile, 1)} of them" if tile else '; no repeat seen, it is longer than this stretch') + (f"; the same picture again after {beat} pictures" if beat else '') + (f"; the half near A {vi(abs(ends[0]), 1)}, the half near B {vi(abs(ends[1]), 1)} px per picture" if None not in ends else '')
    return out


# ---- check of the method on pictures whose answer is known
def fake(kind, n=5, W=420, seed=2):
    """card: a painted burst that is scaled. grains: the same marks fly, their size stays. slide: marks run inside a fixed bar."""
    rnd = np.random.RandomState(seed); K = 16; ang = rnd.uniform(0, 2 * math.pi, K); r = rnd.uniform(35, 80, K); s0 = rnd.uniform(5, 11, K); ims, boxes = [], {f'S{i:02d}': [None] * n for i in range(K)}
    lane = rnd.uniform(-1, 1, K); start = rnd.uniform(0, 1, K); own = rnd.uniform(.5, 2., K)
    for j in range(n):
        im = np.zeros((W, W, 3), np.uint8); k = 1 + .28 * j
        if kind == 'slide': cv2.rectangle(im, (50, 170), (370, 250), (120, 90, 90), -1)
        for i in range(K):
            z = s0[i]
            if kind == 'slide':
                u = (start[i] + .055 * j) % 1; c = (60 + 300 * u, 210 + 30 * lane[i])
            else:
                q = k if kind in ('card', 'same') else 1 + .28 * j * own[i]; c = (W / 2 + r[i] * q * math.cos(ang[i]), W / 2 + r[i] * q * math.sin(ang[i])); z = s0[i] * (k if kind == 'card' else 1)
            cv2.ellipse(im, (int(c[0] * 8), int(c[1] * 8)), (int(z * 8), int(z * 6)), math.degrees(ang[i]) if kind != 'slide' else 0, 0, 360, (200, 230, 255), -1, cv2.LINE_AA, 3)
            boxes[f'S{i:02d}'][j] = [int(c[0] - z), int(c[1] - z), max(2, round(2 * z)), max(2, round(2 * z))]
        ims.append(im)
    return ims, boxes


def selftest():
    for kind, want in (('card', 'card'), ('same', 'grains'), ('grains', 'grains'), ('slide', 'slide')):
        for seed in (2, 5, 9):
            ims, boxes = fake(kind, seed=seed); mem = [[k, list(range(5))] for k in boxes]
            if kind == 'slide': boxes = {'BAR': [[50, 170, 320, 80]] * 5}; mem = [['BAR', list(range(5))]]
            r = measure([dict(id=k, boxes=v) for k, v in boxes.items()], ims, mem, lambda i: ims[i])
            assert r['v'] == want, (kind, seed, r)
    ims, boxes = fake('card'); _, more = fake('same', seed=7); mix = {**boxes, **{'T' + k: v for k, v in more.items()}}
    g = groups(mix, list(mix), 5); assert g and len(g[0]) >= 12 and sum(k.startswith('T') for k in g[0]) <= 2, g
    few = measure([dict(id='A', boxes=[[10, 10, 30, 30], None])], [ims[0]] * 2, [['A', [0]]], lambda i: ims[i]); assert few['v'] == 'few', few
    rng = np.random.default_rng(4); tile = cv2.GaussianBlur(np.tile(rng.normal(0, 1, (1, 70)), 9).astype(np.float32), (0, 0), sigmaX=4, sigmaY=.01)[0]; tile *= 40 / tile.std(); x = np.arange(300); env = 80 * np.exp(-((x - 150) / 90.) ** 2)
    for v in (6.5, -4.):
        r = scroll([env + np.interp((x - v * i) % 70 + 140, np.arange(630), tile) + rng.normal(0, 3, 300) for i in range(30)]); assert r['v'] == 'slide' and abs(r['speed'] - v) < .6 and abs(r['tile'] - 70) < 4, (v, r)
    assert scroll([env + tile[:300] + rng.normal(0, .5, 300) for _ in range(30)])['v'] == 'still' and scroll([env + cv2.GaussianBlur(rng.normal(0, 90, (1, 300)).astype(np.float32), (0, 0), 4)[0] for _ in range(30)])['v'] == 'redrawn'
    im = np.zeros((300, 300), np.uint8); cv2.line(im, (40, 250), (240, 90), 255, 5); s = straight(im, (40, 250), (240, 90), 20); assert s[18:23].mean() > 200 > 20 > s[:8].mean(), s.mean(1)
    print('PASS: speed and repeat of a sliding texture, one card, pieces under one force, pieces with their own speeds, sliding mesh, missing evidence')


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='do', required=True)
    a = sub.add_parser('test'); a.add_argument('folder'); a.add_argument('plan', nargs='?'); a.add_argument('--only')
    a = sub.add_parser('find'); a.add_argument('folder'); a.add_argument('--only')
    a = sub.add_parser('sheet'); a.add_argument('folder'); a.add_argument('out'); a.add_argument('parts'); a.add_argument('plan', nargs='?')
    a = sub.add_parser('scroll'); a.add_argument('folder'); a.add_argument('a'); a.add_argument('b'); a.add_argument('--wide', type=float, default=30, help='half width of the band in pixels'); a.add_argument('--from', dest='first', type=int, default=1); a.add_argument('--to', dest='last', type=int, default=0); a.add_argument('--out', help='picture to look at: across is A to B, down is time. A sliding texture draws slanted stripes')
    sub.add_parser('selftest'); a = ap.parse_args()
    if a.do == 'selftest': return selftest()
    b = Book(a.folder); d = b.need('bbox'); n, get = len(d['files']), reader(d['images'])
    if a.do == 'scroll':
        P, Q = ([float(v) for v in q.split(',')] for q in (a.a, a.b)); fr = range(a.first - 1, min(a.last or n, n))
        rows = [np.median(straight(get(i), P, Q, a.wide).astype(np.float32).max(2), 0) for i in fr]; r = scroll(rows); fps = d.get('fps') or 0
        print(r['say'])
        beat = r.get('period') or r.get('tile') and r['tile'] / abs(r['speed'])
        if r['v'] == 'slide' and beat: print(f"uv.scroll.speed = fps / {vi(beat, 1)} repeats per second ({vi(fps or 30)} fps: {vi((fps or 30) / beat, 1)}), way {'1' if r['speed'] > 0 else '-1'} when u or v rises from A to B")
        if a.out:
            K = np.float32(rows); K = K - cv2.GaussianBlur(K, (0, 0), sigmaX=max(8, K.shape[1] / 10), sigmaY=.01); K = np.clip(128 + 90 * K / (np.abs(K).max() * .5 + 1e-6), 0, 255).astype(np.uint8)
            cv2.imencode('.png', cv2.resize(K, None, fx=2, fy=max(2, 400 // len(K)), interpolation=cv2.INTER_NEAREST))[1].tofile(a.out); print(a.out, 'across is A to B, down is time: a sliding texture gives slanted stripes, a still one upright stripes')
        return
    if a.do == 'find':
        ids = a.only.split(',') if a.only else [t['id'] for t in d['tracks']]; g = groups({t['id']: t['boxes'] for t in d['tracks']}, ids, n)
        for q in g: print(len(q), 'marks move as one card:', ', '.join(q))
        return print(len(g), 'groups. None found through the boxes does not mean separate pieces: run one.py test as well' if not g else 'groups')
    if a.plan:
        import parts as P
        d2 = P.pair(b); raw = json.loads(Path(a.plan).read_text('utf-8-sig')); seen = {t['id']: [i for i, q in enumerate(t['boxes']) if q] for t in d['tracks']}
        parts = [dict(id=p['id'], name=p['name'], carrier=p.get('carrier'), members=[list(P.expand(s, seen, n)) for s in p.get('members', [])]) for p in raw['parts']]
    else: parts = b.need('parts')['parts']
    only = set((a.parts if a.do == 'sheet' else a.only or '').split(',')) - {''}
    parts = [p for p in parts if p['members'] and (not only or p['id'] in only)]
    if a.do == 'sheet': return sheet(get, parts, d['tracks'], n, a.out)
    for p in parts:
        r = measure(d['tracks'], d['images'], p['members'], get); print(f"{p['id']:8} {len(p['members']):3} ID  {SAY[r['v']]:28} {p.get('carrier') or '':8} {p['name'][:34]:34} {r['say']}")


if __name__ == '__main__':
    try:  # what a run prints and draws goes into the record of this step on the shared page
        sys.path.append(str(Path(__file__).resolve().parents[2] / 'vfx-pipeline-visualization' / 'scripts'))
        import journal
        journal.start(__file__)
    except ImportError: pass
    main()
