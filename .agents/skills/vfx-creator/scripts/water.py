"""Texture xám cho nước: sợi chảy, bọt, nhiễu méo (lát được), hình dải theo từng khung, sheet nước văng.

python scripts/water.py tiles  OUT [--seed 3]          # wt-strand, wt-foam, wt-warp, wt-clip: bốn ảnh lát liền hai chiều
python scripts/water.py band   band.json OUT           # <id>.png, mỗi khung ref một hàng
python scripts/water.py splash OUT [--id wt-splash] [--seed 5] [--kinds 8] [--steps 6]

Ảnh hình (band, splash) không chứa sợi: kênh A là khoảng cách tới mép ngoài (0,5 = mép, trên 0,5 = trong), kênh R là chỗ trắng.
Ảnh band có thêm: B là khoảng cách tới mép phần nước dày (giữa A và B là màng mỏng nhìn xuyên được), G là tông đậm nhạt lớn.
Vân, viền, lỗ thủng do họ shader water và splash tính lúc chạy, từ các ảnh lát. Xem references/liquid.md.

band.json:
{"id":"wa-shape","length":9.97,"width":0.54,"out":0.12,"reach":0.10,
 "keys":[{"t":0.12,"pieces":[{"edge":[[x, ngoài, trong], …]}, …], "crest":[[[x, chỗ, bề, độ trắng], …], …]}, …],
 "crest": … dùng chung cho khung không ghi riêng}
x: mét dọc dải. ngoài, trong: mét tính từ đường gốc vào phía trong, âm là lấn ra ngoài. width: bề ngang tấm, out: phần tấm thò ra ngoài đường gốc.
trace: {"file":"a.npz","skip":[[từ, tới, giây đầu, giây cuối]…],"thick":.46,"film":.16,"sharp":1.1}: khuôn do trace.py take kéo thẳng từ ref. Có nó thì khe, lỗ, dòng bện
lấy đúng từ ref; quãng skip và chỗ không tin được thì dùng đường viền chấm tay.
keys: đường viền nước ở từng khung của ref, mỗi khung thành một hàng của ảnh: lớp dùng frame {"grid":[1,số hàng],"frames":số hàng,"curve":…,"blend":true}.
Đầu và đuôi chạy nhanh thì ghi vào lớp: born [[phần đường, giây nước tới]…], gone [[phần đường, giây đuôi rút qua]…] (giây tính từ delay).
Hàng kế tiếp vẫn vẽ nước ở quãng đuôi vừa rút qua, để gone cắt dần; nếu không cả quãng tắt cùng lúc.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree


def even(a):
    """Trải đều độ xám 0..1: mọi ngưỡng cắt đều bỏ đúng tỉ lệ diện tích, nên tan đều chứ không biến mất một phát."""
    r = np.empty(a.size, np.float32)
    r[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size, dtype=np.float32)
    return r.reshape(a.shape)


def cloud(h, w, sy, sx, rng):
    """Nhiễu mượt lát liền, cỡ đốm sy × sx điểm ảnh."""
    a = gaussian_filter(rng.standard_normal((h, w)), (sy, sx), mode="wrap")
    return a / a.std()


def look(a, y, x):
    return map_coordinates(a, [y, x], order=1, mode="grid-wrap")


def strand(w=1024, h=512, seed=3):
    """Sợi nước: tích chập nhiễu dọc theo dòng chảy (LIC). Ba cỡ sợi, đầu sợi thon vì nhân tích chập giảm dần về hai đầu."""
    rng = np.random.default_rng(seed)
    slope = .055 * cloud(h, w, 70, 150, rng) + .03 * cloud(h, w, 26, 70, rng)      # dòng lượn nhẹ, sợi chụm rồi tách
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    out = 0
    for thick, reach, gain in ((11, 420, .8), (4.5, 330, 1.), (1.6, 200, .75)):
        src = gaussian_filter(rng.standard_normal((h, w)), (thick, thick * 1.5), mode="wrap")
        src /= src.std()
        acc, tot = src.copy(), 1.
        n = 60
        for way in (1, -1):
            y, x = Y.copy(), X.copy()
            for i in range(1, n + 1):
                k = look(slope, y, x)
                x += way * reach / n
                y += way * reach / n * k
                g = .5 + .5 * np.cos(np.pi * i / n)
                acc += look(src, y, x) * g
                tot += g
        out = out + gain * acc / acc.std()
    return even(out)


def cells(w, h, n, rng, stretch=1.):
    """Khoảng cách tới hai điểm gần nhất, lát liền: F2 − F1 nhỏ là vách giữa hai bọt."""
    p = rng.uniform(0, 1, (n, 2)) * [h, w]
    tile = np.concatenate([p + [i * h, j * w] for i in (-1, 0, 1) for j in (-1, 0, 1)]) / [1, stretch]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    dy, dx = 9 * cloud(h, w, 26, 26, rng), 9 * cloud(h, w, 26, 26, rng)
    d, _ = cKDTree(tile).query(np.stack([(Y + dy).ravel(), ((X + dx) / stretch).ravel()], -1), k=2)
    return d[:, 0].reshape(h, w), d[:, 1].reshape(h, w)


def foam(w=512, h=512, seed=4):
    """Bọt: vách bọt sáng, nút giao dày, vài bọt mất vách."""
    rng = np.random.default_rng(seed)
    a = 0
    for n, g in ((26, 1.), (90, .7)):
        f1, f2 = cells(w, h, n, rng, 1.7)
        s = np.sqrt(w * h / n)
        a = a + g * np.exp(-((f2 - f1) / (.16 * s)) ** 1.3) * (.55 + .45 * np.clip(f1 / (.5 * s), 0, 1.3))
    return even(a + .22 * cloud(h, w, 40, 60, rng) + .05 * cloud(h, w, 3, 5, rng))


CLIP = 48.                                                                          # hàng ảnh ứng với kênh R bằng 1


def clip(w=1024, h=512, seed=8, n=26, stretch=5.):
    """Mask cắt: ô dài hình hạt thóc nằm theo dòng chảy. R là khoảng cách tới vách ô (hàng ảnh / 48), G là số ngẫu nhiên của ô.
    Shader mở từng ô theo giờ riêng: lỗ thủng ở giữa ô, lan ra, chỉ còn vách, rồi vách đứt. Đúng cách một màng nước rách thành dây."""
    rng = np.random.default_rng(seed)
    p = rng.uniform(0, 1, (n * 9, 2))
    keep = [0]
    for i in range(1, len(p)):                                                       # rải thưa đều vừa phải: vẫn có ô to ô nhỏ
        d = np.abs(p[i] - p[keep])
        d = np.minimum(d, 1 - d) * [h, w / stretch]
        if np.hypot(*d.T).min() > rng.uniform(.35, .95) * np.sqrt(h * w / stretch / n):
            keep.append(i)
        if len(keep) == n:
            break
    p = p[keep] * [h, w]
    tile = np.concatenate([p + [i * h, j * w] for i in (-1, 0, 1) for j in (-1, 0, 1)]) / [1, stretch]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    y = Y + 13 * cloud(h, w, 34, 120, rng) + 3.5 * cloud(h, w, 9, 34, rng) + 9 * np.sin(2 * np.pi * (X / w + .2))
    x = X + 26 * cloud(h, w, 30, 70, rng)
    d, k = cKDTree(tile).query(np.stack([y.ravel(), (x / stretch).ravel()], -1), k=2)
    wall = ((d[:, 1] - d[:, 0]) / 2).reshape(h, w)
    ids = rng.permutation(np.linspace(0, 1, len(p)))[k[:, 0] % len(p)].reshape(h, w)
    ids = gaussian_filter(ids, (4, 80), mode="wrap")                                  # giờ mở chuyển dần dọc dòng chảy: lỗ thon ở hai đầu. Để nhảy bậc thì màng bị cắt thẳng ngang
    a = np.dstack([gaussian_filter(wall, .8, mode="wrap") / CLIP, ids, np.zeros_like(ids)])
    return Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + .5), "RGB")


def warp(w=512, h=512, seed=6):
    rng = np.random.default_rng(seed)
    return even(sum(g * cloud(h, w, s, s * 1.4, rng) for s, g in ((60, 1.), (26, .55), (11, .28))))


def grey(a):
    return Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + .5), "L")


def pair(white, dist, reach):
    """R: chỗ trắng. A: khoảng cách tới mép, mét, từ −reach tới +reach."""
    r = np.uint8(np.clip(white, 0, 1) * 255 + .5)
    a = np.uint8(np.clip(.5 + .5 * dist / reach, 1 / 255, 1) * 255 + .5)
    return Image.fromarray(np.dstack([r, r, r, a]), "RGBA")


def traced(q, t, W, H, L):
    """khuôn kéo thẳng từ ref (trace.py take) ứng với giây t: phủ, tông, độ tin; không có ảnh đó thì None"""
    z = q["_z"] if "_z" in q else q.setdefault("_z", dict(np.load(q["file"])))
    i = int(np.abs(z["t"] - t).argmin())
    if abs(z["t"][i] - t) > .012:
        return None
    def fit(a):
        a = np.asarray(a, np.float32)
        return a if a.shape == (H, W) else np.asarray(Image.fromarray(a).resize((W, H), Image.BILINEAR))
    c, k, s = (fit(z[n][i]) for n in ("cover", "tone", "sure"))
    u = (np.arange(W) + .5) / W
    g = np.ones(W, np.float32)
    for a, b, *f in q.get("skip", []):                                               # quãng bị lớp khác hay nhân vật đè: [từ, tới (phần đường), giây đầu, giây cuối]
        if not f or f[0] - .01 <= t <= f[1] + .01:
            g = np.minimum(g, np.clip(np.maximum(a - u, u - b) / .03, 0, 1))
    return c, k, s * g


def signed(inside, sy, sx):
    return np.where(inside, distance_transform_edt(inside, (sy, sx)) - .5 * sy, -distance_transform_edt(~inside, (sy, sx)) + .5 * sy)


def bend(P, x, soft):
    """Đường nối các điểm đọc từ ref, vuốt tròn góc."""
    P = np.array(P, float)
    return [gaussian_filter1d(np.interp(x, P[:, 0], P[:, i]), soft, mode="nearest") for i in range(1, P.shape[1])]


def band(spec, out):
    """Mỗi khung ref một hàng trong ảnh. Shader nội suy giữa hai hàng, nên mép, viền trắng và lỗ rách luôn có khoảng cách thật."""
    keys = spec["keys"]
    W, H = spec.get("size", [2048, 2048 // len(keys)])
    L, wide, over, reach = (spec[k] for k in ("length", "width", "out", "reach"))
    x = (np.arange(W) + .5) / W * L
    s = (np.arange(H) + .5) / H * wide - over                                       # hàng đầu là mép ngoài: v = 1
    sx, sy, soft, fine = L / W, wide / H, spec.get("soft", .05) / L * W, 3
    sf = ((np.arange(H * fine) + .5) / (H * fine) * wide - over)[:, None]            # dày gấp ba theo bề ngang để sợi mảnh vài mm không mất
    dist, white, body, tone, tr = [], [], [], [], spec.get("trace")
    for key in keys:
        d = np.full((H, W), -reach, np.float32)
        w, lead = np.zeros((H, W), np.float32), np.full(W, 1e3)
        for q in key["pieces"]:
            e = np.array(q["edge"], float)
            top, low = bend(e, x, soft)
            on = (x >= e[0, 0]) & (x <= e[-1, 0])
            tip = np.clip(np.minimum(x - e[0, 0], e[-1, 0] - x) / spec.get("tip", .12), 0, 1) ** .7      # hai đầu mảnh luôn thon
            mid = top * .7 + low * .3
            top, low = mid + (top - mid) * tip, mid + (low - mid) * tip
            hold = on & (sf >= top) & (sf <= low)
            lead = np.where(on, np.minimum(lead, mid), lead)
            if hold.any():
                d = np.maximum(d, signed(hold, sy / fine, sx).reshape(H, fine, W).mean(1))
        for c in key.get("crest") or spec.get("crest") or []:
            y, r, k = bend(c, x, soft)
            ends = np.clip(np.minimum(x - c[0][0], c[-1][0] - x) / .25 + (1 if c[0][0] <= 0 else 0), 0, 1)
            g = s[:, None] - y
            w = np.maximum(w, k * ends * np.where(g < 0, np.exp(-(g / (.9 * r)) ** 2), .62 * np.exp(-np.abs(g / (.75 * r)) ** 1.6) + .38 * np.exp(-np.abs(g / (2.4 * r)))))   # lõi hẹp, vai loang chậm vào lòng
        d, w = gaussian_filter(d, (.5, 1.2)), gaussian_filter(w, (.5, 1.2))
        hand = key.get("hand") or (tr or {}).get("hand", [.34, .5])                                           # tông chỗ không có ref: nền, thêm ở đỉnh sóng
        thick, tint = d, np.clip(hand[0] + hand[1] * w, 0, 1)
        T = traced(tr, key["t"], W, H, L) if tr else None
        if T is not None:
            c, k, sure = T
            crisp = lambda a, g: np.clip(a + g * (a - gaussian_filter1d(a, .022 / sy, axis=0)), 0, 1)      # ref nhòe: gắt lại, chỉ theo bề ngang, nên dòng nào tách dòng đó
            z, q = crisp(c, tr.get("sharp", 1.1)), crisp(k, 1.5 * tr.get("sharp", 1.1))                      # phủ quyết định dày hay mỏng, tông chỉ quyết định màu: lam đậm vẫn là nước dày
            cut = lambda a, v: gaussian_filter(signed(a > v, sy, sx), (.8, tr.get("along", .035) / sx))                # mượt dọc dòng 3,5 cm: hết bậc thang. Bọt cuộn ngang dòng cần ngắn hơn, 1,5 cm
            room = d + tr.get("grow", 0) * np.clip((s[:, None] - lead) / .02, 0, 1)                 # grow: ref loang vào lòng rộng hơn đường chấm tay mấy mét. Chỉ nới phía trong, phía ngoài là cảnh
            near = np.clip(.5 + (room + .012) / .012, 0, 1)
            low = key.get("film", tr.get("film", .16))                                              # ngưỡng có nước: một số, hoặc [[phần đường, ngưỡng]…] khi chỉ một quãng cần gắt hơn
            low = np.interp((np.arange(W) + .5) / W, *np.array(low, float).T) if np.ndim(low) else low
            film = np.minimum(np.maximum(room, -.004), cut(c, low))
            film = film + key.get("bold", 0)                                                      # nét cuối chỉ dày vài điểm ảnh: mép mềm của shader ăn hết, phải nở ra trước
            deep = np.minimum(film, cut(z, tr.get("thick", .46)) + key.get("bold", 0))
            mix = lambda a, b: a + (b - a) * sure
            d, thick = np.where(near > 0, mix(d, film), d), np.where(near > 0, mix(d, deep), d)
            w, tint = mix(w, np.clip((q * z - .74) / .24, 0, 1)), mix(tint, q)
            if key.get("hand"):                                                                   # khung có hand riêng: nước đã thành nét trắng, tông đọc ra không thấp hơn nền này
                tint, w = np.maximum(tint, key["hand"][0]), np.maximum(w, np.clip((d + .004) / .008, 0, 1) * key["hand"][0])
        dist.append(d), white.append(w), body.append(thick), tone.append(tint)
    g = lambda a: np.uint8(np.clip(np.vstack(a), 0, 1) * 255 + .5)
    far = lambda a, lo: np.uint8(np.clip(.5 + .5 * np.vstack(a) / reach, lo, 1) * 255 + .5)
    Image.fromarray(np.dstack([g(white), g(tone), far(body, 0), far(dist, 1 / 255)]), "RGBA").save(Path(out) / f"{spec['id']}.png")
    return len(keys)


def splash(out, name="wt-splash", seed=5, kinds=8, steps=6, cell=(256, 340)):
    """Một chuỗi mảnh nước bay lên theo trục dọc của ô: màng gãy góc liền nhau → cổ giữa các nút hẹp lại → đứt thành mảnh nhọn → mảnh teo.
    Mỗi nút là một ngôi sao lõm cạnh: ba tới năm gai nhọn mọc phần lớn theo hướng bay, chỗ gai gặp nhau có màng. Nút tròn và dây đều nhau thì ra rễ cây, không ra nước."""
    rng = np.random.default_rng(seed)
    w, h = cell
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    X, Y = (X + .5) / w * .62 - .31, .5 - (Y + .5) / h                                # ô rộng .62, cao 1; bay lên trên
    cols = 8
    rows = -(-kinds * steps // cols)
    A, R = np.zeros((rows * h, cols * w), np.float32), np.zeros((rows * h, cols * w), np.float32)
    for q in range(kinds):
        n = int(rng.integers(3, 7))
        at = np.sort(rng.uniform(-.34, .34, n))
        at = at * .55 + np.linspace(-.33, .33, n) * .45                                # khoảng cách lúc dày lúc thưa
        bend, lean = rng.uniform(-.5, .5), rng.uniform(-.22, .22)
        side = rng.normal(0, .028, n)
        big = np.sort(rng.uniform(.35, 1, n))[::-1][np.argsort(np.abs(at - rng.uniform(-.2, .15)))]
        spikes = []                                                                  # (nút, góc, dài, nửa bề gốc, độ sáng)
        for j in range(n):
            axis = np.pi / 2 + 2 * bend * at[j]
            for a, l in ((axis, 1), (axis + np.pi, .85)):
                spikes.append((j, a + rng.normal(0, .28), l * big[j] * rng.uniform(.11, .20), big[j] * rng.uniform(.026, .040), rng.uniform(.5, .95)))
            for _ in range(int(rng.integers(1, 4))):
                spikes.append((j, axis + rng.choice([-1, 1]) * rng.uniform(.6, 1.9), big[j] * rng.uniform(.05, .13), big[j] * rng.uniform(.018, .032), rng.uniform(.35, .85)))
        neck = [(j, j + 1, rng.uniform(.25, 1), rng.uniform(-.03, .03)) for j in range(n - 1)]
        chip = [(rng.uniform(-.13, .13), rng.uniform(-.42, .42), rng.uniform(.012, .035), rng.normal(np.pi / 2, .5), rng.uniform(.004, .009)) for _ in range(int(rng.integers(3, 8)))]
        grab = lambda a, x, y: look(a, (y + .75) * 330, (x + .75) * 330)
        mid, fine = cloud(512, 512, 13, 10, rng), cloud(512, 512, 5, 4, rng)
        for m in range(steps):
            t = m / (steps - 1)
            go = .60 + .40 * (1 - (1 - t) ** 2)                                       # chuỗi giãn ra theo hướng bay
            cy = at * go
            cx = bend * (cy ** 2 - .06) * 1.2 + lean * cy + side * go
            x, y = X + .007 * grab(mid, X / go, Y / go) + .0028 * grab(fine, X / go, Y / go), Y + .009 * grab(mid, Y / go, X / go)
            E, G, web = [], [], np.interp(t, [0, .25, .6, 1], [.020, .012, .007, .004])
            def seg(x0, y0, x1, y1, r0, r1, p, g):
                dx, dy = x1 - x0, y1 - y0
                k = np.clip(((x - x0) * dx + (y - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
                E.append((r0 - r1) * (1 - k) ** p + r1 - np.hypot(x - x0 - dx * k, y - y0 - dy * k)), G.append(g - .25 * k)
            for j, a, l, r, g in spikes:
                l2, r2 = l * np.interp(t, [0, .3, 1], [.72, 1, .82]), r * np.interp(t, [0, .3, .65, 1], [1.35, .92, .62, .30])
                seg(cx[j], cy[j], cx[j] + np.cos(a) * l2, cy[j] + np.sin(a) * l2, r2, -.0015, 1.25, g)
            for i, j, r, o in neck:                                                   # cổ: hai nửa thon vào giữa, giữa đứt trước
                mx, my = (cx[i] + cx[j]) / 2 + o, (cy[i] + cy[j]) / 2
                thin = np.interp(t, [0, .25, .55, .8, 1], [.024, .010, .0035, -.004, -.012]) * r
                for e in (i, j):
                    seg(cx[e], cy[e], mx, my, big[e] * .022 * np.interp(t, [0, 1], [1.3, .35]), thin, 1.6, .6)
            for px, py, l, a, r in chip:
                if t > .1:
                    z = np.interp(t, [.1, .4, 1], [.4, 1, .45])
                    seg(px * go * 1.15, py * go * 1.1, px * go * 1.15 + np.cos(a) * l, py * go * 1.1 + np.sin(a) * l, r * z, -.001, 1.2, .9)
            E, G = np.stack(E), np.stack(G)
            top = E.max(0)
            k = np.exp((E - top) / web)
            e = top + web * np.log(k.sum(0)) * np.clip(1 + top / .05, 0, 1) * .8       # gộp mềm: chỗ gai gặp nhau có màng lõm
            c = q * steps + m
            y0, x0 = c // cols * h, c % cols * w
            A[y0:y0 + h, x0:x0 + w] = np.minimum(gaussian_filter(e, .6), np.minimum(.31 - np.abs(X), .5 - np.abs(Y)) - .006)
            R[y0:y0 + h, x0:x0 + w] = np.clip((k * G).sum(0) / k.sum(0) + .10 * grab(mid, X, Y), 0, 1)
    pair(R, A, .06).save(Path(out) / f"{name}.png")
    return cols, rows


def note(out, rows):
    """Ghi vào index.csv của thư mục tex: id trùng thì thay dòng cũ."""
    f = Path(out) / "index.csv"
    head = ["id", "file", "grid", "frames", "slots", "wrap", "why"]
    old = []
    if f.exists():
        with open(f, encoding="utf-8-sig", newline="") as h:
            r = csv.DictReader(h)
            head = list(dict.fromkeys([*(r.fieldnames or []), *head]))
            old = [q for q in r if q["id"] not in {x["id"] for x in rows}]
    with open(f, "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, head, restval="")
        w.writeheader()
        w.writerows(old + rows)


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("tiles"); p.add_argument("out"); p.add_argument("--seed", type=int, default=3)
    p = sub.add_parser("band"); p.add_argument("spec"); p.add_argument("out")
    p = sub.add_parser("splash"); p.add_argument("out"); p.add_argument("--id", default="wt-splash"); p.add_argument("--seed", type=int, default=5); p.add_argument("--kinds", type=int, default=8); p.add_argument("--steps", type=int, default=6)
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.cmd == "tiles":
        for i, f, slot, why in (("wt-strand", strand, "mask", "sợi nước, tích chập nhiễu dọc dòng chảy"), ("wt-foam", foam, "foam", "vách bọt"), ("wt-warp", warp, "warp", "nhiễu méo"), ("wt-clip", clip, "clip", "mask cắt: ô dài theo dòng, R khoảng cách tới vách, G số riêng của ô")):
            z = f(seed=a.seed)
            (z if isinstance(z, Image.Image) else grey(z)).save(Path(a.out) / f"{i}.png")
            note(a.out, [dict(id=i, file=f"{i}.png", grid="1x1", frames=1, slots=slot, wrap="Repeat", why=why)])
            print(i)
    elif a.cmd == "band":
        q = json.loads(Path(a.spec).read_text(encoding="utf-8"))
        for spec in q if isinstance(q, list) else [q]:
            n = band(spec, a.out)
            i = spec["id"]
            note(a.out, [dict(id=i, file=f"{i}.png", grid=f"1x{n}", frames=n, slots="main", wrap="Clamp", why="mỗi khung ref một hàng: khoảng cách tới mép và chỗ trắng")])
            print(f"{i}: grid [1, {n}]")
    else:
        c, r = splash(a.out, a.id, a.seed, a.kinds, a.steps)
        note(a.out, [dict(id=a.id, file=f"{a.id}.png", grid=f"{c}x{r}", frames=a.kinds * a.steps, slots="main", wrap="Clamp", why=f"{a.kinds} mảng nước, mỗi mảng {a.steps} ô từ màng tới giọt")])
        print(f"{a.id}: grid [{c}, {r}], run {a.steps}")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
