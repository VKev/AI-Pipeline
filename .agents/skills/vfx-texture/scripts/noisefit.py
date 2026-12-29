"""Hình của một part đổi mỗi khung là do đâu: hình vẽ sẵn, hình vẽ bị tan, hay nhiễu trôi qua một mask? Nếu là nhiễu thì nhiễu nào, cỡ nào, trôi hướng nào, nhanh bao nhiêu.

  python noisefit.py read warp.json RA_DIR [ID …]          đo và kết luận: duỗi part qua các khung liền nhau, RA_DIR/ID-khung.png là băng hình đã duỗi
  python noisefit.py fit  warp.json RA_DIR [ID …]          với part do nhiễu: tìm mask, ô nhiễu, cỡ, hướng trôi, tốc độ; RA_DIR/ID-so.png xếp ref trên, nhiễu dựng lại dưới, cùng giây
  python noisefit.py test                                  tự kiểm: dựng chuỗi giả biết trước đáp án rồi đo lại

Luật cắt dùng chung cho mọi part loại nhiễu, cũng là luật của params.noise trong runtime:
  có hình ở chỗ  nhiễu(uv, giây) > 1 − mask(uv) × level(tuổi)          ô nhiễu trải đều 0..1
nên mask chính là xác suất có hình ở mỗi điểm = trung bình độ phủ qua nhiều khung. Đo được thẳng từ video, không phải vẽ.

Trong warp.json (xem warp.py), thêm:
  "live": [{"id": "ORB4", "as": "ring", "by": "g", "key": [.42,.54], "cell": [512,96],
            "runs": [{"frames": [138,157], "center": [950,308], "r": [36,68]}, …]}]
Mỗi run là một lần hình sống, camera và vật trong hệ của nó coi như đứng yên. Khung phải liền nhau: ảnh thưa hơn 1/12 giây thì không phân biệt được nhiễu với hình mới.
  as ring    center, r [trong, ngoài], axes: u quanh vòng (tự ghép liền), v từ trong ra ngoài. Hình tỏa tâm (cánh lửa, gai, sao) cũng dùng ring với r trong nhỏ
  as strip   head, tail là {"khung": [x,y], …}, width px, len px (đuôi dài cố định tính từ đầu): u từ đuôi tới đầu. Dải đứng yên thì path + width
             comb px của ô (dải): bỏ mọi thứ ngắn hơn chừng này theo u, tức cục và hạt đè lên luồng; thớ dài ở lại
  as cut     center (hoặc {"khung": [x,y]}), size [rộng, cao] px, angle, grow {"khung": lần} khi hình phồng lên
"""
import argparse, json, sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(ROOT / "vfx-creator" / "scripts")); sys.path.insert(0, str(ROOT / "vfx-parts" / "scripts"))
from warp import CHANNEL, Source, S, lay, level, stop

NOISE = {"smoke": .16, "ink": .30, "fire": .10, "ridge": .08, "wisp": 0, "bubble": 0, "crack": 0, "blotch": 0, "streak": .03}
SAY = {"drawn": "HÌNH VẼ: nắn một ô bằng warp.py", "erode": "HÌNH VẼ RỒI TAN: nắn một ô, cộng ô tan", "pan": "NHIỄU TRÔI một tầng: mask đứng yên, vân trượt",
       "noise": "NHIỄU trong mask: hình mới liên tục, không vẽ, không chép khung"}


def at(track, f):
    """giá trị ở một khung: hằng số, hoặc nội suy giữa các khung đã ghi"""
    if not isinstance(track, dict): return np.float32(track)
    k = sorted(track, key=float); return np.array([np.interp(f, [float(x) for x in k], [np.ravel(track[x])[i] for x in k]) for i in range(np.size(track[k[0]]))], np.float32)


def stretch(L, run, f):
    """một khung của một run → toạ độ px gốc của từng điểm trong ô đã duỗi"""
    c = {**{k: v for k, v in L.items() if k not in ("id", "runs", "cell", "part", "note")}, **run}; W, H = L["cell"]
    if c.get("as") == "strip" and c.get("head") is not None:
        h, t = at(c["head"], f), at(c["tail"], f); d = (h - t) / max(1e-3, np.hypot(*(h - t))); ln = c.get("len") or float(np.hypot(*(h - t))); q = {"as": "strip", "path": [list(h - d * ln), list(h)], "width": c["width"]}
    elif c.get("as") == "ring": q = {"as": "ring", "center": list(at(c["center"], f)), "r": list(at(c["r"], f)), "axes": c.get("axes"), "from": c.get("from", 0) + float(c.get("turn", 0)) * (f - run["frames"][0])}
    elif c.get("as") == "cut":
        w, h = np.float32(c["size"]) * float(at(c.get("grow", 1.), f).ravel()[0]); a = np.radians(c.get("angle", 0)); x, y = at(c["center"], f); e = np.float32([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        q = {"as": "quad", "quad": [list(np.float32([x, y]) + np.float32([i * w / 2, j * h / 2]) @ e) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]}
    else: q = c
    return tuple(np.float32(z) for z in lay(q, None, None, (W, H), {})[:2])


def ring(src, L, run, fr):
    """vòng tự bám: mỗi khung một tâm, một bán kính, khớp vào chỗ có hình, bỏ hạt lạc; rồi lọc trung vị qua các khung"""
    ch, c0, r = CHANNEL[L.get("by", "g")], np.float32(run["center"]), run["r"]; got = []; lo = (L.get("key") or [.4, .5])[0]
    for f in fr:
        im = ch(src.get(f)); c, R = c0.copy(), (r[0] + r[1]) / 2; ys, xs = np.nonzero(im > lo)
        for wide in (1, .75, .55, .45):
            d = np.hypot(xs - c[0], ys - c[1]); k = np.abs(d - R) < (r[1] - r[0]) / 2 * wide + 2
            if k.sum() < 30: break
            x, y = xs[k], ys[k]; ang = np.floor((np.arctan2(y - c[1], x - c[0]) + np.pi) / (2 * np.pi) * 24).astype(int) % 24; w = 1 / np.maximum(np.bincount(ang, minlength=24)[ang], 8)      # mỗi cung góp như nhau, cung dày không kéo lệch tâm
            A = np.stack([2 * x, 2 * y, np.ones(len(x))], 1) * np.sqrt(w)[:, None]; q = np.linalg.lstsq(A, (x ** 2 + y ** 2) * np.sqrt(w), rcond=None)[0]; n, m = np.float32(q[:2]), float(np.sqrt(max(1, q[2] + q[0] ** 2 + q[1] ** 2)))
            if np.hypot(*(n - c0)) > r[1] * .5 or not r[0] * .8 < m < r[1] * 1.1: break
            c, R = n, m
        got.append([c[0], c[1], R])
    g = np.array(got); return np.stack([np.median(g[max(0, i - 1):i + 2], 0) for i in range(len(g))])


def stack(src, L):
    """mỗi run → (khung, độ phủ [n,H,W], độ xám của kênh [n,H,W])"""
    out = []; raw = []
    for n, run in enumerate(L["runs"]):
        a, b = run["frames"]; fr = list(range(a, b + 1, run.get("step", 1))); F = []
        if L.get("track") == "circle":
            g = ring(src, L, run, fr); q = (run["r"][1] - run["r"][0]) / (run["r"][1] + run["r"][0]); run = {**run, "center": {str(f): list(v[:2]) for f, v in zip(fr, g)}, "r": {str(f): [v[2] * (1 - q), v[2] * (1 + q)] for f, v in zip(fr, g)}}
            print(f"  {L['id']} run {n}: tâm {g[0, :2].round()} → {g[-1, :2].round()}, bán kính {g[0, 2]:.0f} → {g[-1, 2]:.0f} px")
        for f in fr: X, Y = stretch(L, run, f); F.append(cv2.remap(src.get(f), X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
        raw.append((fr, np.stack(F)))
    ch = CHANNEL[L.get("by", "g")]; all_ = np.concatenate([ch(q) for _, q in raw]); key = L.get("key")
    if not key: big = all_.reshape(-1, all_.shape[-1]); key = level(np.float32(big), np.ones(big.shape, bool))
    small = L.get("crumb", .0015) * L["cell"][0] * L["cell"][1]                          # tàn lửa, hạt lạc bay ngang: bỏ, không để nó làm nhiễu trông vụn hơn thật
    for fr, q in raw:
        g = np.float32(ch(q)); A = S(g, *key)
        for a in A:
            n, lab, stat, _ = cv2.connectedComponentsWithStats(np.uint8(a > .3)); bad = np.nonzero(stat[:, 4] < small)[0]
            if len(bad): a[cv2.dilate(np.uint8(np.isin(lab, bad)), np.ones((3, 3), np.uint8)) > 0] = 0
        if L.get("comb"): A = np.stack([cv2.morphologyEx(np.float32(a), cv2.MORPH_OPEN, np.ones((1, int(L["comb"])), np.float32)) for a in A])      # cục, hạt đè lên luồng thì ngắn, thớ thì dài: bỏ mọi thứ ngắn hơn comb
        out.append((fr, A, g))
    return out, [round(float(k), 3) for k in key]


def around(M, loop):
    """phần nền của mask: mờ hẳn đi để còn lại chỗ hay có hình, không còn hình nào"""
    h, w = M.shape; s = max(h, 24) / 7, w / 7
    if loop: return np.repeat(cv2.GaussianBlur(np.repeat(M.mean(1, keepdims=True), 3, 1).astype(np.float32), (0, 0), sigmaX=.3, sigmaY=max(1., h / 40))[:, :1], w, 1)
    return cv2.GaussianBlur(np.float32(M), (0, 0), sigmaX=s[1], sigmaY=s[0])


def follow(P, Q, M, loop, reach):
    """độ giống của hai khung khi được phép trượt: (tương quan ở chỗ khớp nhất, du, dv theo ô, tương quan khi không trượt)"""
    s = np.sqrt(np.maximum(M * (1 - M), .02)); on = (M > .04) & (M < .985); a, b = (P - M) / s * on, (Q - M) / s * on; h, w = a.shape; hh, ww = h * 2, w if loop else w * 2
    A, B = np.fft.rfft2(a, (hh, ww)), np.fft.rfft2(b, (hh, ww)); c = np.fft.irfft2(np.conj(A) * B, (hh, ww)); n = np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6; c = np.fft.fftshift(c / n)
    cy, cx = hh // 2, ww // 2; ry, rx = max(1, int(h * reach[1])), max(1, int(w * reach[0])); z = c[cy - ry:cy + ry + 1, max(0, cx - rx):cx + rx + 1]; y, x = np.unravel_index(int(z.argmax()), z.shape); return float(z.max()), (x - min(rx, cx)) / w, (y - ry) / h, float(c[cy, cx])


def shape(A, M):
    """dáng của mảng hình, không phụ thuộc chỗ đứng: bề rộng nét theo u, v; chu vi trên diện tích; số mảnh, số lỗ, bề dày; tính theo phần của ô"""
    h, w = A.shape; B = np.uint8(A > .5); area = max(1., B.sum()); s = np.sqrt(np.maximum(M * (1 - M), .02)); z = np.float32((A - M) / s)
    def half(ax):
        v = np.fft.irfft((np.abs(np.fft.rfft(z, axis=ax)) ** 2).mean(1 - ax)); v = v / (v[0] + 1e-9); k = np.nonzero(v[: len(v) // 2] < .5)[0]; return (k[0] if len(k) else len(v) // 2) / z.shape[ax]
    e = np.abs(np.diff(B, axis=0)).sum() + np.abs(np.diff(B, axis=1)).sum(); n1, _, s1, _ = cv2.connectedComponentsWithStats(B); n0, _, s0, _ = cv2.connectedComponentsWithStats(1 - B); d = cv2.distanceTransform(B, cv2.DIST_L2, 3)
    gx, gy = np.diff(np.float32(A), axis=1)[:-1], np.diff(np.float32(A), axis=0)[:, :-1]; J = np.array([(gx * gx).sum(), (gy * gy).sum(), (gx * gy).sum()]); tilt = 2 * J[2] / (J[0] + J[1] + 1e-6)
    big = (s1[1:, 4] > area * .004).sum(); gap = (s0[1:, 4] > area * .003).sum()
    return np.array([np.log(half(1) + .004), np.log(half(0) + .01), np.log(e / area), np.log1p(big), np.log1p(gap), np.log(d[B > 0].mean() / h + 1e-3) if B.any() else -6, tilt, (J[0] - J[1]) / (J[0] + J[1] + 1e-6), np.log(np.quantile(d[B > 0], .95) / d[B > 0].mean()) if B.any() else 0])      # cuối: cục to lẫn sợi mảnh hay dày đều


WEIGHT = np.array([1.2, 1., 1.2, .8, .7, 1.2, .6, 1., 1.]); SPREAD = np.array([.25, .25, .2, .4, .5, .2, .15, .15, .15])


def inside(a, b, loop):
    """khung có hình nhỏ hơn nằm trong khung kia bao nhiêu, trừ phần trùng do may: 1 là nằm trọn, 0 là như hai hình không liên quan"""
    if a.sum() < b.sum(): a, b = b, a
    luck = float((around(a, loop) * b).sum() / max(1, b.sum())); return float((np.minimum(a, b).sum() / max(1, b.sum()) - luck) / max(.05, 1 - luck))


def drift(st, base):
    """vòng: một tốc độ quay chung khớp cả ba độ lệch khung. Lấy từng cặp rồi trung bình thì hình lát lặp làm nhảy sang bản sao bên cạnh và ra ngược chiều. Trả (phần vòng mỗi khung, độ giống ở từng độ lệch)"""
    s = np.sqrt(np.maximum(base * (1 - base), .02)); C = {}
    for lag in (1, 2, 3):
        v = []
        for _, A, _ in st:
            for i in range(len(A) - lag):
                a, b = (A[i] - base) / s, (A[i + lag] - base) / s; n = np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6; v.append(np.fft.irfft((np.conj(np.fft.rfft(a, axis=1)) * np.fft.rfft(b, axis=1)).sum(0), n=a.shape[1]) / n)
        if v: C[lag] = np.mean(v, 0)
    if not C: return 0., {}
    W = base.shape[1]; at_ = lambda c, x: float(np.interp((x * W) % W, np.arange(W + 1), np.r_[c, c[0]])); V = np.linspace(-.12, .12, 481); score = [sum(at_(c, v * k) for k, c in C.items()) for v in V]; v = float(V[int(np.argmax(score))]); return v, {k: at_(c, v * k) for k, c in C.items()}


def judge(st, loop, fps):
    """đo mọi run rồi kết luận một trong bốn loại"""
    M = np.concatenate([a for _, a, _ in st]).mean(0); base = around(M, loop); rows = {}; ok = lambda x: x.mean() > .004
    for lag in (1, 2, 3, 4, 6, 8):
        v = [(*follow(a[i], a[i + lag], base, loop, (min(.5, .1 * lag + .03), min(.6, .12 * lag + .04))), inside(a[i], a[i + lag], loop)) for fr, a, _ in st for i in range(len(a) - lag) if ok(a[i]) and ok(a[i + lag])]
        if v: rows[lag] = np.median(np.array(v), 0)
    if not rows: return {"kind": None, "why": "không có hai khung liền nhau"}, M, base
    same = {"age": [], "clock": []}                                                     # hai lần sống: giống nhau ở cùng tuổi, hay ở cùng giờ của video
    for n, (fp, p, _) in enumerate(st):
        for fq, q, _ in st[n + 1:]:
            same["age"] += [follow(p[i], q[i], base, loop, (.5 if loop else .1, .12))[0] for i in range(1, min(len(p), len(q)), 2) if ok(p[i]) and ok(q[i])]
            same["clock"] += [follow(p[fp.index(f)], q[fq.index(f)], base, loop, (.5 if loop else .1, .12))[0] for f in fp[::2] if f in fq and ok(p[fp.index(f)]) and ok(q[fq.index(f)])]
    twin = {k: round(float(np.median(v)), 2) for k, v in same.items() if len(v) > 1}
    ar = [a.reshape(len(a), -1).mean(1) for _, a, _ in st]; fall = float(np.median([x[-1] / max(x.max(), 1e-6) for x in ar])); dt = (st[0][0][1] - st[0][0][0] if len(st[0][0]) > 1 else 1) / fps
    l3 = max(k for k in rows if k <= 3); c3 = rows[l3][0]; pan = np.array([[r[1], r[2]] for k, r in rows.items() if k <= 3]); lags = np.array([k for k in rows if k <= 3]); v = (pan * lags[:, None]).sum(0) / (lags ** 2).sum() / dt
    if loop: v = np.array([drift(st, base)[0] / dt, 0. if abs(v[1]) * dt * l3 < .06 else v[1]])      # vòng thì hình chạy quanh; xê dịch nhỏ theo bán kính là do vòng co và do đo
    still, hold = rows[l3][3], rows[l3][4]; half = next((k * dt for k in rows if rows[k][0] < .5), None); moved = abs(v[0]) * dt * l3 > .02 or abs(v[1]) * dt * l3 > .05
    miss, grow = burning(st, loop)
    if fall < .75 and miss < .27: kind = "erode"
    elif c3 >= .62: kind = "pan" if moved and still < c3 - .12 else "drawn"
    else: kind = "noise"
    r3 = lambda d, i: {f"{k * dt:.3f}s": round(float(r[i]), 2) for k, r in d.items()}
    return {"kind": kind, "keep": r3(rows, 0), "keep_still": r3(rows, 3), "hold": r3(rows, 4), "pan": [round(float(x), 3) for x in v], "half_life": None if half is None else round(half, 3), "area_end": round(fall, 2), "one_tile_miss": round(miss, 2), "grow": grow, "twin": twin,
            "clock": "giờ chung" if twin.get("clock", 0) > max(.5, twin.get("age", 0) + .12) else "tuổi hạt" if twin.get("age", 0) > .5 else "mỗi lần một khác" if twin else None, "frames": sum(len(a) for _, a, _ in st)}, M, base


def repeated(st, base):
    """vòng lát mấy lần cùng một ô: xoay 1/n vòng mà vẫn trùng chính nó. Trả (n, độ trùng, nền)"""
    s = np.sqrt(np.maximum(base * (1 - base), .02)); a = np.concatenate([(x - base) / s for _, x, _ in st if len(x)]); a = a - a.mean((1, 2), keepdims=True); W = a.shape[2]
    F = np.fft.rfft(a, axis=2); c = np.fft.irfft((np.abs(F) ** 2).sum((0, 1)), n=W); c = c / c[0]; back = float(np.median(c[int(W * .1):int(W * .9)])); r = max(1, int(W * .012)); best = (1, 0., back)
    for n in (2, 3, 4, 5, 6):
        hit = min(float(c[max(0, round(k * W / n) - r):round(k * W / n) + r + 1].max()) for k in range(1, n))
        if hit > max(.26, back + .12) and hit > best[1] - .04: best = (n, round(hit, 2), back)
    return best


def signed(A, k=4.):
    """khoảng cách tới mép, dương ở trong"""
    B = np.uint8(A > .5); return (cv2.distanceTransform(B, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - B, cv2.DIST_L2, 5)).astype(np.float32)


def burn(A, G=None):
    """chuỗi khung của một hình đang cháy → (bản đồ cháy 0..1, bản đồ sinh 0..1, khung đầy nhất, level theo tuổi, sai số). Điểm sáng cháy sau cùng.
    Giây mất của từng điểm nội suy giữa hai khung bằng khoảng cách tới mép, nên bản đồ mịn chứ không có bậc theo khung"""
    ar = A.reshape(len(A), -1).mean(1); top = int(ar.argmax()); D = np.stack([signed(a) for a in A]); n, H, W = D.shape
    def cross(seq):                                                                    # seq[0] là khung đầy; trả về lúc (tính bằng khung) mà điểm ra khỏi hình lần cuối
        t = np.where(seq[0] > 0, 0., -1.).astype(np.float32); live = seq[0] > 0
        for i in range(1, len(seq)):
            a, b = seq[i - 1], seq[i]; out = live & (b <= 0); t[out] = i - 1 + np.clip(a[out] / np.maximum(a[out] - b[out], 1e-3), 0, 1); live &= b > 0
        t[live] = len(seq) - 1 + np.clip(seq[-1][live] / max(1e-3, seq[-1].max()), 0, 1) * max(1., len(seq) * .15); return t
    die, born = cross(D[top:]), cross(D[top::-1]); stay = die > n - 1 - top
    if 0 < stay.sum() < .2 * (die >= 0).sum():                                        # vài mảng còn sáng ở khung cuối là vật khác bay vào: lấp từ xung quanh, không để thành đốm trắng
        top_ = float(np.quantile(die[(die >= 0) & ~stay], .995)); u = np.uint8(np.clip(die / max(top_, 1e-3), 0, 1) * 255); q = cv2.inpaint(u, cv2.dilate(np.uint8(stay), np.ones((5, 5), np.uint8)), 7, cv2.INPAINT_TELEA) / 255 * top_; die = np.where(stay | (cv2.dilate(np.uint8(stay), np.ones((5, 5), np.uint8)) > 0) & (die >= 0), q, die).astype(np.float32)
    out = [np.where(t < 0, 0, .02 + .98 * t / max(1e-3, t.max())).astype(np.float32) for t in (die, born)]
    for m in out: m[:] = np.where(m > 0, cv2.GaussianBlur(m, (0, 0), 1.) / np.maximum(cv2.GaussianBlur(np.float32(m > 0), (0, 0), 1.), .05), 0)
    span = max(1, len(A) - 1 - top); lv = [[round(i / span, 3), round(float(np.quantile(out[0][out[0] > 0], 1 - min(1, ar[top + i] / ar[top]))) if ar[top + i] > 1e-4 else 1.02, 3)] for i in range(span + 1)]
    err = [1 - np.minimum(S(out[0] - th, -.02, .02), A[top + i]).sum() / max(1, np.maximum(S(out[0] - th, -.02, .02), A[top + i]).sum()) for i, (_, th) in enumerate(lv) if A[top + i].mean() > .01]
    return out[0], out[1], top, lv, float(np.mean(err))


def grown(A, top, g, loop):
    """gỡ phần hình phồng ra: mỗi khung cách khung đầy nhất i khung thì co lại (1+g)^i. Vòng, tỏa tâm: co theo v; tấm: co quanh tâm ô"""
    if not g: return A
    n, H, W = A.shape; u, v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); o = []
    for i, a in enumerate(A): k = (1 + g) ** (i - top); X, Y = (u, H - (H - v) * k) if loop else (W / 2 + (u - W / 2) * k, H / 2 + (v - H / 2) * k); o.append(cv2.remap(a, np.float32(X), np.float32(Y), cv2.INTER_LINEAR, borderValue=0))
    return np.stack(o)


def burning(st, loop):
    """thử giả thuyết "một ô cháy dần": dựng lại từng khung bằng một ô xám và một ngưỡng rồi đo lệch. Trả (lệch trung vị, độ phồng mỗi khung)"""
    best = (9, 0)
    for g in (0, .02, .045, .08, .12):
        e = []
        for _, A, _ in st: k = A.reshape(len(A), -1).mean(1); top = int(k.argmax()); live = [i for i in range(top, len(A)) if k[i] > .08 * k[top]]; e += [burn(grown(A[top:live[-1] + 1], 0, g, loop))[4]] if len(live) > 2 else []
        if e and np.median(e) < best[0] - .01: best = (float(np.median(e)), g)
    return best


def tone(st):
    """độ xám theo độ sâu tính từ mép: viền sáng lòng tối, hay lõi sáng mép tối"""
    v = {k: [] for k in (1, 2, 4, 7, 11)}
    for _, a, g in st:
        for A, G in zip(a, g):
            d = cv2.distanceTransform(np.uint8(A > .5), cv2.DIST_L2, 5)
            for k in v: q = G[(d >= k - .6) & (d < k + 1.2)]; v[k] += [] if len(q) < 20 else [float(q.mean())]
    r = [round(float(np.mean(v[k])), 3) for k in v if v[k]]
    return r, ("lòng sáng dần" if len(r) > 1 and r[-1] > r[0] + .06 else "viền sáng, lòng tối" if len(r) > 1 and r[-1] < max(r) - .05 else "phẳng")


class Field:
    """nhiễu trong mask đúng như runtime tính"""
    tiles = {}

    def __init__(s, kind, seed=3, size=256, more=None):
        import noise
        k = (kind, seed, size, json.dumps(more or {}))
        if k not in s.tiles:
            a = np.float32(noise.draw(kind, size=size, seed=seed, **{"even": True, **(more or {})})); a = a / 255 if a.max() > 1.5 else a; r = np.argsort(np.argsort(a, axis=None)).reshape(a.shape); s.tiles[k] = np.float32(r / (a.size - 1))
        s.a = s.tiles[k]

    def read(s, u, v):
        n = s.a.shape[0]; return cv2.remap(s.a, np.float32(np.mod(u, 1) * n), np.float32(np.mod(v, 1) * n), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def made(q, W, H, t, seed=0., soft=.06):
    """độ phủ ở giây t theo bộ số q; seed đổi chỗ lấy nhiễu"""
    u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); n, w = Field(q["noise"], more=q.get("set")), Field("smoke", 5, more={"octaves": 2})
    u, v = u - q["pan"][0] * t, v - q["pan"][1] * t; b = c = 0                       # cả ô cắt lẫn ô uốn cùng trôi; bend_pan là phần ô uốn trượt thêm, làm hình sôi
    if q["bend"]: x, y = u * q["bend_scale"][0] - q["bend_pan"][0] * t + seed * 1.7, v * q["bend_scale"][1] - q["bend_pan"][1] * t + seed * .6; b = (w.read(x, y) - .5) * q["bend"]; c = (w.read(x + .37, y + .71) - .5) * q["bend"]
    return n.read(u * q["scale"][0] + seed + b, v * q["scale"][1] + seed * .37 + c)


def cover(n, mask, lv=1., soft=.05): m = np.clip(mask * lv, 0, 1); return S(n - (1 - m), -soft / 2, soft / 2) * S(m, .05, .12)      # rìa mask quá thưa thì bỏ, không để vụn lạc


def fit(st, M, info, loop, fps, tries=2, rep=1, pick=None):
    """dò loại nhiễu, số mắt theo u và v, số tầng, độ uốn bằng dáng mảng; rồi dò độ sôi bằng tốc độ mất giống. Ô không lặp trong tầm mắt: đổi số mắt chứ không lặp ô"""
    import noise as nz
    H, W = M.shape; base = around(M, loop); mask = base if loop else cv2.GaussianBlur(np.float32(M), (0, 0), max(1.5, H / 24)); y = (np.arange(H) + .5) / H; rim = np.float32(S(np.minimum(y, 1 - y), .0, .14))[:, None]; mask = mask * rim if M[[0, -1]].mean() < .5 * M.mean() else mask;                                    # hình không chạm mép ô thì mask phải tắt trước mép, không để bị cắt phẳng
    fr = [A for _, a, _ in st for A in a if A.mean() > .25 * M.mean()]; fr = fr[:: max(1, len(fr) // 24)]
    want = np.median([shape(A, base) for A in fr], 0); lv = float(np.median([A.mean() for A in fr]) / max(1e-4, M.mean())); wide, tall = np.exp(want[0]) - .004, np.exp(want[1]) - .01
    def q_(kind, cu, cv, o, warp, bend): return {"noise": kind, "set": {"cells": [max(1, round(cu / rep)), int(cv)], "octaves": o, "warp": warp}, "scale": [rep, 1], "bend": bend, "bend_scale": [rep * max(1, round(cu / 5 / rep)), max(1, round(cv / 4))], "pan": [0., 0.], "bend_pan": [0., 0.]}
    def score(q, n=tries): d = np.median([shape(cover(made(q, W, H, 0, k * 3.1 + .2), mask, lv), base) for k in range(n)], 0); return float((np.abs(d - want) / SPREAD * WEIGHT).sum() / WEIGHT.sum())
    cu = sorted({rep * max(1, round(np.clip(round(k / max(wide, .01)), 1, 24) / rep)) for k in (.12, .2, .3, .45)}); cv_ = sorted({int(np.clip(round(k / max(tall, .02)), 1, 12)) for k in (.15, .28, .5)}); got = []
    for kind in NOISE:
        r = nz.RECIPES[kind][1]
        for a in cu:
            for b in cv_:
                if kind == "streak": b = b * 3 + 2                              # thớ song song: mắt theo v phải dày hơn hẳn bề cao của mảng, vì mảng là nhiều thớ dính nhau
                for o in ((2, 4) if kind == "streak" else (1, 2) if nz.RECIPES[kind][0] != "cell" else (1,)):
                    for w in sorted({r.get("warp", 0.), .22 / max(1, a / 6)}): q = q_(kind, max(1, a // 2) if kind == "streak" else a, b, o, round(min(w, .06) if kind == "streak" else w, 3), 0); got.append((score(q, 1), q))
    got.sort(key=lambda z: z[0]); more = []
    for _, q in got[:14] + [z for z in got[14:] if z[1]["noise"] == pick][:5]:
        for bend in (0, .05, .1, .18): p = {**q, "bend": bend}; more.append((score(p, 3), p))
    more.sort(key=lambda z: z[0]); top = []
    for z, q in more:
        if q["noise"] not in [p["noise"] for _, p in top]: top.append((z, q))
    floor, q = next((z for z in top if z[1]["noise"] == pick), top[0]); first = list(info["keep"].values())[0]; calm = info["kind"] == "pan" or first > .5 or first > list(info["keep_still"].values())[0] + .12;                     # khớp hơn hẳn khi cho trượt là có trôi thật, dù hình còn sôi
    q = {**q, "pan": info["pan"] if calm else [0., 0.]}; keep = {float(k[:-1]): v for k, v in info["keep"].items()}; trial = []
    if info["kind"] != "pan":                                                       # độ sôi: ô uốn trượt nhanh bao nhiêu thì mất giống đúng nhịp ref
        for bend in sorted({q["bend"] or .05, max(.05, q["bend"]) * 1.6}):
            for sp in (0, .4, .8, 1.4, 2.4, 4):
                p = {**q, "bend": round(bend, 3), "bend_pan": [round(sp * .5, 2), sp]}; e = []
                for k, want_c in list(keep.items())[:4]: e.append(np.mean([follow(cover(made(p, W, H, 0, s), mask, lv), cover(made(p, W, H, k, s), mask, lv), base, loop, (.45, .5))[0] for s in (.2, 3.3)]) - want_c)
                trial.append((float(np.abs(e).mean()) + .25 * max(0, score(p) - floor - .1), p, [round(float(x), 2) for x in e]))
        trial.sort(key=lambda z: z[0]); q = trial[0][1]
    return q, mask, lv, [(round(z, 2), p["noise"], p["set"], p["bend"], {**p, "bend_pan": q["bend_pan"], "pan": q["pan"]}) for z, p in top[:5]], score(q, 3), (trial[0][2] if trial else None)


def tiles_of(q, name, out, size=512):
    """xuất ô nhiễu của riêng part này: nz-ID.png để cắt, nz-ID-uon.png để uốn. Lát liền hai chiều, xám trải đều 0..1 nên mask đọc thẳng thành xác suất. Đọc lại để chắc tệp 8 bit vẫn đúng hai điều đó"""
    got = {}
    for key, f, tag in (("noise_file", Field(q["noise"], size=size, more=q.get("set")), ""), ("bend_file", Field("smoke", 5, size=size, more={"octaves": 2}), "-uon")):
        n = f"nz-{name}{tag}.png"; b = np.uint8(np.round(f.a * 255)); cv2.imencode(".png", b)[1].tofile(str(out / n)); got[key] = n; b = np.float32(b)
        seam = max(np.abs(b[:, 0] - b[:, -1]).mean() / max(.5, np.abs(np.diff(b, axis=1)).mean()), np.abs(b[0] - b[-1]).mean() / max(.5, np.abs(np.diff(b, axis=0)).mean())); flat_ = float(np.abs(np.sort(b.ravel()) / 255 - np.linspace(0, 1, b.size)).max())
        if seam > 2.5 or flat_ > .03: print(f"  XEM LẠI {n}: mép ghép {seam:.1f} lần bước thường, lệch trải đều {flat_:.0%}")
    return got


def curve(st, M):
    """level theo tuổi: diện tích mỗi khung so với trung bình"""
    n = 6; v = [[] for _ in range(n)]
    for _, a, _ in st:
        x = a.reshape(len(a), -1).mean(1) / max(1e-5, M.mean())
        for i, y in enumerate(x): v[min(n - 1, int(i / max(1, len(x) - 1) * (n - 1) + .5))].append(float(y))
    return [[round(i / (n - 1), 2), round(float(np.median(q)), 2)] for i, q in enumerate(v) if q]


def film(rows, names, path, wide=300, cols=6):
    """mỗi nhóm hàng: các khung cạnh nhau"""
    n = max(len(r) for r in rows); H, W = rows[0][0].shape; h = max(26, int(wide * H / W)); out = []
    for i in range(0, n, cols):
        for r, nm in zip(rows, names):
            line = np.full((h + 14, cols * (wide + 4), 3), 28, np.uint8)
            for k, a in enumerate(r[i:i + cols]): line[14:14 + h, k * (wide + 4):k * (wide + 4) + wide] = np.uint8(np.clip(cv2.resize(np.float32(a), (wide, h), interpolation=cv2.INTER_AREA), 0, 1) * 255)[..., None]
            cv2.putText(line, nm(i) if callable(nm) else nm, (3, 11), 0, .38, (120, 225, 255), 1, cv2.LINE_AA); out.append(line)
    cv2.imencode(".png", np.vstack(out))[1].tofile(str(path)); return path


def crowd(src, L):
    """part khác đang nằm trong ô đo: nhiều mảnh nhỏ nằm đè cũng làm hình mỗi khung một khác, y như nhiễu"""
    if not L.get("part") or not src.spec.get("folder"): return
    try:
        from cover import crossing
        from book import Book
        from measure import seconds
        b = Book(src.base / src.spec["folder"]); d = b.get("parts")
    except ImportError: return
    if not d: return
    T, clock = seconds(b, len(d["images"])); got = {}
    if not clock and not src.pages: return
    for run in L["runs"]:
        for f in np.linspace(*run["frames"], 4).round():
            X, Y = stretch(L, {**run, **({"r": run["r"], "center": run["center"]} if L.get("track") else {})}, int(f)); w = [float(np.nanmin(X)), float(np.nanmin(Y)), float(np.nanmax(X)), float(np.nanmax(Y))]
            for k, name, share in crossing(d, int(f) - 1 if src.pages else int(np.argmin(np.abs(np.array(T) - src.second(int(f))))), w, L["part"]): got[k] = (name, max(share, got.get(k, ("", 0))[1]))
    if got: print("  CÓ PART KHÁC ĐÈ LÊN: " + "; ".join(f"{k} {n} (tới {s:.0%} ô)" for k, (n, s) in sorted(got.items(), key=lambda z: -z[1][1])[:6]) + "\n  Nhìn các khung liền nhau trước khi tin chữ NHIỄU: mảnh nào giữ nguyên đường bao mà chỉ đổi chỗ thì là part riêng. Gỡ nó (warp.py: at nhiều khung kèm move) rồi đo lại phần còn lại.")


def report(L, info, key):
    k = info["kind"]; line = lambda d: "  ".join(f"{a} {b:+.2f}" for a, b in d.items()); print(f"\n{L['id']}  {SAY.get(k, info.get('why'))}\n  khung {info['frames']}, ngưỡng {key}\n  giống khi cho trượt   {line(info['keep'])}\n  giống khi đứng yên    {line(info['keep_still'])}\n  nằm trong khung kia   {line(info['hold'])}")
    print(f"  trôi {info['pan'][0]:+.2f} ô/s theo u, {info['pan'][1]:+.2f} ô/s theo v; nửa đời của hình {info['half_life'] or 'dài hơn quãng đo'} s; diện tích cuối còn {info['area_end']:.0%}\n  thử dựng lại cả chuỗi bằng MỘT ô + ngưỡng: lệch {info['one_tile_miss']:.0%}" + (f", hình phồng {info['grow']:.1%} mỗi khung" if info["grow"] else "") + (f"; hai lần sống giống nhau: cùng tuổi {info['twin'].get('age', '-')}, cùng giờ video {info['twin'].get('clock', '-')} → nhiễu chạy theo {info['clock']}" if info["twin"] else ""))


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("read", "fit"): q = sub.add_parser(n); q.add_argument("spec", type=Path); q.add_argument("out", type=Path); q.add_argument("ids", nargs="*")
    sub.add_parser("test"); a = ap.parse_args()
    if a.cmd == "test": return test()
    spec = json.loads(a.spec.read_text(encoding="utf-8-sig")); src = Source(spec, a.spec.resolve().parent); fps = spec.get("fps", 30); a.out.mkdir(parents=True, exist_ok=True); f = a.out / "noise.json"; book = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    todo = [L for L in spec.get("live") or [] if not a.ids or L["id"] in a.ids]
    if not todo: stop("warp.json chưa có mục live nào mang ID đó")
    for L in todo:
        L = {"as": "ring", "cell": [512, 96], **L}; loop = L["as"] == "ring"; st, key = stack(src, L); info, M, base = judge(st, loop, fps); report(L, info, key); r, say = tone(st); info.update(key=key, tone=r, tone_say=say); rep = repeated(st, base) if loop else (1, 0, 0); info["repeat"] = rep[0]
        if rep[0] > 1: print(f"  cùng một ô lát {rep[0]} lần quanh vòng (xoay 1/{rep[0]} vòng trùng {rep[1]:.2f}, nền {rep[2]:.2f}): ô nhiễu chỉ cần 1/{rep[0]} vòng")
        crowd(src, L); names = [f"run {n} khung {fr[0]}-{fr[-1]}" for n, (fr, _, _) in enumerate(st)]
        print(f"  độ sáng từ mép vào {r}: {say}"); film([list(x) for _, x, _ in st], names, a.out / f"{L['id']}-khung.png")
        if a.cmd == "fit" and info["kind"] == "erode":
            tiles, err = [], []
            for n, (fr, A, G) in enumerate(st):
                top = int(A.reshape(len(A), -1).mean(1).argmax()); Z = grown(A, top, info["grow"], loop); b, born, top, lv, e = burn(Z); tiles.append(b); err.append(e); own = [S(b - th, -.02, .02) for _, th in lv]; film([list(Z[top:]), own], [lambda i, fr=fr, top=top: f"run {n} ref {fr[top] + i}..", "mot o + nguong"], a.out / f"{L['id']}-so{n}.png"); g = np.uint8(b * 255); cv2.imencode(".png", g)[1].tofile(str(a.out / f"{L['id']}-chay{n}.png"))
                print(f"  run {n}: đầy nhất ở khung {fr[top]}, một ô cháy + ngưỡng dựng lại {len(lv)} khung, lệch {e:.0%}; ngưỡng theo tuổi {lv}")
            info["burn"] = {"tiles": [f"{L['id']}-chay{n}.png" for n in range(len(tiles))], "miss": [round(e, 2) for e in err]}
        if a.cmd == "fit" and (info["kind"] in ("noise", "pan") or L.get("force")):
            q, mask, lv, top, sc, off = fit(st, M, info, loop, fps, rep=info.get("repeat", 1), pick=L.get("pick")); W, H = L["cell"]; cv = curve(st, M); fr, A, _ = max(st, key=lambda z: len(z[0])); own = A.reshape(len(A), -1).mean(1) / max(1e-5, M.mean())
            sim = [cover(made(q, W, H, i * (fr[1] - fr[0]) / fps, .2), mask, own[i]) for i in range(len(A))]; rest = [z for z in top if z[1] != q["noise"]][:3]; film([list(A[:12]), sim[:12]] + [[cover(made(z[4], W, H, i * (fr[1] - fr[0]) / fps, .2), mask, own[i]) for i in range(len(A[:12]))] for z in rest], [lambda i: f"ref {fr[i]}..", f"CHON {q['noise']} {q['set']['cells']}"] + [f"{z[1]} {z[2]['cells']} lech {z[0]}" for z in rest], a.out / f"{L['id']}-so.png")
            peak = float(mask.max()); g = np.uint8(np.clip(mask / max(peak, 1e-4), 0, 1) * 255); cv2.imencode(".png", np.dstack([np.full_like(g, 255)] * 3 + [g]))[1].tofile(str(a.out / f"{L['id']}-mask.png"))
            files = tiles_of(q, L["id"], a.out); info["fit"] = {**q, **files, "mask": f"{L['id']}-mask.png", "peak": round(peak, 2), "level": cv, "score": round(sc, 2)}
            print(f"  tệp: {files['noise_file']}, {files['bend_file']}, {L['id']}-mask.png"); print(f"  nhiễu hợp nhất: {q['noise']} {q['set']}, uốn {q['bend']} bằng ô nhiễu mềm lặp {q['bend_scale'][0]}×{q['bend_scale'][1]} trượt {q['bend_pan']} ô/s; trôi {q['pan']}; lệch dáng {sc:.2f} (dưới 1 là trong mức lệch giữa các khung của chính ref)\n  các loại khác: " + "; ".join(f"{z[1]} {z[0]:.2f}" for z in top if z[1] != q["noise"]) + f"\n  mask đỉnh {peak:.2f}, level theo tuổi {cv}" + (f"\n  lệch nhịp mất giống {off}" if off else "") + f"\n  Số chỉ để lọc. Mở {L['id']}-so.png: hàng nào cùng họ hình với hàng ref (cục to nối bằng sợi mảnh, hay vụn đều, hay thớ song song) thì ghi \"pick\": \"tên\" vào live rồi chạy lại.")
        book[L["id"]] = info
    f.write_text(json.dumps(book, ensure_ascii=False, indent=1), encoding="utf-8"); print("\nGhi", f)


def test():
    """bốn chuỗi giả: hình đứng yên, hình tan, nhiễu trôi, nhiễu sôi"""
    W, H = 384, 96; v = (np.arange(H) + .5) / H; mask = np.repeat((np.exp(-((v - .5) / .2) ** 2) * .75)[:, None], W, 1).astype(np.float32); ok = 0
    base = {"noise": "ink", "scale": [3, .8], "bend": .16, "bend_scale": [3, .8], "pan": [0, 0], "bend_pan": [0, 0]}; still = made(base, W, H, 0, .4); er = made({**base, "noise": "smoke", "scale": [6, 2]}, W, H, 0, 1.4)
    for want, f in {"drawn": lambda t: cover(still, mask), "erode": lambda t: np.minimum(cover(still, mask), S(er - t * 1.4, -.03, .03)), "pan": lambda t: cover(made({**base, "pan": [.6, 0]}, W, H, t, .4), mask), "noise": lambda t: cover(made({**base, "bend": .3, "pan": [.4, 0], "bend_pan": [1, 4]}, W, H, t, .4), mask)}.items():
        info, M, _ = judge([(list(range(16)), np.stack([f(i / 30) for i in range(16)]), None)], True, 30); good = info["kind"] == want; ok += good; print("ĐẠT " if good else "HỎNG", want, "→", info["kind"], info["keep"], "trôi", info["pan"])
    truth = {"noise": "smoke", "set": {"cells": [10, 3], "octaves": 1, "warp": .05}, "scale": [1, 1], "bend": .05, "bend_scale": [2, 1], "pan": [0, 0], "bend_pan": [1, 2.]}; st = [(list(range(16)), np.stack([cover(made(truth, W, H, i / 30, .4), mask) for i in range(16)]), None)]; info, M, _ = judge(st, True, 30); q, *_, sc, _ = fit(st, M, info, True, 30); good = sc < .6 and 6 <= q["set"]["cells"][0] <= 16; ok += good
    print("ĐẠT " if good else "HỎNG", "dò lại nhiễu 10×3 mắt →", q["noise"], q["set"], "lệch dáng", round(sc, 2)); sys.exit(0 if ok == 5 else 1)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
