"""Góc khuất: bản dựng có đúng khối 3D không, kể cả ở góc mà video không có.
  python unseen.py measure SPEC.json PAGE.html INPUT_DIR        đo và ghi `unseen` vào SPEC
  python unseen.py seed    SPEC.json OUT.json sau|det LAYER,…   gieo lỗi mà nhìn từ góc ref không thấy, để thử chính phép kiểm này
Ở góc ref, mọi điểm trên cùng một tia nhìn trông như nhau. Nên khớp ref tuyệt đối vẫn có thể sai: đẩy lùi ra sau, hoặc bẹp thành một tấm giấy vuông góc với máy quay.
Phép kiểm đọc vị trí thật bằng mét (lab.bones), so với điều bước 3D và Motion đã nói: gắn ở đâu, tỏa thế nào.
"""
import json, re, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "vfx-pipeline-visualization" / "scripts")]
DEEP, FLAT = 1.6, .13       # lệch theo tia nhìn, tính bằng bán kính của component; dày theo tia nhìn so với bề rộng


def cloud(b, spec, L, t):
    """điểm của lớp lúc t: [x, y, z], và hướng dài nếu là tấm theo hướng bay"""
    q = b.p.evaluate("([id,t])=>{const L=S.layers.find(l=>l.id===id),c=lab.view(S.cameras.game,t);return {cam:c,pts:lab.bones(L,t,c)}}", [L["id"], t])
    P, D = [], []
    for v in q["pts"]:
        if v.get("a", 1) is not None and v.get("a", 1) <= .03:
            continue
        if v.get("path"):
            P += v["path"][:: max(1, len(v["path"]) // 8)]
        else:
            P.append(v["P"])
            if L.get("orient") == "velocity":
                D.append(v["Y"])
    return q["cam"], np.array(P, float).reshape(-1, 3), np.array(D, float).reshape(-1, 3)


def front(cam):
    f = np.array(cam.get("f") or np.subtract(cam["target"], cam["pos"]), float)
    return np.array(cam["pos"], float), f / np.linalg.norm(f)


def measure(spec, page, folder):
    from book import Book, layers_of
    from page import Browser
    book = Book(folder)
    s, d3, parts = book.space(), book.need("d3"), book.need("parts")
    A = {k: np.array(v, float) for k, v in s["anchors"].items()}
    form = {}
    for q in d3["parts"]:
        for l in layers_of(q["id"], spec["layers"]):
            i = l["id"] if isinstance(l, dict) else l
            form[i] = q
    of, home = {q["id"]: q["group"] for q in parts["parts"]}, {}
    stem = lambda k: re.sub(r"\d+$", "", k)
    for g in {*of.values()}:                    # điểm gắn của component, kể cả các chỗ cùng họ tên (NO1, NO2…) khi nó lặp ở nhiều chỗ
        mine = {q.get("anchor") for q in d3["parts"] if of.get(q["id"]) == g} & set(A)
        home[g] = [A[k] for k in A if k in mine or re.search(r"\d$", k) and stem(k) in {stem(m) for m in mine if re.search(r"\d$", m)}]
    for c in s["components"]:                   # thứ đang bay thì rời điểm gắn: thêm các chặng của đường bay mà bước Motion đã chốt
        em = {e["id"] for e in c["emitters"] if e["law"] in ("along", "converge", "orbit", "spiral")}      # mảnh văng ra từ một chỗ thì không tính
        for it in s["items"]:
            w = [v[1:4] for v in it["path"]]
            if c["id"] in home and it["id"].rsplit(".", 1)[0] in em and len(w) > 2 and np.linalg.norm(np.subtract(w[0], w[-1])) > 2:
                home[c["id"]] += [np.array(v, float) for v in w[:: max(1, len(w) // 8)]]
    half = lambda q: max(q.get("size") or [1.]) / 2
    b, out, n = Browser(Path(page)), [], 0
    for L in spec["layers"]:
        i, pts = L["id"], L["emit"].get("points") or []
        q = form.get(i)
        if not q or q["form"] in ("ground", "screen") or L.get("mesh") == "plane":
            continue
        life = [(p.get("delay", L.get("delay", 0)), p.get("life", L.get("life", .2))) for p in pts] or [(L.get("delay", 0), L.get("life", .2))]
        ts = sorted({round(d + min(.4 * l, .1), 3) for d, l in life})
        ts = ts[:: max(1, len(ts) // 6)][:6]
        R, thin, fan = [], [], []
        for t in ts:
            cam, P, D = cloud(b, spec, L, t)
            if not len(P):
                continue
            o, f = front(cam)
            c = np.median(P, 0)
            if len(P) > 5:                       # nhiều chỗ cùng nổ thì chỉ xét đám gần tâm nhất, không gộp hai chỗ làm một
                r0 = np.linalg.norm(P - c, axis=1)
                P = P[r0 <= max(np.percentile(r0, 70), .6)]
                c = P.mean(0)
            side = P - c
            deep = side @ f
            wide = np.linalg.norm(side - deep[:, None] * f, axis=1)
            # từng hạt so với điểm gắn gần nó nhất trong những điểm component này dùng
            C = home[of[q["id"]]]
            if C:
                ray = P - o
                ray /= np.linalg.norm(ray, axis=1, keepdims=True)
                d = P[:, None] - np.array(C)[None]
                al = np.einsum("ijk,ik->ij", d, ray)
                ac = np.linalg.norm(d - al[..., None] * ray[:, None], axis=2)
                j = (np.abs(al) + ac).argmin(1)
                al, ac = np.abs(al[np.arange(len(P)), j]), ac[np.arange(len(P)), j]
                R.append((float(np.median(al)), float(np.median(ac)), max(.6, half(q))))
            if len(P) >= 6 and np.percentile(wide, 80) > .25:
                thin.append(float(deep.std() / max(wide.std() + wide.mean(), 1e-3)))
            if len(D) >= 5:
                u = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-6)
                fan.append(float(np.abs(u @ f).mean()))
        if not R:
            continue
        n += 1
        k = sorted(R, key=lambda v: v[0] / v[2])[len(R) // 2]
        # một luồng đang bay thì lệch cả ngang lẫn dọc; chỉ lệch dọc tia nhìn mới là đẩy ra sau
        if k[0] > DEEP * k[2] and k[0] > 1.5 * k[1] + .4 and q.get("place") in (None, "fixed", "particles"):
            out.append(dict(id=i, v=round(k[0], 2), say=f"nằm lệch {k[0]:.1f} m dọc tia nhìn so với điểm gắn mà ngang chỉ {k[1]:.1f} m: nhìn từ bên thì rời khỏi chỗ của nó"))
        if thin and max(thin) < FLAT and q["form"] not in ("card", "sheet", "arc", "ring"):
            out.append(dict(id=i, v=round(max(thin), 3), say=f"{len(pts)} hạt nằm bẹp trên một mặt vuông góc với máy quay: nhìn ngang chỉ còn một vệt"))
        elif fan and max(fan) < .10:
            out.append(dict(id=i, v=round(max(fan), 3), say="mọi gai chĩa trong mặt ảnh, không gai nào chĩa tới hay lui: xoay 90 độ thì mất chùm"))
    b.close()
    return n, out


def seed(spec, kind, ids):
    """lỗi không thấy từ góc ref: sau = đẩy theo tia nhìn và phóng bù; det = ép hạt vào mặt vuông góc với tia nhìn"""
    import orbit

    def cam_at(t):
        return front(orbit.front(spec, t))
    for L in spec["layers"]:
        if L["id"] not in ids:
            continue
        born = [(p.get("delay", 0), p.get("at") or (p["track"][0][1] if "track" in p else None)) for p in L["emit"].get("points") or []]
        for p in L["emit"].get("points") or []:
            o, f = cam_at(p.get("delay", 0))
            g = lambda v: (o + (np.array(v[:3], float) - o) * 1.45).round(4).tolist() if kind == "sau" else v
            if kind == "det":
                c0 = np.mean([v for a, v in born if v and abs(a - p.get("delay", 0)) < .12], 0)
                def g(v, c0=c0):
                    v = np.array(v, float); r = v - o; return (o + r * (((c0 - o) @ f) / (r @ f))).round(4).tolist()
            if "at" in p: p["at"] = g(p["at"])
            if "track" in p: p["track"] = [[a, g(v)] for a, v in p["track"]]
            if kind == "sau":
                for k in ("size", "len", "wid"):
                    if k in p: p[k] = round(p[k] * 1.45, 4)
    return spec


def test():
    """gieo lỗi không được làm đổi hình ở góc ref, chỉ đổi khối"""
    cam = dict(pos=[0, 1, 5], target=[0, 1, 0], vfov=60)
    spec = dict(cameras=dict(game=cam), components=[dict(id='A', at=[0, 1, 0])], layers=[dict(id="A", emit=dict(points=[dict(at=[x, 1 + x / 2, z], delay=0, size=1) for x, z in ((-.5, .4), (.2, -.3), (.6, .1))]))])
    eye = np.array(cam["pos"], float)
    look = lambda S: np.array([(lambda r: r / -r[2])(np.array(p["at"]) - eye)[:2] for p in S["layers"][0]["emit"]["points"]])
    z = lambda S: np.ptp([p["at"][2] for p in S["layers"][0]["emit"]["points"]])
    for k in ("sau", "det"):
        q = seed(json.loads(json.dumps(spec)), k, {"A"})
        assert np.abs(look(q) - look(spec)).max() < 1e-3, k
        assert z(q) < .01 if k == "det" else z(q) > z(spec), k
    print("ĐẠT: hai loại lỗi gieo giữ nguyên hình ở góc ref")


def main():
    if sys.argv[1:2] == ["test"]:
        return test()
    c, src, *rest = sys.argv[1:]
    spec = json.loads(Path(src).read_text("utf-8"))
    if c == "seed":
        return Path(rest[0]).write_text(json.dumps(seed(spec, rest[1], set(rest[2].split(","))), ensure_ascii=False), "utf-8")
    n, bad = measure(spec, rest[0], rest[1])
    print(f"{'HỎNG' if bad else 'QUA '} góc khuất: soi {n} lớp, {len(bad)} lỗi")
    for q in bad:
        print("   ", q["id"], q["say"])
    spec["unseen"] = dict(n=n, bad=bad)
    Path(src).write_text(json.dumps(spec, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    main()
