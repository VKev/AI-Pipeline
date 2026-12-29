"""Sinh ô nhiễu xám lát liền hai chiều cho VFX, và đo ô nhiễu có dùng được không.

  python noise.py list                               mọi công thức, dùng khi nào, tránh khi nào
  python noise.py make smoke ink OUT [--size 512] [--seed 3] [--set warp=.6 octaves=5]   vẽ vài ô vào OUT (thư mục tex/ của effect)
  python noise.py sheet OUT.png [smoke fire …]       tờ xem: ô lát 2×2, rồi tan ở 25, 50, 75%
  python noise.py even  a.png OUT/b.png              trải đều độ xám một ô có sẵn (kho hoặc tự vẽ) để làm ô tan
  python noise.py check a.png b.png … [--stock]      mép ghép, độ xám trải đều, hướng thớ, vệt lưới, số đốm trên một ô; --stock soi cả kho

make ghi nz-<tên>.png và một dòng trong OUT/index.csv, nên effect.json gọi thẳng "tex": {"erode": "nz-smoke"}.
--name đặt tên khác khi chỉ vẽ một ô. --set chỉnh số của công thức: cells, octaves, gain, weight, warp, turn, sharp, jitter, reach, give,
flip (đảo sáng tối), even (trải đều độ xám), span (bề rộng dải xám, .56 cho params.tear). `list` in số đang dùng.
Chọn công thức nào: ../references/noise.md. Cần numpy, scipy, Pillow.

Cách cộng quãng tám có trọng số, pingpong và các kiểu trả về của ô tế bào viết lại theo FastNoise Lite
(MIT, Copyright (c) 2020 Jordan Peck, Copyright (c) 2020 Contributors; https://github.com/Auburn/FastNoiseLite). Toàn văn giấy phép: ../references/licenses.md.
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# tên: (vẽ bằng gì, số mặc định, dùng khi, tránh khi)
RECIPES = {
    "smoke":   ("fbm",    dict(cells=(4, 4), octaves=5, gain=.5, weight=.35, warp=.16), "khói, bụi, sương tan; nhiễu tan vạn năng", "mảnh to rõ cạnh: ra lốm đốm"),
    "ink":     ("fbm",    dict(cells=(3, 3), octaves=4, gain=.45, weight=0., warp=.30, turn=2), "mực loang, khói cuộn, phép tối: vân bị gấp nhiều lần", "chất chảy một chiều"),
    "fire":    ("billow", dict(cells=(5, 3), octaves=4, gain=.55, weight=.5, warp=.10), "lửa, hơi nóng: múi tròn, khe tối sắc, cuộn lên theo v", "khói nguội: khe quá gắt"),
    "ridge":   ("ridged", dict(cells=(4, 4), octaves=4, gain=.5, weight=.8, warp=.08, sharp=1.6), "gân sáng, sống sóng, tia điện trong thân, dung nham", "ô tan: thủng thành sợi mì"),
    "bands":   ("bands",  dict(cells=(2, 2), octaves=2, gain=.18, weight=0., warp=.14, sharp=4.), "năng lượng xếp lớp, vân đồng mức, khiên, dầu loang", "chất tự nhiên như khói, nước"),
    "bubble":  ("cell",   dict(cells=(7, 7), jitter=1., give="near"), "bọt, sủi: còn lại chấm tròn co dần (flip=1 thì lỗ tròn mở từ giữa ô)", "vỡ thành mảnh"),
    "crack":   ("cell",   dict(cells=(6, 6), jitter=1., give="wall", sharp=.8), "nứt, vách ô băng, mạng lưới: vạch đều bề dày", "khói, lửa"),
    "shard":   ("cell",   dict(cells=(8, 8), jitter=1., give="id", even=False), "vỡ từng mảnh: mỗi ô một độ xám nên mỗi mảnh biến mất một lúc", "mép mềm: phải để ngưỡng cứng"),
    "scale":   ("cell",   dict(cells=(7, 7), jitter=.35, give="near", metric="square"), "vảy, ô số hóa, khiên công nghệ", "chất hữu cơ"),
    "caustic": ("cell",   dict(cells=(5, 5), jitter=1., give="ratio", warp=.10, sharp=2.4), "ánh nước, lưới sáng mềm", "tan"),
    "streak":  ("fbm",    dict(cells=(2, 14), octaves=4, gain=.55, weight=0., warp=.03), "vệt chém, gió, beam: thớ dọc u", "khối tròn"),
    "wisp":    ("wisp",   dict(cells=(3, 3), octaves=2, gain=.4, reach=.16), "sợi uốn theo xoáy: gió xoáy, khói lụa, năng lượng cuộn", "ô tan to"),
    "blotch":  ("fbm",    dict(cells=(2, 2), octaves=2, gain=.35, weight=0.), "mảng đậm nhạt lớn, nhân lên lớp khác để giấu lặp", "dùng một mình: quá mờ"),
}


# ---------- nhiễu gốc, lát liền ----------

def grid(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x / w, y / h


def perlin(u, v, nx, ny, rng):
    """Nhiễu gradient lặp sau nx × ny ô. Nội suy bậc năm nên đạo hàm liền, dùng làm bóng nổi không lộ ô."""
    a = rng.uniform(0, 2 * np.pi, (ny, nx)).astype(np.float32)
    gx, gy = np.cos(a), np.sin(a)
    x, y = u * nx, v * ny
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j
    sx, sy = (t * t * t * (t * (t * 6 - 15) + 10) for t in (fx, fy))

    def at(p, q):
        k, m = (i + p) % nx, (j + q) % ny
        return gx[m, k] * (fx - p) + gy[m, k] * (fy - q)
    lo = at(0, 0) * (1 - sx) + at(1, 0) * sx
    hi = at(0, 1) * (1 - sx) + at(1, 1) * sx
    return (lo * (1 - sy) + hi * sy) * 1.5                            # về khoảng −1..1


def fractal(u, v, o, rng, mode):
    """Cộng quãng tám. weight > 0: chỗ quãng trước thấp thì quãng sau nhỏ đi, nên vùng trũng phẳng, vùng cao nhiều chi tiết."""
    (nx, ny), amp, out, top = o["cells"], 1., 0., 0.
    amp = np.full(u.shape, amp, np.float32)
    weight, gain, a = o.get("weight", 0.), o.get("gain", .5), 1.
    for _ in range(int(o.get("octaves", 4))):
        n = np.clip(perlin(u, v, nx, ny, rng), -1, 1)
        if mode == "billow":
            n, lift = abs(n) * 2 - 1, abs(n)
        elif mode == "ridged":
            n = 1 - 2 * abs(n)
            lift = (n + 1) / 2
        elif mode == "bands":
            t = (n + 1) * o.get("sharp", 2.)
            t = t - np.floor(t / 2) * 2
            lift = np.where(t < 1, t, 2 - t)
            n = (lift - .5) * 2
        else:
            lift = (n + 1) / 2
        out = out + n * amp
        top += a
        amp = amp * (1 + (lift - 1) * weight) * gain
        a *= gain
        nx, ny = nx * 2, ny * 2                                       # bội số nguyên, nếu không ô không ghép liền
    return out / top


def cells(u, v, o, rng):
    """Ô tế bào: khoảng cách tới điểm gần nhất, tới vách, tỉ số hai điểm gần nhất, hoặc số riêng của ô."""
    nx, ny = o["cells"]
    px, py = (rng.random((ny, nx)).astype(np.float32) for _ in range(2))
    own = rng.permutation(nx * ny).reshape(ny, nx).astype(np.float32) / max(1, nx * ny - 1)
    j0 = o.get("jitter", 1.)
    x, y = u * nx, v * ny
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j
    far = np.full(u.shape, 9., np.float32)
    f1, f2, who, bx, by = far.copy(), far.copy(), np.zeros_like(far), np.zeros_like(far), np.zeros_like(far)
    around = [(p, q) for q in range(-2, 3) for p in range(-2, 3)]
    spot = {}
    for p, q in around:
        k, m = (i + p) % nx, (j + q) % ny
        dx, dy = p + .5 + (px[m, k] - .5) * j0 - fx, q + .5 + (py[m, k] - .5) * j0 - fy
        spot[p, q] = dx, dy
        d = np.maximum(abs(dx), abs(dy)) if o.get("metric") == "square" else np.hypot(dx, dy)
        near = d < f1
        f2 = np.where(near, f1, np.minimum(f2, d))
        who, bx, by = np.where(near, own[m, k], who), np.where(near, dx, bx), np.where(near, dy, by)
        f1 = np.minimum(f1, d)
    give = o.get("give", "near")
    if give == "id":
        return who
    if give == "near":
        return 1 - f1
    if give == "ratio":
        return (f1 / np.maximum(f2, 1e-4)) ** o.get("sharp", 1.)
    wall = far.copy()                                                 # khoảng cách thật tới đường trung trực: vạch đều bề dày, khác F2 − F1 chỗ to chỗ nhỏ
    for dx, dy in spot.values():
        ex, ey = dx - bx, dy - by
        n = np.hypot(ex, ey)
        wall = np.where(n > 1e-3, np.minimum(wall, ((dx + bx) * ex + (dy + by) * ey) / 2 / np.maximum(n, 1e-3)), wall)
    return np.clip(wall, 0, 1) ** o.get("sharp", 1.)


def pull(a, u, v):
    h, w = a.shape
    return map_coordinates(a, [v * h, u * w], order=1, mode="grid-wrap")


def wisp(u, v, o, rng):
    """Kéo nhiễu dọc đường xoáy (rot của một nhiễu cao độ). Trường xoáy không có chỗ dồn, chỗ rỗng nên sợi dày đều khắp ô."""
    h, w = u.shape
    hill = fractal(u, v, dict(cells=o["cells"], octaves=o.get("octaves", 2), gain=o.get("gain", .4)), rng, "fbm")
    gy, gx = (np.roll(hill, -1, k) - np.roll(hill, 1, k) for k in (0, 1))
    n = np.hypot(gx, gy) + 1e-6
    dx, dy = gy / n / w, -gx / n / h
    grain = gaussian_filter(rng.standard_normal((h, w)), max(1., h / 260), mode="wrap").astype(np.float32)
    steps = max(8, int(o.get("reach", .16) * h / 2))
    out, tot = grain.copy(), 1.
    for sign in (1, -1):
        x, y = u.copy(), v.copy()
        for s in range(1, steps):
            x, y = x + sign * 2 * pull(dx, x, y), y + sign * 2 * pull(dy, x, y)
            k = .5 + .5 * np.cos(np.pi * s / steps)                   # nhỏ dần về hai đầu nên sợi thon
            out += pull(grain, x, y) * k
            tot += k
    return out / tot


def even(a):
    """Trải đều độ xám: ngưỡng chạy đều thì diện tích mất đều."""
    r = np.empty(a.size, np.float32)
    r[np.argsort(a, axis=None, kind="stable")] = np.linspace(0, 1, a.size, dtype=np.float32)
    return r.reshape(a.shape)


def draw(name, size=512, seed=3, **more):
    how, o = RECIPES[name][:2]
    o = {**o, **more}
    rng = np.random.default_rng([seed, sorted(RECIPES).index(name)])
    u, v = grid(size, size)
    for _ in range(int(o.get("turn", 1)) if o.get("warp") else 0):    # méo chồng: mỗi lượt đọc trường méo ở chỗ đã méo, vân gấp lên nhau
        wu, wv = (fractal(u, v, dict(cells=(3, 3), octaves=3, gain=.5), rng, "fbm") for _ in range(2))
        u, v = u + wu * o["warp"], v + wv * o["warp"]
    u, v = u % 1, v % 1
    a = cells(u, v, o, rng) if how == "cell" else wisp(u, v, o, rng) if how == "wisp" else fractal(u, v, o, rng, how)
    if how == "ridged" and o.get("sharp"):
        a = np.clip((a + 1) / 2, 0, 1) ** o["sharp"]
    if o.get("flip"):
        a = -a
    if o.get("even", True):
        return .5 + (even(a) - .5) * o.get("span", 1.)
    return np.clip((a - a.min()) / (a.max() - a.min() + 1e-9), 0, 1)


# ---------- đo ----------

def judge(a):
    """a: 0..1. Trả về số đo và lời báo."""
    h, w = a.shape
    lines = lambda b: np.percentile(np.abs(np.diff(b, axis=0)).mean(1), 99) + 2e-3     # chỗ gắt nhất trong lòng ô, để vạch tự nhiên không bị tính là đường ghép
    edge = max(np.abs(b[0] - b[-1]).mean() / lines(b) for b in (a, a.T))
    q = np.linspace(.1, .9, 9)
    kept = np.array([(a < x).mean() for x in q])                      # ngưỡng chạy đều thì mất bao nhiêu diện tích
    lump = float(np.abs(kept - q).max())
    gy, gx = np.gradient(gaussian_filter(a, 1.2, mode="wrap"))
    xx, yy, xy = (gx * gx).mean(), (gy * gy).mean(), (gx * gy).mean()
    lean = float(np.hypot(xx - yy, 2 * xy) / (xx + yy + 1e-9))        # 0 tròn, 1 toàn thớ một chiều
    side = float(np.degrees(.5 * np.arctan2(2 * xy, xx - yy)) + 90) % 180
    ang, mag = np.arctan2(gy, gx), np.hypot(gx, gy)
    box = [mag[np.abs((ang - c + np.pi / 4) % (np.pi / 2) - np.pi / 4) < np.pi / 16].sum() for c in (0, np.pi / 4)]
    lattice = float(box[0] / (box[1] + 1e-9))                         # mép dồn theo trục hơn đường chéo: lộ lưới
    F = np.abs(np.fft.rfft2(a - a.mean())) ** 2
    ky, kx = np.fft.fftfreq(h) * h, np.fft.rfftfreq(w) * w
    r = np.hypot(*np.meshgrid(kx, ky))
    size = float((F * r).sum() / (F.sum() + 1e-9))                    # số đốm trung bình dọc một cạnh ô
    say = []
    if edge > 1.6:
        say.append("lộ đường ghép")
    if lump > .18:
        say.append(f"độ xám dồn cục: ngưỡng {q[np.abs(kept - q).argmax()]:.1f} mà đã mất {kept[np.abs(kept - q).argmax()]:.0%} diện tích, tan sẽ ào một phát")
    if lattice > 1.45 and lean < .3:
        say.append("lộ lưới ngang dọc")
    if size < 2.2:
        say.append("đốm to quá, lát ra thấy lặp ngay")
    return dict(edge=edge, lump=lump, lean=lean, side=side, lattice=lattice, size=size), say


def grey(p):
    im = Image.open(p)
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    return a[..., 3] if im.mode in ("RGBA", "LA") and np.ptp(a[..., 0]) < .02 else a[..., 0]


def check(files, stock):
    files = [Path(f) for f in files] + (sorted((ASSETS / "textures" / "noise").glob("*.png")) if stock else [])
    print(f"{'ô nhiễu':34} mép  dồn  thớ      lưới đốm")
    bad = 0
    for f in files:
        m, say = judge(grey(f))
        bad += bool(say)
        print(f"{f.stem[:34]:34} {m['edge']:3.1f}  {m['lump']:4.2f} {m['lean']:4.2f}{'@%3.0f°' % m['side'] if m['lean'] > .25 else '     '} {m['lattice']:4.2f} {m['size']:4.1f}  {'; '.join(say)}")
    print(f"{len(files)} ô, {bad} ô có điều cần biết. Dồn cục mà định làm ô erode: noise.py even, hoặc vẽ ô mới bằng make. Làm ô main, mask, warp thì không sao.")


# ---------- ghi ----------

def make(names, out, size=512, seed=3, more={}, name=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    table, rows = out / "index.csv", {}
    if table.exists():
        with open(table, encoding="utf-8-sig", newline="") as f:
            rows = {r["id"]: r for r in csv.DictReader(f)}
    head = list(next(iter(rows.values())).keys()) if rows else ["id", "file", "slots", "grid", "frames", "wrap", "foot", "even", "comp"]
    for n in names:
        a, own = draw(n, size, seed, **more), name or f"nz-{n}"
        Image.fromarray(np.uint8(np.clip(a * 255 + np.random.default_rng(1).random(a.shape) - .5, 0, 255).round())).save(out / f"{own}.png")
        rows[own] = {k: "" for k in head} | {"id": own, "file": f"{own}.png", "slots": "erode warp mask", "wrap": "Repeat"}
        m, say = judge(a)
        print(f"{own}: {RECIPES[n][2]}.{' ' + '; '.join(say) if say else ''}")
    with open(table, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, head, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows.values())


def sheet(path, names, seed, size=256):
    names = names or list(RECIPES)
    P, W = 150, 5 * 150 + 330
    im = Image.new("RGB", (W, (P + 8) * len(names) + 26), "#14161a")
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("segoeui.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    for x, t in ((8, "tên, dùng khi"), (330, "lát 2×2"), (330 + P, "một ô"), (330 + 2 * P, "tan 25%"), (330 + 3 * P, "tan 50%"), (330 + 4 * P, "tan 75%")):
        d.text((x, 4), t, fill="#9aa3ad", font=font)
    for k, n in enumerate(names):
        a, y = draw(n, size, seed), 26 + k * (P + 8)
        words, line, ty = RECIPES[n][2].split(), "", y + 26
        d.text((8, y + 2), n, fill="#ffffff", font=font)
        for w in words + [None]:
            if w is None or d.textlength(line + " " + w, font=font) > 300:
                d.text((8, ty), line, fill="#9aa3ad", font=font)
                line, ty = "", ty + 19
            line = (line + " " + w).strip() if w else line
        show = [np.tile(a, (2, 2)), a] + [np.where(a > q, .35 + .65 * a, .04) for q in (.25, .5, .75)]
        for c, b in enumerate(show):
            im.paste(Image.fromarray(np.uint8(np.clip(b, 0, 1) * 255)).resize((P - 4, P)).convert("RGB"), (330 + c * P, y))
    im.save(path)
    print(path)


def value(text):
    k, v = text.split("=", 1)
    if "," in v:
        return k, tuple(int(x) for x in v.split(","))
    try:
        v = float(v)
    except ValueError:
        return k, {"true": True, "false": False}.get(v.lower(), v)
    if k == "cells":
        return k, (int(v), int(v))
    return k, bool(v) if k == "even" else v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("list", "make", "sheet", "even", "check"))
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--set", nargs="*", default=[], metavar="số=trị")
    ap.add_argument("--name", help="tên tệp khi chỉ vẽ một ô")
    ap.add_argument("--stock", action="store_true")
    a = ap.parse_args()
    if a.cmd == "list":
        for n, (how, o, use, no) in RECIPES.items():
            print(f"{n:8} {use}. Tránh: {no}.\n{'':9}{how}: {', '.join(f'{k}={v}' for k, v in o.items())}")
        return
    if a.cmd == "check":
        return check(a.rest, a.stock)
    if a.cmd == "even":
        src = grey(a.rest[0])
        src = src + gaussian_filter(np.random.default_rng(1).standard_normal(src.shape), .8, mode="wrap") * 1e-3     # mảng bằng phẳng không xếp hạng được, rắc rất nhẹ
        Image.fromarray(np.uint8(even(src) * 255)).save(a.rest[1])
        return check([a.rest[1]], False)
    if a.cmd == "sheet":
        out, names = a.rest[0], a.rest[1:]
    else:
        *names, out = a.rest or [""]
    wrong = [n for n in names if n not in RECIPES]
    if wrong or not out or (a.cmd == "make" and not names):
        sys.exit(f"Không có công thức {', '.join(wrong) or '(chưa ghi tên)'}. Có: {', '.join(RECIPES)}. Thư mục ra đứng cuối lệnh make.")
    more = dict(value(x) for x in a.set)
    make(names, out, a.size, a.seed, more, a.name if len(names) == 1 else None) if a.cmd == "make" else sheet(out, names, a.seed)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    main()
