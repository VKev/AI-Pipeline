"""Group tracked VFX components into the parts an artist would build.

  parts.py init   INPUT_DIR PLAN.json   measure every ID, draft a plan and PLAN.tsv
  parts.py check  INPUT_DIR PLAN.json [--sheet OUT.png]   validate, list doubts, show members side by side
  parts.py render INPUT_DIR PLAN.json [--library LIB]     write the Part step of the shared page
  parts.py plan   INPUT_DIR PLAN.json   recover the plan of the current page

The shared page is INPUT_DIR/.output/vfx-pipeline-visualization.html. It must already hold BBox and Motion.
"""
import argparse, base64, io, json, math, re, statistics, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'vfx-pipeline-visualization' / 'scripts'))
try:
    from book import Book
except ImportError:
    sys.exit('The skill vfx-pipeline-visualization must sit next to vfx-parts: every VFX skill writes into its page.')

# code: name, meaning, evidence from 367 library effects (see references/split-rules.md)
RULES = {
 'look':   ('Khác hình', 'Hình dáng hoặc texture khác nhau, một material không vẽ được cả hai.', '88% cặp part trong cùng hiệu ứng dùng texture khác nhau.'),
 'shape':  ('Khác kiểu dựng', 'Tấm dán đất, vòng, tia kéo dài, vệt nối và khối quay về camera cần mesh hoặc renderer riêng.', '78% cặp part khác mesh hoặc kiểu render.'),
 'clock':  ('Khác đồng hồ', 'Sinh, sống hoặc tắt khác nhau: chớp rất ngắn, thân, tàn dư, đợt sau.', '184/209 hiệu ứng từ 4 part trở lên có part sống lâu gấp 2,5 lần part khác.'),
 'motion': ('Khác chuyển động', 'Văng ra, rơi, bốc lên, nở tròn hay đứng yên cần luật vận tốc riêng.', '31% cặp part khác tốc độ trên 2,5 lần.'),
 'colour': ('Khác màu, blend', 'Phần phát sáng HDR, quầng cộng sáng và phần tối che nền không chung material. Màu trong một part gần như cố định.', '52% cặp part khác sắc màu, 23% khác blend. Ba phần tư part nhiều hạt không đổi sắc giữa các hạt.'),
 'size':   ('Khác cỡ hạt', 'Chênh lệch cỡ lớn hơn mức random thường thấy trong một emitter.', 'Trong một part, hạt lớn gấp 1,4 lần hạt nhỏ (trung vị), ba phần tư part không quá 2,4 lần.'),
 'anchor': ('Khác điểm gắn', 'Nòng súng, đường đạn, chỗ trúng và mặt đất là các prefab riêng.', '136/278 chiêu có prefab trúng đòn tách riêng.'),
 'layer':  ('Lớp chồng', 'Cùng chỗ, cùng dáng nhưng là lõi, thân, viền hoặc quầng, để chỉnh màu và thời gian độc lập.', '53/306 hiệu ứng chồng hai part cùng mesh và texture, chỉ khác màu.'),
 'copy':   ('Bản sao đặt tay', 'Cùng asset nhưng hướng, chỗ đặt hoặc góc xoay do người làm chọn, không random.', '80/306 hiệu ứng có bản sao chỉ khác vị trí hoặc góc.'),
}
# where the detail of a part comes from: code, name
# a first guess for vfx-texture, which decides. Textures are grey, so 'painted' means drawn detail, never colour
SURFACE = {'painted': 'Texture xám vẽ nét', 'ramp': 'Texture xám, màu đổi theo tuổi', 'noise': 'Nhiễu ghép liền', 'shader': 'Chỉ shader', 'mesh': 'Chỉ mesh hoặc đường 3D'}
ID = re.compile(r'[A-Za-z0-9_-]{1,12}')

def check(ok, msg):
    if not ok: raise ValueError(msg)

def text(v): return isinstance(v, str) and bool(v.strip())

def pair(book):
    b, m = book.need('bbox', 'motion')
    role = {t['id']: t for t in m['tracks']}
    check(b['files'] == m['files'] and [t['id'] for t in b['tracks']] == list(role), 'The Motion step belongs to another BBox step. Run vfx-motion again.')
    for t in b['tracks']:
        check(t['boxes'] == role[t['id']]['boxes'], f"{t['id']} differs between the BBox and Motion steps. Run vfx-motion again.")
        t['role'] = role[t['id']]['role']
    b['origin'] = m['origin']
    b['big'] = [c for c in (m.get('space') or {}).get('components', []) if c.get('members')]  # big components of the 3D motion, reused as groups
    return b

# ---- measurements
def centre(b): return b[0] + b[2] / 2, b[1] + b[3] / 2
def scale(b): return max(b[2], b[3])  # longest side, like the library measurements
def spread(v):
    """Tenth to ninetieth percentile ratio."""
    v = sorted(v)
    return v[min(len(v) - 1, int(.9 * len(v)))] / max(v[int(.1 * len(v))], .01)

def tint(im, b):
    """Mean colour of the pixels that stand out most from a thin frame around the box, and whether they are lighter."""
    x, y, w, h = b[:4]
    big = im.crop((x - 3, y - 3, x + w + 3, y + h + 3))
    if max(big.size) > 90: big.thumbnail((90, 90))
    W, H = big.size
    px = list(big.get_flattened_data() if hasattr(big, 'get_flattened_data') else big.getdata())
    rim = [p for i, p in enumerate(px) if i % W < 2 or i % W >= W - 2 or i // W < 2 or i // W >= H - 2]
    bg = [statistics.median(c) for c in zip(*rim)]
    px.sort(key=lambda p: -sum(abs(a - c) for a, c in zip(p, bg)))
    top = [sum(c) / len(c) for c in zip(*px[:max(1, len(px) // 4)])]
    lum = lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2]
    d = lum(top) - lum(bg)
    tone = 'dark' if d < -12 else 'hot' if d > 0 and top[0] - top[2] > 45 else 'pale'
    return '#%02x%02x%02x' % tuple(int(v) for v in top), tone

def decode(d):
    return [ImageOps.exif_transpose(Image.open(io.BytesIO(base64.b64decode(i['src'].split(',', 1)[1])))).convert('RGB') for i in d['images']]

def measure(d, pics):
    ox, oy = d['origin']
    out = {}
    for t in d['tracks']:
        seen = [i for i, b in enumerate(t['boxes']) if b]
        bs = [t['boxes'][i] for i in seen]
        step, away = [], []
        for i in seen:
            if i + 1 in seen:
                a, b = centre(t['boxes'][i]), centre(t['boxes'][i + 1])
                step.append(math.dist(a, b)); away.append(math.dist(b, (ox, oy)) - math.dist(a, (ox, oy)))
        cols = [tint(pics[i], t['boxes'][i]) for i in seen]
        lead = max(range(len(bs)), key=lambda k: bs[k][2] * bs[k][3])
        out[t['id']] = dict(seen=seen, size=statistics.median(map(scale, bs)), long=statistics.median(max(b[2], b[3]) / min(b[2], b[3]) for b in bs),
                            step=statistics.median(step) if step else None, away=statistics.median(away) if away else None,
                            colour=cols[lead][0], tone=cols[lead][1], tones=[c[1] for c in cols], at=centre(bs[0]),
                            doubt=sum(len(b) > 4 and b[4].startswith('?') for b in bs))
    return out

# ---- plan
def expand(spec, seen, n):
    """'L01' is every observation, 'L01@1-3' or 'L01@2,5' only those image numbers."""
    m = re.fullmatch(r'([A-Za-z0-9_-]{1,12})(?:@([\d,-]+))?', spec) if isinstance(spec, str) else None
    check(m and m[1] in seen, f'Unknown member {spec}')
    if not m[2]: return m[1], list(seen[m[1]])
    want = set()
    for r in m[2].split(','):
        q = re.fullmatch(r'(\d+)(?:-(\d+))?', r)
        check(q and 1 <= int(q[1]) <= int(q[2] or q[1]) <= n, f'Invalid image range in {spec}')
        want.update(range(int(q[1]) - 1, int(q[2] or q[1])))
    got = sorted(want & set(seen[m[1]]))
    check(got, f'{spec} selects no observation')
    return m[1], got

def resolve(d, plan, facts):
    """Validate the plan. Returns parts with members, a box per image, and the excluded list."""
    n = len(d['files'])
    seen = {k: f['seen'] for k, f in facts.items()}
    boxes = {t['id']: t['boxes'] for t in d['tracks']}
    check(text(plan.get('title')) and isinstance(plan.get('notes', ''), str), 'Invalid title or notes')
    groups = [g['id'] for g in plan['groups']]
    check(groups and len(set(groups)) == len(groups) and all(text(g['name']) for g in plan['groups']), 'Invalid groups')
    owner = {}
    def claim(specs, who):
        out = []
        for s in specs:
            k, fr = expand(s, seen, n)
            for i in fr:
                check((k, i) not in owner, f'{k} in image {i + 1} belongs to both {owner.get((k, i))} and {who}')
                owner[k, i] = who
            out.append([k, fr])
        return out
    parts, ids = [], set()
    for p in plan['parts']:
        k = p['id']
        check(ID.fullmatch(k) and k not in ids and k not in seen, f'Invalid, repeated or bbox ID used for part {k}')
        ids.add(k)
        check(p['group'] in groups, f'{k}: unknown group {p["group"]}')
        for f in ('name', 'shape', 'texture', 'motion'): check(text(p.get(f)), f'{k}: write {f}')
        check(p.get('blend') in ('additive', 'alpha', 'alpha-hdr'), f'{k}: blend is additive, alpha or alpha-hdr')
        check(p.get('confidence') in ('high', 'medium', 'low'), f'{k}: confidence is high, medium or low')
        check(type(p.get('order')) == int, f'{k}: order is an integer, 0 is drawn first')
        why = p.get('split')
        check(isinstance(why, list) and why, f'{k}: give at least one split reason')
        for w in why: check(isinstance(w, list) and len(w) == 2 and w[0] in RULES and text(w[1]), f'{k}: a split reason is [code, text], codes {", ".join(RULES)}')
        c = p.get('clock')
        check(isinstance(c, list) and len(c) == 3 and all(isinstance(v, (int, float)) for v in c) and c[0] <= c[1] <= c[2] and c[0] < c[2], f'{k}: clock is [start, peak, end] in image numbers')
        mem = claim(p.get('members', []), k)
        # optional: solid form, source of the detail, drawing style, details painted into the texture instead of having a part
        for f in ('form', 'style'): check(p.get(f) is None or text(p[f]), f'{k}: {f} is text')
        sf = p.get('surface')
        check(sf is None or (isinstance(sf, list) and len(sf) == 2 and sf[0] in SURFACE and text(sf[1])), f'{k}: surface is [code, reason], codes {", ".join(SURFACE)}')
        inside = {m[0] for m in mem}
        allowed = {*STROKES, *(q for f in d.get('families', []) for q in f['anatomy'])}
        check(p.get('pieces') is None or (isinstance(p['pieces'], dict) and set(p['pieces']) <= allowed), f'{k}: pieces has the keys {", ".join(sorted(allowed))}')
        check(p.get('hero') in (None, True, False), f'{k}: hero is true or left out')
        check(p.get('shapes') is None or (isinstance(p['shapes'], list) and all(map(text, p['shapes']))), f'{k}: shapes is a list, one line per distinct silhouette')
        check(p.get('joins') is None or (isinstance(p['joins'], list) and all(isinstance(j, dict) and text(j.get('to')) and text(j.get('how')) for j in p['joins'])), f'{k}: joins is a list of {{"to": part ID, "how": ...}}')
        check(p.get('stages') is None or (isinstance(p['stages'], dict) and set(p['stages']) <= {'birth', 'peak', 'fade'} and all(map(text, p['stages'].values()))), f'{k}: stages has birth, peak, fade, one line of silhouette each')
        for q in p.get('painted') or []:
            check(isinstance(q, dict) and q.get('ids') and text(q.get('how')) and set(q['ids']) <= inside, f'{k}: painted needs ids that are members of this part, and how')
        own = p.get('boxes') or [None] * n
        check(isinstance(own, list) and len(own) == n, f'{k}: boxes needs one entry per image')
        for i, b in enumerate(own):
            W, H = d['images'][i]['w'], d['images'][i]['h']
            check(b is None or (len(b) == 4 and all(type(v) == int for v in b) and b[0] >= 0 and b[1] >= 0 and b[2] > 0 and b[3] > 0 and b[0] + b[2] <= W and b[1] + b[3] <= H), f'{k}: invalid box in image {i + 1}')
        if not mem: check(any(own) and text(p.get('note')), f'{k}: an inferred part needs boxes and a note that explains the evidence')
        if len({m[0] for m in mem}) > 1: check(text(p.get('merge')), f'{k}: explain why its members share one part')
        union = []
        for i in range(n):
            q = [boxes[m][i] for m, fr in mem if i in fr] + ([own[i]] if own[i] else [])
            union.append([min(b[0] for b in q), min(b[1] for b in q), max(b[0] + b[2] for b in q) - min(b[0] for b in q), max(b[1] + b[3] for b in q) - min(b[1] for b in q)] if q else None)
        lit = [i + 1 for i, b in enumerate(union) if b]
        check(p.get('unseen') is None or (text(p['unseen']) and not mem), f'{k}: unseen is the reason why no picture shows this part, only for a part without members')
        check(p.get('unseen') or (c[0] <= lit[0] and c[2] >= lit[-1]), f'{k}: clock {c} does not cover images {lit}')
        parts.append({**{f: p.get(f) for f in ('id', 'group', 'name', 'shape', 'texture', 'motion', 'blend', 'confidence', 'order', 'split', 'clock', 'boxes')},
                      **{f: p[f] for f in ('form', 'surface', 'style', 'painted', 'pieces', 'hero', 'shapes', 'joins', 'unseen', 'stages') if p.get(f)},
                      'merge': p.get('merge', ''), 'note': p.get('note', ''), 'like': p.get('like', []), 'members': mem, 'union': union})
    out = []
    for e in plan.get('exclude', []):
        check(text(e.get('why')), 'Every exclusion needs a reason')
        out.append(dict(why=e['why'], members=claim(e['ids'], 'the excluded list')))
    left = {}
    for k, fr in seen.items():
        for i in fr:
            if (k, i) not in owner: left.setdefault(k, []).append(i + 1)
    for p in plan['parts']:
        for j in p.get('joins') or []: check(j['to'] in ids, f"{p['id']}: joins names an unknown part {j['to']}")
    for g in plan['groups']:
        for s in g.get('stack') or []: check(isinstance(s, dict) and text(s.get('name')) and text(s.get('how')) and len(s.get('layers', [])) > 1 and set(s['layers']) <= ids, f"group {g['id']}: stack is [{{name, layers: part IDs from back to front, how: what covers what and what shows through}}]")
    check(not left, 'Observations without a part: ' + ', '.join(f'{k}@{",".join(map(str, v))}' for k, v in left.items()))
    return parts, out

# how much of a source is used again, from the whole arrangement down to the grain (see references/reuse.md)
LEVELS = {'component': 'Cả component', 'part': 'Một part', 'drawing': 'Cùng hình vẽ', 'mesh': 'Cùng mesh', 'noise': 'Cùng nhiễu, mask'}
CHANGES = {'rotate', 'scale', 'stretch', 'mirror', 'delay', 'speed', 'tint', 'crop', 'age'}

def reuse(plan, parts, issues):
    """One source, many places. Returns the checked list, and for every part that is a copy: [part, source part, reuse id, level]."""
    rows, by, groups = plan.get('reuse'), {p['id']: p for p in parts}, {g['id'] for g in plan['groups']}
    check(rows is None or isinstance(rows, list), 'reuse is a list, see references/reuse.md')
    links, seen = [], set()
    for r in rows or []:
        k = r.get('id')
        check(isinstance(k, str) and ID.fullmatch(k) and k not in seen, f'reuse: invalid or repeated id {k}')
        seen.add(k)
        check(r.get('level') in LEVELS, f'{k}: level is one of {", ".join(LEVELS)}')
        whole = r['level'] == 'component'; field, home = ('group', groups) if whole else ('part', by)
        check(text(r.get('name')) and text(r.get('same')), f'{k}: write name, and same: the odd marks that both places show')
        check(r.get('confidence') in ('high', 'medium', 'low'), f'{k}: confidence is high, medium or low')
        check(r.get('source') in home, f"{k}: source is the ID of a {field}, got {r.get('source')}")
        uses = r.get('uses')
        check(isinstance(uses, list) and uses and all(isinstance(u, dict) for u in uses), f'{k}: uses lists every place')
        for u in uses:
            check(u.get(field) in home and text(u.get('where')), f'{k}: every use needs {field} and where')
            c = u.get('change') or {}
            check(isinstance(c, dict) and set(c) <= CHANGES, f'{k}: change has the keys {", ".join(sorted(CHANGES))}')
            for f in ('rotate', 'scale', 'delay', 'speed'): check(f not in c or isinstance(c[f], (int, float)) and not isinstance(c[f], bool), f'{k}: {f} is a number')
            if whole:
                m = u.get('map') or {}
                check(isinstance(m, dict) and all(a in by and b in by and by[a]['group'] == u['group'] and by[b]['group'] == r['source'] for a, b in m.items()), f"{k}: map is {{part here: part of {r['source']}}}")
                if u['group'] != r['source'] and not m: issues.append([u['group'], 'copy', f'{k}: chưa ghi map, bước sau không biết part nào ở đây là bản sao của part nào.'])
                links += [[a, b, k, r['level']] for a, b in m.items() if a != b]
            else:
                own = {i for i, _ in by[u['part']]['members']}
                check(set(u.get('ids') or []) <= own, f"{k}: ids must be members of {u['part']}")
                if u['part'] != r['source']: links.append([u['part'], r['source'], k, r['level']])
        places = {(u.get(field), tuple(u.get('ids') or []), u['where']) for u in uses} | ({(r['source'],)} if not any(u.get(field) == r['source'] for u in uses) else set())
        if len(places) < 2: issues.append([r['source'], 'copy', f'{k}: chỉ có một chỗ dùng. Ghi đủ mọi chỗ, hoặc bỏ mục này.'])
    if rows is None: issues.append(['-', 'copy', 'Chưa xét component nào được dùng lại. Đọc references/reuse.md rồi ghi reuse; không có thì ghi reuse [] kèm reuseNote.'])
    elif not rows and not text(plan.get('reuseNote')): issues.append(['-', 'copy', 'reuse để trống mà chưa ghi reuseNote: đã so những cặp nào.'])
    told = {q for a, b, *_ in links for q in (a, b)} | {u.get('part') for r in rows or [] for u in r['uses']}
    note = str(plan.get('reuseNote') or '')
    for p in parts:
        if rows is not None and any(w[0] == 'copy' for w in p['split']) and p['id'] not in told: issues.append([p['id'], 'copy', 'Tách vì là bản sao mà chưa có trong reuse: bản gốc là part nào?'])
    if rows is not None:
        fam = {}
        for p in parts:
            for f in p.get('family') or []: fam.setdefault(f, []).append(p['id'])
        for f, q in fam.items():
            left = [i for i in q if i not in told and i not in note]
            if len(q) > 1 and left: issues.append([left[0], 'copy', f'Họ {f} có {len(q)} part ({", ".join(q)}). Đã so {", ".join(left)} với part còn lại chưa? Trùng thì ghi reuse, khác thì nêu ID trong reuseNote.'])
    return rows or [], links

def review(parts, facts, role, n):
    """Doubts, not errors. Thresholds are what the library puts inside one part."""
    out = []
    for p in parts:
        drawn = {k for q in p.get('painted', []) for k in q['ids']}            # strokes inside a texture are not particles
        ids = [m[0] for m in p['members'] if m[0] not in drawn] or [m[0] for m in p['members']]
        if not ids: continue
        f = [facts[k] for k in ids]
        p['facts'] = dict(ids=len(set(ids)), size=round(statistics.median(x['size'] for x in f), 1), spread=round(spread([x['size'] for x in f]), 1),
                          long=round(statistics.median(x['long'] for x in f), 1), colour=max(f, key=lambda x: x['size'])['colour'],
                          step=(lambda v: round(statistics.median(v), 1) if v else None)([x['step'] for x in f if x['step'] is not None]), doubt=sum(x['doubt'] > 0 for x in f))
        if len(ids) >= 5 and p['facts']['spread'] > 2.4: out.append([p['id'], 'size', f"Cỡ hạt chênh {p['facts']['spread']:g} lần, kho thường dưới 2,4 lần."])
        first = [t for k, fr in p['members'] for t in [facts[k]['tones'][facts[k]['seen'].index(fr[0])]]]
        hot, dark = first.count('hot') / len(first), first.count('dark') / len(first)
        if min(hot, dark) >= .2: out.append([p['id'], 'colour', f'{hot:.0%} thành phần sáng ấm và {dark:.0%} tối hơn nền ở lần đầu thấy.'])
        start = sorted(fr[0] for _, fr in p['members'])
        late = [k for k, fr in p['members'] if fr[0] - start[0] >= 2]
        if len(late) >= max(2, .2 * len(ids)): out.append([p['id'], 'clock', f'{len(late)} thành phần xuất hiện muộn hơn từ 2 ảnh: {", ".join(late[:8])}.'])
        kinds = sorted({role[k] for k in ids})
        if len(kinds) > 1: out.append([p['id'], 'motion', 'Gộp nhiều vai trò motion: ' + ', '.join(kinds) + '.'])
        lit = [i for i, b in enumerate(p['union']) if b]
        gap = [str(i + 1) for i in range(lit[0], lit[-1]) if not p['union'][i]]
        if gap: out.append([p['id'], 'clock', 'Đứt quãng ở ảnh ' + ', '.join(gap) + '.'])
    for i, a in enumerate(parts):
        for b in parts[:i]:
            if a['group'] != b['group'] or not a['members'] or not b['members'] or a['shape'] != b['shape'] or a['blend'] != b['blend']: continue
            x, y = a['facts']['size'], b['facts']['size']
            meet = min(a['clock'][2], b['clock'][2]) - max(a['clock'][0], b['clock'][0]) >= .6 * min(a['clock'][2] - a['clock'][0], b['clock'][2] - b['clock'][0])
            told = any(b['id'] in w[1] for w in a['split']) or any(a['id'] in w[1] for w in b['split'])
            if meet and max(x, y) < 1.67 * min(x, y) and not told: out.append([a['id'], 'look', f"Cùng kiểu dựng, blend, cỡ và đồng hồ với {b['id']}. Nêu rõ khác biệt hoặc gộp."])
    return out

def details(d, parts, out):
    """Doubts about lost detail. A detail is a track that bbox marks as drawn inside another one."""
    by = {t['id']: t for t in d['tracks']}
    owner = {m[0]: p for p in parts for m in p['members']}
    gone = {m[0]: e['why'] for e in out for m in e['members']}
    kids = {}
    for t in d['tracks']:
        if t.get('in'): kids.setdefault(t['in'], []).append(t['id'])
    if not kids: return [['-', 'look', 'Báo cáo bbox chưa ghi chi tiết nào nằm trong khối lớn. Quét lại bằng sweep.py của vfx-bbox trước khi tách part.']], None
    res, tally = [], dict(own=0, painted=0, out=0); told = {k for f in d.get('families', []) if 'rhythm' in f for k in f['ids']}
    for box, ids in kids.items():
        for k in ids:
            if k in gone: tally['out'] += 1; continue
            p = owner[k]
            if any(k in q['ids'] for q in p.get('painted', [])): tally['painted'] += 1
            elif p is owner.get(box): res.append([p['id'], 'look', f'{k} ({by[k]["name"]}) nằm chung part với khối chứa nó. Tách part riêng, hoặc ghi vào painted là vẽ thế nào.'])
            else: tally['own'] += 1
    for t in d['tracks']:
        b = max((b for b in t['boxes'] if b), key=lambda b: b[2] * b[3])
        if t['id'] not in kids and t['id'] not in told and not t.get('in') and not t.get('solid') and t['id'] in owner and b[2] * b[3] > .012 * d['images'][0]['w'] * d['images'][0]['h']:
            res.append([owner[t['id']]['id'], 'lost', f'{t["id"]} ({t["name"]}) là hộp lớn mà chưa ai tả bên trong có gì. Cho nó một họ khối ở vfx-bbox (plume, shell, plate…), hoặc đánh dấu solid.'])
    for p in parts:
        lack = [] if p.get('style') else ['style (nét vẽ)']
        if lack: res.append([p['id'], 'look', 'Chưa ghi ' + ', '.join(lack) + '.'])
    return res, tally

STROKES = ('root', 'body', 'kink', 'branch', 'tip', 'halo')

def strokes(d, parts):
    """One family, one way of drawing, for strokes and for masses. A part that mixes two families is drawn as neither."""
    fam = {k: f for f in d.get('families', []) for k in f['ids']}
    if not fam: return [['-', 'look', 'Báo cáo bbox chưa xếp sét, tia, gai, sợi vào họ nét nào. Chạy sweep.py lines của vfx-bbox trước, nếu không mọi tia sẽ chung một kiểu vẽ.']], []
    res, home = [], {}
    none = lambda v: str(v).strip().lower() in ('none', 'không có', 'không')
    for p in parts:
        drawn = {k for q in p.get('painted', []) for k in q['ids']}
        got = {}
        for k, _ in p['members']:
            if k in fam and k not in drawn: got.setdefault(fam[k]['id'], []).append(k)
            if k in fam: home.setdefault(fam[k]['id'], set()).add(p['id'])
        p['family'] = sorted(got, key=lambda k: -len(got[k]))
        kind = {f['id']: f for f in d['families']}
        if len(got) > 1: res.append([p['id'], 'lost' if any('rhythm' in kind[k] for k in got) else 'look', 'Trộn ' + str(len(got)) + ' họ nét: ' + '; '.join(f'{k} ({", ".join(v[:4])})' for k, v in got.items()) + '. Tách mỗi họ một part.'])
        if not got: continue
        f = next(f for f in d['families'] if f['id'] == p['family'][0]); need = [q for q in f['anatomy'] if not none(f['anatomy'][q])]
        lack = [q for q in need if not text((p.get('pieces') or {}).get(q))]
        if lack: res.append([p['id'], 'look', f'Họ {f["name"]}: chưa ghi cách làm {", ".join(lack)} trong pieces.'])
        if 'rhythm' not in f: continue
        want = min(f['count'], 6) if f['kind'] in ('plume', 'swirl', 'plate', 'shell', 'hang', 'spray') else 1; have = sum(len(q.get('shapes') or []) or 1 for q in parts if any(fam.get(k, {}).get('id') == f['id'] for k, _ in q['members']))
        if f['kind'] in ('plume', 'spray') and have < want: res.append([p['id'], 'lost', f'Họ {f["name"]} có {f["count"]} dáng khác nhau trong ref mà các part mới tả {have}. Ghi shapes, mỗi dáng một dòng. Cùng chất liệu không có nghĩa là cùng hình.'])
        if p.get('hero') and sum(map(bool, p['union'])) >= 3:
            S = p.get('stages') or {}; gone = [w for q, w in (('birth', 'lúc sinh'), ('peak', 'lúc đỉnh'), ('fade', 'lúc tan')) if not S.get(q)]
            if gone or len(set(S.values())) < 3: res.append([p['id'], 'lost', 'Hình chính sống qua nhiều ảnh mà stages chưa tả đủ ba lúc khác nhau' + (f' (thiếu {", ".join(gone)})' if gone else '') + '. Chốt hình theo một khung thì các khung khác dựng ra sai.'])
        if f.get('joins') and not p.get('joins'): res.append([p['id'], 'lost', f'Họ {f["name"]} nối với {", ".join(j["to"] for j in f["joins"])} mà part chưa ghi joins: dựng rời ra sẽ hở.'])
    for f in d['families']:
        if 'rhythm' in f and not home.get(f['id']): res.append(['-', 'lost', f'Họ {f["name"]} không có part nào.'])
        if f['kind'] in ('plume', 'swirl', 'shell', 'plate', 'prop', 'spray') and home.get(f['id']) and not any(p.get('hero') for p in parts if p['id'] in home[f['id']]): res.append([sorted(home[f['id']])[0], 'lost', f'Họ {f["name"]} là hình mắt nhớ được mà chưa part nào của nó là hero.'])
    return res, [dict(id=f['id'], name=f['name'], kind=f['kind'], parts=sorted(home.get(f['id'], []))) for f in d['families']]

def contact(d, pics, parts, path, side=80, cols=18):
    """Every member of each part with several IDs, cropped where it is largest. The odd one out is easy to see."""
    box, rows = {t['id']: t['boxes'] for t in d['tracks']}, []
    for p in parts:
        if len(p['members']) < 2: continue
        out = Image.new('RGB', (cols * side + 44, -(-len(p['members']) // cols) * (side + 12) + 4), '#222')
        g = ImageDraw.Draw(out); g.text((4, 4), p['id'], fill='yellow')
        for j, (k, fr) in enumerate(p['members']):
            i = max(fr, key=lambda i: box[k][i][2] * box[k][i][3])
            x, y, w, h = box[k][i][:4]
            r, cx, cy = max(w, h, 12) // 2 + 5, x + w // 2, y + h // 2
            at = 44 + j % cols * side, j // cols * (side + 12)
            out.paste(pics[i].crop((cx - r, cy - r, cx + r, cy + r)).resize((side - 4, side - 4), Image.LANCZOS), at)
            g.text((at[0] + 1, at[1] + side - 4), f'{k}@{i + 1}', fill='white')
        rows.append(out)
    if not rows: return
    out = Image.new('RGB', (rows[0].width, sum(r.height + 4 for r in rows)))
    y = 0
    for r in rows: out.paste(r, (0, y)); y += r.height + 4
    out.save(path); print(path, out.size)

# ---- commands
def draft(d, facts):
    """A mechanical first grouping from motion role, size, elongation and first image."""
    parts, box, now = [], [], ['MAIN']
    letter = next(c for c in 'PVQYZ' if not any(re.fullmatch(c + r'\d+', k, re.I) for k in facts))  # never reuse a bbox ID
    def add(name, ids):
        if not ids: return
        seen = sorted({i + 1 for k in ids for i in facts[k]['seen']})
        parts.append(dict(id=f'{letter}{len(parts) + 1:02d}', group=now[0], name=name, members=ids, shape='', texture='', blend='', motion='', clock=[seen[0], seen[0], seen[-1] + 1],
                          order=len(parts), split=[], merge='', confidence='low', note='', like=[]))
    def sort_out(tracks):
        by = {}
        for t in tracks:
            if re.search('tổng|aggregate|overall|whole', t['type'], re.I): box.append(t['id'])
            else: by.setdefault(t['role'], []).append(t)
        for t in by.pop('mass', []) + by.pop('ring', []): add(t['name'], [t['id']])
        for r, ts in by.items():
            if r == 'ignore': continue
            if r in ('smoke', 'debris'):  # cut at the widest gap in size when it exceeds what one emitter holds
                ts = sorted(ts, key=lambda t: facts[t['id']]['size'])
                v = [facts[t['id']]['size'] for t in ts]
                cut = max(range(1, len(v)), key=lambda i: v[i] / v[i - 1], default=0)
                if cut and v[cut] / v[cut - 1] < 1.5: cut = 0
                sets = [('nhỏ', ts[:cut]), ('lớn', ts[cut:])] if cut else [('', ts)]
            elif r == 'burst': sets = [('tia dài', [t for t in ts if facts[t['id']]['long'] >= 1.9]), ('đốm', [t for t in ts if facts[t['id']]['long'] < 1.9])]
            else: sets = [('', ts)]
            for label, s in sets:
                early = min((facts[t['id']]['seen'][0] for t in s), default=0)
                add(f'{r} {label}'.strip(), [t['id'] for t in s if facts[t['id']]['seen'][0] <= early + 1])
                add(f'{r} {label} đợt sau'.replace('  ', ' '), [t['id'] for t in s if facts[t['id']]['seen'][0] > early + 1])
    big = d.get('big') or []
    owner = {k: c['id'] for c in big for k in c['members']}
    groups = [dict(id=c['id'], name=c['name'], why=c.get('why', '')) for c in big]
    for g in groups:
        now[0] = g['id']; sort_out([t for t in d['tracks'] if owner.get(t['id']) == g['id']])
    rest = [t for t in d['tracks'] if t['id'] not in owner]
    if rest:
        now[0] = 'MAIN'; sort_out(rest)
    groups = [g for g in groups + [dict(id='MAIN', name='Hiệu ứng chính', why='')] if any(p['group'] == g['id'] for p in parts)] or [dict(id='MAIN', name='Hiệu ứng chính', why='')]
    out = [dict(ids=[t['id'] for t in d['tracks'] if t['role'] == 'ignore' and t['id'] not in box], why='Nền hoặc nghi ngờ nền theo báo cáo motion.')]
    if box: out.append(dict(ids=box, why='Hộp tổng, các thành phần bên trong đã có part riêng.'))
    return dict(title=d['title'], notes='', groups=groups, parts=parts, exclude=[e for e in out if e['ids']])

def table(d, facts):
    rows = ['id\ttype\trole\timages\tdoubt\tsize\tlong\tstep\taway\ttone\tcolour\tfirst_centre\tname']
    num = lambda v: '' if v is None else f'{v:.1f}'
    for t in d['tracks']:
        f = facts[t['id']]
        rows.append('\t'.join([t['id'], t['type'], t['role'], ''.join(str(i + 1) for i in f['seen']), str(f['doubt']), num(f['size']), num(f['long']), num(f['step']), num(f['away']), f['tone'], f['colour'], '%d,%d' % f['at'], t['name']]))
    return '\n'.join(rows) + '\n'

def analogues(parts, root):
    """Embed the library parts named by like: NAME#index."""
    from library import Library
    lib, cache = Library(root), {}
    for p in parts:
        out = []
        for s in p['like']:
            m = re.fullmatch(r'(\S+)#(\d+)', s)
            check(m, f"{p['id']}: like is NAME#index, got {s}")
            if s not in cache:
                q, im = lib.part(m[1], int(m[2])), lib.thumb(m[1], int(m[2]))
                buf = io.BytesIO()
                if im: im.save(buf, 'WEBP', quality=82)
                cache[s] = {**q, 'id': s, 'src': 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode() if im else ''}
            out.append(cache[s])
        p['like'] = out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest='do', required=True)
    for c in ('init', 'check', 'render'):
        a = s.add_parser(c)
        for f in ('folder', 'plan'): a.add_argument(f, type=Path)
        if c != 'init': a.add_argument('--library', type=Path)
        if c == 'check': a.add_argument('--sheet', type=Path)
    a = s.add_parser('plan'); a.add_argument('folder', type=Path); a.add_argument('plan', type=Path)
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding='utf-8')
    book = Book(a.folder)
    dump = lambda path, v: path.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding='utf-8')
    if a.do == 'plan':
        check(not a.plan.exists(), f'{a.plan} exists'); dump(a.plan, book.need('parts')['plan']); return print(a.plan)
    d = pair(book)
    pics = decode(d)
    facts = measure(d, pics)
    if a.do == 'init':
        tsv = a.plan.with_suffix('.tsv')
        check(not a.plan.exists() and not tsv.exists(), f'{a.plan} or its .tsv exists')
        dump(a.plan, draft(d, facts)); tsv.write_text(table(d, facts), encoding='utf-8')
        return print(a.plan, tsv, f"{len(facts)} IDs measured. The draft has no reasons yet and will not render.")
    plan = json.loads(a.plan.read_text('utf-8-sig'))
    parts, out = resolve(d, plan, facts)
    issues = review(parts, facts, {t['id']: t['role'] for t in d['tracks']}, len(d['files']))
    more, tally = details(d, parts, out)
    lines, homes = strokes(d, parts)
    issues += more + lines
    again, links = reuse(plan, parts, issues)
    if a.library: analogues(parts, a.library)
    else:
        for p in parts: p['like'] = [dict(id=x) for x in p['like']]
    for g in plan['groups']: print(g['id'], g['name'], '|', ', '.join(f"{p['id']} {p['name']} ×{len(p['members'])}" for p in parts if p['group'] == g['id']))
    stuck = [i for i in issues if i[1] == 'lost']
    for i in issues: print('BAD   ' if i in stuck else 'REVIEW', *i)
    if tally: print('details inside containers:', tally['own'], 'own part,', tally['painted'], 'painted into a texture,', tally['out'], 'left out with a reason')
    for r in again: print('reuse ', r['id'], r['level'], r['source'], '→', ', '.join(f"{u.get('part') or u.get('group')} ({u['where']})" for u in r['uses']))
    for f in homes: print('family', f['id'], f['kind'], '→', ', '.join(f['parts']) or 'NO PART')
    if a.do == 'check':
        if a.sheet: contact(d, pics, parts, a.sheet)
        return print(len(parts), 'parts valid,', len(issues), 'to review,', len(stuck), 'BAD: a mass was lost, render refuses until it is described')
    check(not stuck, f'{len(stuck)} masses are lost between the box and the part, see the BAD lines. A note does not replace them')
    data = dict(title=plan['title'], notes=plan.get('notes', ''), files=d['files'], images=d['images'], origin=d['origin'], groups=plan['groups'], parts=parts, exclude=out, reuse=again, reuseNote=plan.get('reuseNote', ''), links=links, levels=LEVELS,
                tracks=[{k: t[k] for k in ('id', 'type', 'name', 'boxes', 'in', 'look') if k in t} for t in d['tracks']], rules=RULES, surfaces=SURFACE, families=d.get('families', []), homes=homes, issues=issues, plan=plan)
    json.dumps(data, allow_nan=False)
    book.put('parts', data)
    print(len(parts), 'parts', len(issues), 'to review')
    book.save()

if __name__ == '__main__':
    try: main()
    except (ValueError, KeyError) as e: sys.exit(f'error: {e}')
