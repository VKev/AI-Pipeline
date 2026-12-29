"""Bọt, nước văng, mảnh vỡ: lấy từng mảng thật trên ref, theo dõi nó qua các khung, dựng lại đúng dáng, đúng chỗ, đúng giờ.

  python foam.py mark effect.json INPUT_DIR SO.png --at 4,5,6,7 [--zones V.json]        đánh dấu mọi mảng sáng, để khoanh vùng
  python foam.py take effect.json INPUT_DIR V.json OUT                                   OUT/<id>.png (flipbook khoảng cách tới mép) và OUT/<id>.json (emit.points)
  python foam.py like effect.json RA.html INPUT_DIR V.json [--at 4,5,9]                  diện tích bọt ref / dựng và phần trùng nhau, từng khung

Vì sao không rải mảnh ngẫu nhiên: mắt nhận ra bọt bằng mảng lớn liền khối, hướng xếp và khoảng trống giữa các mảng. Rải số ngẫu nhiên thì đủ số mảnh
vẫn ra vụn giấy. Ở đây mỗi mảng là một vật: có dáng riêng ở từng khung, có đường đi riêng, sinh và tan đúng lúc nó sinh và tan trên ref.

V.json (vùng đọc bằng mắt trên tờ mark):
{"scale": 0.75,                                    toạ độ vùng ghi theo tờ thu nhỏ bao nhiêu. 1 là điểm ảnh gốc
 "keep": {"4": [[x0,y0,x1,y1],[x0,y0,x1,y1,"G"]]},  chỉ nhận bọt trong các ô này; phần tử thứ năm là tên mặt đặt mảng lên
 "cut":  {"9": [[x0,y0,x1,y1]]},                   bỏ trong ô này (áo, đá, vũ khí cũng trắng)
 "skip": ["PA1","PB1"],                             lớp mesh path: bỏ phần đang có dải nước
 "planes": {"A": {"at":[..],"axis":[..]}, "G": {"at":[0,0.03,0],"axis":[0,1,0]}}, "plane": "A",
 "deep": 0.2, "seed": 3,                            rải thêm theo chiều sâu: phần của khoảng cách tới camera
 "sheets": [{"id":"wt-foam-s","upto":64,"cell":[60,80]}, {"id":"wt-foam-l","upto":999,"cell":[156,208]}], "steps": 8}

Texture bốn kênh dữ liệu: A khoảng cách tới mép (0,5 = mép), R độ đặc và tông, G B hướng trôi tới bước sau (0,5 = đứng yên). Lớp dùng family splash, orient velocity, frame {"run": steps, "blend": true,
"curve": "linear"}, params.drift [0.25, 0.03]. Nét không cắt ngưỡng trên ảnh phóng to mà giải ngược từ độ phủ của điểm ảnh gốc, nên sợi mảnh vẫn mảnh. planes.<tên>.white ép độ trắng của mảng đặc khi mảng quá nhỏ để tự đo.
"""
import argparse, json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label, map_coordinates
from scipy.signal import fftconvolve

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "vfx-animation" / "scripts"))
import life
from closeup import Built, Eyes, N, Ref, lay
from water import note

REACH, FLOW = .10, .25                                                                          # tầm trường khoảng cách, phần của bề cao ô


def white(im, base):
    """độ trắng 0..1: kênh thấp nhất cao, ít màu, và sáng hơn hẳn nền ở đúng chỗ đó (đá, sỏi sáng sẵn thì tự mất)"""
    U = gaussian_filter(np.asarray(im, np.float32), (.6, .6, 0))
    lo = U.min(-1)
    return np.clip((lo - 150) / 60, 0, 1) * np.clip((95 - U.max(-1) + lo) / 40, 0, 1) * np.clip((lo - base.min(-1) - 18) / 40, 0, 1), lo


def wet(spec, ids, t, eye, size):
    """chỗ dải nước đang có mặt thật: sau giờ nước tới, trước giờ đuôi rút"""
    m = np.zeros(size[::-1], bool)
    for L in spec["layers"]:
        if L["id"] not in ids or not L.get("delay", 0) <= t <= L.get("delay", 0) + L["life"]:
            continue
        G, _ = lay(L, t, 1600, 90, 0)
        u, wid, au = (np.arange(1600) + .5) / 1600, L["emit"]["points"][0]["wid"], ((L.get("params") or {}).get("aura") or [0, 0, 0, .1])[3]
        on = np.ones(1600, bool)
        for k, sign in (("born", 1), ("gone", -1)):
            if L.get(k):
                q = np.array(L[k], float)
                on &= sign * (t - L.get("delay", 0) - np.interp(u, q[:, 0], q[:, 1])) >= -.004
        x, y = eye(G[max(0, int(90 * (au - .035) / wid)):int(90 * (au + .16) / wid)][:, on])
        o = (x > 0) & (x < size[0] - 1) & (y > 0) & (y < size[1] - 1)
        m[y[o].astype(int), x[o].astype(int)] = True
    return binary_dilation(m, iterations=2)


def pick(a, zones, f, plane):
    """chỉ giữ trong ô keep, bỏ ô cut. Trả thêm bản đồ mặt đặt. Mảng bọt nằm vắt qua ranh ô thì rách theo nhiễu, không đứt thành cạnh thẳng"""
    k, m, on = 1 / zones.get("scale", 1), np.zeros(a.shape, bool), {}
    for x0, y0, x1, y1, *p in zones.get("keep", {}).get(str(f), []):
        s = (slice(int(y0 * k), int(y1 * k)), slice(int(x0 * k), int(x1 * k)))
        m[s] = True
        on[p[0] if p else plane] = on.get(p[0] if p else plane, []) + [s]
    for x0, y0, x1, y1 in zones.get("cut", {}).get(str(f), []):
        m[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)] = False
    n = gaussian_filter(np.random.default_rng(f).random(a.shape).astype(np.float32) - .5, 3.2)          # đo từ mép của cả vùng gộp: hai ô kề nhau không để khe giữa
    m = np.clip((distance_transform_edt(m) - 2.5 - 2.5 * np.clip(n / (2.2 * n.std()), -1, 1)) / 2, 0, 1).astype(np.float32)      # mỗi chỗ lùi 0–5 điểm ảnh
    return a * m, on


def blobs(a, lo, on, f, least=20):
    g, n = label(binary_dilation(a > .4, iterations=3))
    out = []
    for k in range(1, n + 1):
        y, x = np.nonzero(g == k)
        s = (slice(y.min(), y.max() + 1), slice(x.min(), x.max() + 1))
        z = np.where(g[s] == k, a[s], 0)
        if (z > .4).sum() < least:
            continue
        c = np.array([(x.min() + x.max()) / 2, (y.min() + y.max()) / 2])
        where = next((p for p, q in on.items() for r in q if r[0].start <= c[1] < r[0].stop and r[1].start <= c[0] < r[1].stop), None)
        out.append(dict(f=f, o=np.array([x.min(), y.min()]), a=z, k=lo[s], n=int((z > .4).sum()), on=where))
    return out


def slide(p, q):
    """dời mảng p bao nhiêu thì trùng mảng q nhất: (điểm trùng 0..1, dời x, dời y)"""
    c = fftconvolve(q["a"], p["a"][::-1, ::-1])
    h, w = p["a"].shape
    dy, dx = np.mgrid[0:c.shape[0], 0:c.shape[1]]
    dx, dy = dx - w + 1 + q["o"][0] - p["o"][0], dy - h + 1 + q["o"][1] - p["o"][1]
    v = p.get("v", np.zeros(2))
    s = c / min((p["a"] ** 2).sum(), (q["a"] ** 2).sum()) - .008 * np.hypot(dx - v[0], dy - v[1])      # ưu tiên chỗ gần chỗ nó đang bay tới
    i = np.unravel_index(s.argmax(), s.shape)
    return float(s[i]), int(dx[i]), int(dy[i])


def merge(Q):
    if len(Q) == 1:
        return Q[0]
    o = np.min([q["o"] for q in Q], 0)
    e = np.max([q["o"] + q["a"].shape[::-1] for q in Q], 0)
    a, k = np.zeros((e - o)[::-1], np.float32), np.zeros((e - o)[::-1], np.float32)
    for q in Q:
        x, y = q["o"] - o
        h, w = q["a"].shape
        a[y:y + h, x:x + w] = np.maximum(a[y:y + h, x:x + w], q["a"])
        k[y:y + h, x:x + w] = np.maximum(k[y:y + h, x:x + w], q["k"])
    return dict(f=Q[0]["f"], o=o, a=a, k=k, n=sum(q["n"] for q in Q), on=Q[0]["on"])


def chains(R, spec, zones, eyes, log=print):
    done, live = [], []
    for f in sorted(int(k) for k in zones["keep"]):
        a, lo = white(R.im[f - 1], R.back(f))
        for x0, y0, x1, y1 in zones.get("lace", {}).get(str(f), []):                          # lưới bọt: sợi mảnh quanh ô màng xám. Chỉ giữ chỗ sáng hơn xung quanh, nếu không cả lưới thành một mảng đặc
            k = [slice(int(v / zones.get("scale", 1)), int(w / zones.get("scale", 1))) for v, w in ((y0, y1), (x0, x1))]
            q = np.asarray(R.im[f - 1], np.float32)[k[0], k[1]].min(-1)
            a[k[0], k[1]] = np.clip((lo[k[0], k[1]] - 135) / 60, 0, 1) * np.clip((gaussian_filter(q, .7) - gaussian_filter(q, 5) - 3) / 16, 0, 1)
        a[wet(spec, zones.get("skip", []), R.t[f - 1], eyes.at(R.t[f - 1]), R.size)] = 0
        a, on = pick(a, zones, f, zones.get("plane"))
        Q, want = blobs(a, lo, on, f), {}
        for i, q in enumerate(Q):
            c = q["o"] + np.array(q["a"].shape[::-1]) / 2
            for j, ch in enumerate(live):
                p = ch[-1]
                if p["f"] != f - 1 or np.hypot(*(p["o"] + np.array(p["a"].shape[::-1]) / 2 - c)) > 60 + .5 * (max(p["a"].shape) + max(q["a"].shape)):
                    continue
                if q["n"] > max(260, 2.6 * p["n"]) or max(q["a"].shape) > 45 + 1.7 * max(max(z["a"].shape) for z in ch):
                    continue                                                         # to vọt lên là đợt nước mới trùm qua mảng cũ, không phải mảng cũ lớn lên
                s, dx, dy = slide(p, q)
                if s > .34 and s * math.sqrt(p["n"]) > want.get(i, (0,))[0]:
                    want[i] = (s * math.sqrt(p["n"]), j, dx, dy)
        nxt = []
        for j, ch in enumerate(live):
            mine = [i for i in want if want[i][1] == j]
            if mine:
                q = merge([Q[i] for i in mine])
                _, dx, dy = slide(ch[-1], q)
                q["at"], q["v"] = ch[-1]["at"] + [dx, dy], np.clip([dx, dy], -30, 30) * .6
                ch.append(q), nxt.append(ch)
        for i, q in enumerate(Q):
            if i not in want and q["n"] >= 34:
                w = q["a"] / q["a"].sum()
                q["at"] = q["o"] + np.array([(w.sum(0) * np.arange(w.shape[1])).sum(), (w.sum(1) * np.arange(w.shape[0])).sum()])
                done.append([q]), nxt.append(done[-1])
        live = nxt
    log(f"{len(done)} mảng, {sum(len(c) for c in done)} lần thấy, {sum(len(c) > 1 for c in done)} mảng sống từ hai khung")
    return done


class Bare:
    """ref ở độ phân giải gốc của video. Tệp ảnh hay bị phóng to: một sợi bọt mảnh hơn một điểm ảnh gốc chỉ còn là vệt mờ rộng 3–5 điểm ảnh của tệp"""
    def __init__(self, R):
        big = [np.asarray(p, np.float32) for p in R.im]
        self.s = life.native(big)
        self.im = [life.shrink(a, self.s) if self.s > 1 else a for a in big]
        base = np.median(np.stack(self.im), 0)
        near = (lambda i: life.shrink(R.back(i + 1), self.s) if self.s > 1 else R.back(i + 1)) if R.view else (lambda i: base)      # máy quay đi thì nền của từng khung đã gỡ máy quay
        self.plate = [life.settle(near(i), a) for i, a in enumerate(self.im)]


DEBUG = None


def threads(c, k, seed):
    """nhiễu kéo dài theo chiều dài của mảng, trải đều 0–1 (ngưỡng 0,2 thì đúng 20% diện tích thành khe)"""
    h, w = c.shape
    y, x = np.nonzero(c > .25)
    d = np.array([1., 0.])
    if len(x) > 5:
        e, v = np.linalg.eigh(np.cov(np.stack([x, y])) + 1e-6 * np.eye(2))
        d = v[:, 1]
    rng = np.random.default_rng(seed)
    N = gaussian_filter(rng.random((256, 256)), 1., mode="wrap")
    M = gaussian_filter(rng.random((256, 256)), 1.4, mode="wrap")
    Y, X = np.mgrid[0:h * k, 0:w * k].astype(np.float32) / k
    bend = 1.6 * (map_coordinates(M, [Y * .35 % 256, X * .35 % 256], order=1, mode="wrap") - .5) / max(float(M.std()), 1e-6) * .5       # khe lượn, không thẳng như lược
    a, b = X * d[0] + Y * d[1], -X * d[1] + Y * d[0] + bend
    v = map_coordinates(N, [b * 1.6 + 40, a * .45 + 40], order=1, mode="wrap")
    return (np.argsort(np.argsort(v.ravel())) / v.size).reshape(v.shape).astype(np.float32)


def fine(ch, frames, B, seed, floor=None):
    """mảng ở các khung đã chọn: hình sắc giải ngược từ độ phủ, nối nhau bằng trường trôi để sợi giữ nguyên chỗ, không sôi"""
    k, s = 6, B.s
    lo = np.min([q["o"] - q["at"] for q in ch], 0) / s - 4
    hi = np.max([q["o"] + q["a"].shape[::-1] - q["at"] for q in ch], 0) / s + 4
    w, h = (int(math.ceil(v)) for v in hi - lo)
    C, tone, G0 = [], [], []
    top, peak = np.zeros(3), 0.
    for q in ch:                                                                      # màu bọt đọc tại chỗ: trên bụi cây là trắng, trên cát là trắng ngả tím
        y, x = np.nonzero(q["a"] > .8)
        if len(x):
            I = B.im[q["f"] - 1][np.clip(((y + q["o"][1]) / s).astype(int), 0, B.im[0].shape[0] - 1), np.clip(((x + q["o"][0]) / s).astype(int), 0, B.im[0].shape[1] - 1)]
            top, peak = np.maximum(top, np.percentile(I, 80, axis=0)), max(peak, float(np.percentile(I.min(-1), 96)))
    F = np.clip(top + 4, 214, 250)
    for q in frames:
        o = q["at"] / s + lo - (s - 1) / (2 * s)                                                          # góc ô, tính bằng điểm ảnh gốc, có phần lẻ
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        get = lambda A: np.stack([map_coordinates(A[..., j], [Y + o[1], X + o[0]], order=1, mode="nearest") for j in range(3)], -1)
        I, P = get(B.im[q["f"] - 1]), get(B.plate[q["f"] - 1])
        c = life.matte(I, P, F) if floor is None else np.clip((I.min(-1) - floor) / (.94 * F.min() - floor), 0, 1)       # nhân vật đứng đó suốt nên nền trung vị là chân và bóng: đo thẳng độ trắng
        big = np.pad(gaussian_filter((q["a"] > .3).astype(np.float32), 1.6 * s), 1)                           # chỉ phần thuộc mảng này, thở ra một điểm ảnh rưỡi
        near = map_coordinates(big, [(Y + o[1] + .5) * s - .5 - q["o"][1] + 1, (X + o[0] + .5) * s - .5 - q["o"][0] + 1], order=1)
        C.append(c * np.clip(near / .16, 0, 1))
        tone.append(I.min(-1))
        G0.append(np.minimum(P.min(-1), F.min() - 8))
    out, p0, grain = [], None, None
    for i, c in enumerate(C):
        G = None
        if i:
            G = life.flow(C[i - 1], c, start=life.nudge(C[i - 1], c, 6))
            p0 = life.warp(p0, np.stack([life.up(g, k) for g in G]) * k)
        u, p0, _, film = life.sharp(c, k, seed, p0, veil=.25)
        full = gaussian_filter((u * life.up(film, k)).reshape(h, k, w, k).mean((1, 3)), .6)                # hình vừa giải, nếu đặc kín, thì ở cỡ gốc phủ tới đâu
        lin, b, w_ = lambda v: (np.clip(v, 0, 255) / 255) ** 2.2, G0[i], max(float(F.min()), peak)       # mốc đặc là chỗ trắng nhất của mảng: lấy mốc thấp thì cả lòng bị kéo về trắng, mất gân
        seen = np.clip((tone[i] - b) / np.maximum(w_ - b, 8), 0, 1.05)
        g = gaussian_filter(seen * full, .7) / (gaussian_filter(full * full, .7) + 1e-2)                  # sáng thật chia cho sáng đáng có. Cân theo lõi: chia ngay ở mép thì mép luôn ra đặc, lõi ra trong, ngược với ref
        core = full > .6
        g = np.clip(g / max(float(np.percentile(g[core], 92)) if core.sum() > 5 else 1., .5), .2, 1)
        # thiếu sáng ở lòng mảng thì ref có khe hở nhỏ hơn một điểm ảnh: khoét đúng bằng ấy diện tích thành khe chạy dọc mảng, nên lại gần vẫn là nhiều tia mảnh chứ không phải tấm mờ
        if grain is None:
            grain = threads(c, k, seed + 90)
        elif G is not None:
            grain = life.warp(grain, np.stack([life.up(v, k) for v in G]) * k)                   # khe trôi cùng mảng, không sôi
        deep = np.clip((distance_transform_edt(p0 > 0) / k - .4) / .7, 0, 1)                         # chừa mép: khe chỉ mở trong lòng, thỉnh thoảng ăn ra mép
        miss = np.clip(life.up(1 - g, k) * 1.05 + .11, 0, .62) * (.25 + .75 * deep) * (life.up(film, k) > .8)
        L, m = life.up(tone[i], k), (p0 > 0).astype(np.float32)
        W = gaussian_filter(m, 1.5 * k) + 1e-3
        mid = gaussian_filter(L * m, 1.5 * k) / W
        rib = np.tanh(1.2 * (L - mid) / (np.sqrt(np.maximum(gaussian_filter((L - mid) ** 2 * m, 2 * k) / (gaussian_filter(m, 2 * k) + 1e-3), 0)) + 5))      # 1 ở gân sáng của ref, -1 ở chỗ trũng: khe mở đúng chỗ trũng
        cutp = np.clip((grain + .12 * rib * deep - miss) * 6, -1.2, 1.2)
        out.append(dict(p=np.minimum(p0 + .08, np.where(miss > .02, cutp, 1.2)), film=film, tone=tone[i], flow=G, c=c, dense=1 - .3 * (1 - g)))
        if DEBUG is not None:
            DEBUG.append((c, full, g, u))
    return out, lo, k


def film(ch, steps, cell, B, seed=1, floor=None):
    """flipbook của một mảng, mỗi khung ref một bước. Kênh A: khoảng cách tới mép. R: tông và độ đặc của màng. G, B: chỗ này sẽ trôi đi đâu ở bước sau (phần của ô)"""
    w, h = cell
    P = []
    for q in ch:
        y, x = np.nonzero(q["a"] > .4)
        P.append(np.stack([x + q["o"][0] - q["at"][0], y + q["o"][1] - q["at"][1]], 1))
    P = np.concatenate(P).astype(float)
    e, v = np.linalg.eigh(np.cov((P - P.mean(0)).T) + 1e-6 * np.eye(2))
    d = v[:, 1] * (-1 if v[1, 1] > 0 else 1)                                          # hướng dài, chỉ lên trên ảnh
    n = np.array([-d[1], d[0]])                                                      # hướng ngang của ô
    s = np.stack([P @ d, P @ n], 1)
    c = (s.min(0) + s.max(0)) / 2
    mid = d * c[0] + n * c[1]
    size = max(np.ptp(s[:, 0]), np.ptp(s[:, 1]) * h / w) * 1.12 + 5 * B.s
    keep = list(ch)
    while len(keep) > steps - 3:                                                     # sống lâu hơn số bước: bỏ khung nào đổi ít nhất so với hai bên
        j = min(range(1, len(keep) - 1), key=lambda j: abs(math.log(keep[j + 1]["n"] / keep[j - 1]["n"])) + .4 * (keep[j + 1]["f"] - keep[j - 1]["f"]))
        keep.pop(j)
    F, lo, k = fine(ch, keep, B, seed, floor)
    f0, f1 = ch[0]["f"], ch[-1]["f"]
    T = [f0 - .8, *(q["f"] for q in keep), f1 + .5, f1 + 1.]
    z = 3
    Y, X = np.mgrid[0:h * z, 0:w * z].astype(np.float32)
    a, b = .5 - (Y + .5) / (h * z), (X + .5 - w * z / 2) / (h * z)
    x, y = (mid[0] + (d[0] * a + n[0] * b) * size) / B.s - lo[0], (mid[1] + (d[1] * a + n[1] * b) * size) / B.s - lo[1]       # ô -> điểm ảnh gốc trong khung cắt
    cut = lambda q: q.reshape(h, z, w, z).mean((1, 3))
    at = lambda q, j=1, far="nearest": map_coordinates(q, [(y + .5) * j - .5, (x + .5) * j - .5], order=1, mode=far, cval=-1.)
    rub = life.solid(X.shape, seed + 40, size and 1.1 * z * h * B.s / size)           # nhiễu gân khoét lúc hiện và lúc tan
    edge = np.minimum(np.minimum(X, w * z - 1 - X), np.minimum(Y, h * z - 1 - Y)) / (h * z) - .008

    def sdf(p):
        m = (p > 0) & (edge > 0)
        return np.clip(cut((np.where(m, distance_transform_edt(m), -distance_transform_edt(~m)) / (h * z)).astype(np.float32)), -REACH, REACH) if m.any() else np.full((h, w), -REACH, np.float32)

    def drift(G):
        """trường trôi (điểm ảnh gốc) -> phần của ô: ngang, dọc lên"""
        gx, gy = at(G[0]) * B.s, at(G[1]) * B.s
        return cut(gx * n[0] + gy * n[1]) / (size * w / h), cut(gx * d[0] + gy * d[1]) / size

    none = np.zeros((h, w), np.float32)
    p = [at(q["p"], k, "constant") for q in F]
    def grey(q):
        """tông xám mà shader đổi lại thành độ đặc (body[1] = 0.3) và màu: chỗ đặc trắng, màng trong ngả lam. Độ đặc là phần ánh sáng thật sự có chia cho phần đáng có nếu hình đặc kín"""
        t = np.clip((cut(at(gaussian_filter(q["tone"], .5))) - 205) / 35, 0, 1)                 # trắng tới đâu là đọc thẳng: bọt trên cát trắng hơn bọt trên bụi cây
        v = np.clip((cut(at(q["film"])) * cut(at(q["dense"])) - .3) / .7, 0, 1)
        return .33 + .5 * (.5 - np.sin(np.arcsin(1 - 2 * v) / 3)) + .17 * t * np.clip((v - .7) / .25, 0, 1)

    R = [grey(q) for q in F]
    out = [(sdf(p[0] - .25 - .75 * rub), R[0], (none, cut(a) * .12 + .03))]                # vừa bật: chỉ những sợi dày đã có mặt, còn đang vươn ra khỏi gốc
    for i in range(len(F)):
        G = F[i + 1]["flow"] if i + 1 < len(F) else None
        g = drift(G) if G is not None else tuple(q * .5 for q in out[-1][2]) if i else (none, none)
        out.append((sdf(p[i]), R[i], g))
    out.append((sdf(p[-1] - .12 - .8 * rub), R[-1], tuple(q * .6 for q in out[-1][2])))    # tan: thủng theo gân nhiễu, cổ hẹp đứt trước
    out.append((np.full((h, w), -REACH, np.float32), R[-1], (none, none)))
    ta, tb = T[0], T[-1]
    out += [out[-1]] * (steps - len(out))
    return out, d, size, mid, (ta, tb), [[round((t - ta) / (tb - ta), 4), i] for i, t in enumerate(T)]


_B = None


def _open(B):
    global _B
    _B = B


def _film(q):
    return film(*q[:3], _B, *q[3:])


def seat(px, plane, cam, F, size, push, low=None):
    """điểm ảnh -> điểm 3D trên mặt đặt, kéo gần hay đẩy xa thêm push. low: điểm thấp nhất của mảng trên ảnh, để cả mảng đứng trước mặt đất chứ không chìm xuống"""
    c, f, r, u = cam
    d = f * F + r * (px[0] - size[0] / 2) - u * (px[1] - size[1] / 2)
    n = np.array(plane["axis"], float)
    k = ((np.array(plane["at"], float) - c) @ n) / (d @ n)
    L = np.linalg.norm(d)
    if not 1.2 < k * L < plane.get("far", 6.4):
        k = plane.get("else", 5.2) / L
    k *= 1 + push
    if low is not None:
        g = f * F + r * (low[0] - size[0] / 2) - u * (low[1] - size[1] / 2)
        if g[1] < 0:
            k = min(k, .985 * (.02 - c[1]) / g[1])
    return c + d * k, k                                       # điểm, mét trên một điểm ảnh


def take(R, spec, zones, eyes, out, log=print):
    rng, steps, C = np.random.default_rng(zones.get("seed", 3)), zones.get("steps", 8), chains(R, spec, zones, eyes, log)
    B = Bare(R)
    if B.s > 1:
        log(f"ảnh ref bị phóng to {B.s:g} lần: hình lấy ở độ phân giải gốc {B.im[0].shape[1]}×{B.im[0].shape[0]} rồi giải ngược ra nét mảnh")
    fps = (len(R.t) - 1) / (R.t[-1] - R.t[0])
    r4 = lambda v: round(float(v), 4)
    S = [dict(q, cells=[], pts=[]) for q in zones["sheets"]]
    span = lambda ch: max(max(q["a"].shape) for q in ch)
    C = sorted(C, key=lambda c: (c[0]["f"], c[0]["at"][0]))
    into = [next(q for q in S if span(ch) <= q["upto"]) for ch in C]
    with ProcessPoolExecutor(min(6, max(1, (os.cpu_count() or 2) // 2)), initializer=_open, initargs=(B,)) as pool:
        reels = list(pool.map(_film, [(ch, steps, sh["cell"], i + 1, zones["planes"][ch[0]["on"] or zones.get("plane")].get("white")) for i, (ch, sh) in enumerate(zip(C, into))], chunksize=4))
    for ch, sh, (E, d, size, mid, (ta, tb), reel) in zip(C, into, reels):
        name = ch[0]["on"] or zones.get("plane")
        pl = zones["planes"][name]
        eye = eyes.at(R.t[ch[0]["f"] - 1])
        cam, F = (eye.p, eye.f, eye.r, eye.u), eye.F
        push = rng.uniform(*pl["deep"]) if "deep" in pl else rng.uniform(-1, 1) * zones.get("deep", .2)
        fs, at = np.array([q["f"] for q in ch], float), np.array([q["at"] + mid for q in ch])
        v0 = (at[1] - at[0]) if len(at) > 1 else d * 5 * (1 if d[1] < 0 else -1)
        v1 = (at[-1] - at[-2]) if len(at) > 1 else np.array([0, 4.])
        fs, at = np.r_[ta, fs, tb], np.vstack([at[0] - v0 * .8 * 1.2, at, at[-1] + v1 * .7 * (tb - fs[-1])])
        foot = np.array([at[1][0], max(at[1][1], *(q["o"][1] + q["a"].shape[0] for q in ch))])        # mép dưới thấp nhất trong cả đời mảng
        if pl.get("stand"):                                                             # đứng ngay trên chỗ mép dưới chạm sàn: che được vật ở sau nó
            G, mp = seat(foot, pl, cam, F, R.size, 0)
            G, mp = seat(at[1], {"at": G, "axis": eye.f, "far": 99}, cam, F, R.size, push)
        else:
            G, mp = seat(at[1], pl, cam, F, R.size, push, foot)
        w3 = N(eye.r * d[0] - eye.u * d[1])                                             # hướng dài trong 3D: thêm phần chúc vào, chúc ra để xoay camera không thành cả đàn song song
        up = N(w3 + (eye.f * rng.uniform(-.55, .55) if not pl.get("stand") else eye.f * -.25 * w3[1]))
        cos = max(.45, float(np.linalg.norm(up - eye.f * (up @ eye.f))))
        drift = rng.uniform(-.5, .5) * np.hypot(*(at[-1] - at[1])) * mp / max(tb - ta, 1)  # bay cả theo chiều sâu, cùng cỡ với đường bay trên ảnh
        T = []
        for f, p in zip(fs, at):
            e = eyes.at(R.t[0] + (f - 1) / fps)                                              # máy quay của đúng khung đó: máy lao vào thì mảng đứng yên không bị tính thành bay ra
            r = e.f * F + e.r * (p[0] - R.size[0] / 2) - e.u * (p[1] - R.size[1] / 2)
            T.append([r4((f - ta) / fps), [r4(z) for z in e.p + r * (((G - e.p) @ e.f + drift * (f - fs[1])) / F)]])
        sh["pts"].append({"track": T, "up": [r4(z) for z in up], "delay": r4(R.t[0] + (ta - 1) / fps), "life": r4((tb - ta) / fps), "film": reel, "len": r4(size * mp / cos), "wid": r4(size * mp * sh["cell"][0] / sh["cell"][1]), "frame": len(sh["cells"]) // steps, "seed": r4(rng.uniform()), "on": name, "from": ch[0]["f"]})
        sh["cells"] += E
    for sh in S:
        w, h = sh["cell"]
        n = len(sh["cells"])
        if not n:
            continue
        cols = max(1, min(n, 3840 // w, math.ceil(math.sqrt(n * h / w) / steps) * steps))
        rows = math.ceil(n / cols)
        I = np.zeros((rows * h, cols * w, 4), np.uint8)
        b8 = lambda v: np.uint8(np.clip(v, 0, 1) * 255 + .5)
        for i, (e, k, (gu, gv)) in enumerate(sh["cells"]):
            y, x = i // cols * h, i % cols * w
            I[y:y + h, x:x + w] = np.dstack([b8(k), b8(.5 + .5 * gu / FLOW), b8(.5 + .5 * gv / FLOW), np.maximum(1, b8(.5 + .5 * e / REACH))])
        Path(out).mkdir(parents=True, exist_ok=True)
        Image.fromarray(I, "RGBA").save(Path(out) / f"{sh['id']}.png", optimize=True)
        gone = all(not (np.asarray(sh["cells"][p["frame"] * steps + round(p["film"][-1][1])][0]) > 0).any() for p in sh["pts"])   # bước cuối của mọi mảng thật sự trống: lúc hạt chết không còn gì để bật tắt
        (Path(out) / f"{sh['id']}.json").write_text(json.dumps({"frame": {"grid": [cols, rows], "frames": n, "run": steps, "blend": True, "curve": "linear", **({"empty": True} if gone else {})}, "reach": REACH, "flow": FLOW, "points": sh["pts"]}), encoding="utf-8")
        note(out, [dict(id=sh["id"], file=f"{sh['id']}.png", grid=f"{cols}x{rows}", frames=n, slots="main", wrap="Clamp", why=f"{n // steps} mảng bọt kéo từ ref, mỗi mảng {steps} bước theo giờ thật: A khoảng cách tới mép, R tông, G B hướng trôi tới bước sau")])
        log(f"{sh['id']}: {n // steps} mảng × {steps} bước, ảnh {I.shape[1]}×{I.shape[0]}, grid [{cols}, {rows}]")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("mark", "take", "like")), ap.add_argument("src"), ap.add_argument("rest", nargs="+"), ap.add_argument("--at"), ap.add_argument("--zones")
    a = ap.parse_args()
    spec = json.loads(Path(a.src).read_text(encoding="utf-8"))
    R = Ref(spec, a.rest[1] if a.cmd == "like" else a.rest[0])
    eyes = Eyes(spec, R.size)
    zf = a.zones if a.cmd == "mark" else a.rest[-1] if a.cmd == "like" else a.rest[1]
    zones = json.loads(Path(zf).read_text(encoding="utf-8")) if zf else {}
    if a.cmd == "take":
        return take(R, spec, zones, eyes, a.rest[2])
    at = [int(v) for v in a.at.split(",")] if a.at else [int(k) for k in zones.get("keep", {})] or range(1, len(R.im) + 1)
    if a.cmd == "mark":
        C = []
        for f in at:
            z, lo = white(R.im[f - 1], R.back(f))
            z[wet(spec, zones.get("skip", []), R.t[f - 1], eyes.at(R.t[f - 1]), R.size)] = 0
            z, on = pick(z, zones, f, None) if zones.get("keep") else (z, {})
            V = Image.fromarray(np.uint8(np.asarray(R.im[f - 1]) * .5))
            g = ImageDraw.Draw(V)
            for i, q in enumerate(blobs(z, lo, on, f)):
                (x, y), (h, w) = q["o"], q["a"].shape
                V.paste(Image.new("RGB", (w, h), tuple(int(v) for v in np.random.default_rng(i).integers(110, 256, 3))), (int(x), int(y)), Image.fromarray(np.uint8(q["a"] * 255)))
                g.rectangle([x - 1, y - 1, x + w, y + h], outline=(255, 210, 0))
            g.text((6, 6), f"anh {f}", fill=(255, 255, 255))
            C.append(V.resize((V.width * 3 // 4, V.height * 3 // 4)))
        w, h = C[0].size
        O = Image.new("RGB", (2 * w, h * math.ceil(len(C) / 2)))
        for i, c in enumerate(C):
            O.paste(c, (i % 2 * w, i // 2 * h))
        O.save(a.rest[-1])
        return print(a.rest[-1], O.size, "toạ độ trong tờ này là scale 0.75, trừ gốc của ô")
    br = Built(a.rest[0], R.size)
    try:
        N_ = Bare(R)
        s, T = N_.s, []
        low = lambda a: life.shrink(np.asarray(a, np.float32), s) if s > 1 else np.asarray(a, np.float32)
        F = np.array([244, 248, 250], np.float32)
        print(f"So ở độ phân giải gốc của ref ({N_.im[0].shape[1]}×{N_.im[0].shape[0]}), bằng độ phủ. Bề dày: 2 × diện tích / chiều dài mép, tính bằng điểm ảnh gốc")
        print("khung   độ phủ ref / dựng (px)   dựng/ref   trùng %   bề dày ref / dựng")
        for f in at:
            C, big, bare = [], (np.asarray(R.im[f - 1], np.float32), np.asarray(br.im(R.t[f - 1]), np.float32)), np.asarray(br.im(R.t[f - 1], False), np.float32)
            plate = low(bare)
            for im, base, I, P in ((big[0], R.back(f), N_.im[f - 1], N_.plate[f - 1]), (big[1], bare, low(big[1]), plate)):
                z, _ = white(im, base)
                z[wet(spec, zones.get("skip", []), R.t[f - 1], eyes.at(R.t[f - 1]), R.size)] = 0
                z = pick(z, zones, f, None)[0]
                C.append(life.matte(I, P, F) * np.clip(low(gaussian_filter((z > .3).astype(np.float32), 1.2 * s)) / .16, 0, 1))
            edge = lambda c: np.hypot(*np.gradient(gaussian_filter(c, .4))).sum()
            soft = lambda c: gaussian_filter(c, .9)
            x, y = C[0].sum(), C[1].sum()
            T.append((x, y, np.minimum(soft(C[0]), soft(C[1])).sum(), edge(C[0]), edge(C[1])))
            print(f"{f:4d}     {x:6.0f} / {y:6.0f}          {y / max(x, 1):5.2f}      {100 * T[-1][2] / max(x, 1):4.0f}      {2 * x / max(T[-1][3], 1e-3):.2f} / {2 * y / max(T[-1][4], 1e-3):.2f}")
        T = np.sum(T, 0)
        k, h, tr, tb = T[1] / max(T[0], 1), T[2] / max(T[0], 1), 2 * T[0] / max(T[3], 1e-3), 2 * T[1] / max(T[4], 1e-3)
        bad = [q for q, v in (("sai cỡ", not .7 < k < 1.3), ("sai chỗ hoặc sai hình", h < .55), ("béo hơn ref", tb > 1.2 * tr), ("vụn hơn ref", tb < .75 * tr)) if v]
        print(f"cả đoạn: dựng/ref {k:.2f}, trùng {100 * h:.0f}%, bề dày {tr:.2f} / {tb:.2f}" + ("   XEM LẠI: " + ", ".join(bad) if bad else ""))
    finally:
        br.b.close()


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
