"""Giữ đám hạt của một emitter đúng chỗ đo được trên ảnh.
Luật bay (tỏa, hút, xoáy, dọc đường) quyết định các hạt đi quanh tâm ra sao và dày bao nhiêu theo chiều sâu.
Bề rộng của đám đọc từ hộp của ID ghi ở `like`, phóng một lần cho cả đời quanh chỗ sinh.
Chỗ sinh thì đứng yên ở điểm gắn: dời nó theo tâm hộp là dời trên mặt ảnh của ref, xoay ra thì hạt tóe từ khoảng không. Chỉ luật chạy dọc một trục mới được trượt, và chỉ dọc trục đó.
  python pin.py test
"""
import math, sys

NEAR = .4
GROW = (.25, 4.)        # phải phóng quá mức này thì số khai trong plan sai, không ép


def hull(bs):
    x, y = min(b[0] for b in bs), min(b[1] for b in bs)
    return [x, y, max(b[0] + b[2] for b in bs) - x, max(b[1] + b[3] for b in bs) - y]


def crowd(like, count, kin, boxes, far=1.5):
    """Một emitter nhiều hạt mà `like` chỉ ghi vài ID (than, kim, vụn) thì đứng cho cả đám cùng part ở chỗ đó"""
    ks = [k for k in like if k in boxes]
    small = lambda k: max((max(b[2:4]) for b in boxes[k] if b), default=0) < 60
    if ks and count > 3 * len(ks) and all(map(small, ks)):      # khối lớn thì `like` là chính nó; chỉ vụn mới gộp với đồng loại
        for m in kin(ks[0]):
            if m in ks or m not in boxes:
                continue
            for i, x in enumerate(boxes[m]):
                near = [boxes[k][i][:4] for k in ks if boxes[k][i]] if x else []
                if near:
                    h = hull(near); R = max(h[2], h[3], 60) * far
                    if abs(x[0] - h[0] - h[2] / 2) < R and abs(x[1] - h[1] - h[3] / 2) < R:
                        ks.append(m); break
    return ks


def at(path, x):
    """điểm của hạt lúc x: [x, y, z, cỡ], None khi chưa sinh hoặc đã tắt"""
    if not path or not path[0][0] <= x <= path[-1][0]:
        return None
    for a, b in zip(path, path[1:]):
        if a[0] <= x <= b[0]:
            u = (x - a[0]) / max(b[0] - a[0], 1e-9)
            return [a[j] + (b[j] - a[j]) * u for j in (1, 2, 3, 4)]
    return list(path[-1][1:5])


def cut(v, q):
    v = sorted(v); k = (len(v) - 1) * q; i = int(k)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (k - i)


def frame(P, solid, px, focal, depth):
    """khung của đám hạt trên ảnh: tâm x, tâm y, nửa đường chéo, sâu trung bình"""
    q = []
    P = [p for p in P if depth(p[:3]) > NEAR] or P[:1]      # hạt sau lưng hoặc sát ống kính không có chỗ trên ảnh
    for p in P:
        d = max(depth(p[:3]), NEAR); u = px(p[:3]); r = p[3] * focal / d * (1 if solid else .5)
        q.append((u[0], u[1], r, d))
    x0, x1 = cut([a[0] - a[2] for a in q], .08), cut([a[0] + a[2] for a in q], .92)
    y0, y1 = cut([a[1] - a[2] for a in q], .08), cut([a[1] + a[2] for a in q], .92)
    return (x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) / 2, sum(a[3] for a in q) / len(q)


def free(e, axis):
    """hướng mà cả đám được phép dời theo khi khớp với hộp: along dọc đường bay, rise dọc phương đứng, còn lại không dời"""
    return axis if e.get('law') == 'along' else [0., 1., 0.] if e.get('law') == 'rise' else None


def hold(items, e, boxes, kin, cam, root=None, axis=None):
    """root: điểm gắn, nơi đám hạt sinh ra; axis: trục bay. Không có root thì dời tự do trên mặt ảnh (chỉ bài tự kiểm cũ dùng).
    Phóng một lần cho cả đời của emitter: hướng, nhanh dần, hãm lại, bề dày đều còn nguyên.
    Chỉ luật `along` được thêm độ trôi đều theo thời gian, vì hai đầu đường bay đều đo được.
    Không ghim từng ảnh: hộp nhiễu vài điểm ảnh thì hạt giật theo, và cổng Motion tự khớp với chính nó.
    Sửa path tại chỗ. Trả {moved: px, grow: lần, n: số ảnh}, hoặc {dead: True} nếu không ảnh nào có cả hộp lẫn hạt."""
    ks = crowd(e.get("like") or [], e.get("count", 1), kin, boxes)
    if not ks or not items:
        return None
    solid, line = e.get("shape") in ("ring", "ball"), e.get("law") == "along"
    rows = []
    for i in range(len(boxes[ks[0]])):
        bs = [boxes[k][i][:4] for k in ks if boxes[k][i]]
        if bs and any(p and cam.depth(p[:3]) > NEAR for p in (at(q["path"], i) for q in items)):
            rows.append((i, hull(bs)))
    if not rows:
        return dict(dead=True, n=0)
    mid = lambda v: sorted(v)[len(v) // 2]
    look = lambda i: frame([p for p in (at(q["path"], i) for q in items) if p], solid, cam.px, cam.F, cam.depth)
    now = [look(i) for i, _ in rows]
    grow = 1. if line or len(items) < 3 and not solid else mid([math.hypot(h[2], h[3]) / 2 / max(c[2], 1e-3) for (_, h), c in zip(rows, now)])
    moved = mid([math.hypot(c[0] - h[0] - h[2] / 2, c[1] - h[1] - h[3] / 2) for (_, h), c in zip(rows, now)])
    k = min(GROW[1], max(GROW[0], grow))
    D = mid([c[3] for c in now])
    home = list(root) if root else cam.at(mid([c[0] for c in now]), mid([c[1] for c in now]), D)
    way = free(e, axis) if root else None
    def allow(d):
        if not root: return d
        if not way: return [0., 0., 0.]
        a = [way[j] - sum(way[n] * cam.f[n] for n in range(3)) * cam.f[j] for j in range(3)]; n = sum(x * x for x in a)      # phần của trục thấy được trên mặt ảnh
        return [x * sum(p * q for p, q in zip(d, a)) / n for x in way] if n > .06 else [0., 0., 0.]
    for q in items:
        q["path"] = [[v[0], *[home[j] + (v[1 + j] - home[j]) * k for j in range(3)], v[4] * (k if solid else min(k, 1.5)), v[5]] for v in q["path"]]
    for _ in range(3):                    # phóng quanh tâm rồi chiếu phối cảnh làm tâm xê dịch một chút: lặp vài lượt
        S = []
        for i, h in rows:
            c = look(i); u, w = cam.at(c[0], c[1], c[3]), cam.at(h[0] + h[2] / 2, h[1] + h[3] / 2, c[3])
            S.append((i, allow([w[j] - u[j] for j in range(3)])))
        if line and len(S) > 1 and S[-1][0] > S[0][0]:
            n = len(S); mt = sum(a for a, _ in S) / n; den = sum((a - mt) ** 2 for a, _ in S)
            ms = [sum(d[j] for _, d in S) / n for j in range(3)]; g = [sum((a - mt) * d[j] for a, d in S) / den for j in range(3)]
            lo, hi = S[0][0] - 1, S[-1][0] + 1
            shift = lambda t: [ms[j] + g[j] * (min(hi, max(lo, t)) - mt) for j in range(3)]
        else:
            ms = [mid([d[j] for _, d in S]) for j in range(3)]
            shift = lambda t: ms
        for q in items:
            q["path"] = [[v[0], *[a + b for a, b in zip(v[1:4], shift(v[0]))], *v[4:]] for v in q["path"]]
    for q in items:
        out = []
        for v in q["path"]:
            P = v[1:4]
            if P[1] < .02 and not solid:              # dưới sàn: kéo lại gần dọc tia nhìn, góc ref không đổi
                o = cam.pos; u = (o[1] - .02) / max(o[1] - P[1], 1e-6); P = [o[j] + (P[j] - o[j]) * u for j in range(3)]
            out.append([v[0], *[round(a, 3) for a in P], round(v[4], 3), v[5]])
        q["path"] = out
    left = [math.hypot(c[0] - h[0] - h[2] / 2, c[1] - h[1] - h[3] / 2) / max(1, math.hypot(h[2], h[3]) / 2) for (_, h), c in zip(rows, [look(i) for i, _ in rows])]
    return dict(n=len(rows), moved=round(moved, 1), grow=round(grow, 2), off=round(mid(left), 2))


def test():
    class Cam:                         # nhìn theo -z từ (0, 1, 6)
        pos, F = [0., 1., 6.], 800.
        depth = staticmethod(lambda p: 6. - p[2])
        px = staticmethod(lambda p: (640 + 800 * p[0] / (6 - p[2]), 360 - 800 * (p[1] - 1) / (6 - p[2])))
        at = staticmethod(lambda x, y, d: [(x - 640) / 800 * d, 1 + (360 - y) / 800 * d, 6 - d])
    import random
    r = random.Random(2)
    dirs = [[r.gauss(0, 1) for _ in range(3)] for _ in range(30)]
    dirs = [[v / math.hypot(*d) for v in d] for d in dirs]
    its = [dict(path=[[float(t), d[0] * t * .2, 1 + d[1] * t * .2, d[2] * t * .2, .05, 1.] for t in range(6)]) for d in dirs]
    box = {"A": [None, [700, 200, 100, 100], [720, 190, 140, 140], [740, 180, 180, 180], None, None]}
    g = hold(its, dict(like=["A"], count=30, shape="dot"), box, lambda k: [], Cam)
    for i in (1, 2, 3):
        c = frame([at(q["path"], i) for q in its], False, Cam.px, Cam.F, Cam.depth); b = box["A"][i]
        assert math.hypot(c[0] - b[0] - b[2] / 2, c[1] - b[1] - b[3] / 2) < .6 * b[2] * .7071, (i, c, b)
    v = [math.dist(q["path"][-1][1:4], q["path"][0][1:4]) for q in its]
    assert max(v) / min(v) < 1.02 and all(abs(sum((q["path"][-1][1 + j] - q["path"][0][1 + j]) * d[j] for j in range(3)) / w - 1) < .01 for q, d, w in zip(its, dirs, v)), "hướng bay đã đổi"
    z = [at(q["path"], 3)[2] for q in its]
    assert max(z) - min(z) > .5, "đám hạt bị ép phẳng"
    Cam.f = [0., 0., -1.]                                                     # có điểm gắn: chỗ sinh đứng yên, along chỉ trượt dọc trục
    born = lambda: [dict(path=[[float(t), d[0] * t * .2, 1 + d[1] * t * .2, d[2] * t * .2, .05, 1.] for t in range(6)]) for d in dirs]
    a = born(); g2 = hold(a, dict(like=["A"], count=30, shape="dot", law="burst"), box, lambda k: [], Cam, [0., 1., 0.], [1., 0., 0.])
    assert all(math.dist(q["path"][0][1:4], [0, 1, 0]) < 1e-3 for q in a) and g2["off"] > .3, g2
    a = born(); hold(a, dict(like=["A"], count=30, shape="dot", law="along"), box, lambda k: [], Cam, [0., 1., 0.], [1., 0., 0.])
    assert all(abs(q["path"][0][2] - 1) < 1e-3 and abs(q["path"][0][3]) < 1e-3 for q in a) and a[0]["path"][0][1] > .3, a[0]["path"][0]
    assert hold(its, dict(like=["A"], count=30), {"A": [None] * 9}, lambda k: [], Cam)["dead"]
    print("ĐẠT: đám hạt về đúng hộp, hướng bay và chiều sâu còn nguyên, chỗ sinh không rời điểm gắn", g, g2)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test()
