"""Đi một vòng quanh từng component: từ góc nào thì part nào mỏng đi, component nào gần như biến mất. shape.py gọi, không chạy riêng.

Mỗi dạng còn thấy bao nhiêu phần diện tích khi nhìn từ một hướng tính được thẳng từ trục của nó. 12 hướng quanh vòng × 5 độ cao.
"""
import math

YAW, PITCH = range(0, 360, 30), (3, 12, 30, 55, 85)                       # sát sàn, thấp, vừa, cao, từ trên
THIN, LOW = .15, .12                                                     # part dưới ngần này là coi như mất; component dưới ngần này so với góc đầy nhất là thủng
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
norm = lambda a: [x / (math.sqrt(dot(a, a)) or 1) for x in a]
cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
WORD = {3: 'sát sàn', 12: 'góc thấp', 30: 'góc vừa', 55: 'góc cao', 85: 'từ trên'}
say = lambda a: f"{WORD[a[1]]}, xoay {a[0]}°"


def eyes(back):
    """Hướng từ vật tới mắt. 0° là phía camera của ref."""
    y0 = math.atan2(back[0], back[2])
    return {(y, p): [math.sin(y0 + math.radians(y)) * math.cos(math.radians(p)), math.sin(math.radians(p)), math.cos(y0 + math.radians(y)) * math.cos(math.radians(p))] for p in PITCH for y in YAW}


def seen(q, n, e):
    """phần diện tích còn thấy của một part có trục n khi nhìn từ hướng e"""
    f = q['form']
    face = abs(dot(n, e)); side = math.sqrt(max(0, 1 - face * face))
    a, b = q.get('size') or [1, 1]
    loose = q.get('place') == 'particles' or q.get('count', 1) >= 6 and (q.get('spread') or q.get('rhythm'))        # cả đám chĩa mọi hướng
    if f in ('sprite', 'card', 'bulge', 'solid', 'prop', 'shell', 'dome'): return 1.
    if f == 'upright': return max(math.sqrt(max(0, 1 - e[1] ** 2)), .1)
    if f in ('strip', 'trail') and (q.get('around') or q.get('bend')): return max(side, .55)
    if f in ('streak', 'spike', 'strip', 'trail', 'plume'): return max(side, .6 if loose else min(1, b / max(a, 1e-6)))
    if f in ('ring', 'disc', 'ground', 'arc'): return max(face, .55 if loose else .02)
    if f == 'cross': return max(side * .85, .1)                             # hai tấm cùng chứa trục: nhìn dọc trục chỉ còn chữ X
    if f == 'flower': return max(side * .85, face)
    if f == 'band':
        v = q.get('lean', 45); v = sum(v) / len(v) if isinstance(v, list) else v; v = math.radians(v)
        return max(.25, abs(math.cos(v)) * abs(e[1]) + abs(math.sin(v)) * math.sqrt(max(0, 1 - e[1] ** 2)) * .64)
    if f == 'cone': return max(side, face * min(1, .8 * b / max(a, 1e-6)))
    if f == 'vortex': return max(face, side * min(1, .7 * b / max(a, 1e-6)))
    if f == 'wall': return max(side, face * .25)
    if f in ('tube', 'helix'): return max(side, face * min(1, .25 * b / max(a, 1e-6)))
    return 1.


LONG = ('streak', 'spike', 'strip', 'trail', 'plume', 'upright', 'cross', 'tube', 'helix')


def end_on(q, n):
    """còn bao nhiêu khi mắt nhìn đúng dọc trục dài của nó. 60 góc cách nhau 30° nên gần như không bao giờ đứng đúng chỗ này."""
    return min(seen(q, n, n), seen(q, n, [-x for x in n]))


def touch(a, b, ends_of, q):
    """part b có che được đầu mút của part a không: tâm nó cách một trong hai đầu không quá cỡ của chính nó"""
    if not ends_of: return False
    (p0, p1), (c, _) = ends_of(a), ends_of(b)
    return min(math.dist(c, p0), math.dist(c, p1)) <= .75 * max(b.get('size') or [0]) + .1


def area(q):
    a, b = q.get('size') or [0, 0]
    f = q['form']
    A = math.pi * (a / 2) ** 2 if f in ('disc', 'vortex', 'dome', 'bulge') else math.pi * max(0, a * b - b * b) if f in ('ring', 'ground') else math.pi * a * b if f == 'wall' else .6 * math.pi * a * b if f in ('arc', 'band') else a * b
    return A * min(q.get('count', 1), 12) ** .5


def tour(rows, back):
    """rows: [(part ID, plan của nó, trục)]. Trả (điểm của component theo góc, góc yếu nhất của từng part)."""
    E = eyes(back)
    part = {i: {a: seen(q, n, e) for a, e in E.items()} for i, q, n in rows}
    body = [(i, q) for i, q, _ in rows if q['form'] != 'ground'] or []
    S = {a: sum(area(q) * part[i][a] for i, q in body) for a in E}
    top = max(S.values(), default=0)
    return {a: round(v / top, 3) if top else 0 for a, v in S.items()} if body else {}, part


def check(plan, group, axis_of, back_of, ends_of=None):
    """(dòng chặn, dòng xem lại, dữ liệu cho trang). ends_of: hai đầu của một part, để biết part của component khác có che được đầu mút không"""
    bad, doubt, page = [], [], dict(parts={}, groups={})
    live = [q for q in plan['parts'] if q['form'] not in ('painted', 'screen')]
    every = {q['id']: q for q in live}
    for g in dict.fromkeys(group[q['id']]['group'] for q in live):
        rows = [(q['id'], q, axis_of(q)) for q in live if group[q['id']]['group'] == g]
        cover, part = tour(rows, back_of(g))
        by = {i: q for i, q, _ in rows}
        for i, v in part.items():
            worst = min(v, key=v.get)
            page['parts'][i] = dict(least=round(v[worst], 2), at=list(worst), rows=[[round(v[y, p], 2) for y in YAW] for p in PITCH])
            q = by[i]
            tip = end_on(q, axis_of(q)) if q['form'] in LONG and not q.get('around') and not q.get('bend') else 1.
            if tip < 1: page['parts'][i]['end'] = round(tip, 2)
            if q['form'] == 'ground' or not (group[i].get('hero') or area(q) > .25 * sum(area(x) for x in by.values())):
                continue
            fill, thin = q.get('fill') or [], str(q.get('thin') or '').strip()
            wrong = [k for k in fill if k not in part and not (k in every and touch(q, every[k], ends_of, q))]
            if wrong:
                bad.append(f"{i}: fill {', '.join(wrong)} không cùng component và cũng không nằm ở đầu nào của part này"); continue
            told = len(thin.split()) >= 5
            if v[worst] >= THIN:
                if tip < THIN and not told and not any(seen(every[k], axis_of(every[k]), axis_of(q)) > .4 for k in fill):
                    doubt.append(f"{i}: 60 góc đều còn thấy, nhưng nhìn đúng dọc trục chỉ còn {tip:.0%}. Ghi fill: part che hai đầu (được lấy ở component khác), hoặc thin: vì sao chấp nhận")
                continue
            lost = [a for a in v if v[a] < THIN]
            view = eyes(back_of(g))
            look = lambda k, a: part[k][a] if k in part else seen(every[k], axis_of(every[k]), view[a])
            hole = [a for a in lost if not any(look(k, a) > .4 for k in fill)]
            if told:
                continue
            if hole and len(lost) < 4:                                       # tấm khóa trục nhìn đúng dọc trục: vật thật cũng chụm lại
                doubt.append(f"{i}: {q['form']} mỏng đi ở {len(lost)}/60 góc ({say(lost[0])}), lúc mắt nhìn đúng dọc trục")
            elif hole:
                helps = [k for k in part if k != i and all(part[k][a] > .4 for a in lost)]
                bad.append(f"{i}: {q['form']} gần như biến mất ở {len(lost)}/60 góc ({say(lost[0])}). " + ('fill chưa đỡ được góc đó. ' if fill else '') + (f"Ghi fill: part nào còn đầy ở góc đó ({', '.join(helps[:4])}). " if helps else 'Chưa part nào đỡ: thêm tấm khóa trục dọc đường đó, xếp tấm chéo, hoặc đổi sang mesh có bề sâu. ') + 'Vật thật cũng mỏng vậy thì ghi thin: vì sao')
        if cover:
            a = min(cover, key=cover.get)
            page['groups'][g] = dict(least=cover[a], at=list(a), rows=[[cover[y, p] for y in YAW] for p in PITCH])
            if cover[a] < LOW:
                bad.append(f"component {g}: {say(a)} chỉ còn {cover[a]:.0%} so với góc đẹp nhất. Cả nhóm toàn tấm phẳng cùng hướng: đổi ít nhất một part lớn sang dạng có bề sâu hoặc khóa trục")
            elif cover[a] < .25:
                doubt.append(f"component {g}: {say(a)} còn {cover[a]:.0%}")
            size = sum(area(q) for q in by.values() if q['form'] != 'ground')
            same = sum(area(q) for q in by.values() if q['form'] in ('sprite', 'card', 'bulge') and q.get('count', 1) < 3)
            if size > .4 and same > .9 * size:
                doubt.append(f'component {g}: gần hết là một hai tấm quay về camera, đi vòng quanh vẫn thấy đúng một hình. Thêm bề sâu: tấm lệch lớp, dải khóa trục, mesh, hoặc nhiều tấm nhỏ trong 3D')
    return bad, doubt, page


def selftest():
    back = [0, .2, 1]
    mk = lambda i, f, s, n, **k: (dict(id=i, form=f, size=s, **k), n)
    part = {k: dict(group='G', hero=k == 'ARC') for k in ('ARC', 'STR', 'RIN', 'CON')}
    def run(*rows):
        ax = {q['id']: n for q, n in rows}
        return check(dict(parts=[q for q, _ in rows]), part, lambda q: norm(ax[q['id']]), lambda g: back)
    lone = run(mk('ARC', 'arc', [3, .8], [0, 1, 0]))
    assert len(lone[0]) == 2, lone[0]                                     # cung nằm ngang một mình: mất ở góc thấp, cả nhóm thủng
    held = run(mk('ARC', 'arc', [3, .8], [0, 1, 0], fill=['STR']), mk('STR', 'strip', [3, .5], [1, 0, 0], around=1.5))
    assert not held[0], held[0]
    assert not run(mk('CON', 'cone', [2, 1.5], [1, 0, 0]))[0] and run(mk('RIN', 'ring', [2, .3], [1, 0, 0]))[0]
    beam, orb = mk('ARC', 'strip', [6, .5], [1, 0, 0]), mk('ORB', 'sprite', [1, 1], [0, 1, 0], pos=[0, 0, 0])
    part['ORB'] = dict(group='H')                                         # tia mảnh: 60 góc không góc nào đứng đúng dọc trục, quả cầu của nhóm khác che đầu nó
    ends = lambda q: (q.get('pos', [0, 0, 0]), [6, 0, 0])
    def beamrun(**k):
        ax = {'ARC': [1, 0, 0], 'ORB': [0, 1, 0]}
        return check(dict(parts=[{**beam[0], **k}, orb[0]]), part, lambda q: ax[q['id']], lambda g: [0, .2, 1], ends)
    assert any('dọc trục' in w for w in beamrun()[1]) and not any('dọc trục' in w for w in beamrun(fill=['ORB'])[1]), beamrun()
    orb[0]['pos'] = [3, 4, 0]; assert any('không nằm ở đầu nào' in w for w in beamrun(fill=['ORB'])[0])
    x = seen(dict(form='cross', size=[2, 1]), [0, 1, 0], [0, 1, 0]); y = seen(dict(form='flower', size=[2, 1]), [0, 1, 0], [0, 1, 0])
    assert x < THIN < .9 < y, (x, y)
    print('ĐẠT: tia nhìn dọc trục bị nhắc, part nhóm khác che đầu tia thì qua, đứng xa thì không; cung một mình bị bắt, có dải đỡ thì qua, nón qua, tấm chéo nhìn dọc trục thì mất còn hoa tấm thì không')


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    selftest()
