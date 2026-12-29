"""Soi bản dựng từ mọi góc. Ref có nhiều góc thì so từng góc với ref và chỉ ra component nào sai; không có thì vẫn xoay đủ vòng mà soi.

  python angles.py take    effect.json [views.json] [--at 0.12,0.24,0.4]     chọn góc và giây sẽ soi, ghi vào effect.json (mục "angles")
  python angles.py measure effect.json RA.html [SO.png] [--view g2,g5] [--by layer]    đo mọi góc, in part nào sai ở góc nào và sửa ở bước nào
  python angles.py sheet   effect.json RA.html SO.png --view g5 [--t 0.24] [--only VB1,VB2] [--box x,y,w,h]    ref | dựng | chỗ thiếu, chỗ thừa
  python angles.py flat    effect.json RA.html SO.png --views views.json --on floor|A --at 0.24,0.4 [--only VB1] [--r 3] [--y 0.1]
                           trải một mặt phẳng (sàn, vành đã giải) từ mọi góc: hàng trên ref, hàng dưới bản dựng, cột cuối là chỗ mọi góc cùng thấy
  python angles.py turn    effect.json RA.html [--views views.json] [--only BO1,VN1]
                           lớp này nên quay về camera hay nằm yên? thử từng kiểu ngay trên bản dựng, chấm bằng MỌI góc ref cùng lúc
  python angles.py list    effect.json                                       góc nào đạt, góc nào chưa chấm, bản dựng có đổi sau lần soi cuối không

views.json   camera của từng góc ref, do ../vfx-3d/scripts/views.py giải. Không có tệp này thì chỉ tạo các góc xoay.
take         góc ref: ảnh ref ở mỗi giây, ảnh nền và camera được chép vào thư mục angles/ cạnh effect.json, lần sau không cần video nữa.
             góc xoay: 45, 90, 135, 180, 270 độ, sát sàn, chếch cao, từ trên. Có góc ref gần đó rồi thì bỏ.
measure      viết số đo vào effect.json, giữ nguyên lời chấm. So với lần đo trước, góc nào kém đi thì báo: sửa góc này rất dễ hỏng góc kia.
Chấm: mỗi góc trong "angles" điền "same", "off", "ok" sau khi nhìn sheet. Góc xoay chỉ cần "off" (thấy gì lạ, không có thì ghi "không") và "ok".
`page.py publish` chặn khi còn góc chưa chấm, bản dựng đã đổi mà chưa đo lại, quá nửa số góc hỏng, hoặc component mất hẳn, thủng, hở ở góc khác. Lỗi xoay nhẹ chỉ nhắc.
"""
import argparse, base64, hashlib, io, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label

HERE = Path(__file__).resolve()
W, H = 800, 450
TURN = [("x45", "Xoay 45°", 45, None), ("x90", "Xoay 90°", 90, None), ("x135", "Xoay 135°", 135, None), ("x180", "Sau lưng", 180, None), ("x225", "Xoay 225°", 225, None), ("x270", "Xoay 270°", 270, None), ("x315", "Xoay 315°", 315, None),
        ("thap", "Sát sàn", 30, 4), ("cao", "Chếch cao", 30, 50), ("tren", "Từ trên", 0, 84)]
DRAW = ("([t,cam,w,h,sets,who])=>{lab.resize(w,h);const go=(show,person)=>{lab.draw(t,{cam,bg:'stage',person,show});return $lab.toDataURL('image/png')};"
        "return [go(undefined,true),go(()=>false,true),who?go(()=>false,false):null,...sets.map(s=>go(i=>s.includes(i),true))]}")
A = lambda im: np.asarray(im, np.float32)
soft = lambda a, s=1.3: gaussian_filter(a, (s, s, 0))
lum = lambda a: a @ np.array([.299, .587, .114], np.float32)
line = lambda a: np.abs(lum(a) - gaussian_filter(lum(a), 5))
SIDES = ["bên phải", "dưới phải", "phía dưới", "dưới trái", "bên trái", "trên trái", "phía trên", "trên phải", "giữa"]


def seal(spec):
    """dấu của bản dựng: đổi lớp nào cũng đổi theo"""
    return hashlib.sha1(json.dumps([spec.get(k) for k in ("layers", "groups", "lamp", "bloom", "fire", "lights")], sort_keys=True).encode()).hexdigest()[:12]


def unseen(spec):
    """lý do chưa đưa lên trang được, và những góc biết là chưa đạt"""
    Q = spec.get("angles") or []
    if not Q:
        return ["chưa soi các góc: chạy angles.py take rồi angles.py measure, nhìn và chấm từng góc"], []
    stop = [f"góc {q['id']} {q.get('name', '')}: " + ("chưa đo" if not q.get("seal") else "chưa ghi " + ("same, off, ok" if q["kind"] == "ref" else "off, ok"))
            for q in Q if not q.get("seal") or not str(q.get("off") or "").strip() or not isinstance(q.get("ok"), bool) or (q["kind"] == "ref" and not str(q.get("same") or "").strip())]
    # góc chấm chưa đạt: trang hiện "chưa đạt" và publish nhắc lại, không chặn. Quá nửa số góc hỏng thì chưa phải effect 3D, chặn
    weak = [q for q in Q if q.get("ok") is False and str(q.get("off") or "").strip() and not str(q.get("locked") or "").strip()]
    if len(weak) * 2 > len(Q):
        stop += [f"góc {q['id']} {q.get('name', '')} chưa đạt: {q['off']}" for q in weak]
    now = seal(spec)
    # máy đi một vòng: component nào thủng, hở, co, tối ở góc khác thì phải sửa. `oneSide` chỉ dành cho thứ vốn chỉ có một phía (bụi hất về trước)
    import orbit
    walk = spec.get("round") or {}
    if walk.get("seal") != now:
        stop.append("chưa đi một vòng quanh bản dựng này: chạy lại angles.py measure (không kèm --view)")
    else:
        fine = orbit.told(spec)
        grave = [q for q in walk.get("faults") or [] if q["comp"] not in fine and orbit.grave(q)]
        stop += ["góc khác hỏng: " + x for x in orbit.lines(grave)]
        for x in orbit.lines([q for q in walk.get("faults") or [] if q["comp"] not in fine and not orbit.grave(q)]):
            print("NHẮC góc khác:", x)
    # từng lớp đứng một mình: hình của vật khác dính vào phim nằm trùng khít ở góc ref, chỉ mắt nhìn tờ này mới thấy
    one = spec.get("solo") or {}
    if one.get("seal") != now:
        stop.append("chưa có tờ từng lớp đứng một mình của bản dựng này: chạy lại angles.py measure effect.json RA.html SO.png")
    elif one.get("ok") is not True or len(str(one.get("off") or "").strip()) < 20:
        stop.append("chưa chấm tờ từng lớp (SO-lop.jpg): lớp nào mang cả hình của vật khác thì tách lại; sạch rồi thì ghi solo.ok = true và solo.off = đã xem gì, còn gì lạ")
    old = [q["id"] for q in Q if q.get("seal") and q["seal"] != now]
    if old:
        stop.append("bản dựng đã đổi sau lần soi góc cuối (" + ", ".join(old) + "): chạy lại angles.py measure, sửa góc này dễ hỏng góc kia")
    return stop, [q["id"] for q in Q if q.get("ok") is False]


def shots(q, folder):
    """ảnh của các góc thành data URL để nhúng vào trang"""
    q = json.loads(json.dumps(q))
    for s in q["shots"]:
        for k in ("src", "bare"):
            f = Path(folder) / s.get(k, "") if s.get(k) and not s[k].startswith("data:") else None
            if f and f.exists():
                s[k] = "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode()
    return q


def pic(src, folder):
    return Image.open(io.BytesIO(base64.b64decode(src.split(",", 1)[1])) if src.startswith("data:") else Path(folder) / src).convert("RGB")


# ---------- take ----------

def moments(spec):
    """ba giây đáng soi: lúc nhiều component cùng hiện nhất, giữa chừng, và lúc tan. Lúc tan hay bị bỏ quên nhất"""
    C = [c["when"] for c in spec["components"] if c.get("when")] or [spec["duration"]]
    T = np.linspace(min(a for a, _ in C), max(b for _, b in C), 200)
    n = np.array([sum(a <= t <= b for a, b in C) for t in T])
    full = T[n == n.max()]
    a, b = float(full[0] + .25 * (full[-1] - full[0])), float(T[-1])
    return [round(x, 3) for x in (a, a + .4 * (b - a), a + .7 * (b - a))]


def around(cam, turn, up):
    p, g = np.array(cam["pos"], float), np.array(cam["target"], float)
    d = p - g
    r, y = np.linalg.norm(d), math.atan2(d[0], d[2]) + math.radians(turn)
    e = math.radians(up) if up is not None else math.asin(d[1] / r)
    q = g + r * np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    q[1] = max(.15, q[1])
    return {"pos": q.round(4).tolist(), "target": g.round(4).tolist(), "vfov": cam["vfov"]}


def front(spec, t):
    """camera ref ở giây t, đã đặt điểm xoay. Video cắt cảnh (`shots`) thì mỗi đoạn một máy quay, và chỉ các component của giây đó làm tâm"""
    Q = spec.get("shots") or []
    if not Q:
        return pivot(spec, spec["cameras"].get("game") or next(iter(spec["cameras"].values())))
    s = min(Q, key=lambda q: max(q["time"][0] - t, t - q["time"][1], 0))
    C = [c for c in spec["components"] if c.get("when") and c["when"][0] <= t <= c["when"][1]] or [c for c in spec["components"] if c.get("when") and c["when"][0] < s["time"][1] and c["when"][1] > s["time"][0]]
    return pivot({**spec, "components": C or spec["components"]}, {k: s[k] for k in ("pos", "target", "vfov")})


def pivot(spec, cam):
    """điểm xoay: tâm các component, dời lên tia nhìn của camera ref. target của camera nằm xa quá effect thì xoay một cái là effect trôi khỏi khung"""
    p, g = np.array(cam["pos"], float), np.array(cam["target"], float)
    f = (g - p) / np.linalg.norm(g - p)
    mid = np.mean([c["at"] for c in spec["components"]], 0)
    d = float((mid - p) @ f)
    if abs(d - np.linalg.norm(g - p)) > .25 * d and not spec.get("shots"):
        print(f"LƯU Ý cameras.game.target cách camera {np.linalg.norm(g - p):.1f} m mà effect cách {d:.1f} m: người xem xoay thì effect trôi khỏi khung. Đặt target ở {[round(float(v), 2) for v in p + f * d]}")
    return {**cam, "target": (p + f * d).tolist()}


def take(path, spec, views, times):
    folder = Path(path).parent
    old = {q["id"]: q for q in spec.get("angles") or []}
    T, Q = times or moments(spec), []
    game = front(spec, T[0])
    if views:
        sys.path.insert(0, str(HERE.parents[2] / "vfx-3d" / "scripts"))
        sys.path.insert(0, str(HERE.parents[2] / "vfx-bbox" / "scripts"))
        from views import Views
        import steady
        from concurrent.futures import ThreadPoolExecutor
        V = Views(views)
        (folder / "angles").mkdir(exist_ok=True)
        small = lambda im: im.resize((W, round(W * V.H / V.W)), Image.LANCZOS)

        def one(job):
            i, n, t = job
            d = V.after(t)
            im, base = small(V.frame(i, d)), small(V.bare(i))
            k, a, b = steady.track([im, base])[0][:3]                 # máy quay đi: nền phải đứng đúng chỗ máy quay lúc đó
            base = steady.undo(base, (1 / k, -a / k, -b / k))[0]
            s = {"t": round(V.second(d), 4), "src": f"angles/{i}-{n}.jpg", "bare": f"angles/{i}-{n}-nen.jpg", "cam": V.cam(i, d)}
            im.save(folder / s["src"], quality=86), base.save(folder / s["bare"], quality=78)
            return i, s
        with ThreadPoolExecutor(6) as ex:
            got = list(ex.map(one, [(i, n + 1, t) for i in V.v for n, t in enumerate(T)]))
        for i, v in V.v.items():
            Q.append({"id": i, "name": v.get("name") or i, "kind": "ref", "shots": [s for j, s in got if j == i]})
    way = lambda c: (np.array(c["pos"], float) - game["target"]) / np.linalg.norm(np.array(c["pos"], float) - game["target"])
    seen = [way(q["shots"][0]["cam"]) for q in Q]
    for i, name, turn, up in TURN:
        c = around(game, turn, up)
        if not any(way(c) @ s > math.cos(math.radians(22)) for s in seen):
            Q.append({"id": i, "name": name, "kind": "turn", "shots": [{"t": t, "cam": around(front(spec, t), turn, up) if spec.get("shots") else c} for t in T]})
    for q in Q:
        q.update({k: old[q["id"]][k] for k in ("same", "off", "ok", "score") if q["id"] in old and k in old[q["id"]]} or {"same": "", "off": "", "ok": None})
    spec["angles"] = Q
    ref = [q["id"] for q in Q if q["kind"] == "ref"]
    print(f"{len(ref)} góc ref ({', '.join(ref) or 'ref chỉ có một góc'}), {len(Q) - len(ref)} góc xoay, ở giây {', '.join(f'{t:g}' for t in T)}")


# ---------- vẽ và đo ----------

class Eye:
    def __init__(s, page, spec, folder):
        from page import Browser
        s.b, s.spec, s.folder = Browser(page, (500, 400)), spec, folder
        s.end = spec["duration"][1]

    def __call__(s, shot, sets):
        cam = shot["cam"]
        got = [A(Image.open(io.BytesIO(base64.b64decode(u.split(",", 1)[1]))).convert("RGB")) for u in s.b.p.evaluate(DRAW, [shot["t"], cam, W, H, sets, True])]
        late = [A(Image.open(io.BytesIO(base64.b64decode(u.split(",", 1)[1]))).convert("RGB")) for u in s.b.p.evaluate(DRAW, [s.end, cam, W, H, [], True])[1:3]] if shot.get("src") else None
        full, bare, empty, solo = got[0], got[1], got[2], got[3:]
        who = np.abs(bare - empty).max(-1) > 8                        # chỗ nhân vật đứng: dáng thật của ref khác khối thay thế nên không chấm ở đây
        if late:
            who |= np.abs(late[0] - late[1]).max(-1) > 8
        return full, bare, solo, binary_dilation(who, iterations=max(2, round(H * .03))) if shot.get("src") else np.zeros_like(who)

    def close(s):
        s.b.close()


def where(m, w):
    """đám điểm m nằm phía nào của component w: tám hướng quanh tâm, kể tối đa hai hướng nặng nhất"""
    y, x = np.nonzero(m)
    Y, X = np.nonzero(w)
    a, b = (x - (X.min() + X.max()) / 2) / max(20, np.ptp(X)), (y - (Y.min() + Y.max()) / 2) / max(20, np.ptp(Y))
    n = np.bincount(np.where(np.hypot(a, b) < .13, 8, np.round(np.degrees(np.arctan2(b, a)) / 45).astype(int) % 8), minlength=9) / len(x)
    top = [i for i in np.argsort(-n)[:2] if n[i] > .2]
    return " và ".join(SIDES[i] for i in top) or "khắp vòng ngoài"


def compare(eye, shot, names, sets):
    """một góc ref, một giây: trùng bao nhiêu, và mỗi component thiếu, thừa, sáng, nhiều nét ra sao"""
    full, bare, solo, who = eye(shot, sets)
    ref, back = A(pic(shot["src"], eye.folder).resize((W, H), Image.LANCZOS)), A(pic(shot["bare"], eye.folder).resize((W, H), Image.LANCZOS))
    dr, db = np.abs(soft(ref) - soft(back)).max(-1), np.abs(soft(full) - soft(bare)).max(-1)
    noise = float(np.percentile(np.r_[dr[:12].ravel(), dr[:, :12].ravel(), dr[:, -12:].ravel()], 80))      # nền ref không trùng khít: nâng ngưỡng theo mép ảnh
    cut = float(np.clip(noise * 1.6, 22, 45))
    ok = ~who
    up = lum(soft(full) - soft(bare))
    if (up < -8).sum() < .1 * max(1, (db > 22).sum()):                # effect chỉ làm sáng lên: chỗ ref tối đi là bóng đổ, tóc áo nhân vật, không phải thứ dựng thiếu
        dr = np.where(lum(soft(ref) - soft(back)) < 0, 0, dr)
    R, B = (dr > cut) & ok, (db > 22) & ok
    near = lambda m, r=round(W * .009): binary_dilation(m, iterations=r)
    lack, over = R & ~near(B), B & ~near(R)
    S = np.stack([np.abs(soft(s) - soft(bare)).max(-1) for s in solo]) if solo else np.zeros((0, H, W))
    alive = [i for i in range(len(solo)) if (S[i] > 22).sum() > 60]
    out = {"hit": float((R & B).sum() / max(1, (R | B).sum())), "ref": float(R.mean()), "got": float(B.mean()), "parts": {}}
    maps = dict(full=full, ref=ref, lack=lack, over=over, who=who)
    if not alive:
        return out, maps
    own = np.array(alive)[S[alive].argmax(0)]
    crumbs = {}
    for i in alive:                                                   # vụn rải rác không bao giờ trùng từng mảnh: chỉ hỏi chỗ đó có vụn không
        n = label((own == i) & B)[1]
        crumbs[i] = n > 14 and ((own == i) & B).sum() / n < W * H * .0012
    wideR, wideB = near(R, round(W * .035)), near(B, round(W * .035))
    dist = np.stack([distance_transform_edt(~((own == i) & B)) if ((own == i) & B).any() else np.full((H, W), 1e6) for i in alive])
    home = np.array(alive)[dist.argmin(0)]
    lr, lb, er, eb = lum(ref - back), lum(full - bare), line(soft(ref, .6)), line(soft(full, .6))
    for i in alive:
        mine, both = (own == i) & B, (own == i) & B & R
        less, more = lack & (home == i), over & (own == i)
        if crumbs[i]:
            less, more = less & ~wideB, more & ~wideR
        n = mine.sum() + less.sum()
        if n < 80:
            continue
        q = {"lack": float(less.sum() / n), "over": float(more.sum() / n), "size": float(n / W / H)}
        if both.sum() > 80:
            q["light"] = float((lb[both].mean() - lr[both].mean()) / 255)
            q["line"] = float((eb[both].mean() + .5) / (er[both].mean() + .5))
        if q["lack"] > .1:
            q["lackAt"] = where(less, mine | less)
            q["halo"] = bool(er[less].mean() < .45 * (er[both].mean() if both.sum() > 80 else 12))      # ref ở đó không có nét, chỉ sáng mờ
        if q["over"] > .1:
            q["overAt"] = where(more, mine | less)
        if min(q["lack"], q["over"]) > .1 and not crumbs[i] and .4 < q["lack"] / q["over"] < 2.5:                            # một bên thiếu một bên thừa: nằm lệch chỗ
            a, b = (np.array([v.mean() for v in np.nonzero(m)[::-1]]) for m in (less, more))
            q["move"] = [int(v) for v in np.round(a - b)]
        out["parts"][names[i]] = q
    return out, maps


def alone(eye, shot, names, sets):
    """góc xoay: mỗi component chiếm bao nhiêu, gầy tới đâu, sáng và nhiều nét ra sao"""
    full, bare, solo, _ = eye(shot, sets)
    out = {}
    for i, s in enumerate(solo):
        d = np.abs(soft(s) - soft(bare)).max(-1)
        m = d > 18
        if m.sum() < 40:
            out[names[i]] = {"size": float(m.mean())}
            continue
        y, x = np.nonzero(m)
        w = np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov(np.stack([x, y]).astype(float)) + np.eye(2) * .1), .1))
        rim = np.zeros_like(m); rim[:5] = rim[-5:] = True; rim[:, :5] = rim[:, -5:] = True
        out[names[i]] = {"size": float(m.mean()), "thin": float(w[0] / w[1]), "light": float(np.abs(lum(s - bare))[m].mean() / 255), "line": float(line(soft(s, .6))[m].mean() + .5),
                         "out": float((m & rim).sum() / rim.sum()), "at": [float(x.mean() / W), float(y.mean() / H)]}
    return out, dict(full=full)


def sick(q):
    """vì sao component này sai ở góc này (góc ref)"""
    w, n = [], q["size"]                                              # con số thứ ba: lỗi chiếm bao nhiêu khung hình, để xếp nặng trước nhẹ sau
    if q.get("move") and max(map(abs, q["move"])) > 6:
        w.append(("lệch", f"lệch chỗ, cần dời {q['move'][0]:+d},{q['move'][1]:+d} px", n * (q["lack"] + q["over"]) / 2))
    else:
        if q["lack"] > .22:
            w.append(("quầng" if q.get("halo") else "thiếu", f"thiếu {'quầng' if q.get('halo') else 'nét'} {q['lack']:.0%} ở {q.get('lackAt', '?')}", n * q["lack"]))
        if q["over"] > .22:
            w.append(("thừa", f"thừa {q['over']:.0%} ở {q.get('overAt', '?')}", n * q["over"]))
    if abs(q.get("light", 0)) > .13:
        w.append(("sáng", f"{'sáng' if q['light'] > 0 else 'tối'} hơn {abs(q['light']):.0%}", n * abs(q["light"])))
    if q.get("line") and not .55 < q["line"] < 1.8:
        w.append(("nét", f"{'nhiều' if q['line'] > 1 else 'ít'} nét hơn, {q['line']:.1f} lần", n * .15))
    return [x for x in w if x[2] > .0015]


def odd(q, g):
    """vì sao component này lạ ở góc xoay, so với chính nó ở góc ref"""
    if not g or g["size"] < .003:
        return []
    w = []
    if q["size"] < .35 * g["size"]:
        w.append(f"chỉ còn {q['size'] / g['size']:.0%} diện tích của góc ref, mất hình")
    if q.get("thin", 1) < .12 and g.get("thin", 0) > .22:
        w.append("dẹt thành một nét")
    if q.get("out", 0) > .1 and g.get("out", 0) < .04:
        w.append(f"tràn khỏi khung {q['out']:.0%} mép")
    if "at" in q and "at" in g and max(abs(q["at"][0] - .5), abs(q["at"][1] - .5)) > .34 and max(abs(g["at"][0] - .5), abs(g["at"][1] - .5)) < .25:
        w.append("trôi khỏi giữa khung, coi lại tâm xoay hoặc độ sâu điểm gắn")
    if "light" in q and "light" in g and not .55 < q["light"] / max(g["light"], 1e-3) < 1.8:
        k = q["light"] / max(g["light"], 1e-3)
        w.append(f"sáng gấp {k:.1f} lần góc ref, lớp chồng sáng lên nhau hoặc quầng thành tấm" if k > 1 else f"chỉ sáng bằng {k:.0%} góc ref, bị che hoặc quay mặt tối ra")
    if "line" in q and "line" in g and not .5 < q["line"] / g["line"] < 2:
        w.append(f"{'gai, rối' if q['line'] > g['line'] else 'trơn'} hơn góc ref ({q['line'] / g['line']:.1f} lần nét)")
    return w


TELL = {  # loại lỗi: (chỉ sai ở vài góc, sai ở hầu hết các góc, chỉ sai lúc tan)
    "lệch": ("sai trong không gian: độ sâu trước (views.py depth, vfx-3d), rồi trục, độ nghiêng, kiểu quay (angles.py turn, vfx-3d)", "chỗ đứng hoặc giờ sai chung: vfx-3d (điểm gắn, đường bay, giờ trong space)", "trôi sai lúc tan: vfx-3d (space: tốc độ, lực cản)"),
    "thiếu": ("có hình chỉ thấy từ góc này: thêm part (vfx-bbox, vfx-parts), hoặc dạng mỏng đi khi nhìn cạnh (vfx-3d)", "thiếu hẳn hình: thêm part, thêm lớp (vfx-parts), hoặc cung đi chưa đủ dài (vfx-3d)", "tan sớm hơn ref: vfx-animation (dissolve, drain), hoặc thiếu nét còn sót lại lúc tan (vfx-parts)"),
    "quầng": ("quầng nằm trong một mặt nên mất ở góc nhìn sát mép: thử angles.py turn, thường là phải quay về camera (vfx-3d)", "quầng hẹp hoặc yếu hơn ref: bề rộng, độ sáng lớp quầng ở vfx-creator, không cần thêm part", "quầng tắt sớm hơn ref: curve mờ của lớp quầng ở vfx-creator"),
    "thừa": ("tấm quay về camera hoặc tấm sàn xòe ra ở góc này: đổi dạng ở vfx-3d, hoặc cho mờ theo góc nhìn (edgeOn, band.graze)", "vẽ rộng quá, dài quá: vfx-texture, cỡ ở vfx-3d", "tan muộn hơn ref: vfx-animation, curve mờ"),
    "sáng": ("độ sáng đổi theo góc: lớp cộng sáng chồng nhau, hoặc mặt trước mặt sau khác nhau. Blend, band.graze, edgeOn ở vfx-creator", "màu, alpha ở vfx-creator", "curve mờ, dải màu lúc tan ở vfx-creator"),
    "nét": ("texture bị ép hoặc giãn khi nhìn từ góc này: chiều UV, cỡ ở vfx-3d", "độ dày và mật độ nét của texture: vfx-texture", "texture tan ra vụn hay mịn khác ref: vfx-animation")}


def verdict(found, shifted):
    """gom qua các góc: sai một góc hay sai mọi góc nói lên bước phải sửa. found[comp][góc][giây] = [(loại, lời, nặng)]"""
    if shifted:
        print("\nCamera: ở", ", ".join(shifted), "mọi component cùng lệch một phía. Camera góc đó giải sai chứ hình không sai: xem lại views.py check trước khi sửa gì.")
    rows = []
    for c, V in found.items():
        V = {v: T for v, T in V.items() if v not in shifted}
        times = sorted({t for T in V.values() for t in T})
        for kind in TELL:
            hit = {v: {t: x[2] for t, w in T.items() for x in w if x[0] == kind} for v, T in V.items()}
            hit = {v: h for v, h in hit.items() if h}
            if not hit:
                continue
            late = len(times) > 1 and all(t == times[-1] for h in hit.values() for t in h)
            few = len(hit) <= max(1, len(V) // 2) and len(V) > 1
            when = sorted({t for h in hit.values() for t in h})
            rows.append((sum(sum(h.values()) for h in hit.values()), f"  {c:8} {kind:6} ở {', '.join(hit)} ({len(hit)}/{len(V)} góc; {', '.join(f'{t:.2f}' for t in when)} s): {TELL[kind][2 if late else 0 if few else 1]}"))
    print("\nSửa ở đâu, nặng trước nhẹ sau (sửa ở bước đầu tiên sai, rồi đo lại MỌI góc):")
    for _, r in sorted(rows, key=lambda r: -r[0]):
        print(r)
    if not rows:
        print("  không component nào vượt ngưỡng. Vẫn phải nhìn sheet từng góc: số không thấy dáng xấu")


def cells(maps, tag, w=400):
    h = round(w * H / W)
    pics = []
    if "ref" in maps:
        heat = maps["full"] * .35 + 40
        heat[maps["who"]] = heat[maps["who"]] * .6
        heat[maps["lack"]] = (40, 200, 255)
        heat[maps["over"]] = (255, 70, 40)
        pics = [maps["ref"], maps["full"], heat]
    else:
        pics = [maps["full"]]
    out = []
    for n, a in enumerate(pics):
        im = Image.fromarray(np.uint8(np.clip(a, 0, 255))).resize((w, h), Image.LANCZOS)
        ImageDraw.Draw(im).text((5, 4), tag if not n else ["", "dung", "xanh: thieu, do: thua"][n], fill=(255, 40, 90))
        out.append(im)
    return out


def paste(rows, out):
    w, h = rows[0][0].size
    n = max(len(r) for r in rows)
    im = Image.new("RGB", (n * (w + 3), len(rows) * (h + 3)), (20, 22, 26))
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            im.paste(c, (i * (w + 3), j * (h + 3)))
    im.save(out)
    print(out, im.size)


def measure(spec, page, folder, out, only, by):
    Q = spec.get("angles") or sys.exit("chưa có góc nào: chạy angles.py take")
    names = [L["id"] for L in spec["layers"]] if by == "layer" else [c["id"] for c in spec["components"]]
    sets = [[n] for n in names] if by == "layer" else [[L["id"] for L in spec["layers"] if L["comp"] == n] for n in names]
    eye, now = Eye(page, spec, folder), seal(spec)
    found, push, rows, turns, worse = {}, {}, [], [], []
    game = spec["cameras"].get("game") or next(iter(spec["cameras"].values()))
    home = {}
    try:
        for q in Q:
            if only and q["id"] not in only:
                continue
            say, hits = [], []
            for s in q["shots"]:
                if q["kind"] == "ref":
                    r, maps = compare(eye, s, names, sets)
                    hits.append(r["hit"])
                    for c, p in r["parts"].items():
                        w = sick(p)
                        found.setdefault(c, {}).setdefault(q["id"], {})[s["t"]] = w
                        say += [(x[2], f"{c} {s['t']:.2f}s {x[1]}") for x in w]
                        if p.get("move"):
                            push.setdefault(q["id"], []).append(p["move"])
                        else:
                            push.setdefault(q["id"], []).append([0, 0])
                    rows.append(cells(maps, f"{q['id']} {s['t']:.3f}s trung {r['hit']:.0%}"))
                else:
                    if s["t"] not in home:
                        home[s["t"]] = alone(eye, {"t": s["t"], "cam": front(spec, s["t"]) if spec.get("shots") else game}, names, sets)[0]
                    r, maps = alone(eye, s, names, sets)
                    say += [(1, f"{c} {s['t']:.2f}s {x}") for c, p in r.items() for x in odd(p, home[s["t"]].get(c))]
                    turns += cells(maps, f"{q['id']} {s['t']:.3f}s")
            say = [x for _, x in sorted(say, key=lambda x: -x[0])]
            line_ = (f"trùng hình {', '.join(f'{h:.0%}' for h in hits)}. " if hits else "") + ("; ".join(say[:6]) + (f"; và {len(say) - 6} lỗi nhẹ hơn" if len(say) > 6 else "") or "không component nào vượt ngưỡng")
            score = float(np.mean(hits)) if hits else -len(say)
            if by != "layer":
                if q.get("score") is not None and score < q["score"] - (.02 if hits else 0):
                    worse.append(f"{q['id']} ({q['score']:.0%} → {score:.0%})" if hits else f"{q['id']} (thêm {int(q['score'] - score)} lỗi)")
                q.update(measured=line_, score=round(score, 4), seal=now)
            print(f"{q['id']:8} {q['name'][:24]:24} {line_}")
        if not only and by != "layer":
            import orbit
            bad, seen = orbit.go(spec, eye.b, around, pivot, folder)
            spec["round"] = {"seal": now, "seen": seen, "faults": bad}
            print(f"\nĐi một vòng: {seen} ảnh, từng component so với chính nó ở góc ref, {len(bad)} lỗi")
            print("\n".join("  HỎNG " + x for x in orbit.lines(bad)) or "  component nào cũng còn nguyên khối")
            if out:
                tour = orbit.sheet(spec, eye.b, around, pivot, out)
                print(f"  {', '.join(map(str, tour))}: hàng đầu là góc ref. Mắt chấm từng hàng, máy không thấy được mép cắt thẳng, mép đĩa lộ, góc nhọn: đẹp ngang hàng đầu chưa?")
                card, was = orbit.solo(spec, eye.b, around, pivot, Path(out).with_name(Path(out).stem + "-lop.jpg")), spec.get("solo") or {}
                spec["solo"] = {"seal": now, "ok": was.get("ok") if was.get("seal") == now else None, "off": was.get("off", "") if was.get("seal") == now else ""}
                print(f"  {card}: từng lớp đứng một mình (góc ref | sát sàn | từ trên). Lớp nào mang cả hình của vật khác, ví dụ tấm laser có nửa vòng sàn? Xem xong ghi solo.ok, solo.off")
                print("\n".join("  " + x for x in orbit.pairs(orbit.twins(spec, eye.b, around, pivot, folder))) or "  không tấm đứng nào trùng nét với tờ sàn")
    finally:
        eye.close()
    if found:
        still = [v for v, M in push.items() if len(M) > 3 and np.linalg.norm(np.mean(M, 0)) > 8 and np.mean([np.dot(m, np.mean(M, 0)) > 0 for m in M]) > .75]
        verdict(found, still)
    if worse:
        print("\nKÉM ĐI so với lần đo trước:", ", ".join(worse), "- lần sửa vừa rồi được góc này hỏng góc kia")
    if out:
        if rows:
            paste(rows, out)
        if turns:
            n = max(len(q["shots"]) for q in Q)
            o = Path(out)
            paste([turns[i:i + n * 2] for i in range(0, len(turns), n * 2)], o.with_name(o.stem + "-xoay" + o.suffix) if rows else o)


def sheet(spec, page, folder, out, only, t, layers, box):
    eye, rows = Eye(page, spec, folder), []
    sets = [layers] if layers else [[L["id"] for L in spec["layers"] if L["comp"] == c["id"]] for c in spec["components"]]
    try:
        for q in spec["angles"]:
            if only and q["id"] not in only:
                continue
            for s in q["shots"]:
                if t is not None and abs(s["t"] - t) > .02:
                    continue
                tag = f"{q['id']} {s['t']:.3f}s"
                if q["kind"] == "ref":
                    maps = compare(eye, s, [str(i) for i in range(len(sets))], sets)[1]
                else:
                    maps = dict(full=eye(s, [])[0])
                if layers:
                    maps["full"] = eye(s, [layers])[2][0]
                r = cells(maps, tag, 800)
                if box:
                    x, y, w, h = box
                    r = [c.crop((x, y, x + w, y + h)).resize((round(w * 640 / max(w, h)), round(h * 640 / max(w, h))), Image.LANCZOS) for c in r]
                rows.append(r)
    finally:
        eye.close()
    if not rows:
        sys.exit("không có góc hoặc giây đó. Có: " + "; ".join(f"{q['id']} {', '.join(str(s['t']) for s in q['shots'])}" for q in spec["angles"]))
    paste(rows, out)


def flat(spec, page, folder, out, src, on, times, r, y, layers):
    """cùng một mặt phẳng nhìn từ mọi góc, ref cạnh bản dựng: nét nào nằm trên mặt đó thì đứng yên một chỗ ở mọi cột, đọc được góc quanh vành và khoảng lệch"""
    sys.path[:0] = [str(HERE.parents[2] / "vfx-3d" / "scripts"), str(HERE.parents[2] / "vfx-bbox" / "scripts")]
    from concurrent.futures import ThreadPoolExecutor
    from scipy.ndimage import map_coordinates
    import steady, warnings
    from views import Views, plane, project
    warnings.simplefilter("ignore")
    V = Views(src)
    c, a, b, r = plane(V, on, r, y)
    n = 380
    u, v = np.meshgrid(np.linspace(-r, r, n), np.linspace(-r, r, n))
    X, N, T = (c + u[..., None] * a + v[..., None] * b).reshape(-1, 3), np.cross(a, b), [V.after(t) for t in times]

    def face(i):                                                  # nhìn gần như sát cạnh thì trải ra chỉ còn vệt kéo dài
        d = np.array(V.cam(i, T[0])["pos"]) - c
        return abs(d @ N) / np.linalg.norm(d)
    ids = [i for i in V.v if face(i) >= .22]
    if not ids:
        sys.exit("không góc nào nhìn vào mặt này đủ chéo")
    eye = Eye(page, spec, folder)
    try:
        made = {}
        for i in ids:
            for t in T:
                full, bare, solo, _ = eye(dict(t=V.second(t), cam=V.cam(i, t)), [layers] if layers else [])
                made[i, t] = (solo[0] if layers else full) - bare
    finally:
        eye.close()

    def seen(k):
        im, ba = (q.resize((W, H)) for q in (V.frame(*k), V.bare(k[0])))
        q, x, z = steady.track([im, ba])[0][:3]
        return A(im) - A(steady.undo(ba, (1 / q, -x / q, -z / q))[0])
    with ThreadPoolExecutor(6) as ex:
        ref = dict(zip(made, ex.map(seen, list(made))))

    def lay(D, i, t):
        q = project(V.cam(i, t), W, H, X).reshape(n, n, 2)
        return np.stack([map_coordinates(D[..., k], [q[..., 1], q[..., 0]], order=1, cval=np.nan) for k in range(3)], -1)

    def cell(m, tag):
        im = Image.fromarray(np.uint8(np.clip(np.nan_to_num(m) * 1.8 + 28, 0, 255)))
        g, h = ImageDraw.Draw(im), n / 2
        if on != "floor":
            q = V.d["rings3d"][on]["radius"] * h / r
            g.ellipse((h - q, h - q, h + q, h + q), outline=(150, 40, 60))
        for d in range(0, 360, 30):
            g.text((h + .93 * h * math.cos(math.radians(d)) - 8, h + .93 * h * math.sin(math.radians(d)) - 5), str(d), fill=(255, 210, 0))
        g.text((4, 4), tag, fill=(255, 60, 120))
        return im
    rows = []
    for t in T:
        for tag, S in (("ref", ref), ("build", made)):
            L = [lay(S[i, t], i, t) for i in ids]
            rows.append([cell(m, f"{tag} {i} {V.second(t):.3f}s") for m, i in zip(L, ids)] + [cell(np.nanmedian(np.stack(L), 0), f"{tag} ALL")])
    paste(rows, out)
    print("góc quanh vành ghi quanh mép (độ), nửa cạnh", round(float(r), 2), "m. Góc bị bỏ vì nhìn sát mặt:", ", ".join(i for i in V.v if i not in ids) or "không")


SPIN = """([id,mode,N,eye,cam])=>{                                     // đổi kiểu quay của một lớp ngay trong trang; góc ref chính luôn giữ nguyên hình
 const L=lab.layers.find(l=>l.id===id),P=lab.parts.get(id),W=window.__was||(window.__was={}),K=['orient','lay','layAt','band','mesh'],Q=['up','nrm','len','wid'];
 W[id]=W[id]||{L:Object.fromEntries(K.map(k=>[k,L[k]])),P:P.map(p=>Object.fromEntries(Q.map(k=>[k,p[k]])))};
 Object.assign(L,W[id].L);P.forEach((p,i)=>Object.assign(p,W[id].P[i]));if(mode==='now')return;
 const s=(a,b)=>a.map((v,i)=>v-b[i]),m=(a,k)=>a.map(v=>v*k),d=(a,b)=>a.reduce((x,v,i)=>x+v*b[i],0),x=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],l=a=>Math.hypot(...a)||1e-9,n=a=>m(a,1/l(a));
 const base=c=>{const f=n(s(c.target,c.pos)),r=n(x(f,[0,1,0]));return{f,r,u:x(r,f)}},E=base(eye),C=base(cam);
 if(P.some(p=>p.path)){                                                  // dải: tắt band của lớp nước thì shader không vẽ được, nên lớp đó chỉ đổi độ nghiêng
  if(mode==='lean'&&W[id].L.band)L.band={...W[id].L.band,lean:(W[id].L.band.lean||0)+N};
  else if(mode==='lean'){const q=P[0].path.P,c=L.layAt||m(q.reduce((a,b)=>a.map((v,i)=>v+b[i]),[0,0,0]),1/q.length);L.band={axis:L.lay,at:c,lean:N,curl:6,cols:8,graze:[.02,.12]};L.lay=null}
  else L.lay=mode==='camera'?null:N;
  return}
 const as=L.aspect||[1,1],round=W[id].L.orient==='billboard';L.orient='velocity';
 for(const p of P){
  const k=p.track,A=k?k[k.length>>1][1]:p.at,v=n(s(eye.pos,A));let up=p.up||(round?s(m(E.u,Math.cos(p.rot)),m(E.r,Math.sin(p.rot))):p.dir),len=p.len!=null?p.len:p.size*as[1],wid=p.wid!=null?p.wid:p.len!=null?p.len*.2:p.size*as[0];
  const show=l(x(up,v));                                                 // phần trục dài mà góc chính thấy được
  if(mode==='camera'){const a=d(up,E.r),b=d(up,E.u);up=n(s(m(C.r,a),m(C.u,-b)));len*=show}
  else if(mode==='frozen')p.nrm=v;
  else{let y=n(x(N,x(v,up)));if(d(y,up)<0)y=m(y,-1);len*=show/Math.max(.35,l(x(y,v)));up=y;if(mode==='plane'){wid/=Math.max(.35,l(x(n(x(y,N)),v)));p.nrm=N}}
  p.up=up;p.len=len;p.wid=wid}}"""
MODES = {"now": "đang dùng", "axis": "trục dài đứng yên, bề ngang quay về camera", "camera": "quay hẳn về camera", "frozen": "nằm yên, mặt hướng về góc chính"}
WAY = lambda b: MODES.get(b) or ("đứng yên, nghiêng khỏi mặt vành như thành phễu" if b.startswith("nghiêng") else "trục dài nằm theo mặt này, bề ngang vẫn quay về camera" if b.startswith("dọc") else "nằm hẳn trong mặt này")


def turn(spec, page, folder, src, only):
    """mỗi lớp thử từng kiểu quay. Phần lớp phải lo = ref trừ đi mọi lớp khác; kiểu nào làm lớp giống phần đó nhất ở mọi góc thì đúng"""
    sys.path[:0] = [str(HERE.parents[2] / "vfx-3d" / "scripts"), str(HERE.parents[2] / "vfx-bbox" / "scripts")]
    Q = [q for q in spec.get("angles") or [] if q["kind"] == "ref"]
    if len(Q) < 2:
        sys.exit("cần ref ít nhất hai góc (angles.py take effect.json views.json). Ref một góc thì chọn bằng mục "Turn the drawing first" ở ../../vfx-3d/references/choose-form.md")
    planes = {"sàn": [0, 1, 0]}
    main_ = Q[0]["id"]
    if src:
        d = json.loads(Path(src).read_text(encoding="utf-8"))
        planes.update({f"mặt {k}": v["axis"] for k, v in (d.get("rings3d") or {}).items()})
        main_ = next((v["id"] for v in d["views"] if v.get("main")), main_)
    first = next((q for q in Q if q["id"] == main_), Q[0])
    eye = Eye(page, spec, folder)
    draw = "([t,cam,w,h,show])=>{lab.resize(w,h);const f=new Function('i','return '+show);lab.draw(t,{cam,bg:'stage',person:true,show:f});return $lab.toDataURL('image/png')}"
    got = lambda t, cam, show: A(Image.open(io.BytesIO(base64.b64decode(eye.b.p.evaluate(draw, [t, cam, W // 2, H // 2, show]).split(",", 1)[1]))).convert("RGB"))
    back = {}
    alive = lambda i: eye.b.p.evaluate("i=>{const P=lab.parts.get(i),L=lab.layers.find(l=>l.id===i);return [!!P.some(p=>p.path),L.mesh,L.orient||'billboard',!!L.lay,!!L.band]}", i)
    say = []
    try:
        for L in spec["layers"]:
            i = L["id"]
            if only and i not in only:
                continue
            strip, mesh, orient, lay, band = alive(i)
            if not strip and (mesh != "quad" or orient in ("ground", "held", "stand", "face", "fixed", "along")):
                continue
            ways = [("now", "now", None)]
            if strip and band:
                ways += [(f"nghiêng {k:+d}", "lean", k) for k in (-60, -30, 30, 60)]
            elif strip:
                ways += ([("camera", "camera", None)] + [(f"nghiêng {k:+d}", "lean", k) for k in (-60, -30, 30, 60, 90)] if lay else []) + [(k, "plane", v) for k, v in planes.items()]
            else:
                ways += [("camera", "camera", None)] if orient != "billboard" else [("axis", "axis", None)]
                ways += [("frozen", "frozen", None)] + [(k, "plane", v) for k, v in planes.items()] + [(f"dọc {k}", "along", v) for k, v in planes.items()]
            score = {w[0]: {} for w in ways}
            for q in Q:
                for n, sh in enumerate(q["shots"]):
                    key = (q["id"], n)
                    ref, bg = (A(pic(sh[k], folder).resize((W // 2, H // 2), Image.LANCZOS)) for k in ("src", "bare"))
                    if key not in back:
                        a, b = got(sh["t"], sh["cam"], "false"), A(Image.open(io.BytesIO(base64.b64decode(eye.b.p.evaluate(DRAW, [sh["t"], sh["cam"], W // 2, H // 2, [], True])[2].split(",", 1)[1]))).convert("RGB"))
                        back[key] = a, binary_dilation(np.abs(a - b).max(-1) > 8, iterations=5)
                    bare, who = back[key]
                    rest = got(sh["t"], sh["cam"], f"i!=={json.dumps(i)}") - bare
                    made = {}
                    for name, mode, N in ways:
                        eye.b.p.evaluate(SPIN, [i, mode, N, first["shots"][min(n, len(first["shots"]) - 1)]["cam"], sh["cam"]])
                        made[name] = got(sh["t"], sh["cam"], "true") - bare - rest
                    eye.b.p.evaluate(SPIN, [i, "now", None, sh["cam"], sh["cam"]])
                    zone = binary_dilation(np.max([np.abs(m).max(-1) for m in made.values()], 0) > 12, iterations=8) & ~who
                    if zone.sum() < 60:
                        continue
                    want = (ref - bg - rest) * zone[..., None]
                    for name, m in made.items():
                        m = m * zone[..., None]
                        c = [float((a * b).sum() / math.sqrt((a * a).sum() * (b * b).sum() + 1e-6)) for a, b in ((soft(want, g), soft(m, g)) for g in (1.5, 4))]
                        score[name].setdefault(q["id"], []).append(float(np.mean(c)))
            ids = [q["id"] for q in Q if q["id"] in score["now"]]
            if len(ids) < 2:
                say.append((i, "hiện ở chưa tới hai góc, không thử được", None))
                continue
            T = {w: [float(np.mean(score[w][v])) for v in ids] for w in score}
            far = [k for k, v in enumerate(ids) if v != first["id"]]                 # góc chính không phân xử được: kiểu nào ở đó cũng ra một hình
            mean = {w: float(np.mean([T[w][k] for k in far])) for w in T}
            best = max(mean, key=mean.get)
            print(f"\n{i} {L.get('name', '')}: đang " + ("nằm trong một mặt (lay, band)" if lay or band else "dải quay về camera" if strip else {"billboard": "quay hẳn về camera", "velocity": "khóa trục dài, bề ngang quay về camera"}.get(orient, orient)))
            print("   " + " " * 14 + "  tb  " + " ".join(f"{v[:6]:>6}" for v in ids))
            for w in sorted(T, key=lambda w: -mean[w]):
                print(f"   {w:14} {mean[w]:5.2f} " + " ".join(f"{x:6.2f}" for x in T[w]))
            gain, drop = mean[best] - mean["now"], min(T[best][k] - T["now"][k] for k in far)
            weak = max(mean.values()) < .15
            word = ("mọi kiểu đều gần 0: lớp này sai CHỖ hoặc sai GIỜ trước đã, sửa độ sâu rồi thử lại" if weak else "giữ kiểu đang dùng" if best == "now" or gain < .02 else
                    f"nên thử {best} ({WAY(best)}): trung bình +{gain:.2f}, không góc nào tụt rõ. Dựng bản riêng, measure cả effect, nhìn sheet rồi mới nhận" if drop > -.04 else
                    f"{best} hơn trung bình +{gain:.2f} nhưng có góc tụt {-drop:.2f}: chưa nhận. Thường là lớp gộp hai loại mảnh, hoặc sai độ sâu ở góc đó")
            print("   ->", word)
            say.append((i, word, best))
    finally:
        eye.close()
    print("\nTóm lại:")
    for i, w, _ in say:
        print(f"  {i:8} {w}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["take", "measure", "sheet", "flat", "turn", "list"])
    ap.add_argument("effect", type=Path), ap.add_argument("rest", nargs="*")
    ap.add_argument("--at"), ap.add_argument("--view"), ap.add_argument("--by", choices=["comp", "layer"], default="comp")
    ap.add_argument("--t", type=float), ap.add_argument("--only"), ap.add_argument("--box", help="x,y,rộng,cao trên khung 800x450")
    ap.add_argument("--views", type=Path, help="flat, turn: views.json đã giải"), ap.add_argument("--on", default="floor", help="flat: floor hoặc tên vành")
    ap.add_argument("--r", type=float, help="flat: nửa cạnh, m"), ap.add_argument("--y", type=float, default=0, help="flat: mặt sàn nâng lên bao nhiêu m, cho thứ bay là là")
    a = ap.parse_args()
    spec = json.loads(a.effect.read_text(encoding="utf-8"))
    cut = lambda v, f=str: [f(x) for x in v.split(",")] if v else None
    if a.cmd == "take":
        take(a.effect, spec, a.rest[0] if a.rest else None, cut(a.at, float))
    elif a.cmd == "measure":
        measure(spec, a.rest[0] if a.rest else ap.error("thiếu RA.html"), a.effect.parent, a.rest[1] if len(a.rest) > 1 else None, cut(a.view), a.by)
    elif a.cmd == "sheet":
        if len(a.rest) < 2:
            ap.error("thiếu RA.html hoặc SO.png")
        return sheet(spec, a.rest[0], a.effect.parent, a.rest[1], cut(a.view), a.t, cut(a.only), cut(a.box, int))
    elif a.cmd == "flat":
        if len(a.rest) < 2 or not a.views or not a.at:
            ap.error("flat cần RA.html, SO.png, --views và --at")
        return flat(spec, a.rest[0], a.effect.parent, a.rest[1], a.views, a.on, cut(a.at, float), a.r, a.y, cut(a.only))
    elif a.cmd == "turn":
        return turn(spec, a.rest[0] if a.rest else ap.error("thiếu RA.html"), a.effect.parent, a.views, cut(a.only))
    else:
        stop, bad = unseen(spec)
        for q in spec.get("angles") or []:
            print(f"{'ĐẠT ' if q.get('ok') else 'HỎNG' if q.get('ok') is False else '....'} {q['id']:8} {q['kind']:4} {q.get('name', '')}: {q.get('off') or 'chưa chấm'}")
        return print("\n".join(stop) or "đã soi đủ góc" + (f", chưa đạt: {', '.join(bad)}" if bad else ""))
    a.effect.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
