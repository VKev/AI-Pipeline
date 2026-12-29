"""Cắt một mảnh lửa, khói, bụi ra khỏi ref thành texture xám mà tông xám là THỨ TỰ NGUỘI, kèm bảng màu theo tuổi.
  python cool.py cut INPUT_DIR PART OUT_DIR [--id H1B,H2B] [--at f34] [--hot .5] [--poly x,y;x,y;…] [--size 256]
  python cool.py test
Vì sao: một khối lửa không nguội đều. Rìa đỏ trước lòng, chân tắt trước đỉnh. Vẽ xám theo độ sáng của một khung thì khối chỉ mờ đều đi.
Lấy hình ở khung rõ nhất, còn xám ở mỗi điểm là nó nguội sớm hay muộn. Khi đó bảng (tuổi × tông) đo dưới cùng mặt nạ dựng lại được từng khung.
Ra: OUT_DIR/PART-ID.png (xám + alpha), PART-ID.json {hot: [[tuổi, [màu theo tông tối → sáng]]…], replay: sai số dựng lại từng khung}.
`hot` đưa thẳng vào params.ramp.hot của lớp. Sai số dựng lại trên 0,10 thì mảnh còn lẫn part khác: quay lại vfx-parts, đừng vá ở texture.
"""
import argparse, json, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
LUM = np.float32([.114, .587, .299])
BINS, BAD = 6, .10


def heat(im):
    return im.astype(np.float32) @ LUM / 255


def shape(im, back, hot=0., area=None):
    """mặt nạ của mảnh: sáng hoặc rực hơn nền, lấy các khối lớn, mép mềm một hai điểm"""
    d = np.abs(im.astype(np.float32) - back).max(-1)
    t = min(70., max(24., cv2.threshold(np.clip(d, 0, 255).astype(np.uint8), 0, 255, cv2.THRESH_OTSU)[0] * .8))
    on = (d > t) & (heat(im) > hot)
    if area is not None:
        on &= area
    n, lab, st, _ = cv2.connectedComponentsWithStats(on.astype(np.uint8), connectivity=8)
    if n < 2:
        return np.zeros(d.shape, np.float32)
    keep = [i for i in range(1, n) if st[i, 4] > .06 * st[1:, 4].max()]
    m = np.isin(lab, keep).astype(np.float32)
    return np.clip(cv2.GaussianBlur(m, (0, 0), .9) * 1.6 - .3, 0, 1)


def order(H, m, t):
    """mỗi điểm nguội lúc nào: thời điểm độ nóng rơi quá nửa đường từ nóng nhất xuống nền. 0 sớm nhất, 1 muộn nhất"""
    H = np.stack(H); top, low = H.max(0), np.minimum(H[-1], H.min(0))
    half = np.maximum((top + low) / 2, .5 * top)
    T = np.full(top.shape, float(t[-1]) + 1, np.float32)
    done = np.zeros(top.shape, bool)
    for i in range(1, len(t)):
        hit = ~done & (H[i] < half) & (H[i - 1] >= half)
        u = (H[i - 1] - half) / np.maximum(H[i - 1] - H[i], 1e-4)
        T[hit] = (t[i - 1] + u * (t[i] - t[i - 1]))[hit]
        done |= hit
    T += .35 * (H.mean(0) - H.mean())                 # cùng một nhịp thì điểm nóng hơn đi sau
    T = cv2.medianBlur(T.astype(np.float32), 5)
    on = m > .5
    if on.sum() < 30:
        return np.zeros_like(T)
    lo, hi = np.percentile(T[on], [2, 98])
    return np.clip((T - lo) / max(hi - lo, 1e-3), 0, 1)


def table(ims, tone, m, ages):
    """màu trung vị của mỗi bậc tông ở mỗi tuổi, đo dưới đúng mặt nạ đó"""
    rows, on = [], m > .6
    edge = np.linspace(0, 1, BINS + 1)
    for im, a in zip(ims, ages):
        c = []
        for k in range(BINS):
            q = on & (tone >= edge[k]) & (tone <= edge[k + 1])
            c.append(np.median(im[q], 0) if q.sum() > 12 else None)
        good = [i for i, v in enumerate(c) if v is not None]
        c = [c[min(good, key=lambda g: abs(g - i))] for i in range(BINS)]
        rows.append([round(float(a), 3), [[round(float(v) / 255, 4) for v in x[::-1]] for x in c]])      # RGB, 0–1, sRGB
    return rows


def replay(rows, tone, k):
    c = np.array(rows[k][1], np.float32)[:, ::-1] * 255
    x = tone * (BINS - 1); i = np.clip(np.floor(x).astype(int), 0, BINS - 2); u = (x - i)[..., None]
    return c[i] * (1 - u) + c[i + 1] * u


def piece(ims, t, back, at=None, hot=0., area=None):
    """ims: cùng một ô qua các ảnh, theo thứ tự. Trả (xám, alpha, bảng, sai số từng khung)"""
    ms = [shape(im, back, hot, area) for im in ims]
    size = [q.sum() * heat(im)[q > .5].mean() if q.max() > .5 else 0 for im, q in zip(ims, ms)]
    k = int(np.argmax(size)) if at is None else at
    m = ms[k]
    ims, t = ims[k:], np.array(t[k:], float) - t[k]
    tone = order([heat(v) for v in ims], m, t) if len(ims) > 2 else cv2.normalize(heat(ims[-1]) * (m > .5), None, 0, 1, cv2.NORM_MINMAX)
    ages = t / max(t[-1], 1)
    rows, on = table(ims, tone, m, ages), m > .6
    err = [round(float(np.abs(replay(rows, tone, i)[on] - im[on]).mean() / 255), 3) for i, im in enumerate(ims)]
    return tone, m, rows, err


def save(tone, m, out, size):
    y, x = np.nonzero(m > .1)
    if not len(x):
        sys.exit("Dừng: không thấy mảnh nào sáng hơn nền trong hộp này")
    a, b, c, d = x.min(), x.max() + 1, y.min(), y.max() + 1
    s = size * .86 / max(b - a, d - c)                                # chừa mép: chạm mép ô thì hình bị cắt thẳng
    g = np.zeros((size, size), np.float32); A = g.copy()
    w, h = max(1, round((b - a) * s)), max(1, round((d - c) * s)); X, Y = (size - w) // 2, (size - h) // 2
    f = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    g[Y:Y + h, X:X + w] = cv2.resize(tone[c:d, a:b], (w, h), interpolation=f); A[Y:Y + h, X:X + w] = cv2.resize(m[c:d, a:b], (w, h), interpolation=f)
    v = (np.clip(.08 + .92 * g, 0, 1) * 255).astype(np.uint8)
    cv2.imencode(".png", np.dstack([v, v, v, (np.clip(A, 0, 1) * 255).astype(np.uint8)]))[1].tofile(str(out))


def cut(folder, part, out, ids=None, at=None, size=256, hot=0., poly=None):
    from book import Book
    from gate import Ref, hull
    b = Book(folder); r, d = Ref(b), b.need("parts")
    p = next((q for q in d["parts"] if q["id"] == part), None) or sys.exit(f"Dừng: không có part {part}")
    tr = {t["id"]: t["boxes"] for t in d["tracks"]}
    Path(out).mkdir(parents=True, exist_ok=True)
    for i, w in p["members"]:
        if ids and i not in ids:
            continue
        ks = [k for k in w if tr[i][k]]
        if len(ks) < 2:
            continue
        x, y, W, H = [int(v) for v in hull([tr[i][k] for k in ks])]
        x, y = max(x - 6, 0), max(y - 6, 0)
        ims = [r.im(k)[y:y + H + 12, x:x + W + 12] for k in ks]
        near = [k for k in range(r.n) if k not in ks and not any(tr[j][k] for j, _ in p["members"])]
        near = sorted(near, key=lambda k: min(abs(k - ks[0]), abs(k - ks[-1])))[:14]
        # nền là phần tối nhất của các ảnh quanh đó: ảnh liền trước thường đang có chớp, lấy trung vị thì lõi kem thành nền và bị khoét
        back = np.percentile([r.im(k)[y:y + H + 12, x:x + W + 12] for k in near], 12, axis=0).astype(np.float32) if len(near) > 2 else np.full(3, 40, np.float32)
        t = [r.t[k] for k in ks]
        area = None
        if poly:
            area = np.zeros(ims[0].shape[:2], np.uint8); cv2.fillPoly(area, [np.int32(poly) - [x, y]], 1); area = area > 0
        tone, m, rows, err = piece(ims, t, back, t.index(at) if at in t else None, hot, area)
        lit = heat(ims[len(ims) - len(err)]) > max(.45, hot)          # ims của khung lấy hình
        lost = float((lit & (m < .3) & (True if area is None else area)).sum() / max(lit.sum(), 1))
        save(tone, m, Path(out) / f"{part}-{i}.png", size)
        (Path(out) / f"{part}-{i}.json").write_text(json.dumps(dict(part=part, id=i, hot=rows, replay=err), ensure_ascii=False), "utf-8")
        worst = max(err)
        print("HỎNG" if worst > BAD or lost > .12 else "ĐẠT ", f"{part}-{i}.png dựng lại {len(err)} khung, sai trung bình {np.mean(err):.3f}, nặng nhất {worst:.3f}" + (": còn lẫn part khác hoặc mảnh có di chuyển" if worst > BAD else "") + (f" | mặt nạ bỏ sót {lost:.0%} điểm sáng: mảnh bị khoét, chọn --at khung khác" if lost > .12 else "") + (" | chỉ có một khung sau lúc lấy hình: chưa biết thứ tự nguội" if len(err) < 3 else ""))


def test():
    """khối nguội từ chân lên: xám phải là thứ tự nguội, và bảng màu phải dựng lại được mọi khung"""
    n, t = 120, [0, 2, 4, 6, 8, 10]
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    inside = np.hypot((x - 60) / 1.1, y - 60) < 42 + 6 * np.sin(np.arctan2(y - 60, x - 60) * 5)
    late = (100 - y) / 80                                                  # chân nguội trước
    ramp = np.float32([[30, 34, 40], [20, 20, 150], [40, 90, 245], [150, 215, 255]])   # BGR than, đỏ, cam, kem
    ims = []
    for q in t:
        h = np.clip(1.15 - .16 * q + .75 * late, 0, 1) * 3
        i = np.clip(np.floor(h).astype(int), 0, 2); u = (h - i)[..., None]
        im = ramp[i] * (1 - u) + ramp[i + 1] * u
        ims.append(np.where(inside[..., None], im, np.float32([30, 34, 40])).astype(np.float32))
    tone, m, rows, err = piece(ims, t, np.full((n, n, 3), np.float32([30, 34, 40])))
    on = cv2.erode(inside.astype(np.uint8), np.ones((7, 7))) > 0
    c = float(np.corrcoef(tone[on], late[on])[0, 1])
    assert c > .85, c
    assert max(err) < .06, err
    flat = cv2.normalize(heat(ims[0]), None, 0, 1, cv2.NORM_MINMAX)          # cách cũ: xám là độ sáng của khung đầu
    old = table(ims, flat, m, np.array(t) / 10)
    e0 = max(float(np.abs(replay(old, flat, i)[m > .6] - im[m > .6]).mean() / 255) for i, im in enumerate(ims))
    assert e0 > 2 * max(err), (e0, err)
    print(f"ĐẠT: xám đúng thứ tự nguội {c:.2f}; dựng lại sai nhiều nhất {max(err):.3f}, cách cũ (xám = độ sáng một khung) sai {e0:.3f}")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["test"]:
        test(); sys.exit()
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("cmd", choices=["cut"]); a.add_argument("folder"); a.add_argument("part"); a.add_argument("out")
    a.add_argument("--id"); a.add_argument("--at"); a.add_argument("--size", type=int, default=256)
    a.add_argument("--hot", type=float, default=0., help="độ nóng tối thiểu 0–1 của mảnh ở khung lấy hình: .45–.7 thì bỏ được quầng đỏ quanh lửa")
    a.add_argument("--poly", help="khoanh mảnh trên ảnh gốc: x,y;x,y;x,y…  dùng khi part khác đè hoặc dính sát")
    a = a.parse_args()
    cut(a.folder, a.part, a.out, set(a.id.split(",")) if a.id else None, int(a.at.lstrip("f")) if a.at else None, a.size, a.hot, [[float(v) for v in q.split(",")] for q in a.poly.split(";")] if a.poly else None)
