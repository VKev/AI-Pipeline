"""Đo dấu vết của hiệu ứng màn hình trên ảnh ref hoặc trên cả video. post.py gọi tới, cũng chạy riêng được.

  python measure.py INPUT_DIR OUT.json                              đo trên bộ ảnh ref trong trang
  python measure.py INPUT_DIR OUT.json --video CLIP.mp4 --zero 13   đo mọi khung của video; --zero là khung ứng với giây 0
  python measure.py INPUT_DIR OUT.json --video CLIP.mp4 --zero 13 --range 80 215

Mỗi khung một hàng số: sáng, bạc màu, tách đỏ lam, nhiễu màu ở rìa, giống khung bên cạnh hay ngược lại, camera dời.
Cuối cùng in các dấu hiệu tìm được. Dấu hiệu là gợi ý, phải mở đúng ảnh đó ra nhìn rồi mới chốt.
"""
import argparse, base64, io, json, math, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "vfx-pipeline-visualization" / "scripts"))
from book import Book, stop

WIDE = 640                                                    # đo ở cỡ này: đủ cho độ lệch nửa điểm ảnh, đủ nhanh cho vài trăm khung
KEYS = ("lum", "corner", "sat", "bright", "mid", "sepIn", "sepMid", "sepOut", "noise", "near", "sharp", "move")


def decode(src):
    return cv2.imdecode(np.frombuffer(base64.b64decode(src.split(",", 1)[1]), np.uint8), cv2.IMREAD_COLOR)


def shrink(im):
    h, w = im.shape[:2]
    return cv2.resize(im, (WIDE, round(h * WIDE / w)), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def radius(shape, centre=(.5, .5)):
    """khoảng cách tới tâm, 1 là góc khung; kèm hướng ra ngoài"""
    h, w = shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = x - centre[0] * w, y - centre[1] * h
    r = np.hypot(dx, dy)
    return r / (math.hypot(w, h) / 2), dx / np.maximum(r, 1), dy / np.maximum(r, 1)


def split(im, centre=(.5, .5), tile=40):
    """Kênh lam nằm xa tâm hơn kênh đỏ bao nhiêu, từng ô: [(bán kính, độ lệch theo chiều cao khung, độ tin)].
    Âm nghĩa là đỏ nằm ngoài. Chỉ nhận ô có nét rõ và hai kênh cùng một hình."""
    h, w = im.shape[:2]
    R, B = cv2.GaussianBlur(im[..., 2], (0, 0), 1), cv2.GaussianBlur(im[..., 0], (0, 0), 1)
    rad, ox, oy = radius(im.shape, centre)
    out = []
    for y in range(0, h - tile + 1, tile // 2):
        for x in range(0, w - tile + 1, tile // 2):
            cy, cx = y + tile // 2, x + tile // 2
            o = np.array([ox[cy, cx], oy[cy, cx]], np.float64)
            a, s, ok = R[y:y + tile, x:x + tile], np.zeros(2), False
            sa = a.std()
            if sa < .035:
                continue
            a = (a - a.mean()) / sa
            for turn in range(4):                             # dời kênh lam theo ước lượng rồi đo tiếp phần còn lệch, để độ lệch lớn không bị đo hụt
                b = cv2.getRectSubPix(B, (tile, tile), (x + (tile - 1) / 2 + s[0], y + (tile - 1) / 2 + s[1]))
                sb = b.std()
                if sb < .035:
                    break
                b = (b - b.mean()) / sb
                ok = (a * b).mean() > (.45 if not turn else .7)
                m = (a + b) / 2
                gx, gy = cv2.Sobel(m, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(m, cv2.CV_32F, 0, 1, scale=.125)
                A = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]], np.float64)
                hold = o @ A @ o                              # có đủ nét cắt ngang hướng tỏa để thấy độ lệch không
                if not ok or hold < tile * tile * .004:
                    ok = False
                    break
                step = np.linalg.solve(A + np.eye(2) * hold * .02, np.array([(gx * (a - b)).sum(), (gy * (a - b)).sum()], np.float64))      # b(x) = F(x − s) nên a − b ≈ s·∇F
                s = s + step
                if np.hypot(*s) > tile * .4:
                    ok = False
                    break
                if np.hypot(*step) < .05:
                    break
            if ok:
                out.append((float(rad[cy, cx]), float(s @ o) / h, float(hold)))
    return out


def ring(tiles, lo, hi):
    q = sorted((s, k) for r, s, k in tiles if lo <= r < hi)
    if len(q) < 3:
        return None
    tot, acc = sum(k for _, k in q), 0
    for s, k in q:
        acc += k
        if acc >= tot / 2:
            return s


def drift(a, b, n=64):
    """Camera dời bao xa giữa hai khung, theo chiều cao khung. Chỉ tin khi nhiều ô ở rìa khung cùng dời một kiểu:
    effect chuyển động ở giữa khung không phải là camera rung. None: nền không đủ nét để biết."""
    h, w = a.shape
    a, b = (q - cv2.GaussianBlur(q, (0, 0), 8) for q in (a, b))
    win, got = cv2.createHanningWindow((n, n), cv2.CV_32F), []
    for y in (0, (h - n) // 2, h - n):
        for x in range(0, w - n + 1, (w - n) // 4):
            if y == (h - n) // 2 and n // 2 < x < w - n * 1.5:
                continue
            p, q = a[y:y + n, x:x + n], b[y:y + n, x:x + n]
            if min(p.std(), q.std()) < .006:
                continue
            (dx, dy), sure = cv2.phaseCorrelate(p, q, win)
            if sure > .25:
                got.append((dx, dy))
    if len(got) < 5:
        return None
    mid = np.median(got, axis=0)
    same = np.hypot(*(np.array(got) - mid).T) < 1
    return float(np.hypot(*mid) / h) if same.mean() > .6 else 0.0


def row(im, prev=None, centre=(.5, .5)):
    """số đo của một khung (BGR 0–1)"""
    L = im @ np.array([.0722, .7152, .2126], np.float32)
    rad, _, _ = radius(im.shape)
    hi, lo = im.max(2), im.min(2)
    t = split(im, centre)
    rb = im[..., 2] - im[..., 0]
    band = cv2.GaussianBlur(rb, (0, 0), 4) - cv2.GaussianBlur(rb, (0, 0), 28)
    out = {"lum": float(L.mean()), "corner": float(L[rad > .82].mean()), "sat": float(((hi - lo) / (hi + .02)).mean()), "bright": float((L > .7).mean()), "mid": float(((L > .2) & (L < .75)).mean()),
           "sepIn": ring(t, 0, .35), "sepMid": ring(t, .35, .65), "sepOut": ring(t, .65, 1.01), "noise": float(band[rad > .72].std()),
           "sharp": float(cv2.Laplacian(L, cv2.CV_32F).std() / (L.std() + .02)), "near": None, "move": None}
    small = cv2.resize(L, (48, 27), interpolation=cv2.INTER_AREA)
    grey = cv2.resize(L, (320, round(320 * L.shape[0] / L.shape[1])), interpolation=cv2.INTER_AREA)
    if prev is not None:
        a, b = small - small.mean(), prev[0] - prev[0].mean()
        out["near"] = float((a * b).sum() / (math.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
        out["move"] = drift(prev[1], grey)
    return out, (small, grey)


def measure(frames, times, names, centre=(.5, .5)):
    """frames: iterable ảnh BGR 8 bit. Trả {t, name, từng cột số}."""
    out, prev = {"t": [], "name": [], **{k: [] for k in KEYS}}, None
    for im, t, n in zip(frames, times, names):
        r, prev = row(shrink(im), prev, centre)
        out["t"].append(round(t, 4))
        out["name"].append(n)
        for k in KEYS:
            out[k].append(None if r[k] is None else round(r[k], 5))
    return out


def runs(on, gap=1):
    """các đoạn liền nhau True, bỏ qua lỗ dài tới gap"""
    out = []
    for i, v in enumerate(on):
        if v:
            if out and i - out[-1][1] <= gap + 1:
                out[-1][1] = i
            else:
                out.append([i, i])
    return out


def signals(m):
    """Dấu hiệu đọc từ dãy số: [{kind, i0, i1, top, t, value, text}]"""
    n, out = len(m["t"]), []
    if n < 3:
        return out
    col = lambda k: np.array([np.nan if v is None else v for v in m[k]], float)
    lum, corner, bright, mid, near, noise, sharp = (col(k) for k in ("lum", "corner", "bright", "mid", "near", "noise", "sharp"))
    name = lambda i: m["name"][i]

    def say(kind, a, b, top, value, text):
        out.append({"kind": kind, "i0": int(a), "i1": int(b), "top": int(top), "t": [m["t"][a], m["t"][b]], "value": round(float(value), 4), "text": text})
    for i in range(1, n - 1):
        c0, c1 = corner[i - 1], corner[i + 1]
        lone = min(corner[i] - max(c0, c1), (lum[i] - max(lum[i - 1], lum[i + 1])) * .6)
        if lone > .12 and max(c0, c1) < .35:                                          # nền tối bỗng sáng đúng một khung: chớp phủ hoặc âm bản
            flip = near[i] < .65 or near[i + 1] < .65                                  # chớp phủ giữ nguyên hình bên dưới nên vẫn giống khung bên; âm bản thì không
            say("invert" if flip else "flash", i, i, i, lum[i], f"khung {name(i)}: cả khung sáng {lum[i]:.2f}, hai khung bên {lum[i - 1]:.2f} và {lum[i + 1]:.2f}; góc khung {corner[i]:.2f} so với {max(c0, c1):.2f}" + (f". Hình khác khung bên (tương quan {np.nanmin(near[i:i + 2]):.2f}): xem nền tối có thành sáng, vệt sáng có thành tối không" if flip else ""))
        elif near[i] < -.25 and near[i + 1] < .3 and lum[i] > .12:
            say("invert", i, i, i, near[i], f"khung {name(i)}: sáng tối ngược với khung trước (tương quan {near[i]:.2f})")
        if mid[i] < .06 and bright[i] > .12:
            say("twotone", i, i, i, mid[i], f"khung {name(i)}: gần như chỉ có hai tông, tông giữa còn {mid[i] * 100:.0f}%")
    for a, b in runs(bright > .5):
        i = a + int(np.nanargmax(bright[a:b + 1]))
        if a > 0 and bright[a - 1] < .25:
            say("flash", a, b, i, bright[i], f"khung {name(a)} tới {name(b)}: {bright[i] * 100:.0f}% khung gần trắng")
    far = np.array([np.nan if a is None else a for a in m["sepOut"]], float)
    inn = np.array([np.nan if a is None else a for a in m["sepIn"]], float)
    grow = np.abs(far) - np.nan_to_num(np.abs(inn))
    for a, b in runs((np.abs(far) > .004) & (grow > .002), 2):
        i = a + int(np.nanargmax(np.abs(far[a:b + 1])))
        say("chroma", a, b, i, far[i], f"khung {name(a)} tới {name(b)}: gần rìa kênh lam nằm {'ngoài' if far[i] > 0 else 'trong'} kênh đỏ tới {abs(far[i]) * 100:.2f}% chiều cao khung, gần tâm {0 if np.isnan(inn[i]) else abs(inn[i]) * 100:.2f}%")
    base = np.nanpercentile(noise, 20)
    for a, b in runs(noise > max(.012, base * 2.5), 2):
        i = a + int(np.nanargmax(noise[a:b + 1]))
        say("edge", a, b, i, noise[i], f"khung {name(a)} tới {name(b)}: mảng đỏ lam ở rìa dao động {noise[i]:.3f}, lúc yên {base:.3f}")
    calm = np.nanpercentile(corner, 20)
    for a, b in runs((corner > calm + .06) | (corner < calm - .06), 1):
        if b - a >= 2:
            i = a + int(np.nanargmax(np.abs(corner[a:b + 1] - calm)))
            say("grade", a, b, i, corner[i] - calm, f"khung {name(a)} tới {name(b)}: bốn góc khung {'sáng' if corner[i] > calm else 'tối'} hơn lúc yên {abs(corner[i] - calm):.2f}")
    mv = col("move")
    for a, b in runs(np.nan_to_num(mv) > .008, 1):
        i = a + int(np.nanargmax(np.nan_to_num(mv[a:b + 1])))
        say("shake", a, b, i, mv[i], f"khung {name(a)} tới {name(b)}: cả khung dời tới {mv[i] * 100:.2f}% chiều cao giữa hai khung")
    side = np.array([np.nanmedian(np.r_[sharp[max(0, i - 3):i], sharp[i + 1:i + 4]]) for i in range(n)])
    for a, b in runs(sharp < side * .55):
        i = a + int(np.nanargmin(sharp[a:b + 1] / side[a:b + 1]))
        say("radial", a, b, i, sharp[i] / side[i], f"khung {name(i)}: nét chỉ còn {sharp[i] / side[i] * 100:.0f}% so với các khung bên cạnh, xem có nhòe tỏa tâm hay nhòe cả khung")
    return sorted(out, key=lambda q: (q["i0"], q["kind"]))


def seconds(b, n):
    """giây của từng ảnh ref: đồng hồ của bước 3D, không có thì số thứ tự"""
    k = (b.space() or {}).get("clock")
    if not k or len(k) < 2:
        return [float(i) for i in range(n)], False
    return [float(np.interp(i, [q[0] for q in k], [q[1] for q in k])) for i in range(n)], True


def pictures(b, centre=(.5, .5)):
    pics = b.get("images") or []
    if not pics:
        stop("trang chưa có ảnh ref, chạy skill vfx-bbox trước")
    t, _ = seconds(b, len(pics))
    m = measure((decode(q["src"]) for q in pics), t, [str(i + 1) for i in range(len(pics))], centre)
    return {"source": "ảnh ref", **m}


def video(path, zero=0.0, span=None, centre=(.5, .5)):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    a, z = span or (0, 10 ** 9)

    def frames():
        i = 0
        while i <= z:
            ok, im = cap.read()
            if not ok:
                return
            if i >= a:
                yield i, im
            i += 1
    got = [(i, shrink(im)) for i, im in frames()]
    if not got:
        stop(f"không đọc được khung nào từ {path}")
    m = measure(((q * 255).astype(np.uint8) for _, q in got), [(i - zero) / fps for i, _ in got], [f"f{i:03d}" for i, _ in got], centre)
    return {"source": f"video {Path(path).name}, {len(got)} khung", "fps": round(fps, 3), **m}


def tell(m):
    f = lambda v, k=100, d=2: "   –  " if v is None else f"{v * k:6.{d}f}"
    print(f"{m['source']}\n{'khung':>6} {'giây':>7}  sáng% góc%  bạc%  trắng%  giữa%  | lam ngoài đỏ, % cao: trong giữa rìa | rìa  giống  dời%")
    for i in range(len(m["t"])):
        print(f"{m['name'][i]:>6} {m['t'][i]:7.3f} {f(m['lum'][i], d=1)} {f(m['corner'][i], d=1)} {f(m['sat'][i], d=0)} {f(m['bright'][i], d=1)} {f(m['mid'][i], d=1)} | {f(m['sepIn'][i])} {f(m['sepMid'][i])} {f(m['sepOut'][i])} | {f(m['noise'][i])} {f(m['near'][i], 1)} {f(m['move'][i])}")
    print("\nDấu hiệu, phải mở ảnh ra nhìn rồi mới chốt:")
    for q in signals(m):
        print(f"  {q['kind']:9} {q['text']}")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("out", type=Path)
    ap.add_argument("--video", type=Path)
    ap.add_argument("--zero", type=float, default=0, help="số khung của video ứng với giây 0 của trang")
    ap.add_argument("--range", type=int, nargs=2, metavar=("ĐẦU", "CUỐI"))
    ap.add_argument("--centre", type=float, nargs=2, default=(.5, .5), help="tâm tỏa của độ lệch màu, 0–1 từ góc trên trái")
    a = ap.parse_args()
    m = video(a.video, a.zero, a.range, a.centre) if a.video else pictures(Book(a.folder), a.centre)
    a.out.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    tell(m)
    print(a.out)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__, 1)
    except ImportError:
        pass
    main()
