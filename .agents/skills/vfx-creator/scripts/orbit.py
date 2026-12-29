"""Đi một vòng quanh effect: từng component có còn nguyên khối ở mọi góc không. `angles.py measure` gọi mô đun này.

Chạy riêng khi đang dựng (không ghi gì vào effect.json):
  python orbit.py solo  effect.json RA.html SO.jpg [--only PT02,PT09]        từng lớp ĐỨNG MỘT MÌNH: góc ref | sát sàn | từ trên
  python orbit.py sheet effect.json RA.html SO.jpg --at 0.4,1.6,3.1 [--views 0,45,90,180,270,45/12,0/84] [--only A,B] [--hide C] [--zoom 2.5]
                                                                              hàng là góc (độ quay, hoặc quay/độ cao), cột là giây
  python orbit.py pair  effect.json RA.html SO.jpg --at 0.4,1.6 --ref "khung/%03d.png" --fps 30 --zero 13 [--box x,y,rộng,cao] [--only A,B]
                                                                              bản dựng ở trên, khung video ở dưới, cùng giây (--zero: khung ứng với giây 0)

Vì sao đo từng component: số đo cả khung hình (sáng, màu, nét, mép) gần như không đổi giữa một bản chỉ đúng ở góc ref và một bản đúng mọi góc.
Lỗi nằm ở từng khối: vỏ thủng, khói hở nửa vòng sau, tấm co lại, nên so mỗi component với CHÍNH NÓ ở góc ref, cùng giây.
"""
import base64
import io
import contextlib
import math

import cv2
import numpy as np
from scipy.ndimage import binary_fill_holes

W, H = 416, 234
VIEWS = [("ref", 0, None)] + [(f"x{a}", a, None) for a in range(45, 360, 45)] + [("thap", 30, 5), ("thap210", 210, 5), ("cao", 30, 52), ("tren", 0, 84)]
STEPS = (.08, .25, .45, .65, .85)
WHERE = {"thap": "sát sàn", "thap210": "sát sàn phía sau", "cao": "chếch cao", "tren": "từ trên"}
JS = ("([t,cams,ids,w,h])=>{lab.resize(w,h);return cams.map(cam=>{lab.draw(t,{cam,bg:'stage',person:false,post:false,show:i=>!ids||ids.includes(i)});return $lab.toDataURL('image/jpeg',.93)})}")
JS = JS.replace("!ids||ids.includes(i)", "ids===1||(ids!==0&&ids.includes(i))")
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
pic = lambda u: cv2.imdecode(np.frombuffer(base64.b64decode(u.split(",", 1)[1]), np.uint8), 1).astype(np.float32)


def say(v):
    return WHERE.get(v) or (f"xoay {v[1:]}°" if v[0] == "x" else v)


def mids(spec, game):
    """góc nằm giữa lúc đổi bản (`sight`): chỗ hay bị hụt hình nhất"""
    p = np.array(game["pos"], float) - np.array(game["target"], float)
    e0, out = math.degrees(math.asin(p[1] / np.linalg.norm(p))), {}
    for L in spec["layers"]:
        q = L.get("sight") or {}
        for k in ("near", "away"):
            if k in q:                                            # lệch g độ trên mặt cầu ở độ cao e0 ≈ yaw g/cos(e0)
                g = sum(q[k]) / 2 / max(.3, math.cos(math.radians(e0)))
                out[f"x{round(g)}"] = (g, None)
        for k in ("up", "flat"):
            if k in q:
                out[f"cao {round(sum(q[k]) / 2)}°"] = (30, sum(q[k]) / 2)
    keep = {}
    for n, v in sorted(out.items(), key=lambda x: (x[1][1] or 0, x[1][0])):
        if all(abs(v[0] - o[0]) > 4 or abs((v[1] or 0) - (o[1] or 0)) > 4 for o in keep.values()):
            keep[n] = v
    return [(n, *v) for n, v in keep.items()][:5]


def shape(a, bare):
    d = np.abs(a - bare).max(-1)
    m = cv2.morphologyEx((blur(d, 1.6) > 16).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
    o = {"area": float(m.mean()), "d": d}
    if o["area"] < .0015:
        return o
    full = binary_fill_holes(m)
    core = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7)))                  # bỏ tia, hạt lẻ: chúng làm đường bao phình ra chứ khối không vỡ
    ys, xs = np.where(core if core.mean() > .5 * m.mean() else m)
    hull = cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))
    rw, rh = cv2.minAreaRect(hull)[1]
    edge = np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]]).mean()
    o.update(solid=float((binary_fill_holes(core) if core.mean() > .5 * m.mean() else full).sum() / max(1, cv2.contourArea(hull))), hole=float((full & (m == 0)).sum() / full.sum()), thin=min(rw, rh) / max(rw, rh, 1), light=float((d * m).sum() / m.sum()), out=float(edge))
    return o


def ring(d, cam, at):
    """nhìn từ trên: độ phủ theo 24 hướng quanh tâm; hướng 6 là phía camera ref đứng"""
    d = blur(d, 1.6)
    p, g = np.array(cam["pos"], float), np.array(cam["target"], float)
    f = (g - p) / np.linalg.norm(g - p)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    q, F = np.array(at, float) - p, H / 2 / math.tan(math.radians(cam["vfov"] / 2))
    cx, cy = W / 2 + F * (q @ r) / (q @ f), H / 2 - F * (q @ np.cross(r, f)) / (q @ f)
    y, x = np.mgrid[0:H, 0:W]
    rr, on = np.hypot(x - cx, y - cy), d > 16
    if on.sum() < 60:
        return None
    R = np.percentile(rr[on], 80)
    k = (((np.degrees(np.arctan2(y - cy, x - cx)) + 360) % 360) // 15).astype(int)
    m = (rr < R) & (rr > .3 * R)
    return [float(on[m & (k == i)].mean()) if (m & (k == i)).any() else np.nan for i in range(24)]


def gap(c):
    """khoảng trống liền nhau dài nhất (độ) ở phía camera ref không thấy, khi phía nó thấy thì đầy"""
    if c is None or np.isnan(c).any():
        return 0
    c = np.array(c)
    if c[3:10].mean() < .6:
        return 0
    bad = np.r_[c < .3 * c[3:10].mean(), c < .3 * c[3:10].mean()]
    best = n = 0
    for b in bad:
        n = n + 1 if b else 0
        best = max(best, n)
    return min(best, 24) * 15


def wrong(v, q, g):
    """component này ở góc v hỏng gì, so với chính nó ở góc ref"""
    if g["area"] < .004 or "solid" not in g:
        return []
    if "solid" not in q:
        return ["mất hẳn hình"]
    w, mass = [], g["solid"] > .78 and g["thin"] > .45 and g["out"] < .12            # khối gọn: cầu, cục khói, vòm. Dải, tia, hạt rải thì chỉ xét mất hình
    tilt = v in WHERE or v.startswith("cao")
    r = q["area"] / g["area"]
    if r < (.3 if tilt else .5 if mass else .22):
        w.append(f"chỉ còn {r:.0%} diện tích")
    if mass:
        if q["hole"] > g["hole"] + .08:
            w.append(f"thủng {q['hole']:.0%}")
        if q["solid"] < g["solid"] - .18 and not tilt:
            w.append("hình vỡ, rỗng một bên")
        if q["light"] < .7 * g["light"]:
            w.append(f"tối còn {q['light'] / g['light']:.0%}")
        if r > (2.6 if tilt else 2.1):
            w.append(f"phình gấp {r:.1f} lần")
    if g["thin"] > .3 and q["thin"] < .1 and not tilt:
        w.append("dẹt thành một nét")
    return w


def front(spec, t):
    from angles import front as f
    return f(spec, t)


def centred(cam, at):
    """camera ref dời ngang để nhìn thẳng vào tâm component, giữ hướng và khoảng cách"""
    p, g, c = (np.array(v, float) for v in (cam["pos"], cam["target"], at))
    f = (g - p) / np.linalg.norm(g - p)
    far = max(.5, float((c - p) @ f))
    return dict(cam, pos=(c - f * far).tolist(), target=c.tolist())


def heart(spec, comp, t):
    """tâm thật của component ở giây t. Một component có khi nổ ở nhiều chỗ khác nhau (tay cung đổi chỗ sau mỗi cú lướt), xoay quanh `at` cố định thì nó ra khỏi khung và bị kể oan là mất hình"""
    P = []
    for L in spec["layers"]:
        for q in (L.get("emit") or {}).get("points") or [] if L["comp"] == comp["id"] else []:
            a = q["delay"] if q.get("delay") is not None else L.get("delay") or 0
            if a <= t <= a + (q.get("life") or L.get("life") or 0):
                if isinstance(q.get("at"), list):
                    P.append(np.array(q["at"], float))
                elif isinstance(q.get("track"), list) and q["track"]:
                    P.append(np.array(min(q["track"], key=lambda k: abs(a + k[0] - t))[1], float))
                elif isinstance(q.get("path"), list):                          # dải chạy theo đường: tâm là chỗ đầu dải đang ở, không phải giữa cả đường
                    Q, u = np.array(q["path"], float), (t - a) / max(1e-6, q.get("life") or L.get("life") or 1)
                    k = np.interp(u, *zip(*L["head"])) if L.get("head") else .5
                    P.append(Q[int(np.clip(k, 0, 1) * (len(Q) - 1))])
    return np.mean(P, 0).tolist() if P else comp["at"]


def go(spec, browser, around, pivot, base=None):
    """→ (danh sách lỗi [{comp, view, t, why}], số ảnh đã xét)"""
    with contextlib.redirect_stdout(io.StringIO()):
        game = pivot(spec, spec["cameras"].get("game") or next(iter(spec["cameras"].values())))
    V = VIEWS + mids(spec, game)
    shoot = lambda t, ids, cams: [pic(u) for u in browser.p.evaluate(JS, [t, cams, ids, W, H])]
    bad, seen = [], 0
    for c in spec["components"]:
        # thứ nằm sàn dẹt khi nhìn thấp là đúng: chỉ xét phần đứng của component. Xoay quanh tâm của chính nó, không thì khối ở xa trục co và chạy khỏi khung vì phối cảnh
        flat = {L["id"] for L in spec["layers"] if L["comp"] == c["id"] and lies(L, base)}
        ids = [L["id"] for L in spec["layers"] if L["comp"] == c["id"] and L["id"] not in flat]
        along = any(L["comp"] == c["id"] and L.get("mesh") in ("path", "ribbon") for L in spec["layers"])      # thứ đi từ A tới B không ôm quanh tâm nào, đừng đòi nó phủ đủ hướng
        a, b = c.get("when") or spec["duration"]
        for t in sorted({round(a + k * (b - a), 3) for k in STEPS}) if ids else []:
            mid = heart(spec, c, t)
            own = centred(game if not spec.get("shots") else front(spec, t), mid)
            cams = [own if n == "ref" else around(own, y, e) for n, y, e in V]
            Q = [shape(x, y) for x, y in zip(shoot(t, ids, cams), shoot(spec["duration"][0], 0, cams))]
            if Q[0]["area"] < .004:
                continue
            seen += len(V) - 1
            for (n, _, _), q in list(zip(V, Q))[1:]:
                bad += [{"comp": c["id"], "view": n, "t": t, "why": x} for x in wrong(n, q, Q[0])]
            i = [n for n, *_ in V].index("tren")
            k = gap(ring(Q[i]["d"], cams[i], mid))
            if k >= 75 and not along:
                bad.append({"comp": c["id"], "view": "tren", "t": t, "why": f"hở {k}° ở phía camera ref không thấy"})
    # hụt hình, tối, vỡ ở đúng một ảnh duy nhất thì thường là dải mỏng nhìn đúng mép: để mắt chấm, không chặn
    n = {}
    for q in bad:
        n[q["comp"], q["why"].split(" ")[0]] = n.get((q["comp"], q["why"].split(" ")[0]), 0) + 1
    return [q for q in bad if n[q["comp"], q["why"].split(" ")[0]] > 1 or q["why"].split(" ")[0] in ("thủng", "hở", "mất")], seen


def grave(q):
    """lỗi chặn publish: mất hẳn hình, thủng, hở. Co lại, tối đi, dẹt, phình thì mắt quyết"""
    return q["why"].split(" ")[0] in ("mất", "thủng", "hở")


def beats(spec, n=14):
    """giây cho tờ ảnh: đoạn nào nhiều component cùng sống thì soi dày hơn, vì lỗi hay nằm ở lúc khối này nhường chỗ cho khối kia"""
    C = [c["when"] for c in spec["components"] if c.get("when")] or [spec["duration"]]
    T = np.array(sorted(a + k * (b - a) for a, b in C for k in np.linspace(.06, .9, 15)))
    return [round(float(t), 3) for t in np.quantile(T, np.linspace(0, 1, n))]


def sheet(spec, browser, around, pivot, out):
    """hai tờ ảnh để mắt chấm: hàng đầu là góc ref, mỗi hàng dưới một góc, mỗi cột một nhịp. Trả tên hai tệp"""
    from pathlib import Path
    with contextlib.redirect_stdout(io.StringIO()):
        game = pivot(spec, spec["cameras"].get("game") or next(iter(spec["cameras"].values())))
    T, files = beats(spec), []
    look = lambda t: (lambda g: [g if n == "ref" else around(g, y, e) for n, y, e in VIEWS])(front(spec, t) if spec.get("shots") else game)
    cols = [[pic(u) for u in browser.p.evaluate(JS, [t, look(t), 1, W, H])] for t in T]
    for k in (0, 1):
        part, rows = range(k * len(T) // 2, (k + 1) * len(T) // 2), []
        for i, (n, _, _) in enumerate(VIEWS):
            r = np.hstack([cv2.resize(cols[c][i], (280, 158), interpolation=cv2.INTER_AREA) for c in part]).astype(np.uint8)
            for x, c in enumerate(part):
                cv2.putText(r, f"{n} {T[c]:.2f}s", (x * 280 + 5, 14), 0, .42, (200, 255, 200), 1)
            rows.append(r)
        files.append(Path(out).with_name(f"{Path(out).stem}-vong{k + 1}.jpg"))
        cv2.imencode(".jpg", np.vstack(rows), [1, 90])[1].tofile(str(files[-1]))
    return files


def life(L):
    """những giây đáng xem của một lớp: lớp sống lâu thì xem ba lúc"""
    num = lambda v, d: float(v[0] if isinstance(v, list) else v) if v not in (None, 0, []) else d
    a, n = num(L.get("delay"), 0.), num(L.get("life"), .5)
    P = [q for q in (L.get("emit") or {}).get("points") or [] if q.get("delay") is not None]
    if P:                                                                    # mỗi hạt có giờ riêng, như tấm vẽ theo khung: giờ của lớp không nói gì, chụp theo nó thì ra ô đen
        mid = sorted(float(q["delay"]) + num(q.get("life"), n) * .45 for q in P)
        return sorted({round(mid[int(k * (len(mid) - 1))], 3) for k in ((.12, .5, .85) if mid[-1] - mid[0] > 1.2 else (.12, .6) if mid[-1] - mid[0] > .2 else (.5,))})
    return [round(a + n * k, 3) for k in ((.12, .5, .85) if n > 1.2 else (.45,))]


def solo(spec, browser, around, pivot, out, only=None, w=1120, h=630, cell=(236, 133), cols=3):
    """tờ ảnh từng lớp đứng một mình, mỗi lớp ba góc. Hình của vật khác dính vào một lớp thì ở góc ref nằm trùng khít nên không ai thấy, đứng riêng là lộ"""
    from pathlib import Path
    with contextlib.redirect_stdout(io.StringIO()):
        game = pivot(spec, spec["cameras"].get("game") or next(iter(spec["cameras"].values())))
    cams, bare, tiles = [game, around(game, 30, 8), around(game, 0, 84)], {}, []
    for L in spec["layers"]:
        if only and L["id"] not in only:
            continue
        for t in life(L):
            if spec.get("shots"):
                g = front(spec, t)
                cams = [g, around(g, 30, 8), around(g, 0, 84)]
            P = [pic(u) for u in browser.p.evaluate(JS, [t, cams, [L["id"]], w, h])]
            if t not in bare:
                bare[t] = [pic(u) for u in browser.p.evaluate(JS, [t, cams, 0, w, h])]
            row = []
            for n, a, b in zip(("ref", "sát sàn", "trên"), P, bare[t]):
                on = blur(np.abs(a - b).max(-1), 2) > 9
                ys, xs = np.where(on)
                if len(xs) > 40:                                                # cắt sát hình của lớp, giữ đúng tỉ lệ
                    x0, x1, y0, y1 = np.percentile(xs, .5), np.percentile(xs, 99.5), np.percentile(ys, .5), np.percentile(ys, 99.5)
                    k = min(1, max((x1 - x0) * 1.25 / w, (y1 - y0) * 1.25 / h, .12))
                    x, y = np.clip((x0 + x1) / 2 - k * w / 2, 0, w - k * w), np.clip((y0 + y1) / 2 - k * h / 2, 0, h - k * h)
                    a = a[int(y):int(y + k * h), int(x):int(x + k * w)]
                a = cv2.resize(np.clip(a * 1.25, 0, 255).astype(np.uint8), cell, interpolation=cv2.INTER_AREA)
                if n == "ref":
                    cv2.putText(a, f"{L['id']} {t:.2f}s", (5, 14), 0, .42, (200, 255, 200), 1)
                row.append(a if len(xs) > 40 else a // 3)
            tiles.append(cv2.copyMakeBorder(np.hstack(row), 0, 3, 0, 8, cv2.BORDER_CONSTANT, value=(70, 70, 70)))
    while len(tiles) % cols:
        tiles.append(tiles[0] * 0)
    cv2.imencode(".jpg", np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [1, 90])[1].tofile(str(Path(out)))
    return out


def lies(L, base):
    """lớp này nằm sát sàn không: `ground`, hoặc mesh riêng phẳng"""
    if L.get("orient") == "ground":
        return True
    f = base / "mesh" / f"{L.get('mesh')}.obj" if base else None
    if L.get("orient") != "fixed" or not f or not f.exists():
        return False
    V = np.array([[float(x) for x in q.split()[1:4]] for q in f.read_text(encoding="utf-8").splitlines() if q.startswith("v ")])
    d = np.ptp(V, 0)
    return bool(d[1] < .06 * max(d[0], d[2]))


def twins(spec, browser, around, pivot, base, w=640, h=360, zoom=2.2):
    """lớp đứng nào mang cùng NÉT với một lớp sàn: hình của sàn dính vào tấm đứng. Trả [(đứng, sàn, giây, phần nét trùng)]. Chỉ là lời nhắc, tờ `solo` mới là chỗ quyết định"""
    with contextlib.redirect_stdout(io.StringIO()):
        cam = pivot(spec, spec["cameras"].get("game") or next(iter(spec["cameras"].values())))
    cam, best = dict(cam, vfov=cam["vfov"] / zoom), {}
    for t in beats(spec, 16):
        if spec.get("shots"):
            cam = front(spec, t)
            cam = dict(cam, vfov=cam["vfov"] / zoom)
        A = [L for L in spec["layers"] if (L.get("delay") or 0) <= t <= (L.get("delay") or 0) + (L.get("life") or 9)]
        flat = {L["id"] for L in A if lies(L, base)}
        up = {L["id"] for L in A if L["id"] not in flat and L.get("orient") in ("upright", "billboard", "fixed") and len((L.get("emit") or {}).get("points") or []) <= 3}
        if not flat or not up:
            continue
        shot = lambda ids: pic(browser.p.evaluate(JS, [t, [cam], ids, w, h])[0])
        bare, G = shot(0), {}
        for i in flat | up:                                                     # nét = độ dốc của ảnh sau khi bỏ mảng mềm
            d = np.abs(shot([i]) - bare).max(-1)
            d = blur(d, 1) - blur(d, 4)
            x, y = cv2.Sobel(d, cv2.CV_32F, 1, 0), cv2.Sobel(d, cv2.CV_32F, 0, 1)
            G[i] = x, y, x * x + y * y
        for i in up:
            for j in flat:
                (x, y, e), (u, v, f) = G[i], G[j]
                a, b = e > 144, f > 144
                same = a & b & (x * u + y * v > .8 * np.sqrt(e * f))
                n, both = int(same.sum()), int((a & b).sum())
                if n >= 1000 and n >= .5 * both and n >= .1 * min(a.sum(), b.sum()) and n / both > best.get((i, j), (0, 0))[0]:
                    best[i, j] = n / both, t
    return [(i, j, t, k) for (i, j), (k, t) in sorted(best.items())]


def told(spec):
    """component có lời giải thích vì sao chỉ có một phía"""
    return {c["id"] for c in spec["components"] if len(str(c.get("oneSide") or "").strip()) >= 20}


def pairs(T):
    return [f"NGHI: tấm đứng {i} mang cùng nét với tờ sàn {j} ở giây {t:.2f} (trùng {k:.0%}): hình của sàn dính vào nó, vẽ lại cho nó một hình riêng" for i, j, t, k in T]


def lines(bad):
    """gộp theo component và lỗi cho dễ đọc"""
    G = {}
    for q in bad:
        key = q["why"].split(" ")[0]
        G.setdefault((q["comp"], key), []).append(q)
    return [f"{c}: {max(v, key=lambda q: q['why'])['why']} ở {', '.join(dict.fromkeys(say(q['view']) for q in v))} (giây {', '.join(dict.fromkeys(format(q['t'], '.2f') for q in v))})" for (c, _), v in G.items()]


def main():
    import argparse
    import json
    import sys
    from pathlib import Path
    from angles import around, front, pivot
    from page import Browser
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["solo", "sheet", "pair"]), ap.add_argument("effect", type=Path), ap.add_argument("page"), ap.add_argument("out")
    ap.add_argument("--at", default=""), ap.add_argument("--views", default="0,45,90,180,270,45/12,0/84"), ap.add_argument("--only", default=""), ap.add_argument("--hide", default="")
    ap.add_argument("--zoom", type=float, default=1), ap.add_argument("--w", type=int, default=300), ap.add_argument("--box"), ap.add_argument("--ref"), ap.add_argument("--fps", type=float, default=30), ap.add_argument("--zero", type=float, default=0)
    a = ap.parse_args()
    cut = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    spec, only, hide, T = json.loads(a.effect.read_text(encoding="utf-8")), cut(a.only), cut(a.hide), [float(x) for x in cut(a.at)]
    if a.cmd != "solo" and not T or a.cmd == "pair" and not a.ref:
        ap.error("sheet cần --at, pair cần --at và --ref")
    ids = [L["id"] for L in spec["layers"] if (not only or L["id"] in only) and L["id"] not in hide]
    eye = Browser(a.page)
    try:
        if a.cmd == "solo":
            print(solo(spec, eye, around, pivot, a.out, only))
            return print("\n".join(pairs(twins(spec, eye, around, pivot, a.effect.parent))) or "Không tấm đứng nào trùng nét với tờ sàn")
        with contextlib.redirect_stdout(io.StringIO()):
            game = pivot(spec, spec["cameras"].get("game") or next(iter(spec["cameras"].values())))
        rows, h = [], round(a.w * 9 / 16)
        if a.cmd == "sheet":
            V = [v.partition("/") for v in cut(a.views)]
            look = lambda t: [dict(c, vfov=c["vfov"] / a.zoom) for g in [front(spec, t) if spec.get("shots") else game] for c in (around(g, float(y), float(e) if e else None) for y, _, e in V)]
            cols = [[cv2.resize(pic(u), (a.w, h), interpolation=cv2.INTER_AREA).astype(np.uint8).copy() for u in eye.p.evaluate(JS, [t, look(t), ids, 960, 540])] for t in T]
            for i, (y, _, e) in enumerate(V):
                for c, t in zip(cols, T):
                    cv2.putText(c[i], f"{y}{'/' + e if e else ''} {t:.2f}s", (5, 14), 0, .42, (200, 255, 200), 1)
                rows.append(np.hstack([c[i] for c in cols]))
        else:                                                                    # hậu kỳ và camera của effect giữ nguyên, để so với đúng khung video
            for t in T:
                r = cv2.imdecode(np.fromfile(a.ref % round(t * a.fps + a.zero), np.uint8), 1)
                H_, W_ = r.shape[:2]
                b = pic(eye.p.evaluate("([t,w,h,ids])=>{lab.resize(w,h);lab.draw(t,{cam:lab.view(S.cameras.game,t),bg:'stage',person:false,show:i=>ids.includes(i)});return $lab.toDataURL('image/png')}", [t, W_, H_, ids])).astype(np.uint8)
                x, y, w, k = [int(v) for v in cut(a.box)] if a.box else (0, 0, W_, H_)
                c = [cv2.resize(q[y:y + k, x:x + w], (a.w, round(a.w * k / w)), interpolation=cv2.INTER_AREA) for q in (b, r)]
                cv2.putText(c[0], f"{t:.2f}s", (5, 14), 0, .42, (200, 255, 200), 1)
                rows.append(np.vstack(c))
            rows = [np.hstack(rows)]
        cv2.imencode(".jpg", np.vstack(rows), [1, 90])[1].tofile(a.out)
        print(a.out)
    finally:
        eye.close()


if __name__ == "__main__":
    import sys
    from pathlib import Path
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
