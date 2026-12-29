"""UV của từng part: cách trải, chiều u và v, nối vòng hay kẹp, trượt ra sao. shape.py gọi, không chạy riêng.

  "uv": {"map": "along", "u": "0 ở gốc nhát, 1 ở lưỡi", "v": "0 mép trong, 1 mép ngoài", "wrap": ["clamp", "clamp"], "tile": [1, 1],
         "scroll": {"axis": "u", "way": 1, "once": true}, "ends": "mờ hai đầu u bằng vertex color", "uv2": "0–1 phủ trọn mesh, để làm mặt nạ"}
"""
import math

LOOP = {'polar', 'spiral', 'wrap'}                                        # u đi trọn vòng rồi gặp lại chính nó
OPEN = {'strip', 'trail', 'tube', 'cone', 'band', 'arc', 'helix', 'wall', 'vortex'}      # có đầu hở: ô chạm mép là thấy vết cắt
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
text = lambda v: isinstance(v, str) and bool(v.strip())


def draft(form, F, does=()):
    kind = (F.get('uv') or ['card'])[0]
    q = dict(map=kind, u='', v='', wrap=['repeat' if kind in LOOP else 'clamp', 'clamp'], tile=[1, 1])
    if 'sweep' in does: q['scroll'] = dict(axis='u' if kind in ('along', 'card', 'grid') else 'v', way=1, once=True)
    elif 'scroll' in does: q['scroll'] = dict(axis='u', way=1, speed=1.); q['wrap'][0] = 'repeat'
    if form in OPEN: q['ends'] = ''
    return q


def check(i, q, F, MAPS, does=(), against=''):
    """(dòng chặn, dòng xem lại) của một part"""
    v, bad, doubt = q.get('uv'), [], []
    allow = F.get('uv') or []
    if isinstance(v, str):
        return [f"{i}: uv giờ là một mục có cấu trúc, không còn là một câu: {{\"map\": \"{allow[0] if allow else 'card'}\", \"u\": …, \"v\": …, \"wrap\": [\"clamp\", \"clamp\"]}}. Xem references/uv.md"], []
    if not isinstance(v, dict):
        return [f'{i}: thiếu uv. Dạng này trải kiểu {", ".join(allow)}, xem references/uv.md'], []
    if set(v) - {'map', 'u', 'v', 'wrap', 'tile', 'scroll', 'ends', 'uv2', 'warp', 'grid', 'pivot', 'note'}:
        bad.append(f"{i}: uv có mục lạ {', '.join(sorted(set(v) - {'map', 'u', 'v', 'wrap', 'tile', 'scroll', 'ends', 'uv2', 'warp', 'grid', 'pivot', 'note'}))}")
    k = v.get('map')
    if k not in MAPS:
        return [*bad, f"{i}: uv.map là một trong {', '.join(MAPS)}"], []
    if k not in allow:
        bad.append(f"{i}: {F['name']} không trải kiểu {k} ({MAPS[k][0].lower()}). Chọn {', '.join(allow)}")
    if not text(v.get('u')) or not text(v.get('v')):
        bad.append(f'{i}: uv.u và uv.v phải nói rõ 0 ở đâu, 1 ở đâu trên vật thật. Mẫu cho {k}: {MAPS[k][1]}')
    w, t = v.get('wrap'), v.get('tile', [1, 1])
    if not (isinstance(w, list) and len(w) == 2 and all(x in ('repeat', 'clamp', 'mirror') for x in w)):
        return [*bad, f'{i}: uv.wrap là [của u, của v], mỗi cái repeat, clamp hoặc mirror'], []
    if not (isinstance(t, list) and len(t) == 2 and all(num(x) and x > 0 for x in t)):
        return [*bad, f'{i}: uv.tile là [số lần lặp theo u, theo v]'], []
    ring = k in LOOP and q['form'] not in ('arc',)
    if ring and w[0] == 'clamp':
        bad.append(f'{i}: u đi trọn vòng mà clamp thì có một đường nối cắt ngang hình. Để repeat')
    if ring and w[0] == 'repeat' and abs(t[0] - round(t[0])) > 1e-6:
        bad.append(f'{i}: u nối vòng mà tile {t[0]:g} thì vân gãy ở chỗ nối. Số lần lặp phải nguyên')
    s = v.get('scroll')
    if s is not None:
        a = s.get('axis') if isinstance(s, dict) else None
        if a not in ('u', 'v') or s.get('way') not in (1, -1) or not (s.get('once') or num(s.get('speed')) and s['speed'] > 0):
            bad.append(f'{i}: uv.scroll là {{"axis": "u" hoặc "v", "way": 1 hoặc -1 là phía vân chạy tới, "speed": số ô mỗi giây}} hoặc "once": true thay cho speed')
        else:
            x = w['uv'.index(a)]
            if s.get('once') and x != 'clamp':
                bad.append(f'{i}: trượt một lượt rồi thôi mà {a} là {x} thì đuôi vân hiện lại ở đầu kia. Để clamp, và chừa biên trong suốt hai đầu ô')
            if not s.get('once') and x == 'clamp':
                bad.append(f'{i}: trượt mãi theo {a} mà clamp thì vân kéo thành sọc. Để repeat, hoặc once')
    if q['form'] in OPEN and not text(v.get('ends')):
        bad.append(f'{i}: đầu hở của mesh cần uv.ends: làm sao không thấy vết cắt (ô chừa biên trong suốt, vertex color mờ hai đầu, mặt nạ ở UV thứ hai)')
    if not text(against):
        if 'scroll' in does and not (s and not s.get('once')):
            bad.append(f'{i}: bước Motion đo ra vân trượt trong đường bao đứng yên, uv.scroll phải có speed')
        if 'sweep' in does and not (s or text(v.get('warp'))):
            bad.append(f'{i}: bước Motion thấy hình lộ dần từ một đầu. Ghi uv.scroll once, hoặc uv.warp là mặt nạ quét')
        if s and not {'scroll', 'sweep', 'fly', 'move', 'follow'} & set(does) and does:
            doubt.append(f"{i}: uv trượt mà bước Motion chỉ thấy {', '.join(does)}")
    return bad, doubt
