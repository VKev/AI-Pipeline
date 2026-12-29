"""Motion of every family that vfx-bbox recorded, small strokes and large masses. Each family lives by its own clock."""

# kind: grow = seconds to full length, life = seconds, hold = what it does while visible
LIMITS = {
    'bolt':    dict(grow=(0, .035), life=(.08, .45), hold=('redraw', 'crawl'), why='lightning is there or it is not: it never slides or stretches slowly'),
    'bend':    dict(grow=(0, .06),  life=(.1, .5),   hold=('redraw', 'crawl', 'flow'), why='soft lightning still strikes in one or two frames'),
    'thread':  dict(grow=(0, .035), life=(.06, .5),  hold=('redraw', 'still'), why='a hairline flickers once'),
    'fork':    dict(grow=(0, .08),  life=(.14, 1.1),  hold=('cool', 'stab'), why='it stabs out of the source, then cools'),
    'thorn':   dict(grow=(0, .08),  life=(.12, .8),  hold=('cool', 'stab', 'breathe'), why='a spike is thrown out and keeps its root on the source'),
    'ray':     dict(grow=(.05, .5), life=(.35, 3.5), hold=('breathe', 'drift', 'open'), why='a soft ray has no edge that may pop: it swells and fades'),
    'silk':    dict(grow=(.05, 1.5), life=(.3, 6),   hold=('flow', 'drift'), why='a ribbon is matter that flows along its curve'),
    'spindle': dict(grow=(0, .05),  life=(.1, 2.5),  hold=('fly', 'fall', 'rise'), why='a spark is born at full speed and is braked'),
    'mark':    dict(grow=(0, .6),   life=(.1, 6),    hold=('ride', 'turn', 'fly', 'still'), why='a sign follows its carrier'),
    # masses
    'plume':   dict(grow=(.1, 1.5), life=(.6, 8),    hold=('curl', 'drift', 'seep'), why='a wisp is pushed out, curls, is torn and dissolves: its outline never stays the same'),
    'haze':    dict(grow=(.2, 3),   life=(.8, 10),   hold=('drift', 'seep', 'breathe'), why='a veil has no edge that may pop'),
    'spray':   dict(grow=(0, .15),  life=(.04, 1.2), hold=('fly', 'fall', 'drift', 'ride'), why='it is torn off at the speed of the edge, thins, snaps at the necks and ends as crumbs'),
    'swirl':   dict(grow=(.05, 1),  life=(.3, 4),    hold=('wind', 'flow'), why='arms wind into the centre and keep their number'),
    'shell':   dict(grow=(.1, 6),   life=(.5, 12),   hold=('creep', 'still'), why='a coat advances from the contact and then stands'),
    'crystal': dict(grow=(.02, 1.5), life=(.3, 12),  hold=('stab', 'still', 'fly', 'fall'), why='a block shoots up or is thrown, it does not swell'),
    'hang':    dict(grow=(.1, 3),   life=(.5, 12),   hold=('creep', 'still'), why='it lengthens from the root, each one at its own time'),
    'plate':   dict(grow=(.2, 6),   life=(.5, 12),   hold=('creep', 'still'), why='the edge runs out from the centre, ridges first'),
    'dust':    dict(grow=(0, 1),    life=(.4, 8),    hold=('drift', 'fall', 'fly'), why='specks ride the air of the mass that carries them'),
    'prop':    dict(grow=(0, 1),    life=(.1, 60),   hold=('still', 'ride'), why='an object is there before the effect and stays'),
}
MORPH = ('plume', 'haze', 'swirl', 'spray')          # masses whose outline must change while they live
DIE = ('thin', 'tip', 'gap', 'cool', 'open', 'shrink', 'fade', 'break')
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)


def audit(sp, families):
    """Rows for the page: bad stops a claim that the motion is finished, it does not stop the report."""
    given, out = sp.get('small', {}), []
    vec = {v['id'] for v in sp.get('vectors', [])}
    known = {f['id'] for f in families}
    for k in given:
        if k not in known: raise ValueError(f'space.small: unknown family {k}')
    for f in families:
        q, bad = given.get(f['id']), []
        row = dict(id=f['id'], name=f['name'], kind=f['kind'], count=len(f['ids']), bad=bad, **(q or {}))
        out.append(row)
        if not q: bad.append('has no motion of its own yet'); continue
        L = LIMITS[f['kind']]
        life = q.get('life')
        if not (isinstance(life, list) and len(life) == 2 and all(map(num, life)) and 0 < life[0] <= life[1]): bad.append('life is [shortest, longest], seconds'); continue
        if not num(q.get('grow')): bad.append('grow is missing, seconds until it is fully long'); continue
        if not L['grow'][0] <= q['grow'] <= L['grow'][1]: bad.append(f"grow {q['grow']:g} s is outside {L['grow'][0]:g}–{L['grow'][1]:g} s for {f['kind']}")
        if life[0] < L['life'][0] or life[1] > L['life'][1]: bad.append(f"life {life[0]:g}–{life[1]:g} s is outside {L['life'][0]:g}–{L['life'][1]:g} s for {f['kind']}")
        if q['grow'] > .6 * life[0]: bad.append('grows for nearly all of its life, nobody can read it')
        if life[1] < 1.15 * life[0] and f['kind'] not in ('mark', 'prop', 'shell', 'plate') and len(f['ids']) > 2: bad.append('all strokes live equally long and will go out together')
        if q.get('hold') not in L['hold']: bad.append(f"hold is {', '.join(L['hold'])}")
        if q.get('die') not in DIE: bad.append(f"die is {', '.join(DIE)}")
        if q.get('force') not in vec: bad.append('force has to be a vector in vectors')
        if not str(q.get('where', '')).strip(): bad.append('where is missing: what its root sits on, in front or behind')
        if f['kind'] in MORPH:
            if not (isinstance(q.get('change'), list) and len(q['change']) >= 3): bad.append('change is missing: at least three silhouettes from birth to end, each unlike the one before')
            if not str(q.get('vary', '')).strip(): bad.append('vary is missing: how two neighbours differ in life, speed, size, turn')
        if f['kind'] == 'fork' and life[1] > .5 and not (isinstance(q.get('change'), list) and len(q['change']) >= 3): bad.append('lives longer than 0.5 s and needs change: at least three silhouettes, for example closed, open, thin, broken')
        a = q.get('after')
        if a and a not in known: bad.append(f'after: there is no family {a}')
        if a and not num(q.get('lag')): bad.append('after needs lag, seconds behind the main stroke')
        if f['kind'] in ('bolt', 'bend', 'fork') and f['anatomy']['branch'].strip().lower() not in ('none', 'không có') and f['kind'] in ('bolt', 'bend', 'fork') and not str(q.get('branch', '')).strip(): bad.append('branch is missing: do the branches come with the trunk or later, go out before or after it')
    same = {}
    for r in out:
        if r.get('life') and r['kind'] not in ('mark', 'prop', 'shell', 'plate', 'crystal'): same.setdefault((tuple(r['life']), r.get('grow')), []).append(r)
    for g in same.values():
        if len(g) > 2:
            for r in g: r['bad'].append('copies the timing of ' + ', '.join(x['id'] for x in g if x is not r))
    return out
