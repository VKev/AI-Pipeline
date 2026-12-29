"""Vật đứng đúng chỗ trong không gian, chứ không chỉ đúng ở góc ref. shape.py và cổng d3 gọi.
  python seat.py            tự kiểm

Ở góc ref, mọi điểm trên cùng một tia nhìn trông như nhau. Nên ba thứ sau khớp ảnh hoàn toàn mà xoay ra là lệch:
  1  tấm, quầng bị đẩy tới lui theo hướng nhìn của ref (thường để tách lớp trước sau)
  2  tấm, quầng, nguồn hạt bị dời ngang vì tâm hộp trên ảnh lệch: hộp lệch do bị che, bị cắt, hoặc do vật khác kéo dài nó
  3  điểm gắn đoán độ sâu tùy ý, trong khi trượt dọc tia ảnh của chính nó thì nằm đúng trên đường đi của lực
"""
import math

sub = lambda a, b: [x - y for x, y in zip(a, b)]
add = lambda a, b: [x + y for x, y in zip(a, b)]
mul = lambda a, k: [x * k for x in a]
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
size = lambda a: math.sqrt(dot(a, a))
unit = lambda a: mul(a, 1 / (size(a) or 1))
said = lambda q: len(str(q.get('aside') or '').split()) >= 5
vi = lambda v: f'{v:.2f}'.replace('.', ',')
RADIAL = ('burst', 'recoil')                                                 # luật bay tỏa ra từ một chỗ: chỗ đó phải là điểm gắn
SKIP = ('ground', 'screen', 'painted')                                       # nằm sàn thì foot lo, không hình riêng thì không có chỗ đứng


def px(cam, P):
    q = sub(P, cam['pos']); z = max(1e-6, dot(q, cam['f']))
    return cam['size'][0] / 2 + cam['focal_px'] * dot(q, cam['r']) / z, cam['size'][1] / 2 - cam['focal_px'] * dot(q, cam['u']) / z


def ray(cam, x, y):
    """hướng của tia nhìn qua một điểm ảnh, dài đúng một mét chiều sâu"""
    return add(cam['f'], add(mul(cam['r'], (x - cam['size'][0] / 2) / cam['focal_px']), mul(cam['u'], (cam['size'][1] / 2 - y) / cam['focal_px'])))


def cross_at(cam, x, y, A, axis):
    """tia nhìn qua điểm ảnh đi sát trục (A, axis) nhất ở đâu: (độ sâu, mét dọc trục, khe hở)"""
    d, w = ray(cam, x, y), sub(cam['pos'], A)
    a, b, c, e, h = dot(d, d), dot(d, axis), dot(axis, axis), dot(d, w), dot(axis, w)
    n = a * c - b * b
    if n < 1e-6: return None
    t, s = (b * h - c * e) / n, (a * h - b * e) / n
    return t, s, size(sub(add(cam['pos'], mul(d, t)), add(A, mul(axis, s))))


def draft(cam, A, axis, box, wide):
    """offset nháp. Tâm hộp gần điểm gắn, hoặc gần trục của lực, thì đứng đúng ở đó; chỉ khi ảnh cho thấy rõ là chỗ khác mới dời."""
    x, y = box[0] + box[2] / 2, box[1] + box[3] / 2
    u = px(cam, A)
    if abs(u[0] - x) < .5 * box[2] and abs(u[1] - y) < .5 * box[3]: return [0, 0, 0]
    if axis and (k := cross_at(cam, x, y, A, axis)) and k[0] > .3 and k[2] < .5 * max(wide, .2): return mul(axis, k[1])
    depth = dot(sub(A, cam['pos']), cam['f'])
    return sub(add(cam['pos'], mul(ray(cam, x, y), depth)), A)


def part(q, A, axis, cam, box):
    """(dòng chặn, dòng xem lại) cho chỗ đứng của một part. axis: đường đi của lực qua điểm gắn, None nếu không có"""
    bad, doubt, i = [], [], q['id']
    for key in ('offset', 'toOffset'):
        o = q.get(key) or [0, 0, 0]; n = size(o)
        if n < .04 or q['form'] in SKIP or key == 'toOffset' and q.get('to') is None: continue
        if axis and abs(dot(o, axis)) > .97 * n: continue                    # trượt dọc đường đi của lực: chỗ đứng thật
        look = unit(sub(add(A, mul(o, .5)), cam['pos'])) if key == 'offset' else cam['f']
        if abs(dot(o, look)) > .85 * n:
            bad.append(f"{i}: {key} đẩy {vi(n)} m theo đúng hướng nhìn của camera ref. Góc ref không thấy gì, xoay ra là nó rời khỏi chỗ. Để {key} [0, 0, 0]. Muốn nó vẽ trước hay sau lớp khác thì ghi bias (mét, kéo về phía mắt đang nhìn). Vật thật sự ở chỗ khác thì cho nó một điểm gắn riêng")
            continue
        if key == 'toOffset' or said(q): continue
        side = sub(o, mul(axis, dot(o, axis))) if axis else o
        if size(side) <= max(.06, .06 * max(q.get('size') or [0])): continue
        where = 'trục của lực' if axis else f"điểm gắn {q.get('anchor')}"
        if box:
            u = px(cam, A); mid = abs(u[0] - box[0] - box[2] / 2) < .25 * box[2] and abs(u[1] - box[1] - box[3] / 2) < .25 * box[3]
        else: mid = True
        if mid: bad.append(f"{i}: đứng lệch {where} {vi(size(side))} m, mà đứng đúng ở đó cũng khớp ảnh. Tâm hộp lệch vì bị che, bị cắt hoặc có vật khác kéo dài hộp. Để offset [0, 0, 0], hoặc ghi aside: ảnh nào cho thấy nó thật sự lệch")
        else: doubt.append(f"{i}: đứng lệch {where} {vi(size(side))} m. Đúng là chỗ khác thì ghi aside: vì sao, độ sâu lấy từ đâu")
    return bad, doubt


def anchors(raw, s, used, cam_of):
    """điểm gắn có độ sâu đoán: trên tia ảnh của nó có chỗ nào nằm đúng đường đi của lực đẩy không"""
    bad = []
    for v in s.get('vectors') or []:
        if v['kind'] != 'push' or not v.get('to'): continue
        A, B = s['anchors'][v['anchor']], s['anchors'][v['to']]; L = size(sub(B, A)); axis = unit(sub(B, A))
        for k, group in used.items():
            q = raw['anchors'].get(k) or {}
            if k in (v['anchor'], v['to']) or 'depth' not in q or said(q): continue
            P, cam = s['anchors'][k], cam_of(group); r = sub(P, A); side = size(sub(r, mul(axis, dot(r, axis))))
            c = cross_at(cam, *q['px'], A, axis)
            if c and c[0] > .3 and side > max(.15, .03 * L) and c[2] < .5 * side and -.3 * L < c[1] < 1.3 * L:
                at = add(A, mul(axis, c[1])); far = dot(sub(at, cam['pos']), cam['f'])
                bad.append((k, f"điểm gắn {k} lệch đường đi của {v['id']} {vi(side)} m, trong khi cùng điểm ảnh đó ở độ sâu {vi(far)} m thì chỉ còn cách {vi(c[2])} m. Độ sâu đang lùi theo hướng nhìn của ref. Vật đứng sau hay trước đích thì lùi theo hướng của {v['id']}, hoặc ghi aside vào điểm gắn: vì sao nó thật sự lệch"))
    return bad


def springs(s):
    """nguồn của đám hạt tỏa ra phải nằm ở điểm gắn"""
    out, by = [], {}
    for it in s.get('items') or []:
        if it.get('emitter') and it.get('path'): by.setdefault((it['comp'], it['emitter']), []).append(it['path'][0][1:4])
    for c in s['components']:
        for e in c.get('emitters') or []:
            q = by.get((c['id'], e['id'])) or []
            if e.get('law') not in RADIAL or len(q) < 4 or c.get('kick'): continue
            A = s['anchors'][e.get('at') or c['anchor']]; mid = [sorted(p[j] for p in q)[len(q) // 2] for j in range(3)]; d = size(sub(mid, A))
            if d > max(.15, .2 * (e.get('radius') or 0), 1.5 * (e.get('core') or 0)): out.append((e['id'], f"{c['id']}.{e['id']}: nguồn phun lệch điểm gắn {vi(d)} m, nhìn từ góc khác thì hạt tóe ra từ khoảng không"))
    return out


def scan(plan, raw, s, parts, cam_of):
    """(dòng chặn [(ID, câu)], dòng xem lại [(ID, câu)]) cho cả effect"""
    P, C, bad, doubt, used = {p['id']: p for p in parts}, {c['id']: c for c in s['components']}, [], [], {}
    for q in plan:
        if q['id'] not in P or q.get('anchor') not in s['anchors']: continue
        g = P[q['id']]['group']; c = C.get(g) or {}; used.setdefault(q['anchor'], g)
        if q.get('to') in s['anchors']: used.setdefault(q['to'], g)
        if q.get('place') == 'particles': continue
        A = s['anchors'][q['anchor']]; far = s['anchors'].get(c.get('toward')); axis = unit(sub(far, s['anchors'][c['anchor']])) if far else None
        if not axis:                                                         # nhóm ở đích: đường của lực đánh tới vẫn đi qua điểm gắn này
            v = next((v for v in s.get('vectors') or [] if v['kind'] == 'push' and q['anchor'] in (v['anchor'], v.get('to'))), None); axis = v and v.get('dir')
        u = [b for b in P[q['id']].get('union') or [] if b]
        x, y = part(q, A, axis, cam_of(g), max(u, key=lambda b: max(b[2:4])) if u else None)
        bad += [(q['id'], w) for w in x]; doubt += [(q['id'], w) for w in y]
    for c in s['components']:
        for e in c.get('emitters') or []:
            if e.get('at'): used.setdefault(e['at'], c['id'])
        used.setdefault(c['anchor'], c['id'])
    return bad + anchors(raw, s, used, cam_of) + springs(s), doubt


def test():
    f = unit([0, -.47, -.88]); r = [1, 0, 0]; u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    cam = dict(pos=[0, 7, 13], f=f, r=r, u=u, focal_px=1100, size=[1280, 714]); A, B = [-4., 1., 4.], [0., 1., 0.]; axis = unit(sub(B, A)); a = px(cam, A)
    box = [a[0] - 90, a[1] - 80, 200, 180]; q = dict(id='Q', form='sprite', anchor='A', size=[1.8, 1.8]); look = unit(sub(A, cam['pos']))
    assert 'hướng nhìn' in part({**q, 'offset': mul(look, .3)}, A, axis, cam, box)[0][0]
    assert 'đứng đúng ở đó' in part({**q, 'offset': mul(cam['r'], .3)}, A, axis, cam, box)[0][0]
    assert part({**q, 'offset': mul(axis, .5)}, A, axis, cam, box) == ([], []) and part({**q, 'offset': [0, 0, 0]}, A, axis, cam, box) == ([], [])
    assert draft(cam, A, axis, box, 1.8) == [0, 0, 0]
    m = add(A, mul(axis, 2.5)); x, y = px(cam, m); o = draft(cam, A, axis, [x - 20, y - 20, 40, 40], .4); assert size(sub(add(A, o), m)) < .05, o
    P = add(B, mul(unit(sub(B, cam['pos'])), 1.3)); s = dict(anchors=dict(A=A, B=B, K=P), vectors=[dict(id='F0', kind='push', anchor='A', to='B')]); raw = dict(anchors=dict(K=dict(px=list(px(cam, P)), depth=dot(sub(P, cam['pos']), cam['f']))))
    assert anchors(raw, s, dict(K='G'), lambda g: cam), 'lùi theo hướng nhìn phải bị bắt'
    P = add(B, mul(axis, 1.3)); s['anchors']['K'] = P; raw['anchors']['K'].update(px=list(px(cam, P)), depth=dot(sub(P, cam['pos']), cam['f'])); assert not anchors(raw, s, dict(K='G'), lambda g: cam), 'lùi theo hướng tia là đúng'
    fly = lambda d: [dict(comp='G', emitter='E', path=[[0, *add(B, d), .1, 1]]) for _ in range(6)]; C = [dict(id='G', anchor='B', emitters=[dict(id='E', law='burst', radius=1.)])]
    assert springs(dict(anchors=dict(B=B), components=C, items=fly([.4, .3, 0]))) and not springs(dict(anchors=dict(B=B), components=C, items=fly([.05, 0, 0])))
    print('ĐẠT: đẩy theo hướng nhìn, dời theo tâm hộp, điểm gắn lùi theo tia ảnh, nguồn hạt lệch đều bị bắt; trượt dọc trục lực thì qua')


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8'); test()
