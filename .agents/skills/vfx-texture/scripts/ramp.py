"""Dải màu cho texture xám: pha màu không xỉn, dải lửa theo nhiệt độ, và soát dải có sẵn.

  python ramp.py mix "#0b1e4a" "#2f8fff" "#f4feff" [--pos 0,.45,1] [--n 7]     chèn bậc giữa pha trong OKLab
  python ramp.py mix "#ffd23a" "#2f4bff" --arc                                 hai sắc xa nhau: đi vòng theo sắc, giữ độ tươi
  python ramp.py heat [--hot 1100,3600] [--smoke "#2a2624"] [--light 7]        dải lửa theo nhiệt độ (K), kèm dải nguội
  python ramp.py check effect.json                                            mọi dải: tối dần đều không, giữa có xỉn, nhảy sắc
  python ramp.py sheet RA.png "#0b1e4a" "#2f8fff" "#f4feff"                    xem ba cách pha cạnh nhau

mix và heat in hai dòng dán được: "ramp" [[mốc, hex], …] cho bước Texture, và {pos, hot, cool} cho effect.json.
Khi nào pha kiểu nào: ../../vfx-creator/references/shader-math.md, mục Màu. Cần numpy; sheet cần thêm Pillow.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grey

# OKLab của Björn Ottosson (https://bottosson.github.io/posts/oklab/, công bố cho dùng tự do)
M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return 255 * np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


lab = lambda rgb: np.cbrt(lin(rgb) @ M1.T) @ M2.T
back = lambda k: srgb((k @ np.linalg.inv(M2).T) ** 3 @ np.linalg.inv(M1).T)
chroma = lambda k: np.hypot(k[..., 1], k[..., 2])
hue = lambda k: np.degrees(np.arctan2(k[..., 2], k[..., 1]))


def bow(x, pos, K):
    """Đi vòng quanh trục xám: độ sáng, độ tươi, góc sắc nội suy riêng, góc theo chiều ngắn."""
    H = np.unwrap(np.radians(hue(K)))
    L, C, H = (np.interp(x, pos, v) for v in (K[:, 0], chroma(K), H))
    return np.stack([L, C * np.cos(H), C * np.sin(H)], -1)


def blend(pos, col, n, arc=False):
    """Chèn bậc giữa các mốc theo đường thẳng trong OKLab. Mốc người dùng đặt giữ nguyên màu."""
    x = sorted({round(float(v), 3) for v in [*pos, *np.linspace(pos[0], pos[-1], n)]})
    K = lab(col)
    if arc:
        return x, back(bow(x, pos, K))
    return x, back(np.stack([np.interp(x, pos, K[:, i]) for i in range(3)], -1))


def body(T):
    """Màu vật đen ở nhiệt độ T (K), độ sáng 1. Khớp đa thức quỹ tích Planck của Kim và cộng sự (2002)."""
    t = 1e3 / min(max(T, 1667.), 25000.)                              # công thức chỉ khớp từ 1667 K
    x = -.2661239 * t ** 3 - .2343589 * t ** 2 + .8776956 * t + .179910 if T <= 4000 else -3.0258469 * t ** 3 + 2.1070379 * t ** 2 + .2226347 * t + .240390
    y = (-1.1063814 * x ** 3 - 1.34811020 * x ** 2 + 2.18555832 * x - .20219683 if T <= 2222 else
         -.9549476 * x ** 3 - 1.37418593 * x ** 2 + 2.09137015 * x - .16748867 if T <= 4000 else
         3.0817580 * x ** 3 - 5.87338670 * x ** 2 + 3.75112997 * x - .37001483)
    X = np.array([x / y, 1., (1 - x - y) / y])
    c = np.array([[3.2404542, -1.5371385, -.4985314], [-.9692660, 1.8760108, .0415560], [.0556434, -.2040259, 1.0572252]]) @ X
    c = np.clip(c, 0, None)
    if T < 1667:                                                      # lửa sắp tắt: lục rút trước, còn đỏ
        c[1] *= (max(T, 800) - 800) / 867 * .8 + .2
    return c / c.max()


def heat(lo, hi, n, smoke, light):
    """HDR của lửa ở từng bậc xám. Lửa vàng trắng ở lõi vì quá sáng, không vì nhiệt độ: đỏ chạm trần trước, rồi lục, rồi lam."""
    x = np.linspace(0, 1, n)
    T = lo * (hi / lo) ** x                                           # nhiệt độ chia theo tỉ lệ, không chia đều
    hot = np.array([body(t) for t in T]) * (light * (T / hi) ** 3.2)[:, None]      # vật thật sáng theo mũ 4; mũ 3,2 để bậc tối còn đọc được
    s = lab(grey.rgbs([smoke]))[0]
    cool = lin(back(np.stack([s * [.55 + .75 * v, 1, 1] for v in x])))             # cùng một sắc khói, chỉ khác sáng tối
    return [round(float(v), 3) for v in x], hot, cool, T


def show(pos, hdr, cool=None):
    row = lambda c: [[t, [[round(float(v), 4) for v in q] for q in c]] for t in (0, 1)]
    print('"ramp":', json.dumps([[p, h] for p, h in zip(pos, grey.hexes(shown(hdr)))]))
    print('"ramp":', json.dumps({"pos": pos, "hot": row(hdr), **({"cool": row(cool)} if cool is not None else {})}))


def judge(pos, col):
    """Lời báo cho một dải: màu 0..255 ở từng mốc."""
    K, say = lab(col), []
    L, C = K[:, 0], chroma(K)
    if (np.diff(L) < -.012).any():
        i = int(np.argmin(np.diff(L)))
        say.append(f"độ sáng tụt giữa mốc {pos[i]:g} và {pos[i + 1]:g}: chỗ sáng trên texture lại ra tối, bậc vẽ bị đảo")
    if L.max() - L.min() < .28:
        say.append(f"cả dải chỉ rộng {L.max() - L.min():.2f} độ sáng: hình sẽ phẳng")
    for i in range(len(pos) - 1):
        a, b = K[i], K[i + 1]
        if min(C[i], C[i + 1]) < .04:
            continue
        turn = abs((hue(b) - hue(a) + 180) % 360 - 180)
        mid = lab([grey.tint(np.array([.5]), [0, 1], col[i:i + 2])[0]])[0]                    # đúng cách nội suy sRGB
        if turn > 60 and chroma(mid) < .72 * min(C[i], C[i + 1]):
            say.append(f"giữa mốc {pos[i]:g} và {pos[i + 1]:g} xỉn xám (sắc lệch {turn:.0f}°): chèn bậc giữa bằng mix, sắc xa thì mix --arc")
        elif turn > 95:
            say.append(f"nhảy sắc {turn:.0f}° giữa mốc {pos[i]:g} và {pos[i + 1]:g}: hai chất khác nhau, tách hai lớp")
    hues = [hue(k) for k, c in zip(K, C) if c > .04]
    if len(hues) > 1 and max(abs((h - hues[0] + 180) % 360 - 180) for h in hues) < 6:
        say.append("cùng một sắc từ tối tới sáng: ra nhựa. Xoay sắc 15–25° giữa hai đầu")
    return say


def shown(c):
    """HDR tuyến tính của effect.json về màu trên màn hình, ngược với grey.linear."""
    c = np.asarray(c, float)
    y = np.where(c < .75, c, .75 + .25 * np.log1p(30 * np.maximum(c - .75, 0)) / math.log(1 + 59.25 * 30))
    return srgb(y)


def check(path):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    near = Path(path).parent / "tex" / "ramps.json"
    kept = json.loads(near.read_text(encoding="utf-8")) if near.exists() else {}
    bad = n = 0
    for L in spec.get("layers", []):
        r = (L.get("params") or {}).get("ramp")
        if not r:
            continue
        if isinstance(r, str):
            if r not in kept:
                print(f"{L['id']}: dải {r} nằm ở trang hoặc tệp khác, không đọc được")
                continue
            sets = [("", kept[r]["pos"], grey.rgbs(kept[r]["hex"]))]
        elif isinstance(r, list):
            sets = [("", [p for p, _ in r], grey.rgbs([h for _, h in r]))]
        else:
            sets = [(f" {k} tuổi {u:g}", r["pos"], shown(c)) for k in ("hot", "cool") if r.get(k) for u, c in r[k]]
        n += 1
        said = {}
        for name, pos, col in sets:
            for s in judge(pos, np.asarray(col, float)):
                said.setdefault(s, name)
        bad += bool(said)
        for s, name in said.items():
            print(f"{L['id']}{name}: {s}")
    print(f"{n} dải, {bad} dải cần xem lại.")


def sheet(out, col):
    from PIL import Image, ImageDraw
    x, pos = np.linspace(0, 1, 900), np.linspace(0, 1, len(col))
    K = lab(col)
    rows = [("thẳng trên sRGB", grey.tint(x, pos, col)),
            ("tuyến tính ánh sáng", srgb(np.stack([np.interp(x, pos, lin(col)[:, i]) for i in range(3)], -1))),
            ("OKLab (mix)", back(np.stack([np.interp(x, pos, K[:, i]) for i in range(3)], -1))),
            ("đi vòng theo sắc (mix --arc)", back(bow(x, pos, K)))]
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("segoeui.ttf", 13)
    except OSError:
        font = ImageFont.load_default()
    im = Image.new("RGB", (900, 78 * len(rows)), "#14161a")
    d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(rows):
        im.paste(Image.fromarray(np.uint8(np.repeat(np.clip(c, 0, 255)[None], 54, 0))), (0, i * 78 + 20))
        d.text((4, i * 78 + 1), t, fill="#cfd6dd", font=font)
    im.save(out)
    print(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("mix", "heat", "check", "sheet"))
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--pos")
    ap.add_argument("--n", type=int, default=7)
    ap.add_argument("--hot", default="1100,3600")
    ap.add_argument("--smoke", default="#2a2624")
    ap.add_argument("--arc", action="store_true")
    ap.add_argument("--light", type=float, default=7., help="HDR của bậc nóng nhất")
    a = ap.parse_args()
    if a.cmd == "check":
        return check(a.rest[0])
    if a.cmd == "heat":
        lo, hi = (float(x) for x in a.hot.split(","))
        pos, hot, cool, T = heat(lo, hi, a.n, a.smoke, a.light)
        print("Nhiệt độ:", " ".join(f"{t:.0f}K" for t in T))
        return show(pos, hot, cool)
    out, hx = (a.rest[0], a.rest[1:]) if a.cmd == "sheet" else (None, a.rest)
    if len(hx) < 2:
        sys.exit("Cần ít nhất hai màu hex.")
    col = grey.rgbs(hx)
    if out:
        return sheet(out, col)
    pos = [float(x) for x in a.pos.split(",")] if a.pos else list(np.linspace(0, 1, len(hx)))
    K = lab(col)
    far = max((abs((hue(q) - hue(p) + 180) % 360 - 180) for p, q in zip(K, K[1:]) if min(chroma(p), chroma(q)) > .04), default=0)
    if far > 75 and not a.arc:
        print(f"Lưu ý: hai màu liền nhau lệch sắc {far:.0f}°, pha thẳng kiểu nào cũng qua vùng xám. Thêm --arc, hoặc tự chèn một màu giữa.")
    pos, col = blend(pos, col, a.n, a.arc)
    for s in judge(pos, col):
        print("Lưu ý:", s)
    show(pos, grey.linear(col))


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    main()
