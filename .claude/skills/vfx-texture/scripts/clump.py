"""Vẽ hai loại ô mà cắt thẳng từ ref hay sai: cụm múi súp lơ và khói mép nhòe.
  python clump.py lobes MÚI.json OUT.png [--size 512]     từng múi một đường cong kín, tông là lúc điểm đó nguội
  python clump.py smoke OUT.png [--n 6] [--grid 3x2] [--cell 256] [--seed 11]     cụm khói tròn, khác dáng nhau, không có hướng
  python clump.py ages KHUNG OUT.png --at x,y,t0;x,y,t0 [--box 260x180] [--age 6,8,10,12,14,16]     mỗi hàng một lần xuất hiện, mỗi cột một tuổi
  python clump.py test

ages chạy TRƯỚC khi vẽ, trên khung video đủ dày (KHUNG là thư mục 000.png…). Cùng một hàng mà nửa cụm đã đỏ, nửa kia còn kem là HAI cụm lệch tuổi:
quay lại vfx-bbox, vfx-parts tách hộp, đừng cắt chung một ô. Cắt chung thì nửa ô bị đen và không bảng màu nào cứu được.

MÚI.json: {"size": [420, 400], "cells": [[múi, múi…], …]}, vẽ từ sau ra trước. Một múi:
  {"at": [[x,y]…], "gap": .1–.36, "last": [dx,dy], "low": .54, "high": 1}
  gap   tông của khe quanh múi: khe mở sớm thì thấp. Khe ngoài mở trước, khe của múi đứng trước cùng mở sau cùng
  last  hướng còn nóng lâu nhất trong múi. low, high là tông ở đầu nguội sớm và đầu nguội muộn
Điểm lấy trên ảnh ref phóng to ở khung khe rõ nhất, bỏ thân nhân vật bị lửa hắt sáng.
"""
import argparse, json, sys
from pathlib import Path

import cv2
import numpy as np

Z = 3


def curve(P, loose=2.2):
    """đường cong kín qua các điểm, bo nhẹ: Chaikin rồi làm trơn"""
    P = np.float32(P)
    for _ in range(4):
        N = np.roll(P, -1, 0); P = np.stack([.75 * P + .25 * N, .25 * P + .75 * N], 1).reshape(-1, 2)
    return P


def cloud(rng, h, w, s):
    n = cv2.GaussianBlur(rng.normal(size=(h, w)).astype(np.float32), (0, 0), s); return n / max(float(n.std()), 1e-6)


def disc(n):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(n), int(n)))


def cluster(lobes, size, seed=7):
    """(tông, alpha) ở cỡ gấp Z"""
    w, h = int(size[0] * Z), int(size[1] * Z)
    tone, sil = np.zeros((h, w), np.float32), np.zeros((h, w), np.uint8)
    nz = cloud(np.random.default_rng(seed), h, w, h / 12); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u = min(size) / 400
    for q in lobes:
        m = np.zeros((h, w), np.uint8); C = curve(q["at"]); cv2.fillPoly(m, [np.int32(C * Z * 16)], 1, cv2.LINE_8, 4)
        if not m.any():
            continue
        out = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) / Z / u; inn = cv2.distanceTransform(m, cv2.DIST_L2, 5) / Z / u
        on = (out < 11) & (sil > 0) & (m == 0); tone[on] = np.minimum(tone[on], q.get("gap", .15) + .02 * out[on])        # khe đè lên múi đứng sau
        dx, dy = q.get("last", (0, 1)); n = max(np.hypot(dx, dy), 1e-6); pr = (xx * dx + yy * dy) / n; pr = (pr - pr[m > 0].min()) / max(float(np.ptp(pr[m > 0])), 1)
        lo, hi = q.get("low", .54), q.get("high", 1.)
        t = lo + (hi - lo) * np.clip(cv2.GaussianBlur(pr + .07 * nz, (0, 0), 4 * Z), 0, 1) ** 1.15
        t = np.minimum(t, .47 + .02 * inn + np.clip(inn - 3, 0, 9) * .09); tone[m > 0] = t[m > 0]; sil |= m
    p = 40 * Z; big = cv2.morphologyEx(cv2.morphologyEx(np.pad(sil, p), cv2.MORPH_CLOSE, disc(20 * Z * u)), cv2.MORPH_OPEN, disc(40 * Z * u))[p:-p, p:-p]
    near = cv2.distanceTransform(1 - sil, cv2.DIST_L2, 5) / Z / u
    full = cv2.GaussianBlur(((near < 5) | (big > 0)).astype(np.float32), (0, 0), 4 * Z * u) > .5
    gap = full & (sil == 0); tone[gap] = np.maximum(.16 - .012 * near[gap], .02)
    return cv2.GaussianBlur(tone, (0, 0), .9 * Z), cv2.GaussianBlur(np.float32(full | (sil > 0)), (0, 0), 1.1 * Z)


def fit(tone, al, N, fill=.9):
    ys, xs = np.where(al > .05); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; s = N * fill / max(x1 - x0, y1 - y0)
    w, h = max(1, int((x1 - x0) * s)), max(1, int((y1 - y0) * s)); o = np.zeros((N, N, 4), np.uint8); y, x = (N - h) // 2, (N - w) // 2
    o[y:y + h, x:x + w, :3] = np.uint8(255 * np.clip(cv2.resize(tone[y0:y1, x0:x1], (w, h), interpolation=cv2.INTER_AREA), 0, 1))[..., None]
    o[y:y + h, x:x + w, 3] = np.uint8(255 * np.clip(cv2.resize(al[y0:y1, x0:x1], (w, h), interpolation=cv2.INTER_AREA), 0, 1)); o[..., :3][o[..., 3] == 0] = 8
    return o


def lobes(d, N=512):
    return np.hstack([fit(*cluster(c, d["size"]), N) for c in d["cells"]])


def puff(rng, M):
    yy, xx = np.mgrid[0:M, 0:M].astype(np.float32); f = np.zeros((M, M), np.float32); a0, sq = rng.uniform(0, 6.3), rng.uniform(.62, 1)
    for _ in range(rng.integers(4, 8)):
        a, r, s = rng.uniform(0, 6.3), rng.uniform(.05, .27), rng.uniform(.075, .15); x, y = r * np.cos(a), r * np.sin(a) * sq
        x, y = x * np.cos(a0) - y * np.sin(a0), x * np.sin(a0) + y * np.cos(a0); f += np.exp(-((xx / M - .5 - x) ** 2 + (yy / M - .5 - y) ** 2) / (2 * s * s))
    wob, lo = cloud(rng, M, M, M / 17), cloud(rng, M, M, M / 10.7)
    al = np.clip((f * (1 + .16 * wob) - .16) / 1.25, 0, 1); al = 1 - (1 - al) ** 2; al = al * al * (3 - 2 * al)
    al *= np.clip(2 * np.clip(1.95 - 2.1 * np.hypot(xx - M / 2, yy - M / 2) / (M / 2), 0, 1), 0, 1)
    return np.clip(.52 + .13 * lo + .05 * wob + .25 * (f / f.max() - .5) - .18 * (yy / M - .5), .05, 1), al


def outline(al):
    m = al > .3; ys, xs = np.nonzero(m); return cv2.resize(m[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8), (72, 72), interpolation=cv2.INTER_NEAREST) > 0, (np.ptp(xs) + 1) / (np.ptp(ys) + 1)


def twin(p, q):
    (a, e), (b, g) = p, q; return max((a & z).sum() / max(1, (a | z).sum()) for z in (b, b[:, ::-1], b[::-1], b[::-1, ::-1])) * min(e / g, g / e) ** .5


def round_(t, al):
    """tấm quay về camera không được vẽ sẵn hướng: hỏi đúng phép đo của vfx-3d"""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-3d" / "scripts"))
    import turn
    from PIL import Image
    return turn.judge(Image.fromarray(np.dstack([np.uint8(255 * t)] * 3 + [np.uint8(255 * al)]), "RGBA"), (1, 1), "sprite")[0] == 0


def smoke(n=6, M=256, seed=11, tries=5000):
    rng, G, far = np.random.default_rng(seed), [], .62
    for k in range(tries):
        t, al = puff(rng, M)
        if (al > .3).mean() < .2:
            continue
        s = outline(al)
        if .62 < s[1] < 1.6 and all(twin(s, g[2]) < far for g in G) and round_(t, al):
            G.append((t, al, s))
        if len(G) == n:
            return G, far
        if k % 500 == 499:
            far = min(far + .03, .73)
    raise SystemExit(f"mới được {len(G)}/{n} dáng khác nhau: đổi --seed")


def ages(folder, at, box, age, out, zoom=1.6):
    w, h = box; rows = []
    for x, y, t0 in at:
        r = []
        for a in age:
            f = round(t0 + a); p = Path(folder) / f"{f:03d}.png"; im = cv2.imread(str(p))
            c = np.zeros((int(h * zoom), int(w * zoom), 3), np.uint8) if im is None else cv2.resize(cv2.copyMakeBorder(im, h, h, w, w, 0)[int(y + h / 2):int(y + h * 1.5), int(x + w / 2):int(x + w * 1.5)], (int(w * zoom), int(h * zoom)), interpolation=cv2.INTER_CUBIC)
            cv2.putText(c, f"f{f} t{a}", (4, 16), 0, .5, (0, 255, 0), 1, cv2.LINE_AA); r.append(c)
        rows.append(np.hstack(r))
    cv2.imwrite(str(out), np.vstack(rows))


def test():
    sq = lambda x, y, r: [[x + r * np.cos(a), y + r * np.sin(a)] for a in np.linspace(0, 6.283, 9)[:-1]]
    d = dict(size=[200, 200], cells=[[dict(at=sq(75, 100, 45), gap=.1, last=[1, 0], low=.55, high=.9), dict(at=sq(125, 100, 45), gap=.35, last=[0, 1], low=.55, high=1)]])
    o = lobes(d, 256); al, t = o[..., 3], o[..., 0] / 255
    assert o.shape == (256, 256, 4) and np.ptp(o[..., :3].astype(int), -1).max() == 0
    assert al[0].max() == 0 and al[-1].max() == 0 and al[:, 0].max() == 0, "hình chạm mép ô"
    row = t[128, 40:216]; assert row.min() < .42 and row.max() > .6, "khe giữa hai múi phải tối hơn lòng múi"
    assert t[170, 165] > t[86, 165] + .08, "múi trước phải nguội từ trên xuống"
    G, far = smoke(3, 128, 5); assert len(G) == 3 and max(twin(a[2], b[2]) for i, a in enumerate(G) for b in G[i + 1:]) <= far
    soft = [float(((g[1] > .04) & (g[1] < .96)).sum() / (g[1] > .04).sum()) for g in G]; assert min(soft) > .45, soft
    print(f"ĐẠT: khe {row.min():.2f}, lòng múi {row.max():.2f}, ba dáng khói trùng nhiều nhất {far:.2f}, phần mép nhòe {min(soft):.0%}")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test(); raise SystemExit
    a = argparse.ArgumentParser(); s = a.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("lobes"); q.add_argument("plan"); q.add_argument("out"); q.add_argument("--size", type=int, default=512)
    q = s.add_parser("smoke"); q.add_argument("out"); q.add_argument("--n", type=int, default=6); q.add_argument("--grid", default="3x2"); q.add_argument("--cell", type=int, default=256); q.add_argument("--seed", type=int, default=11)
    q = s.add_parser("ages"); q.add_argument("frames"); q.add_argument("out"); q.add_argument("--at", required=True); q.add_argument("--box", default="260x180"); q.add_argument("--age", default="6,8,10,12,14,16")
    a = a.parse_args()
    if a.cmd != "ages" and Path(a.out).exists():
        raise SystemExit(f"{a.out} đã có. Ô mới phải mang tên mới: lớp khác có thể đang dùng tệp đó")
    if a.cmd == "lobes":
        cv2.imwrite(a.out, lobes(json.loads(Path(a.plan).read_text(encoding="utf-8")), a.size))
    elif a.cmd == "smoke":
        gx, gy = map(int, a.grid.split("x")); G, far = smoke(a.n, a.cell, a.seed); o = np.zeros((gy * a.cell, gx * a.cell, 4), np.uint8)
        for j, (t, al, _) in enumerate(G[:gx * gy]):
            y, x = j // gx * a.cell, j % gx * a.cell; o[y:y + a.cell, x:x + a.cell, :3] = np.uint8(255 * t)[..., None]; o[y:y + a.cell, x:x + a.cell, 3] = np.uint8(255 * al)
        cv2.imwrite(a.out, o); print(f"{a.n} cụm, trùng dáng nhiều nhất {far:.2f}. Lớp dùng ô này phải bật params.softEdge")
    else:
        ages(a.frames, [tuple(float(v) for v in p.split(",")) for p in a.at.split(";")], tuple(map(int, a.box.split("x"))), [float(v) for v in a.age.split(",")], a.out)
