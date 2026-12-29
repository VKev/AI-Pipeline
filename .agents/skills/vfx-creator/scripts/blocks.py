"""Đặt effect lên nhân vật là khối đơn giản: capsule, trụ, cầu, hộp (khai trong stage.actors của effect.json).

  python blocks.py anchors effect.json                      điểm gắn của từng khối: chân, hông, ngực, đầu, lưng, nòng
  python blocks.py anchors effect.json --from caster --to target [--aim .62]
        thêm điểm trúng nằm TRÊN MẶT khối bị bắn, hướng, độ dài, bán kính gợi ý cho các component
  python blocks.py cling effect.json target --at 0,1.9,0 --count 14 --reach .7 --wid .05 --time 0,.05 --life 3,3.6 [--out lop.json]
        vết nứt, rễ lan: đường 3D gập khúc, có nhánh, men theo mặt khối từ --at  → mesh path, kèm stick
        --kink .1 và --wid lớn thì thành mặt tỏe: dòng năng lượng gặp thân rồi rẽ ngang
  python blocks.py arcs effect.json caster --count 14 --len .5 --time -.1,2.6 --life .15,.24 [--at x,y,z --reach .6] [--band .35,.9]
        sét bám thân: mỗi tia là một hình vẽ trọn, gốc và ngọn đều nằm trên mặt khối  → quad radial
  python blocks.py check effect.json                        lớp nào chìm trong thân, tâm trúng đòn nào không nằm trên mặt

Mét, y hướng lên. Cần numpy.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np

V = lambda p: [round(float(x), 4) for x in p]
F = lambda x: round(float(x), 4)
unit = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)


class Block:
    def __init__(self, a):
        self.a, self.id, self.R, self.H = a, a["id"], a["radius"], a["height"]
        self.foot = np.array(a["foot"], float)
        f = a.get("face") or [0, 0, 1]
        self.f = unit([f[0], 0, f[2]])
        self.r = np.cross(self.f, [0, 1, 0])

    def world(self, p):
        return self.foot + self.r * p[0] + np.array([0, p[1], 0]) + self.f * p[2]

    def sdf(self, P):
        """Khoảng cách có dấu tới mặt khối, âm là ở trong. P: n×3."""
        q = np.atleast_2d(np.asarray(P, float)) - self.foot
        x, y, z, R, H, s = q @ self.r, q[:, 1], q @ self.f, self.R, self.H, self.a["shape"]
        h = np.hypot(x, z)
        if s == "box":
            d = np.stack([np.abs(x) - R, np.abs(y - H / 2) - H / 2, np.abs(z) - (self.a.get("depth") or 2 * R) / 2], 1)
        elif s == "cylinder":
            d = np.stack([h - R, np.abs(y - H / 2) - H / 2], 1)
        else:
            b = R if s == "sphere" else min(R, H / 2)
            return np.hypot(h, y - np.clip(y, b, max(b, H - b))) - R
        return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0)

    def normal(self, p):
        e = 1e-3
        return unit([self.sdf(p + e * k)[0] - self.sdf(p - e * k)[0] for k in np.eye(3)])

    def onto(self, p, lift=0):
        p = np.asarray(p, float)
        for _ in range(4):
            p = p - (self.sdf(p)[0] - lift) * self.normal(p)
        return p

    def points(self):
        H, R = self.H, self.R
        out = {"chân": [0, 0, 0], "hông": [0, .5 * H, 0], "ngực": [0, .68 * H, 0], "đầu": [0, H - .5 * R, 0], "đỉnh": [0, H, 0]}
        P = {k: self.world(v) for k, v in out.items()}
        P["trước ngực"] = self.onto(P["ngực"] + self.f * R * 1.2)
        P["sau lưng"] = self.onto(P["ngực"] - self.f * R * 1.2)
        parts = self.a.get("parts") or []
        P["nòng"] = self.world(parts[-1]["to"]) if parts else P["trước ngực"] + self.f * .35
        return P

    def ray(self, o, d):
        """Điểm đầu tiên trên mặt khối khi đi từ o theo hướng d; None là trượt."""
        o, t = np.asarray(o, float), 0.
        for _ in range(200):
            s = self.sdf(o + d * t)[0]
            if s < 1e-4:
                return o + d * t
            t += s
            if t > 200:
                return None


def load(src):
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    B = {a["id"]: Block(a) for a in (d.get("stage") or {}).get("actors") or [] if a.get("shape")}
    if not B:
        sys.exit("Chưa có khối nào trong stage.actors. Mẫu khai báo ở references/build-3d.md.")
    return d, B


def pick(B, k):
    return B[k] if k in B else sys.exit(f"Không có khối {k}. Có: {', '.join(B)}")


def anchors(o):
    _, B = load(o.src)
    for b in B.values():
        print(f"{b.id}: {b.a['shape']}, cao {b.H} m, bán kính {b.R} m, mặt quay về {V(b.f)}")
        for k, p in b.points().items():
            print(f"  {k:<11}{V(p)}")
    if not o.to:
        return
    a, b = pick(B, o.frm), pick(B, o.to)
    n, goal = a.points()["nòng"], b.foot + [0, o.aim * b.H, 0]
    d = unit(goal - n)
    hit = b.ray(n, d)
    L, m = np.linalg.norm(hit - n), b.normal(hit)
    print(f"\n{a.id} bắn {b.id}, nhắm {o.aim * 100:.0f}% chiều cao")
    print(f"  nòng       {V(n)}\n  chạm       {V(hit)}   trên mặt khối, không phải tâm khối\n  hướng      {V(d)}\n  mặt quay   {V(m)}   vòng ép sát mặt thì lấy hướng này làm axis\n  dài        {L:.2f} m")
    print(f"  gợi ý components: tụ lực at nòng, radius {max(.6, 3 * a.R):.2f}; tia at {V((n + hit) / 2)}, radius {L / 2 + .3:.2f}, long; "
          f"trúng đòn at chạm, radius {max(1., 2.2 * b.R):.2f}; mặt đất at {V(b.points()['chân'])}, radius {max(1., 2.5 * b.R):.2f}")


def cling(o):
    _, B = load(o.src)
    b, g, pts = pick(B, o.block), np.random.default_rng(o.seed), []
    s = b.onto(o.at, o.lift)
    n0 = b.normal(s)
    e1 = unit(np.cross(n0, [0, 1, 0] if abs(n0[1]) < .9 else [1, 0, 0]))
    e2, main = np.cross(n0, e1), max(1, round(o.count * (.5 if o.kink > .3 else 1)))
    for i in range(o.count):
        late = o.time[0] + (o.time[1] - o.time[0]) * ((i * .618 + .3) % 1)
        far, m, wid = o.reach * g.uniform(.45, 1.1), int(g.integers(5, 9)), o.wid * g.uniform(.6, 1.4)
        if i < main:                                              # nhánh chính tỏa đều từ điểm trúng
            w = 2 * math.pi * (i + g.uniform(-.3, .3)) / main
            p, d = s.copy(), e1 * math.cos(w) + e2 * math.sin(w)
        else:                                                     # nhánh phụ tách ra ở giữa một nhánh chính, mảnh và ngắn hơn
            q = pts[int(g.integers(0, main))]
            k = int(g.integers(3, max(4, len(q["path"]) - 3)))
            p, d = np.array(q["path"][k]), np.array(q["path"][k]) - np.array(q["path"][k - 1])
            t, h = b.normal(p), g.uniform(.6, 1.1) * g.choice((1, -1))
            d = unit(d * math.cos(h) + np.cross(t, d) * math.sin(h))
            far, m, wid, late = far * .5, max(3, m - 3), q["wid"] * .6, max(late, q["delay"] + .03)
        path, side = [p], g.choice((1, -1))
        for k in range(m):                                        # mỗi khúc một lần gập, hai bước cho men theo mặt cong
            t, h = b.normal(p), side * o.kink * g.uniform(.45, 1.25)
            side = -side if g.random() < .75 else side
            out = p - s
            d = unit(d + (unit(out) * .5 if np.linalg.norm(out) > .05 else 0))
            d = d * math.cos(h) + np.cross(t, d) * math.sin(h)
            step = far / m * g.uniform(.6, 1.4) / 2
            for _ in range(2):
                t = b.normal(p)
                p = b.onto(p + unit(d - t * np.dot(d, t)) * step, o.lift)
                p[1] = max(p[1], .01)
                path.append(p)
        pts.append(dict(path=[V(q) for q in path], wid=F(wid), delay=F(late), life=F(g.uniform(*o.life)), heat=F(g.uniform(.6, 1))))
    return dict(mesh="path", family="energy", stick=b.id, turnNote="Men theo mặt thân, nên khi xoay nó cong và khuất theo thân", bias=F(max(.02, o.wid * .6)), emit=dict(points=pts), **(dict(sharp=True) if o.kink > .3 else {}),
                head=[[0, .05], [.04, 1.02], [1, 1.02]], tail=0, profile=[[0, 1], [.6, .7], [1, .12]], motion=["erode", "cool"])


def arcs(o):
    _, B = load(o.src)
    b, g, pts, i = pick(B, o.block), np.random.default_rng(o.seed), [], 0
    while len(pts) < o.count and i < o.count * 40:
        i += 1
        if o.at:                                                  # quanh một điểm trên mặt
            p = b.onto(np.array(o.at) + g.normal(0, o.reach / 2, 3), o.lift)
        else:                                                     # rải quanh thân, trong dải chiều cao --band
            w = 2 * math.pi * (i * .618034 % 1)
            p = b.onto(b.world([b.R * math.cos(w), b.H * g.uniform(*o.band), b.R * math.sin(w)]), o.lift)
        n = b.normal(p)
        t = unit(np.cross(n, g.normal(size=3)))
        q = b.onto(p + t * o.len * g.uniform(.6, 1.2), o.lift * 2)
        s = float(np.linalg.norm(q - p))
        if s < o.len * .35 or min(p[1], q[1]) < .05:
            continue
        k = len(pts)
        pts.append(dict(at=V(p), to=V(q), size=F(s), len=F(s / .9), wid=F(s / .9 * .95 * g.uniform(.7, 1) * g.choice((1, -1))), delay=F(o.time[0] + (o.time[1] - o.time[0]) * ((k + .5) / o.count)), life=F(g.uniform(*o.life)), frame=k, heat=1))
    return dict(mesh="quad", family="simple", orient="radial", pivot=[.5, 0], blend="alpha", stick=b.id, bias=F(b.R * .35), frame=dict(grid=[4, 2], frames=8, pick=True), params=dict(paint=[1., 1.], alphaPower=1), emit=dict(points=pts),
                lenCurve=[[0, .55], [.1, 1], [1, 1.03]], widCurve=[[0, 1], [.55, 1], [1, .55]], alphaCurve=[[0, 0], [.07, 1], [.3, .82], [.42, 1], [.68, .85], [1, 0]], motion=["jitter"])


def cloud(l):
    P = []
    for q in (l.get("emit") or {}).get("points") or []:
        P += q.get("path") or [k[1] for k in q.get("track") or []] or [q[k] for k in ("at", "rest", "to") if q.get(k)]
    return P or [v for v in [(l.get("emit") or {}).get("at")] if v]


def check(o):
    d, B = load(o.src)
    bad = 0
    for l in d["layers"]:
        P = cloud(l)
        for b in B.values() if P else []:
            s = b.sdf(P)
            path = l["mesh"] in ("path", "ribbon")
            inside, near = float((s < -max(.04, l.get("bias") or 0)).mean()), float((np.abs(s) < .12).mean())
            if inside > (.2 if path else .5) and not l.get("ztest") is False and not l.get("note"):
                bad += 1
                print(f"CHÌM     {l['id']} {l['name']}: {inside * 100:.0f}% điểm nằm trong {b.id}, sẽ bị thân che. Dời ra mặt khối, tăng bias, hoặc ghi note nếu cố ý")
            if near > .7 and not l.get("stick") and any(b.a.get(k) for k in ("move", "lean", "squash")) and path:
                print(f"CHƯA BÁM {l['id']} {l['name']}: nằm sát {b.id} mà khối có chuyển động. Thêm \"stick\": \"{b.id}\"")
    for c in d.get("components") or []:
        for b in B.values():
            s = b.sdf(c["at"])[0]
            hit = any(k in (c["id"] + " " + c["name"]).lower() for k in ("hit", "trúng", "chạm"))
            if hit and s < c["radius"]:
                ok = abs(s) < .12
                bad += not ok
                print(("ĐẠT      " if ok else "LỆCH MẶT ") + f"{c['id']}: tâm cách mặt {b.id} {s * 100:+.0f} cm")
                if c["radius"] < b.R * 1.2:
                    print(f"NHỎ      {c['id']}: bán kính {c['radius']} m, thân {b.id} rộng {2 * b.R} m sẽ che gần hết ở góc sau lưng")
    print("Không lớp nào chìm trong thân." if not bad else f"{bad} chỗ cần sửa.")
    return not bad


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub, vec = ap.add_subparsers(dest="cmd", required=True), lambda s: [float(v) for v in s.split(",")]
    a = sub.add_parser("anchors")
    a.add_argument("src")
    a.add_argument("--from", dest="frm")
    a.add_argument("--to")
    a.add_argument("--aim", type=float, default=.62, help="nhắm vào phần nào của chiều cao")
    c = sub.add_parser("cling")
    c.add_argument("src")
    c.add_argument("block")
    c.add_argument("--at", type=vec, required=True)
    for k, t, v in (("count", int, 12), ("reach", float, .6), ("wid", float, .05), ("kink", float, .7), ("lift", float, .012), ("seed", int, 1)):
        c.add_argument("--" + k, type=t, default=v)
    c.add_argument("--time", type=vec, default=[0, .05])
    c.add_argument("--life", type=vec, default=[1, 1.4])
    c.add_argument("--out")
    k = sub.add_parser("arcs")
    k.add_argument("src")
    k.add_argument("block")
    k.add_argument("--at", type=vec)
    k.add_argument("--band", type=vec, default=[.3, .92], help="phần chiều cao rải tia khi không có --at")
    for n, t, v in (("count", int, 12), ("len", float, .5), ("reach", float, .5), ("lift", float, .03), ("seed", int, 1)):
        k.add_argument("--" + n, type=t, default=v)
    k.add_argument("--time", type=vec, default=[0, .3])
    k.add_argument("--life", type=vec, default=[.15, .24])
    k.add_argument("--out")
    sub.add_parser("check").add_argument("src")
    argv = sys.argv[1:]
    for i in range(len(argv) - 1):                                # "--at -3.6,1,2": argparse tưởng số âm là một cờ
        if argv[i].startswith("--") and "=" not in argv[i] and argv[i + 1][:1] == "-" and argv[i + 1][1:2] in tuple("0123456789."):
            argv[i], argv[i + 1] = argv[i] + "=" + argv[i + 1], ""
    o = ap.parse_args([v for v in argv if v])
    if o.cmd == "anchors":
        if bool(o.frm) != bool(o.to):
            sys.exit("--from và --to đi cùng nhau")
        anchors(o)
    elif o.cmd == "check":
        sys.exit(0 if check(o) else 1)
    else:
        text = json.dumps((cling if o.cmd == "cling" else arcs)(o), ensure_ascii=False)
        Path(o.out).write_text(text, encoding="utf-8") if o.out else print(text)
        if o.out:
            print(o.out)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
