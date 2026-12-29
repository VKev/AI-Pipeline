"""Hiệu ứng màn hình làm hỏng hình nào của ref, và gỡ nó ra trước khi lấy texture, đo đường nét hay đọc dáng.

  python clean.py list INPUT_DIR                        mỗi ảnh ref: dùng được ngay, phải gỡ, chỉ dùng phần giữa, hay phải tránh
  python clean.py out  INPUT_DIR THU_MUC [--at 3,8]     ghi ảnh đã gỡ méo, gỡ lệch màu, gỡ chớp và đổi tông
  python clean.py test                                  tự thử: bóp méo một ảnh bằng đúng công thức của runtime rồi gỡ, in sai số

Đọc bước Màn hình của trang chung. Skill khác gọi: frames(b) → tình trạng từng ảnh; restore(ảnh, effects, giây) → ảnh đã gỡ.
Công thức chép theo khối HAUKY trong runtime của vfx-creator: sửa ở đó thì sửa ở đây rồi chạy lại test.

Đọc kết quả thế nào:
  sạch    lấy texture thẳng từ ảnh này.
  gỡ      sóng méo, tách màu, ép khung, chớp mờ, đổi tông: tính ngược lại được. warp.py của vfx-texture tự gỡ.
  giữa    nhiễu rìa, vạch tập trung: chỉ phần trong bán kính ghi kèm là còn nguyên.
  tránh   âm bản, hai tông, chớp trắng, nhòe: chi tiết mất hẳn. Lấy hình ở ảnh khác.
"""
import argparse, math, sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parent / "vfx-pipeline-visualization" / "scripts"))
sys.path.insert(0, str(HERE / "scripts"))
SAY = {"sach": "sạch", "go": "gỡ", "giua": "giữa", "tranh": "tránh"}
RANK = ("sach", "go", "giua", "tranh")
rgb = lambda h: np.float32([int(str(h)[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def value(q, t):
    """độ mạnh ở giây t, khớp HAUKY.at"""
    k = q.get("curve") or []
    if not k or t < k[0][0] - 1e-6 or t > k[-1][0] + 1e-6:
        return 0.
    i = max(j for j, p in enumerate(k) if p[0] <= t + 1e-6)
    if q.get("hold") or i == len(k) - 1:
        return float(k[i][1])
    (a, x), (z, y) = k[i], k[i + 1]
    return x + (y - x) * (t - a) / (z - a)


def live(effects, t):
    """mỗi loại lấy cái đang mạnh nhất, như runtime"""
    out = {}
    for q in effects or []:
        k = value(q, t)
        if k > .001 and (q["kind"] not in out or k > out[q["kind"]][1]):
            out[q["kind"]] = (q, k)
    return out


def par(q, name, d):
    v = (q.get("params") or {}).get(name)
    return d if v is None else v


def ring(q, t):
    """sóng méo: bán kính và bề dày lúc t, theo chiều cao khung"""
    c = q["curve"]
    life = min(1., max(0., (t - c[0][0]) / ((c[-1][0] - c[0][0]) or 1)))
    a, b = par(q, "radius", [.05, .7])
    return a + (b - a) * (1 - (1 - life) ** 2), max(par(q, "width", .08), .001)


def judge(effects, t, H):
    """[(id, loại, cách xử, px bị dời hoặc nhòe, câu nói)], bán kính còn sạch"""
    out, rim = [], None
    for kind, (q, k) in live(effects, t).items():
        amt = par(q, "amount", 0.) * k
        add = lambda how, px, text: out.append({"id": q.get("id", kind), "kind": kind, "how": how, "px": round(float(px), 1), "say": text})
        if kind in ("invert", "twotone") and k > .25:
            add("tranh", 0, "màu và tông bị đảo, không tính ngược được")
        elif kind == "flash" and par(q, "amount", .8) * k > .06:
            a = par(q, "amount", .8) * k
            add("tranh" if a > .65 else "go", 0, f"phủ màu {a:.0%}")
        elif kind in ("radial", "blur", "smear"):
            px = amt * H * (.25 if kind == "radial" else 1)
            if px > 1:
                add("tranh", px, f"nhòe khoảng {px:.0f} px" + (f" theo góc {par(q, 'angle', 0.):.0f}°: nét vuông góc với góc đó mất, nét dọc theo nó còn" if kind == "smear" else ": mép và nét mảnh mất"))
        elif kind == "shock" and abs(amt) * H > .75:
            w = ring(q, t)[1]
            add("tranh" if abs(amt) / w * .86 > .9 else "go", abs(amt) * H, f"hình trên vành sóng bị đẩy tới {abs(amt) * H:.0f} px")
        elif kind == "chroma" and amt * H > .75:
            add("go", amt * H, f"đỏ và lam lệch tới {amt * H * 2:.0f} px ở góc: mép có viền màu giả")
        elif kind == "zoom" and amt > .004:
            add("go", amt * H / 2, f"cả khung phóng {amt:.1%}: cỡ đo ở ảnh này lớn hơn thật")
        elif kind == "shake":
            add("sach", 0, "cả khung dời chỗ: hình còn nguyên, nhưng vị trí đọc ở ảnh này lệch vài px")
        elif kind in ("edge", "lines") and (par(q, "amount", .02) * k * H > 1 or par(q, "ink", 0) * k > .15 or kind == "lines"):
            r = par(q, "inner", .45)
            rim = r if rim is None else min(rim, r)
            add("giua", par(q, "amount", .02) * k * H if kind == "edge" else 0, f"ngoài bán kính {r:g} (1 là góc khung) bị phủ vân")
        elif kind in ("grade", "vignette") and k > .05:
            add("go", 0, "màu bị đổi, dải màu đo ở ảnh này phải gỡ trước")
    return out, rim


def frames(b):
    """tình trạng từng ảnh ref: [{image, t, state, rim, fx}]. None khi trang chưa có bước Màn hình"""
    from measure import decode, seconds
    post = b.get("post")
    if post is None:
        return None
    files = b.need("bbox")["files"]
    H = decode(b.need("bbox")["images"][0]["src"]).shape[0]
    times, _ = seconds(b, len(files))
    out = []
    for i, t in enumerate(times):
        fx, rim = judge(post.get("effects"), t, H)
        out.append({"image": i + 1, "t": round(float(t), 4), "state": max((q["how"] for q in fx), key=RANK.index, default="sach"), "rim": rim, "fx": fx})
    return out


def grid(W, H):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return (x + .5) / W, 1 - (y + .5) / H                       # uv của WebGL: gốc ở dưới trái


def shift(kind, x, y, q, k, t, W, H):
    """độ dời mà runtime cộng vào toạ độ đọc ảnh tại (x, y): sóng méo hoặc tách màu của kênh đỏ"""
    a = W / H
    cx, cy = (q.get("center") or [.5, .5])[0], 1 - (q.get("center") or [.5, .5])[1]
    dx, dy = (x - cx) * a, y - cy
    r = np.maximum(np.hypot(dx, dy), 1e-4)
    if kind == "shock":
        R, w = ring(q, t)
        m = -np.exp(-((r - R) / w) ** 2) * par(q, "amount", .03) * k
    else:
        m = par(q, "amount", .01) * k * (r / math.hypot(a / 2, .5)) ** par(q, "power", 1.5)
    return dx / r * m / a, dy / r * m


def read(im, x, y):
    H, W = im.shape[:2]
    return cv2.remap(im, np.float32(x * W - .5), np.float32((1 - y) * H - .5), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def apply(im, effects, t):
    """làm đúng như runtime: sóng méo, tách màu, ép khung, đổi tông, chớp, tối góc. Dùng để tự thử"""
    im = np.float32(im); H, W = im.shape[:2]; L = live(effects, t); x, y = grid(W, H)
    if "zoom" in L:
        z = 1 / (1 - par(L["zoom"][0], "amount", .035) * L["zoom"][1]); im = read(im, (x - .5) / z + .5, (y - .5) / z + .5)
    if "shock" in L:
        dx, dy = shift("shock", x, y, *L["shock"], t, W, H); x, y = x + dx, y + dy
    dx = dy = 0.
    if "chroma" in L:
        dx, dy = shift("chroma", x, y, *L["chroma"], t, W, H)
    c = np.stack([read(im[..., n], x + s * dx, y + s * dy) for n, s in enumerate((1, 0, -1))], -1)
    if "grade" in L:
        q, k = L["grade"]; g = c * 2 ** par(q, "exposure", 0) * rgb(par(q, "tint", "#ffffff")); g = (g - .5) * par(q, "contrast", 1) + .5
        l = g @ np.float32([.2126, .7152, .0722]); g = l[..., None] + (g - l[..., None]) * par(q, "saturation", 1); c = c + (np.maximum(g, 0) - c) * k
    if "flash" in L:
        q, k = L["flash"]; a = par(q, "amount", .8) * k; c = c * (1 - a) + rgb(par(q, "color", "#ffffff")) * a
    if "vignette" in L:
        c = c + (rgb(par(L["vignette"][0], "color", "#000000")) - c) * corner(L["vignette"], W, H)[..., None]
    return np.clip(c, 0, 1)


def corner(pair, W, H):
    q, k = pair; x, y = grid(W, H); r = np.hypot((x - .5) * W / H, y - .5) / math.hypot(W / H / 2, .5)
    s = np.clip((r - par(q, "inner", .45)) / max(.01, par(q, "soft", .55)), 0, 1); return s * s * (3 - 2 * s) * par(q, "amount", .6) * k


def restore(im, effects, t):
    """ảnh RGB 0..1 của ref ở giây t → ảnh như khi chưa có hiệu ứng màn hình. Loại không tính ngược được thì để nguyên"""
    c = np.float32(im); H, W = c.shape[:2]; L = live(effects, t)
    if "vignette" in L:
        a = np.minimum(corner(L["vignette"], W, H), .9)[..., None]; c = (c - rgb(par(L["vignette"][0], "color", "#000000")) * a) / (1 - a)
    if "flash" in L:
        q, k = L["flash"]; a = min(.9, par(q, "amount", .8) * k); c = (c - rgb(par(q, "color", "#ffffff")) * a) / (1 - a)
    if "grade" in L:
        q, k = L["grade"]; v = c.copy()                          # lặp tìm màu gốc: đổi tông là phép trộn nên không đảo thẳng được khi độ mạnh dưới 1
        for _ in range(12):
            g = v * 2 ** par(q, "exposure", 0) * rgb(par(q, "tint", "#ffffff")); g = (g - .5) * par(q, "contrast", 1) + .5
            l = g @ np.float32([.2126, .7152, .0722]); g = l[..., None] + (g - l[..., None]) * par(q, "saturation", 1)
            gain = np.maximum(1 + k * (2 ** par(q, "exposure", 0) * par(q, "contrast", 1) - 1), .15); v = v + (c - (v + (np.maximum(g, 0) - v) * k)) / gain * .9
        c = v
    c = np.clip(c, 0, 1)
    if not {"shock", "chroma", "zoom"} & set(L):
        return c
    x, y = grid(W, H)
    if "zoom" in L:
        z = 1 / (1 - par(L["zoom"][0], "amount", .035) * L["zoom"][1]); x, y = (x - .5) * z + .5, (y - .5) * z + .5
    out = []
    for n, s in enumerate((1, 0, -1)):
        px, py = x, y
        if "chroma" in L and s:
            for _ in range(8):
                dx, dy = shift("chroma", px, py, *L["chroma"], t, W, H); px, py = x - s * dx, y - s * dy
        if "shock" in L:
            ax, ay = px, py
            for _ in range(40):
                dx, dy = shift("shock", px, py, *L["shock"], t, W, H); px, py = .5 * px + .5 * (ax - dx), .5 * py + .5 * (ay - dy)
        out.append(read(c[..., n], px, py))
    return np.clip(np.stack(out, -1), 0, 1)


def test():
    H, W = 360, 640; y, x = np.mgrid[0:H, 0:W].astype(np.float32); base = np.full((H, W, 3), .16, np.float32); base[((x // 32 + y // 32) % 2) > 0] = .3
    for cx, cy, r, c in ((180, 120, 50, (1, .85, .4)), (330, 190, 80, (1, .4, .1)), (500, 250, 40, (.9, .9, 1))):
        base[np.hypot(x - cx, (y - cy) * 1.3) < r * (1 + .25 * np.sin(np.arctan2(y - cy, x - cx) * 7))] = c
    base = cv2.GaussianBlur(base, (0, 0), .8); one = [[0, 1], [1, 1]]; ok = True
    for name, E in (("sóng méo", [{"kind": "shock", "curve": one, "params": {"amount": .03, "width": .1, "radius": [.2, .5]}, "center": [.5, .5]}]),
                    ("tách màu", [{"kind": "chroma", "curve": one, "params": {"amount": .012}, "center": [.4, .5]}]), ("ép khung", [{"kind": "zoom", "curve": one, "params": {"amount": .05}}]),
                    ("đổi tông", [{"kind": "grade", "curve": [[0, .7], [1, .7]], "params": {"exposure": -.6, "saturation": .6, "tint": "#ffd0b0"}}]), ("chớp 40%", [{"kind": "flash", "curve": one, "params": {"amount": .4, "color": "#ffeecc"}}]),
                    ("tối góc", [{"kind": "vignette", "curve": one, "params": {"amount": .6}}])):
        E.append({"kind": "chroma", "curve": one, "params": {"amount": .006}, "center": [.5, .5]}) if name == "sóng méo" else None
        hit = apply(base, E, .5); back = restore(hit, E, .5); s = np.s_[24:-24, 40:-40]; a, b = float(np.abs(hit - base)[s].mean() * 255), float(np.abs(back - base)[s].mean() * 255); good = b < max(1.2, a * .25); ok &= good
        print(f"{'ĐẠT ' if good else 'HỎNG'} {name:10} lệch {a:5.1f}/255 trước khi gỡ, còn {b:4.1f}/255 sau khi gỡ")
    return ok


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("list"); q.add_argument("folder")
    q = sub.add_parser("out"); q.add_argument("folder"); q.add_argument("to", type=Path); q.add_argument("--at", default="", help="số thứ tự ảnh, cách nhau dấu phẩy")
    sub.add_parser("test"); a = ap.parse_args()
    if a.cmd == "test":
        sys.exit(0 if test() else 1)
    from book import Book, stop
    b = Book(a.folder); b.need("post"); F = frames(b)
    if a.cmd == "list":
        return tell(F)
    from measure import decode
    want = {int(v) for v in a.at.split(",") if v}; a.to.mkdir(parents=True, exist_ok=True); n = 0
    if a.to.resolve() == Path(a.folder).resolve() or ".output" in a.to.parts:
        stop("ghi vào thư mục tạm, không ghi đè ảnh ref")
    for q, im in zip(F, b.need("bbox")["images"]):
        if want and q["image"] not in want or not want and q["state"] not in ("go", "giua"):
            continue
        c = restore(cv2.cvtColor(decode(im["src"]), cv2.COLOR_BGR2RGB).astype(np.float32) / 255, b.get("post")["effects"], q["t"]); n += 1
        cv2.imencode(".png", cv2.cvtColor(np.uint8(c * 255 + .5), cv2.COLOR_RGB2BGR))[1].tofile(str(a.to / f"{q['image']:03d}.png"))
    print(f"{n} ảnh đã gỡ, ở {a.to}")


def tell(F):
    """in gọn: ảnh nào phải gỡ, chỉ dùng phần giữa, phải tránh"""
    for k in RANK[:0:-1]:
        mine = [q for q in F if q["state"] == k]
        if mine:
            print(f"{SAY[k].upper()}: ảnh {', '.join(str(q['image']) for q in mine)}")
            for w in {f"{x['id']} {x['kind']}: {x['say']}": 1 for q in mine for x in q["fx"] if x["how"] != "sach"}:
                print("   ", w)
    print(f"SẠCH: {sum(q['state'] == 'sach' for q in F)} trên {len(F)} ảnh lấy texture được ngay")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
