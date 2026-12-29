"""Thước đo giống ref: sáu số cho một vùng, và lời phán không ai tự sửa được. Dùng qua likeness.py; chạy riêng thì chỉ để thử thước.

  python alike.py test REF.png KHUNG_KE.png x,y,w,h      thước có phân biệt được không: khung kế của ref phải đạt, sáu bản làm hỏng phải trượt
  python alike.py pair REF.png DUNG.png x,y,w,h [--next KHUNG_KE.png] [--scatter]

Vì sao có tệp này: "phần trùng của chỗ khác nền" cho một cục mờ vô nghĩa 100%, bằng bản dựng thật. Số nào cũng phải đọc cạnh hai mốc:
  sàn   một cục sáng mờ cùng chỗ, cùng màu trung bình. Bản dựng không hơn hẳn nó là chưa có hình.
  trần  khung ref kế bên. Không bản dựng nào cần giống hơn thế.
"""
import argparse, sys
import cv2
import numpy as np

SCATTER = "scatter"                                                  # hạt, mảnh rải: không đòi đúng chỗ, chỉ so độ mềm, cỡ nét, màu, số đốm
LIMIT = {"shape": .5, "soft": (.6, 1.65), "fine": (.6, 1.7), "big": (.7, 1.45), "colour": 11, "light": (.8, 1.25), "haze": (.7, 1.4), "dots": (.55, 1.8)}
NAME = {"shape": "khớp hình", "soft": "độ mềm mép", "fine": "nét nhỏ", "big": "mảng lớn", "colour": "lệch màu", "light": "độ sáng", "haze": "quầng", "dots": "đốm sáng"}
CURE = {
    "shape": ("mảng, chỗ nối, khoảng trống nằm khác chỗ", ""),
    "soft": ("mép gắt hơn ref: đổi kiểu nét, thêm blur, tách lớp mềm ra riêng", "mép nhòe hơn ref: nét chưa đủ sắc"),
    "fine": ("thiếu nét nhỏ, vân trong lòng", "nét nhỏ quá nhiều, đọc ra vụn"),
    "big": ("thiếu mảng sáng tối lớn, hình phẳng", "mảng lớn gắt hơn ref"),
    "colour": ("", "sai dải màu"),
    "light": ("tối hơn ref", "sáng hơn ref"),
    "haze": ("thiếu sương, quầng loãng quanh hình", "sương, quầng quá tay"),
    "dots": ("thiếu hạt li ti", "hạt li ti quá nhiều"),
}


def _g(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def lab(im):
    return cv2.cvtColor(np.asarray(im, np.float32) / 255, cv2.COLOR_RGB2LAB)


def edge(im):
    """bề rộng mép 10–90% (điểm ảnh) ở các mép mạnh nhất. Mép sắc 1–2, mép loang 5 trở lên"""
    L = lab(im)[..., 0]
    gx, gy = cv2.Sobel(L, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(L, cv2.CV_32F, 0, 1) / 8
    g = np.hypot(gx, gy)
    ys, xs = np.where((g >= max(np.percentile(g, 88), .4)) & (g >= cv2.dilate(g, np.ones((5, 5))) - 1e-4))
    if len(ys) < 8:
        return None
    if len(ys) > 600:
        k = np.random.default_rng(1).choice(len(ys), 600, False)
        ys, xs = ys[k], xs[k]
    t = np.arange(-14, 14.01, .5, np.float32)
    nx, ny = gx[ys, xs] / g[ys, xs], gy[ys, xs] / g[ys, xs]
    P = cv2.remap(L, (xs[:, None] + nx[:, None] * t).astype(np.float32), (ys[:, None] + ny[:, None] * t).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    out, m = [], len(t) // 2
    for p in P:
        a = c = m
        while a > 0 and p[a - 1] <= p[a] + .1:
            a -= 1
        while c < len(t) - 1 and p[c + 1] >= p[c] - .1:
            c += 1
        d = p[c] - p[a]
        if d >= 5:
            q = p[a:c + 1]
            out.append((np.argmax(q >= p[a] + .9 * d) - np.argmax(q >= p[a] + .1 * d)) * .5)
    return float(np.median(out)) if len(out) >= 8 else None


def bands(im, k):
    """độ lệch sáng ở nét nhỏ và ở mảng lớn"""
    L = lab(im)[..., 0]
    return float((_g(L, .8) - _g(L, 2.2 * k)).std()), float((_g(L, 5 * k) - _g(L, 16 * k)).std())


def layout(im, k):
    """sáng và màu ở cỡ mảng vừa, đã bỏ nền chung: cái mắt dùng để nhận ra bố cục"""
    A = lab(_g(np.asarray(im, np.float32), 4 * k))
    return (A - np.stack([_g(A[..., i], 22 * k) for i in range(3)], -1)) * np.float32([1, .6, .6])


def match(a, b):
    p, q = a - a.mean((0, 1)), b - b.mean((0, 1))
    return float((p * q).sum() / max(1e-6, np.sqrt((p * p).sum() * (q * q).sum())))


def dots(im, k):
    """số đốm sáng nhỏ đứng riêng"""
    L = np.asarray(im, np.float32).max(-1)
    r = max(3, int(round(5 * k)))
    top = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    n, _, s, _ = cv2.connectedComponentsWithStats((top > 45).astype(np.uint8))
    s = s[1:]
    return int(((s[:, 4] >= 3) & (s[:, 2] <= 2.4 * r) & (s[:, 3] <= 2.4 * r) & (np.maximum(s[:, 2], s[:, 3]) <= 2.6 * np.minimum(s[:, 2], s[:, 3]))).sum())


def haze(im, bare):
    """phần ảnh chỉ hơi sáng hơn nền: sương, quầng loãng"""
    d = np.abs(_g(np.asarray(im, np.float32), 2) - _g(np.asarray(bare, np.float32), 2)).max(-1)
    return float(((d > 9) & (d <= 70)).mean())


def blob(ref):
    """mốc sàn: một cục sáng mờ cùng màu trung bình, không có hình nào"""
    a = np.asarray(ref, np.float32)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    m = np.clip(1.35 - np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)), 0, 1)[..., None]
    return np.clip(np.percentile(a, 15, (0, 1)) * (1 - m) + np.percentile(a, 85, (0, 1)) * m, 0, 255).astype(np.uint8)


def sums(im, bare, k):
    A = lab(im)
    return {"soft": edge(im), "bands": bands(im, k), "layout": layout(im, k), "lab": A, "light": float(A[..., 0].mean()), "haze": haze(im, bare), "dots": dots(im, k)}


def judge(ref, got, bare_ref, bare_got, near=None, scatter=False, wide=None):
    """ref, got: mảng RGB cùng cỡ. bare: nền khi chưa có effect. near: vùng đó ở khung ref kế. wide: bề ngang cả ảnh, để quy cỡ nét.
    → {"num": số đo, "bad": [(tên, câu)], "ok": bool, "say": một dòng}"""
    ref, got = np.asarray(ref), np.asarray(got)
    k = (wide or 1280) / 1280
    R, G, F = sums(ref, bare_ref, k), sums(got, bare_got, k), layout(blob(ref), k)
    low = max(0., match(R["layout"], F))
    top = max(match(R["layout"], layout(near, k)), low + .25, .55) if near is not None else .85      # khung kế đổi nhiều thì trần thấp, nhưng bản dựng đúng giây phải khớp hơn khung kế
    n = {"floor": round(low, 2), "ceil": round(top, 2), "raw": round(match(R["layout"], G["layout"]), 2)}
    n["shape"] = (n["raw"] - low) / max(.2, top - low)
    ratio = lambda a, b, tiny: (b + tiny) / (a + tiny)
    if R["soft"] and G["soft"]:
        n["soft"] = ratio(R["soft"], G["soft"], .5)
        n["edge"] = (round(R["soft"], 1), round(G["soft"], 1))
    n["fine"], n["big"] = ratio(R["bands"][0], G["bands"][0], .25), ratio(R["bands"][1], G["bands"][1], .5)
    q = np.linspace(.02, .98, 49)
    hue = lambda X, Y: float(np.sqrt(sum(np.mean((np.quantile(X[..., i], q) - np.quantile(Y[..., i], q)) ** 2) * w for i, w in ((0, .35), (1, 1), (2, 1)))))
    n["colour"] = hue(R["lab"], G["lab"])
    slack = min(4., .35 * hue(R["lab"], lab(near))) if near is not None else 0      # chính ref đổi màu nhanh ở khung này thì nới theo đúng chừng đó
    n["light"], n["haze"] = ratio(R["light"], G["light"], 2), ratio(R["haze"], G["haze"], .04)
    n["count"] = (R["dots"], G["dots"])
    n["dots"] = ratio(R["dots"], G["dots"], 4)
    skip = {"shape"} if scatter else set()
    if max(n["count"]) < 12:
        skip.add("dots")
    bad = []
    for c, lim in LIMIT.items():
        if c in skip or c not in n:
            continue
        v = n[c]
        if c == "shape" and v < lim:
            bad.append((c, CURE[c][0]))
        elif c == "colour" and v > lim + slack:
            bad.append((c, CURE[c][1]))
        elif isinstance(lim, tuple) and not lim[0] <= v <= lim[1]:
            bad.append((c, CURE[c][v > lim[1]]))
    say = [] if scatter else [f"khớp hình {min(1, max(0, n['shape'])):.0%}"]
    say += [f"mép {n['edge'][0]}/{n['edge'][1]} px"] if "edge" in n else []
    say += [f"nét nhỏ ×{n['fine']:.2f}", f"mảng lớn ×{n['big']:.2f}", f"lệch màu {n['colour']:.0f}", f"sáng ×{n['light']:.2f}", f"quầng ×{n['haze']:.2f}"]
    say += [f"đốm {n['count'][0]}/{n['count'][1]}"] if "dots" not in skip else []
    return {"num": {c: (round(v, 2) if isinstance(v, float) else v) for c, v in n.items()}, "bad": bad, "ok": not bad, "say": ", ".join(say)}


def spoil(im):
    """sáu cách làm hỏng một ảnh ref mà mắt nhận ra ngay"""
    a = np.asarray(im)
    f = a.astype(np.float32)
    L = lab(a)
    q = np.quantile(L[..., 0], [.3, .6, .85])
    s = np.digitize(cv2.medianBlur(a, 5).astype(np.float32).mean(-1), np.quantile(f.mean(-1), [.3, .6, .85]))
    cut = np.stack([np.median(f[s == i], 0) if (s == i).any() else np.zeros(3) for i in range(4)])[s]
    hue = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    hue[..., 0] = (hue[..., 0].astype(int) + 14) % 180
    h = a.shape[0]
    return {"cục mờ": blob(a), "cắt giấy bốn tông": cut.astype(np.uint8), "nhòe": _g(f, 6).astype(np.uint8), "lật ngang": a[:, ::-1].copy(), "lệch sắc": cv2.cvtColor(hue, cv2.COLOR_HSV2RGB), "dời một phần tư": np.roll(a, h // 4, 0)}


def test(ref, near, bare):
    """→ (đúng hết không, các dòng)"""
    rows = [("khung kế", judge(ref, near, bare, bare, near), True)] + [(n, judge(ref, q, bare, bare, near), False) for n, q in spoil(ref).items()]
    return all(r["ok"] == want for _, r, want in rows), [f"{'đúng' if r['ok'] == want else 'SAI '} {n:18} {'đạt  ' if r['ok'] else 'trượt'} {r['say']}" + (" | " + ", ".join(NAME[c] for c, _ in r["bad"]) if r["bad"] else "") for n, r, want in rows]


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("test", "pair"))
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("box", type=lambda s: [int(float(v)) for v in s.split(",")])
    ap.add_argument("--next")
    ap.add_argument("--bare", help="ảnh nền chưa có effect")
    ap.add_argument("--scatter", action="store_true")
    a = ap.parse_args()
    x, y, w, h = a.box

    def load(p):
        im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
        if im is None:
            sys.exit(f"không đọc được {p}")
        return im[y:y + h, x:x + w, ::-1].copy(), im.shape[1]
    (p, wide), (q, _) = load(a.a), load(a.b)
    bare = load(a.bare)[0] if a.bare else np.zeros_like(p) + np.percentile(p, 3, (0, 1)).astype(np.uint8)
    if a.cmd == "test":
        ok, rows = test(p, q, bare)
        print("\n".join(rows))
        sys.exit(0 if ok else 1)
    r = judge(p, q, bare, bare, load(a.next)[0] if a.next else None, a.scatter, wide)
    print("ĐẠT" if r["ok"] else "SAI", r["say"])
    for c, s in r["bad"]:
        print("  ", NAME[c] + ":", s)


if __name__ == "__main__":
    from pathlib import Path
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
