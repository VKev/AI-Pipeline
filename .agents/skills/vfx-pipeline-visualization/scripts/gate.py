"""Cổng dựng lại: mỗi bước phải dựng lại được ref từ chính điều nó kết luận, đo trên điểm ảnh.
  python gate.py bbox|parts|motion|d3|texture|animation|creator|all INPUT_DIR [--only ID,ID] [--save]
  python gate.py see  INPUT_DIR OUT.png [ID,ID]                  vẽ mỗi part hỏng ở cổng parts: ảnh ref, và hai đồng hồ nằm ở đâu
  python gate.py eye  INPUT_DIR OUT.png [ID,ID]                  mỗi part lớn một hàng theo tuổi, để nhìn
  python gate.py eye  INPUT_DIR notes.json                       ghi lời soát {"CUT3": "một vật; f235 kem, f239 cam, f241 đỏ, mút trước gốc sau"}
  python gate.py why  INPUT_DIR parts CUT3 "lý do đã xem ảnh"     nhận những chỗ CUT3 đang bị báo là đúng ý, có lý do, hiện trên trang. Lỗi khác của CUT3 về sau vẫn bị báo
  python gate.py test
--save ghi kết quả vào trang. Bước sau chỉ ghi được khi mọi bước nó đọc đã qua cổng (Book.put kiểm).
Bước nào sai thì sửa ở bước đó, rồi đo lại: bước đầu tiên hỏng là chỗ phân tích sai, sửa ở bước sau chỉ che lỗi.
"""
import argparse, base64, hashlib, json, re, sys, time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import HERE, Book, layers_of

STEPS = ("bbox", "parts", "motion", "d3", "texture", "animation", "creator")
# Ngưỡng. Muốn nới thì phải có một bản đúng đã duyệt bằng mắt mà vẫn trượt, và ghi lại ở references/gates.md
MISS, CLOCK, SHARE, OFF, WIDE, FAR, LIFE, BAND = .03, .145, .18, .6, 1.9, .75, 1.5, 12.


class Ref:
    """ảnh ref trong trang, số khung lấy ở đuôi tên tệp (f238.jpg là 238), nền là trung vị các ảnh cùng góc máy"""

    def __init__(self, b):
        d = b.need("bbox")
        self.files, self.src, self.n = d["files"], b.get("images"), len(d["files"])
        num = [re.findall(r"\d+", Path(f).stem) for f in self.files]
        self.t = [int(q[-1]) if q else i for i, q in enumerate(num)]
        if any(y <= x for x, y in zip(self.t, self.t[1:])):
            self.t = list(range(self.n))
        self.got = {}
        self.still = self.n < 8            # vài ảnh rời: không biết hai ảnh cách nhau bao lâu, không đo được gì theo thời gian

    def im(self, i):
        if i not in self.got:
            raw = base64.b64decode(self.src[i]["src"].split(",", 1)[1])
            self.got[i] = cv2.imdecode(np.frombuffer(raw, np.uint8), 1).astype(np.float32)
        return self.got[i]

    def heat(self, i):
        """độ nóng 0–1: độ sáng cảm nhận. Lửa nguội kem → cam → đỏ → than thì đi một chiều xuống"""
        return self.im(i) @ np.float32([.114, .587, .299]) / 255

    def glow(self, i):
        """điểm thuộc effect: sáng hoặc rực màu hơn hẳn nền tối. Nền sáng thì so với nền của chính ảnh"""
        a = self.im(i)
        top, sat = a.max(-1), a.max(-1) - a.min(-1)
        base = np.percentile(top[::4, ::4], 40)
        return (top > max(base + 70, 150)) & ((sat > 60) | (top > 235))


def boxes_of(d):
    """{part: {ảnh: [hộp]}} từ thành viên của part"""
    tr, out = {t["id"]: t["boxes"] for t in d["tracks"]}, {}
    for p in d["parts"]:
        o = out.setdefault(p["id"], {})
        for i, w in p["members"]:
            for k in w:
                if tr.get(i) and tr[i][k]:
                    o.setdefault(k, []).append(tr[i][k][:4])
    return out


def hull(bs):
    x0, y0 = min(b[0] for b in bs), min(b[1] for b in bs)
    return [x0, y0, max(b[0] + b[2] for b in bs) - x0, max(b[1] + b[3] for b in bs) - y0]


def paint(bs, shape, pad=0):
    m = np.zeros(shape, bool)
    for x, y, w, h in bs:
        m[max(0, int(y - pad)):int(y + h + pad) + 1, max(0, int(x - pad)):int(x + w + pad) + 1] = True
    return m


# ---- 1 BBox: mọi điểm sáng của effect nằm trong một hộp
def fixed(gs, ims):
    """chỗ sáng VÀ giữ nguyên màu ở mọi ảnh (thác nước, đèn, thanh máu): cảnh nền, không phải effect. Ảnh vẽ lại xê dịch vài điểm nên nới ra.
    Chỉ xét sáng thì sai: ba ảnh của một nhát chém đều sáng ở giữa, vùng đó sẽ được miễn oan"""
    if len(gs) < 2:
        return np.zeros(gs[0].shape, bool)
    lit = np.mean([cv2.dilate(g.astype(np.uint8), np.ones((9, 9), np.uint8)) for g in gs], 0) >= .95
    soft = np.stack([cv2.blur(v, (17, 17)) for v in ims])
    calm = np.stack([cv2.dilate(v, np.ones((21, 21))) for v in np.abs(soft - np.median(soft, 0)).max(-1)])          # viền của một đốm đổi màu cũng là đổi màu
    still = np.mean(calm < 20, 0) >= .95
    n, lab, st, _ = cv2.connectedComponentsWithStats((lit & still).astype(np.uint8))
    return np.isin(lab, [i for i in range(1, n) if st[i, 4] > 60])


def bbox(b, only=None):
    r, d, out = Ref(b), b.need("bbox"), []
    at = [int(i) for i in np.unique(np.linspace(0, r.n - 1, min(r.n, 24)))]
    pick = [r.glow(i) for i in at]
    back = cv2.dilate(fixed(pick, [r.im(i) for i in at]).astype(np.uint8), np.ones((15, 15))) > 0 if len({v.shape for v in pick}) == 1 else None
    if back is not None:
        back &= ~paint([v[:4] for t in d["tracks"] for v in t["boxes"] if v], back.shape, 0)
    if back is not None and back.any():
        n, _, st, _ = cv2.connectedComponentsWithStats(back.astype(np.uint8))
        NOTE["bbox"] = "sáng y nguyên ở mọi ảnh nên coi là cảnh nền, là effect thì phải đóng hộp: " + ", ".join(str(st[i][:4].tolist()) for i in np.argsort(-st[1:, 4])[:4] + 1)
    for i in range(r.n):
        g = r.glow(i)
        g = cv2.morphologyEx(g.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))) > 0
        m = paint([t["boxes"][i][:4] for t in d["tracks"] if t["boxes"][i]] + [s["box"][:4] for s in d.get("skip") or [] if s["image"] == i], g.shape, 6)
        left = g & ~m
        if back is not None and back.shape == g.shape:
            left &= ~back; g &= ~back | m
        v = left.sum() / max(g.sum(), 1)
        if v > MISS and left.sum() > 120:
            n, _, st, _ = cv2.connectedComponentsWithStats(left.astype(np.uint8))
            k = 1 + st[1:, 4].argmax()
            out.append(dict(id=Path(r.files[i]).stem, v=round(float(v), 3), say=f"{v:.0%} điểm sáng chưa ai đóng hộp, to nhất ở {st[k][:4].tolist()}"))
    return r.n, out


# ---- 2 Part: một part là một đồng hồ
def tile(h, bs, n=40):
    x, y, w, hh = hull(bs)
    M = np.float32([[n / max(w, 1), 0, -x * n / max(w, 1)], [0, n / max(hh, 1), -y * n / max(hh, 1)]])
    return cv2.warpAffine(h, M, (n, n), flags=cv2.INTER_AREA if w > n else cv2.INTER_LINEAR)


def kmeans(X, k, seed=3):
    c = cv2.kmeans(X.astype(np.float32), k, None, (3, 60, 1e-4), 6, cv2.KMEANS_PP_CENTERS)
    return c[1].ravel(), c[2], c[0] / len(X)


def apart(a, b, t):
    """khác nhau bao nhiêu sau khi cho phép lệch giờ (rìa nguội trước lòng) và cho phép một bên là quầng của bên kia.
    Quầng là một phần cố định ánh sáng của lõi, nên đường của nó bằng đường của lõi nhân một số không đổi."""
    if np.mean(a) > np.mean(b):
        a, b = b, a
    best, t = 9., np.asarray(t, float)
    for s in np.arange(-3, 3.01, .25):
        q = np.interp(t + s, t, b)
        ok = (t + s >= t[0] - .01) & (t + s <= t[-1] + .01)
        if ok.sum() >= 3:
            g = float(np.clip((a[ok] @ q[ok]) / max(q[ok] @ q[ok], 1e-6), .35, 1.)) if np.mean(a) < .62 else 1.
            best = min(best, float(np.sqrt(np.mean((a[ok] - g * q[ok]) ** 2))) / max(g, .6))
    return best


def runs(ks, t, gap=3, least=4, held=False):
    """các đoạn ảnh sát nhau (cách không quá gap khung) đủ dài để đọc đường nguội.
    held: hai ảnh kề nhau trong bộ ref mà đều có vật thì vật sống suốt, dù bộ ref thưa ở đoạn đó"""
    out, cur = [], []
    for k in ks:
        if cur and t[k] - t[cur[-1]] > gap and not (held and k == cur[-1] + 1):
            out.append(cur); cur = []
        cur.append(k)
    return [q for q in out + [cur] if len(q) >= least]


where = []      # hai đồng hồ nằm ở đâu trong hộp, của lần gọi clocks gần nhất: 1 xanh dương, 2 vàng


def clocks(heats, t):
    """heats: [ảnh, y, x] đã đưa về cùng khung hộp, NaN là điểm của part khác. Trả (độ khác nhất, phần nhỏ hơn, hai đường)"""
    H = np.stack(heats).reshape(len(heats), -1).T
    use = ~np.isnan(H).any(1)
    use[use] = H[use].max(1) > .42
    H = H[use]
    if len(H) < 90:
        return 0., 0., None
    lab, c, _ = kmeans(H, 3)
    where.clear()
    far = (0., 0., None)
    for i in range(3):
        for j in range(i):
            s = min((lab == i).mean(), (lab == j).mean())
            v = apart(c[i], c[j], t)
            if s >= SHARE and v > far[0]:
                far = (v, float(s), (c[i].round(2).tolist(), c[j].round(2).tolist()))
                m = np.zeros(len(use), np.uint8)
                m[np.flatnonzero(use)[lab == i]], m[np.flatnonzero(use)[lab == j]] = 1, 2
                where[:] = [m.reshape(heats[0].shape)]
    return far


def places(p, tr):
    """một part đặt ở nhiều chỗ (ba quả cầu, năm nhát chém) thì đọc từng chỗ: hộp bao cả ba chỗ sẽ trộn ba đồng hồ của cùng một hình.
    Hai ID chạm nhau ở một ảnh nào đó là cùng một chỗ."""
    T = [{k: tr[i][k][:4] for k in w if tr[i][k]} for i, w in p["members"] if i in tr]
    out = []
    hit = lambda a, b: a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    left = list(range(len(T)))
    while left:
        g, go = [], [left.pop(0)]
        while go:
            a = go.pop(); g.append(a)
            near = [c for c in left if any(i in T[c] and hit(q, T[c][i]) for i, q in T[a].items())]
            left = [c for c in left if c not in near]; go += near
        bs = {}
        for a in g:
            for i, q in T[a].items():
                bs.setdefault(i, []).append(q)
        out.append(bs)
    return out


def tile3(im, bs, n=150):
    x, y, w, h = [int(v) for v in hull(bs)]
    return cv2.resize(im[max(y, 0):y + h, max(x, 0):x + w], (n, n)).clip(0, 255).astype(np.uint8)


def tile4(im, bs, n=150):
    """ô để người nhìn: khung vuông có chừa rìa, mảnh nhỏ tới đâu cũng thấy được nó nằm cạnh cái gì"""
    x, y, w, h = hull(bs); s = max(w, h, 40) * 1.25; x0, y0 = x + w / 2 - s / 2, y + h / 2 - s / 2
    return cv2.warpAffine(im, np.float32([[n / s, 0, -x0 * n / s], [0, n / s, -y0 * n / s]]), (n, n), flags=cv2.INTER_AREA if s > n else cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8)


def big_parts(b):
    """part phải có người nhìn: một hộp của nó từ 70 điểm ảnh, sống từ ba ảnh. Vụn, kim, quầng thì phép đếm và cổng Motion đã lo"""
    d = b.need("parts"); B = boxes_of(d)
    few = 1 if len(b.need("bbox")["files"]) < 8 else 3                 # ref vài ảnh rời thì máy không đo được đồng hồ, chỉ còn mắt
    return [p for p in d["parts"] if p.get("carrier") not in ("warp", "screen") and len(B[p["id"]]) >= few and max(min(q[2:4]) for v in B[p["id"]].values() for q in v) >= 70
            and not re.search("vụn|than|kim|chấm|spark|ember|dust|quầng", p["name"], re.I)]


def mark(p):
    """dấu của một part: đổi thành viên thì lời soát cũ hết hiệu lực"""
    return hashlib.sha1(json.dumps(p["members"], sort_keys=True).encode()).hexdigest()[:10]


def eyed(b, only=None):
    """Máy chỉ bắt được khoảng một phần ba số lần gộp nhầm (đo trên tám effect), nên part lớn phải có lời của người đã nhìn"""
    E, r, B, out, said = b.meta.get("eyes", {}), Ref(b), boxes_of(b.need("parts")), [], {}
    for p in big_parts(b):
        k, q = p["id"], E.get(p["id"]) or {}
        if only and k not in only:
            continue
        w = q.get("note", "")
        f = [int(v) for v in re.findall(r"(?:\bf|ảnh )(\d+)", w)]
        t = [r.t[i] for i in B[k]]
        bad = "chưa ai nhìn" if not w else "thành viên đã đổi sau lần nhìn" if q.get("key") != mark(p) else "lời soát dưới tám chữ" if len(w.split()) < 8 else \
            "lời soát chưa dẫn khung nào của part này (viết f238, ref ảnh rời thì viết ảnh 2)" if not any(min(t) <= v <= max(t) for v in f) else f"lời soát chép y của {said[w]}" if w in said else ""
        said.setdefault(w, k)
        if bad:
            out.append(dict(id=k, v=1, say=bad + ": gate.py eye INPUT_DIR OUT.png, xem từng hàng, rồi ghi một vật hay hai, nguội ra sao, ở khung nào"))
    return out


def sheet(b, out, only=None, rows=12):
    """mỗi part lớn một hàng, các ảnh theo tuổi, lấy ở chỗ part to nhất"""
    r, d, got = Ref(b), b.need("parts"), []
    tr = {t["id"]: t["boxes"] for t in d["tracks"]}
    for p in big_parts(b):
        if only and p["id"] not in only:
            continue
        long = 3 if p.get("carrier") in ("grains", "trail") else 8              # hạt chỉ sống vài ảnh: lấy hạt to, đừng lấy hạt sống lâu nhất
        bs = max(places(p, tr), key=lambda q: (min(len(q), long), max(hull(v)[2] * hull(v)[3] for v in q.values())))
        ks = sorted(bs)
        ks = [ks[round(i)] for i in np.linspace(0, len(ks) - 1, min(8, len(ks)))]
        got.append((p["id"], [r.t[i] for i in ks], [tile4(r.im(i), bs[i]) for i in ks], np.zeros((4, 4), np.uint8)))
    for n in range(0, len(got), rows):
        f = Path(out).with_name(f"{Path(out).stem}-{n // rows + 1}.png")
        picture(got[n:n + rows], f); print(f)


def picture(rows, out):
    """mỗi part một hàng: ảnh ref theo thứ tự, ô cuối là hai đồng hồ nằm ở đâu"""
    sheet = []
    for k, t, ims, m in rows:
        z = np.zeros((*m.shape, 3), np.uint8)
        z[m == 1], z[m == 2] = (255, 140, 40), (40, 210, 255)
        row = [v.copy() for v in ims[:8]] + [np.zeros_like(ims[0])] * (8 - len(ims[:8])) + [cv2.resize(z, ims[0].shape[:2], interpolation=cv2.INTER_NEAREST)]
        for v, f in zip(row, t):
            cv2.putText(v, f"f{f}", (4, 14), 0, .45, (0, 255, 0), 1)
        cv2.putText(row[-1], k, (4, 16), 0, .5, (255, 255, 255), 1)
        sheet.append(np.hstack(row))
    cv2.imencode(".png", np.vstack(sheet))[1].tofile(str(out))


def parts(b, only=None, draw=None):
    r, d, out, n = Ref(b), b.need("parts"), [], 0
    B, tr = boxes_of(d), {t["id"]: t["boxes"] for t in d["tracks"]}
    area = lambda bs: sum(q[2] * q[3] for q in bs)
    for p in d["parts"]:
        k = p["id"]
        if only and k not in only:
            continue
        if p.get("carrier") in ("light", "warp", "screen"):                   # ánh sáng, vùng méo, hiệu ứng màn hình không có điểm ảnh của riêng nó: trong hộp là hình của thứ khác
            continue
        body = [B[q["id"]] for q in d["parts"] if q["id"] != k and q.get("carrier") in ("sheet", "solid")] if p.get("carrier") in ("grains", "trail") else []
        for bs, run in [(bs, run[:9]) for bs in places(p, tr) for run in runs(sorted(bs), r.t)]:
            hs = []
            if min(min(hull(bs[i])[2:]) for i in run) < 26:
                continue
            if sum(any(i in w and paint(bs[i], r.heat(i).shape)[paint(w[i], r.heat(i).shape)].sum() > .5 * paint(bs[i], r.heat(i).shape).sum() for w in body) for i in run) > .5 * len(run):
                continue                                                      # mảnh bay sát một thân sáng: hộp chéo của nó toàn điểm của thân, đo ra đồng hồ của thân
            n += 1
            for i in run:
                h = r.heat(i).copy()
                mine = area([hull(bs[i])])
                for q, w in B.items():       # điểm đã có part khác nhỏ hơn nhận thì không tính cho part này
                    if q != k and i in w and area(w[i]) < mine * .9:
                        h[paint(w[i], h.shape)] = np.nan
                a = tile(np.nan_to_num(h, nan=0), bs[i]); m = tile(np.isnan(h).astype(np.float32), bs[i])
                a[m > .15] = np.nan
                hs.append(a)
            v, s, c = clocks(hs, [r.t[i] for i in run])
            if v > CLOCK:
                if draw is not None:
                    draw.append((k, [r.t[i] for i in run], [tile3(r.im(i), bs[i]) for i in run], where[0].copy()))
                out.append(dict(id=k, v=round(v, 3), at=[r.t[i] for i in run], say=f"hai đồng hồ trong một part (phần nhỏ {s:.0%}): sáng theo ảnh {' '.join(f'{round(v * 100)}' for v in c[0])} và {' '.join(f'{round(v * 100)}' for v in c[1])}. Tách ra, hoặc đóng hộp mảnh kia cho part của nó"))
    return n, out + (eyed(b, only) if draw is None else [])


# ---- 3 Motion: lực đọc trên ảnh, đo lại từ hộp
def motion(b, only=None):
    m = b.need("motion")
    if not m.get("flat"):              # trang cũ: bước motion còn giữ phần 3D
        return flight(b, m.get("space"), only)
    sys.path.insert(0, str(HERE.parent / "vfx-motion" / "scripts"))
    import force2d
    d, plan = {**b.need("bbox")}, m["plan"]
    r = force2d.audit(d, plan, b.need("parts")["parts"], plan.get("shift"))
    word = dict(forces="lực", bodies="vật cứng", laws="")
    out = [dict(id=q["id"], v=1, say=f"{word[k]} {x}".strip()) for k in word for q in r[k] if not only or q["id"] in only for x in q["bad"]]
    eye = [q["id"] for q in r["laws"] if q["measured"].get("pictures", 0) > 2 and not {"way", "scroll", "sweep", "turn"} & set(q["measured"])]
    if eye:
        NOTE["motion"] = "không đo được hướng, đọc bằng mắt: " + ", ".join(eye[:12])
    return sum(len(r[k]) for k in word), out


# ---- mô phỏng 3D: thả các hạt xuống ảnh, phải trùng chỗ có lửa
def lens(s, group):
    sys.path.insert(0, str(HERE.parent / "vfx-3d" / "scripts"))
    import shape
    return shape.lens_of(s, group).c


def seen(cam, P):
    q = np.asarray(P, float) - np.array(cam["pos"])
    z = np.maximum(q @ np.array(cam["f"]), .05)
    w, h = cam["size"]
    return np.stack([w / 2 + cam["focal_px"] * (q @ np.array(cam["r"])) / z, h / 2 - cam["focal_px"] * (q @ np.array(cam["u"])) / z, z], -1)


def follow(r, d, c, cam, items):
    """từng emitter so với hộp của ID ghi ở `like`: tâm lệch bao nhiêu nửa hộp, đám hạt rộng bao nhiêu lần hộp"""
    sys.path.insert(0, str(HERE.parent / "vfx-3d" / "scripts"))
    import pin
    tr, n, out = {t["id"]: t["boxes"] for t in d["tracks"]}, 0, []
    kin = {m[0]: [x[0] for x in p["members"]] for p in d["parts"] for m in p["members"]}
    if not any(e.get("like") for e in c["emitters"]):
        return None
    for e in c["emitters"]:
        ks = pin.crowd(e.get("like") or [], e.get("count", 1), lambda k: kin.get(k, []), tr)
        L = [tr[k] for k in ks]
        its = [np.array([x[:6] for x in q["path"]], float) for q in items if q["id"].rsplit(".", 1)[0] == e["id"] and q.get("comp", c["id"]) == c["id"]]
        its = [w for w in its if len(w)]
        if not L or not its:
            continue
        row, near = [], []
        for i in range(r.n):
            bs = [t[i][:4] for t in L if t[i]]
            on = [w for w in its if w[0, 0] <= i <= w[-1, 0]]
            if not bs or not on:
                continue
            x, y, w0, h0 = hull(bs)
            if min(w0, h0) < 12:
                continue
            P = np.array([[np.interp(i, w[:, 0], w[:, j]) for j in (1, 2, 3)] for w in on])
            q = seen(cam, P)
            ok = q[:, 2] > pin.NEAR
            if not ok.any():
                continue
            q, on = q[ok], [w for w, k in zip(on, ok) if k]
            pad = np.array([np.interp(i, w[:, 0], w[:, 4]) for w in on]) * cam["focal_px"] / q[:, 2] * (1 if e.get("shape") in ("ring", "ball") else .5)       # vòng, cầu: một hạt đã rộng bằng cả hộp
            lo, hi = np.percentile(q[:, 0] - pad, 8), np.percentile(q[:, 0] + pad, 92)
            la, ha = np.percentile(q[:, 1] - pad, 8), np.percentile(q[:, 1] + pad, 92)
            off = np.hypot((lo + hi) / 2 - x - w0 / 2, (la + ha) / 2 - y - h0 / 2) / (np.hypot(w0, h0) / 2)
            row.append((float(off), float(np.hypot(hi - lo, ha - la) / np.hypot(w0, h0)), r.t[i], len(on)))
        if not row:
            out.append(dict(id=f"{c['id']}.{e['id']}", v=1, say=f"không có hạt nào sống ở ảnh mà {', '.join(e['like'][:3])} đang hiện")); n += 1
            continue
        n += len(row)
        o, w = np.median([q[0] for q in row]), np.median([q[1] for q in row])
        # ba hạt đầu mũi tên không rộng bằng cả thân: bề rộng chỉ có nghĩa khi luật bay tỏa ra từ một chỗ
        few = e["law"] == "along" or max(q[3] for q in row) < 3 and e.get("shape") not in ("ring", "ball")
        if o > OFF or not few and not 1 / WIDE < w < WIDE:
            z = max(row, key=lambda q: max(q[0] / OFF, q[1] / WIDE, 1 / max(q[1], .01) / WIDE))
            out.append(dict(id=f"{c['id']}.{e['id']}", v=round(float(o), 2), say=f"so với hộp {', '.join(e['like'][:3])}: tâm lệch {o:.1f} nửa hộp, rộng {w:.2f} lần; nặng nhất f{z[2]}: lệch {z[0]:.1f}, rộng {z[1]:.2f}" + (". Đám hạt không tự dời theo hộp: đặt at đúng chỗ nó sinh ra, hoặc nghiêng axis, hẹp cone về phía hộp" if o > OFF else "")))
    return n, out


def flight(b, s, only=None):
    r, d, out, n = Ref(b), b.need("parts"), [], 0
    B = boxes_of(d)
    if not s:
        return 0, [dict(id="space", v=1, say="chưa có chuyển động 3D")]
    known = {c["id"] for c in s["components"]}
    for g in d["groups"]:
        if g["id"] not in known and (not only or g["id"] in only):
            out.append(dict(id=g["id"], v=1, say="component có ở Part mà không có đường bay nào"))
    for c in s["components"]:
        k = c["id"]
        if only and k not in only:
            continue
        cam, bad = lens(s, k), []
        em = {e["id"] for e in c["emitters"]}
        its = [q for q in s["items"] if q["id"].rsplit(".", 1)[0] in em or q.get("component") == k]
        mine = [q["id"] for q in d["parts"] if q["group"] == k]
        for i in range(r.n):
            bs = [x for q in mine for x in B[q].get(i, [])]
            P = []
            for q in its:
                w = np.array([x[:6] for x in q["path"]], float)
                if len(w) and w[0, 0] <= i <= w[-1, 0]:
                    P.append([np.interp(i, w[:, 0], w[:, j]) for j in (1, 2, 3)])
            if not bs or len(P) < 3:
                continue
            g = r.glow(i) & paint(bs, r.heat(i).shape)
            y, x = np.nonzero(g)
            if len(x) < 150:
                continue
            n += 1
            e = seen(cam, P)
            a0, a1 = np.array([x.mean(), y.mean()]), e[:, :2].mean(0)
            R0 = max(12, float(np.sqrt(x.var() + y.var())))
            R1 = max(4, float(np.sqrt(e[:, 0].var() + e[:, 1].var())))
            bad.append((float(np.hypot(*(a1 - a0)) / R0), R1 / R0, i))
        got = follow(r, d, c, cam, s["items"])
        if got is not None:             # emitter nói rõ nó theo vật nào thì đo với đúng hộp của vật đó, không đo cả component
            n += got[0]; out += got[1]
            continue
        if bad:
            o, w = np.median([q[0] for q in bad]), np.median([q[1] for q in bad])
            if o > OFF * 2 or not 1 / (WIDE * 1.4) < w < WIDE:
                far = max(bad)
                out.append(dict(id=k, v=round(float(o), 2), say=f"đám hạt lệch tâm {o:.1f} lần bán kính, tỏa rộng {w:.2f} lần so với chỗ có lửa; xa nhất ở {Path(r.files[far[2]]).stem}"))
    return n, out


# ---- 4 3D: dựng điểm gắn, độ lệch, cỡ của part rồi chiếu xuống, phải trùng hộp lúc to nhất
def d3(b, only=None):
    r, d, x, out, n = Ref(b), b.need("parts"), b.need("d3"), [], 0
    s, B, P = b.space() or {}, boxes_of(d), {q["id"]: q for q in d["parts"]}
    if x.get("space"):                 # chuyển động dựng trong 3D phải chiếu lại đúng ảnh
        n, out = flight(b, s, only)
        for q in s.get("agree") or []:
            n += 1
            if not q["ok"] and (not only or q["id"] in only):
                out.append(dict(id=q["id"], v=round((q.get("off") or 90) / 45, 2), say=q["say"]))
        for w, k in (("components", "component"), ("vectors", "vector"), ("solids", "vật cứng"), ("forces", "sự kiện")):
            out += [dict(id=q["id"], v=1, say=f"{k}: {x_}") for q in s.get(w) or [] if not only or q["id"] in only for x_ in q["bad"]]
    if x.get("space") and x.get("plan"):                                      # đúng ở góc ref chưa đủ: chỗ đứng trong không gian
        sys.path.insert(0, str(HERE.parent / "vfx-3d" / "scripts"))
        import seat
        n += len(x["parts"])
        out += [dict(id=k, v=1, say=w.removeprefix(k + ": ")) for k, w in seat.scan(x["parts"], x["plan"]["space"], s, d["parts"], lambda g: lens(s, g))[0] if not only or k in only]
    A = dict(s.get("anchors") or {})
    for q in x["parts"]:
        k = q["id"]
        if only and k not in only or q.get("anchor") not in A or not B.get(k) or not q.get("size") or q["form"] in ("ribbon", "ground", "screen", "tube", "cone") or q.get("place") not in (None, "fixed"):
            continue
        cam, n = lens(s, P[k]["group"]), n + 1
        at = np.array(A[q["anchor"]], float) + np.array(q.get("offset") or [0, 0, 0], float)
        c = seen(cam, at[None])[0]
        px, best = max(q["size"]) * cam["focal_px"] / c[2], max(B[k].items(), key=lambda v: max(hull(v[1])[2:]))
        h = hull(best[1])
        big, far = max(max(w[2:]) for w in best[1]), max(h[2:])
        o = min(float(np.hypot(c[0] - w[0] - w[2] / 2, c[1] - w[1] - w[3] / 2) / max(max(w[2:]), 20)) for w in best[1])
        if (q.get("count") or 1) > 1 or P[k].get("carrier") in ("card", "sheet", "cluster"):    # nhiều vết trên một tấm, hay một đám: tâm là tâm cả đám, chỗ đó có thể trống
            o = min(o, float(np.hypot(c[0] - h[0] - h[2] / 2, c[1] - h[1] - h[3] / 2)) / max(far, 20))
        if o > FAR:
            out.append(dict(id=k, v=round(o, 2), say=f"điểm gắn chiếu xuống lệch {o:.1f} lần cỡ hộp ở {Path(r.files[best[0]]).stem}"))
        v = px / max(big, 4)
        if not 1 / 2.2 < v < 2.2 * far / big:
            out.append(dict(id=k, v=round(float(v), 2), say=f"cỡ {max(q['size'])} m chiếu ra {px:.0f} px, hộp to nhất {big:.0f} px"))
    for q in x["parts"]:       # hình chính phải nói rõ thấy gì ở góc video không có, để bước dựng bị hỏi lại đúng câu đó
        if P.get(q["id"], {}).get("hero") and (not only or q["id"] in only) and len([v for v in (q.get("views") or {}).values() if len(str(v).split()) > 4]) < 4:
            out.append(dict(id=q["id"], v=1, say="hình chính chưa tả đủ bốn góc video không có (views: 45, 90, 180, top, low)"))
    return n, out


# ---- 6 Texture: ô xám phải là hình của một mảnh trong ref
def texture(b, only=None):
    r, d, x, out, n = Ref(b), b.need("parts"), b.need("texture"), [], 0
    B = boxes_of(d)
    seen_, grid = {}, {}
    for q in x["parts"]:
        k = q["id"]
        if only and k not in only or not q.get("draft") or q["need"] != "draw" or not B.get(k):
            continue
        a = cv2.imdecode(np.frombuffer(base64.b64decode(q["draft"].split(",", 1)[1]), np.uint8), -1)
        if a is None or a.ndim < 3 or a.shape[2] < 4:
            out.append(dict(id=k, v=1, say="ô không có kênh trong suốt")); continue
        n += 1
        gx, gy = q.get("grid") or [1, 1]
        h, w = a.shape[0] // gy, a.shape[1] // gx
        c = [a[j * h:(j + 1) * h, i * w:(i + 1) * w] for j in range(gy) for i in range(gx)]
        c = [v for v in c if (v[..., 3] > 60).sum() > 40]
        rgb = [np.ptp(v[v[..., 3] > 120][:, :3].astype(int), axis=1).mean() for v in c if (v[..., 3] > 120).any()]
        if rgb and max(rgb) > 10:
            out.append(dict(id=k, v=round(float(max(rgb))), say="ô còn màu, phải thuần xám"))
        grey = [v[v[..., 3] > 160][:, 0] for v in c if (v[..., 3] > 160).sum() > 40]
        if not r.still and q.get("style") not in ("mask", "noise", "soft") and grey and max(float(np.ptp(np.percentile(v, [8, 92]))) for v in grey) < 14:
            out.append(dict(id=k, v=0, say="ô một tông phẳng: không có thứ tự nguội để bảng màu chạy theo. Lấy tông ở khung đang nguội dở"))
        for v in c:
            edge = max(v[0, :, 3].mean(), v[:, 0, 3].mean(), v[:, -1, 3].mean())
            if edge > 90 and q.get("wrap") == "clamp" and q.get("flow") in (None, "none"):
                out.append(dict(id=k, v=round(float(edge)), say="hình chạm mép ô: sẽ lòi cạnh thẳng khi dựng")); break
    return n, out


# ---- 7 Animation: tuổi thọ và đường nguội phải đúng số khung đếm được
def animation(b, only=None):
    r, d, x, out, n = Ref(b), b.need("parts"), b.need("animation"), [], 0
    if r.still:
        NOTE["animation"] = f"ref là {r.n} ảnh rời, không biết cách nhau bao lâu: tuổi thọ là phỏng đoán, ghi vào notes"; return 0, []
    m = b.get("motion") or {}
    fps, B = (b.space() or {}).get("fps") or 30, boxes_of(d)
    tr = {t["id"]: t["boxes"] for t in d["tracks"]}
    P, D = {q["id"]: q for q in d["parts"]}, {q["id"]: q.get("place") for q in (b.get("d3") or {}).get("parts", [])}
    for q in x["parts"]:
        k = q["id"]
        if only and k not in only or not q.get("life") or q.get("loop"):
            continue
        L = []
        for i, w in P[k]["members"]:       # đời của từng hộp: từ ảnh đầu tới ảnh cuối, cộng nửa bước mỗi đầu
            for run in runs(sorted(j for j in w if tr[i][j]), r.t, 4, 1, True):
                a, z = run[0], run[-1]
                lo = r.t[z] - r.t[a]
                hi = (r.t[z + 1] if z + 1 < r.n else r.t[z] + 9) - (r.t[a - 1] if a else r.t[a] - 9)
                L.append((lo, min(hi, lo + 8)))
        if not L:
            continue
        n += 1
        rough = 2. if D.get(k) == "particles" else 1.       # hạt nhỏ dễ mất dấu giữa hai ảnh: chỉ bắt khi lệch gấp đôi nữa
        whole = [r.t[u[-1]] - r.t[u[0]] + 8 for u in runs(sorted(B[k]), r.t, 6, 1, True)]          # cả part còn thấy liền bao lâu: chặn trên của tuổi thọ
        v, lo, hi = q["life"] * fps, np.percentile([z[0] for z in L], 50), max(z[1] for z in L)
        hi = max(hi, max(whole))
        if v < lo / LIFE / rough - 1 or v > hi * LIFE * rough + 1:
            out.append(dict(id=k, v=round(v, 1), say=f"tuổi thọ {v:.0f} khung, ref đếm được {lo:.0f} tới {hi:.0f} khung"))
    return n, out


# ---- 8 Creator: những lỗi dựng mà nhìn từng bước không ra
def creator(b, only=None):
    c, out = b.need("creator"), []
    E = c["spec"]
    L, tex, n = E["layers"], {}, 0
    reg = {}
    for t in E.get("textures") or c.get("textures") or []:
        if isinstance(t, dict) and t.get("id"):
            reg[t["id"]] = t.get("grid")
    for l in L:
        k, t = l["id"], l.get("tex") or {}
        if only and k not in only:
            continue
        n += 1
        f = (l.get("frame") or {}).get("grid")
        for slot in ("erode", "mask"):       # bản đồ cháy vẽ theo ô thì phải cùng lưới, cùng hình với ô chính
            q = t.get(slot, "")
            stem = re.sub(r"-(chay|burn|mask)$", "", q)
            if stem != q and stem != t.get("main"):
                out.append(dict(id=k, v=1, say=f"bản đồ {slot} là {q}, thuộc ô {stem}, mà ô chính là {t.get('main')}: hình bị cắt theo ô khác"))
        rows = [v for _, row in ((l.get("params") or {}).get("ramp") or {}).get("hot") or [] for v in row] if isinstance((l.get("params") or {}).get("ramp"), dict) else []
        if any(not np.isfinite(v).all() or max(v) > 60 or min(v) < 0 for v in rows):
            out.append(dict(id=k, v=1, say="dải màu có số âm, quá lớn hoặc không phải số"))
        for v in rows:
            if v[2] > v[0] * 1.6 and v[2] > .5 and np.median([u[0] - u[2] for u in rows]) > 0:
                out.append(dict(id=k, v=1, say=f"một bậc màu {np.round(v, 2).tolist()} lạc hệ so với cả dải: số tràn khi đổi mã màu")); break
    return n, out


CUT_, MUSH = .30, .45


def cells(a, grid):
    gx, gy = grid or (1, 1); h, w = a.shape[0] // gy, a.shape[1] // gx
    return [a[j * h:(j + 1) * h, i * w:(i + 1) * w] for j in range(gy) for i in range(gx)]


def straight(a):
    """đoạn mép thẳng đứng hoặc nằm ngang dài nhất, so với bề ngang hoặc bề cao của hình. Nét vẽ tay hiếm khi quá .25; hình bị cắt ngang thì gần 1"""
    ys, xs = np.nonzero(a > 128)
    if len(ys) < 200:
        return 0.
    best = 0.
    for q, z in ((a, np.ptp(xs) + 1), (a.T, np.ptp(ys) + 1)):
        for v in (q, q[::-1]):
            p = np.pad(v.astype(int), ((0, 3), (0, 0))); e = (p[:-3] > 150) & (p[3:] < 40) & (p[1:-2] < 150)
            for row in e[e.sum(1) > .2 * z]:
                d = np.diff(np.concatenate([[0], row.astype(int), [0]])); i, j = np.where(d == 1)[0], np.where(d == -1)[0]
                best = max(best, (j - i).max() / z)
    return float(best)


def tiles(E, pics, only=None):
    """ô bị cắt cụt và mép nhòe bị cháy đặc, đo trên chính ảnh nằm trong trang"""
    out, note, had = [], [], {}
    for l in E["layers"]:
        t = (l.get("tex") or {}).get("main"); P = l.get("params") or {}
        if only and l["id"] not in only or l.get("family") != "gradient" or l.get("blend") != "alpha" or l.get("mesh", "quad") != "quad" or (l.get("wrap") or {}).get("main") != "Clamp" or t not in pics:
            continue
        if t not in had:
            a = cv2.imdecode(np.frombuffer(base64.b64decode(pics[t].split(",", 1)[1]), np.uint8), -1)
            if a is None or a.ndim < 3 or a.shape[2] < 4:
                had[t] = (0., 0.); continue
            c = [q for q in cells(a[..., 3], (l.get("frame") or {}).get("grid")) if q.max() > 60]
            had[t] = (max(map(straight, c), default=0.), float(np.median([((q > 10) & (q < 245)).sum() / max((q > 10).sum(), 1) for q in c])) if c else 0.)
        cut, mush = had[t]
        if cut > CUT_ and min(p.get("size", p.get("wid", 1)) or 1 for p in (l.get("emit") or {}).get("points") or [{}]) > .25:
            out.append(dict(id=l["id"], v=round(cut, 2), say=f"ô {t} có cạnh cắt thẳng dài {cut:.0%} hình: làm mềm chân hình rồi mới dựng"))
        R = P.get("ramp"); hot = max([max(v) for _, row in (R.get("hot") or []) for v in row] or [0]) if isinstance(R, dict) else 0
        if mush > MUSH and hot > 1 and not P.get("softEdge"):
            note.append(l["id"])
    if note:
        NOTE["creator"] = "ô mép nhòe tô màu sáng mà chưa bật params.softEdge, mép sẽ cháy thành mảng đặc (khói thì phải bật, lõi nóng cần rực thì để nguyên): " + ", ".join(note[:9])
    return out


def built(b, only=None):
    """bước dựng: lỗi tĩnh, rồi hai phép đo mà vfx-creator ghi vào spec là bậc nhiệt (bands.py) và góc khuất (unseen.py)"""
    n, out = creator(b, only)
    E = b.need("creator")["spec"]
    pics = b.need("creator").get("textures") or {}
    pics = {k: (v if isinstance(v, str) else v.get("src") or v.get("data") or "") for k, v in (pics.items() if isinstance(pics, dict) else ((q["id"], q) for q in pics))}
    out += tiles(E, {k: v for k, v in pics.items() if v.startswith("data:")}, only)
    for k, cmd in (("bands", "bands.py measure"), ("unseen", "unseen.py measure")):
        if k not in E:
            out.append(dict(id=k, v=1, say=f"chưa đo: chạy vfx-creator/scripts/{cmd} rồi ghi lại bước dựng"))
    for g, q in (E.get("bands") or {}).items():
        if q["mean"] > BAND or q["far"]:
            z = q["worst"]
            out.append(dict(id=g, v=q["mean"], say=f"bậc nhiệt lệch trung bình {q['mean']}%, {q['far']} khung lệch nặng, nặng nhất f{z['f']}: {z['say']}"))
        for n_, z in enumerate(q.get("lack") or []):
            out.append(dict(id=f"{g}.toi{n_ or ''}", v=q["dark"][1][0], say=z))
    out += [dict(q, say="góc khuất: " + q["say"]) for q in (E.get("unseen") or {}).get("bad", [])]
    return n + len(E.get("bands") or {}), out


NOTE = {}
RUN = dict(bbox=bbox, parts=parts, motion=motion, d3=d3, texture=texture, animation=animation, creator=built)


STEP = dict(d3="vfx-3d", texture="vfx-texture", animation="vfx-animation")


def missing(b, k):
    """part đã tách mà bước này chưa xét: cổng không được qua chỉ vì những part còn lại đều đúng"""
    if k not in STEP:
        return []
    have = {q["id"] for q in b.need(k)["parts"]}
    return [dict(id=q["id"], v=1, say=f"part này chưa được xét ở bước {STEP[k]}: kế hoạch mới bị từ chối hoặc chưa ghi") for q in b.need("parts")["parts"] if q["id"] not in have and q.get("group") != "DUM" and q["id"] != "DUM"]


def kind_of(say):
    """loại của một lỗi: câu báo bỏ hết số, nên đo lại lệch chút ít vẫn là lỗi đó, còn lỗi khác của cùng ID thì không được miễn theo"""
    return re.sub(r"\s+", " ", re.sub(r"[-\d.,%°×–]+", "", say.split(":")[0])).strip()[:70]


def judge(b, k, only=None):
    NOTE.pop(k, None); n, bad = RUN[k](b, only)
    bad += [q for q in missing(b, k) if not only or q["id"] in only]
    said = (b.meta.get("gates", {}).get(k) or {}).get("why", {})
    for q in bad:
        w = said.get(q["id"])
        if isinstance(w, str):                                                # bản cũ: một lý do cho mọi lỗi của ID này
            q["why"] = w
        elif w and kind_of(q["say"]) in w["for"]:
            q["why"] = w["why"]
    left = [q for q in bad if not q.get("why")]
    return dict(n=n, bad=bad, ok=not left, rev=b.rev(k), at=time.strftime("%Y-%m-%dT%H:%M:%S"), why=said, note=NOTE.get(k, ""))


def show(k, g, most=16):
    left = [q for q in g["bad"] if not q.get("why")]
    print(f"{'QUA ' if g['ok'] else 'HỎNG'} {k:10} đo {g['n']} chỗ, còn {len(left)} lỗi" + (f", {len(g['bad']) - len(left)} chỗ đã nhận có lý do" if len(g["bad"]) > len(left) else ""))
    if g.get("note"):
        print("    chú ý:", g["note"])
    for q in left[:most]:
        print("   ", q["id"], q["say"] + (f" | khung {q['at'][0]}–{q['at'][-1]}" if q.get("at") else ""))
    if len(left) > most:
        print(f"    … và {len(left) - most} lỗi nữa")


def test():
    """lỗi gieo sẵn phải bị bắt, bản đúng không bị báo oan"""
    t = np.arange(0, 7.)
    y, x = np.mgrid[-1:1:40j, -1:1:40j]
    R = np.hypot(x, y)
    cool = lambda s, v: np.clip(.95 - v * np.maximum(t[:, None, None] - s, 0), .05, 1)
    one = cool(1.5 - 1.2 * R[None], .16)                                                    # một đám nguội từ rìa vào
    two = np.where(np.abs(np.sin(3 * np.arctan2(y, x)))[None] > .6, cool(0., .42), cool(3., .05))  # gai tắt nhanh lẫn cánh nguội chậm
    core = cool(2., .2)
    halo = np.where(R[None] > .6, .55 * core, core)                                           # quầng quanh lõi
    assert clocks(list(halo.astype(np.float32)), t)[0] < CLOCK, 'quầng bị báo là part khác'
    a, b_ = clocks(list(one.astype(np.float32)), t)[0], clocks(list(two.astype(np.float32)), t)[0]
    assert a < CLOCK < b_, (a, b_)
    assert runs([0, 1, 2, 3, 9, 10], list(range(20)), 3, 4) == [[0, 1, 2, 3]]

    assert runs([0, 1, 2], [0, 9, 20], 3, 1, True) == [[0, 1, 2]] and len(runs([0, 2], [0, 9, 20], 3, 1, True)) == 2

    a_, b2 = np.zeros((60, 60), bool), np.zeros((60, 60), bool); a_[5:15, 5:15] = b2[7:17, 6:16] = True; a_[30:40, 30:40] = True      # thác nước xê hai điểm, chớp chỉ có ở một ảnh
    im = lambda m, c: np.where(m[..., None], np.float32(c), 30.)
    q = fixed([a_, b2], [im(a_, [250, 220, 90]), im(b2, [250, 220, 90])]); assert q[10, 10] and not q[35, 35]
    assert not fixed([a_, a_], [im(a_, [250, 220, 90]), im(a_, [40, 120, 255])]).any(), 'chỗ sáng nhưng đổi màu là effect'

    class F:
        def __init__(s, l): s.l = l
        def need(s, k): return dict(spec=dict(layers=s.l))
    ok = dict(id="A", tex=dict(main="cau", erode="nz-ink"), params=dict(ramp=dict(hot=[[0, [[1, .5, .1]] * 3]])))
    assert not creator(F([ok]))[1]
    assert creator(F([{**ok, "tex": dict(main="cau", erode="mui-chay")}]))[1]
    assert creator(F([{**ok, "params": dict(ramp=dict(hot=[[0, [[1, .5, .1], [1, .5, .1], [.1, .2, 1.]]]]))}]))[1]
    y2, x2 = np.mgrid[:200, :200]; ball = np.uint8(255 * (np.hypot(x2 - 100, y2 - 100) < 70)); half = ball.copy(); half[120:] = 0
    assert straight(ball) < .25 < .8 < straight(half), (straight(ball), straight(half))
    fade = np.uint8(half * np.clip((120 - y2) / 50, 0, 1)); assert straight(fade) < .1

    a_, c_ = "hai đồng hồ trong một part (phần nhỏ 30%): sáng 9 8", "hai đồng hồ trong một part (phần nhỏ 21%): sáng 7 7"
    assert kind_of(a_) == kind_of(c_) != kind_of("chưa ai nhìn: gate.py eye")

    class G:
        def need(s, k): return dict(parts=[dict(id="A"), dict(id="B")] if k == "parts" else [dict(id="A")])
    assert [q["id"] for q in missing(G(), "texture")] == ["B"] and missing(G(), "motion") == []
    print(f"ĐẠT: một đám nguội từ rìa vào {a:.3f}, hai thứ lẫn nhau {b_:.3f}, ngưỡng {CLOCK}")


def main():
    if sys.argv[1:2] == ["test"]:
        return test()
    if sys.argv[1:2] == ["why"]:
        _, _, d, k, i, w = sys.argv
        b = Book(d)
        if len(w.split()) < 6:
            sys.exit("Lý do phải nói thấy gì trên ảnh, ít nhất sáu chữ.")
        g = b.meta.setdefault("gates", {}).setdefault(k, {}).setdefault("why", {})
        g.pop(i, None)
        hit = [q["say"] for q in judge(b, k)["bad"] if q["id"] == i]
        if not hit:
            sys.exit(f"{i} đang không bị cổng {k} báo gì, không có gì để nhận.")
        g[i] = {"why": w, "for": sorted({kind_of(x) for x in hit})}
        b.save(); print("đã ghi", k, i, "cho", len(hit), "chỗ:")
        return print(*("   " + x for x in hit), sep="\n")
    if sys.argv[1:2] == ["eye"]:
        b, f = Book(sys.argv[2]), sys.argv[3]
        if not f.endswith(".json"):
            return sheet(b, f, set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None)
        P = {p["id"]: p for p in b.need("parts")["parts"]}
        for k, w in json.loads(Path(f).read_text("utf-8")).items():
            b.meta.setdefault("eyes", {})[k] = dict(note=w, key=mark(P[k]))
        b.save(); return print("đã ghi lời soát", len(b.meta["eyes"]), "part")
    if sys.argv[1:2] == ["see"]:
        rows = []
        parts(Book(sys.argv[2]), set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None, rows)
        return picture(rows, sys.argv[3]) if rows else print("không part nào có hai đồng hồ")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("step", choices=(*STEPS, "all")); a.add_argument("folder"); a.add_argument("--only"); a.add_argument("--save", action="store_true")
    a = a.parse_args()
    b, first = Book(a.folder), None
    for k in STEPS if a.step == "all" else (a.step,):
        if not b.has(k):
            print(f"chưa  {k}"); continue
        g = judge(b, k, set(a.only.split(",")) if a.only else None)
        show(k, g)
        first = first or (None if g["ok"] else k)
        if a.save and not a.only:
            b.meta.setdefault("gates", {})[k] = g
    if a.save and not a.only:
        b.save()
    if first and a.step == "all":
        print("Sửa từ bước", first, "trước: lỗi ở các bước sau có thể chỉ là hệ quả.")


if __name__ == "__main__":
    import journal
    journal.start(__file__)
    sys.stdout.reconfigure(encoding="utf-8")
    main()
