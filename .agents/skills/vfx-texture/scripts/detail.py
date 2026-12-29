"""Đo chỗ nào dày chi tiết, chỗ nào giản lược (stylized), chỗ nào nhòe, và cả khung có bị nhòe theo một hướng không.

  python detail.py read    INPUT_DIR TAM/detail.json [--out TAM/detail.png] [--part A,B]   từng part ở khung nó rõ nhất
  python detail.py picture ANH.png [--box x,y,w,h] [--out TAM/mot.png]                     một ảnh bất kỳ
  python detail.py smear   KHUNG_DIR [--from 80 --to 90]                                   đốm sáng kéo vạch cùng một hướng: camera rung nhòe
  python detail.py compare KHUNG_REF KHUNG_DUNG [--box x,y,w,h] [--from a --to b]          bản dựng giàu nét bằng mấy phần ref

Ba màu trên ảnh ra: đỏ là dày nét nhỏ, lục là mảng phẳng có mép (giản lược), lam là loang mềm. Không tô là nền.
Nhìn vào đâu: đỏ nằm ở phần nào của hình thì vẽ kỹ phần đó, lục thì để phẳng, đừng rải nét đều. Lam thì để shader hoặc blur lo.
`compare` cho hai số khác nhau. Lượng nét: dưới 0,75 ở vùng đỏ là nghèo nét hơn ref, quay lại texture, đừng tăng sáng; trên 1,3 là gắt hơn ref.
Nét đúng chỗ: hai bản cùng lượng nét mà số này thấp thì nét rải bừa, sai số nhánh, sai chỗ rách.
Không thấy được: nét đó thuộc part nào khi hai part đè nhau. Việc đó là của vfx-parts.
Cần Pillow, numpy.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
RED, GREEN, BLUE = (255, 70, 60), (70, 220, 110), (70, 140, 255)
WHERE = {(0, 0): "trên trái", (1, 0): "trên giữa", (2, 0): "trên phải", (0, 1): "giữa trái", (1, 1): "chính giữa", (2, 1): "giữa phải", (0, 2): "dưới trái", (1, 2): "dưới giữa", (2, 2): "dưới phải"}


def soft(a, s):
    """Làm mềm bằng hai lần cộng dồn hộp mỗi chiều, đủ gần Gauss và không cần thư viện ngoài."""
    r = max(1, int(round(s * 1.2)))
    for ax in (0, 1):
        for _ in range(2):
            p = np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], "edge").cumsum(ax, dtype=np.float64)
            n = a.shape[ax]
            a = (np.take(p, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(p, range(n), ax)) / (2 * r + 1)
    return a.astype(np.float32)


def grey(p):
    return np.asarray(Image.open(p).convert("RGB"), np.float32).max(-1) if not isinstance(p, np.ndarray) else p.max(-1)


def layers(rgb):
    """Độ dày nét nhỏ, và ba mặt nạ dày, phẳng, mềm.

    Nét đo trên cả ba kênh. Đo riêng kênh sáng nhất thì effect lam sai hẳn: kênh lam bão hòa ở cả quầng lẫn mảng trắng nên nét biến mất,
    chỉ còn nhiễu nén của video, và bản dựng sạch nhiễu bị báo nghèo nét. Dải 0,6 tới 2,5 px giữ nét, bỏ bớt nhiễu từng điểm ảnh.
    """
    rgb = np.asarray(rgb, np.float32)
    fine = np.sqrt(soft(sum((soft(rgb[..., k], .6) - soft(rgb[..., k], 2.5)) ** 2 for k in range(3)) / 3, 3))
    base = soft(rgb.max(-1), 2.5)
    gy, gx = np.gradient(soft(rgb.mean(-1), 2.5))
    slope = np.hypot(gx, gy)
    dark = np.percentile(base, 10)
    lit = base > dark + max(12, .12 * (np.percentile(base, 99) - dark))
    top = max(4., .3 * np.percentile(fine, 98))
    dense = fine > top
    flat = lit & ~dense & (slope < 1.1)
    return fine, dense, flat, lit & ~dense & ~flat


def place(mask):
    """Chín ô của hộp, ô nào chứa nhiều nhất."""
    h, w = mask.shape
    q = {(i, j): mask[j * h // 3:(j + 1) * h // 3, i * w // 3:(i + 1) * w // 3].mean() for i in range(3) for j in range(3)}
    best = sorted(q, key=q.get, reverse=True)
    return [WHERE[k] for k in best[:3] if q[k] > .5 * q[best[0]] and q[k] > .04]


def width(g, dense):
    """Bề rộng nét sáng trong vùng dày: số điểm ảnh liền nhau trên nửa độ chênh, lấy chiều hẹp hơn."""
    top = g - soft(g, 6)
    m = (top > .5 * np.percentile(top[dense], 95)) & dense if dense.any() else dense
    if m.sum() < 12:
        return None
    run = []
    for a in (m, m.T):
        r = np.zeros(a.shape, np.int32)
        for line, o in zip(a, r):
            e = np.flatnonzero(np.diff(np.r_[0, line.astype(np.int8), 0]))
            for s, t in zip(e[::2], e[1::2]):
                o[s:t] = t - s
        run.append(r)
    return float(np.median(np.minimum(run[0], run[1].T)[m]))


def describe(rgb):
    g = np.asarray(rgb, np.float32).mean(-1)
    fine, dense, flat, mild = layers(rgb)
    lit = max(1, (dense | flat | mild).sum())
    return {"dense": round(float(dense.sum() / lit), 2), "plain": round(float(flat.sum() / lit), 2), "soft": round(float(mild.sum() / lit), 2),
            "stroke": width(g, dense), "at": {"dense": place(dense), "plain": place(flat), "soft": place(mild)}}, (dense, flat, mild)


def paint(rgb, masks, k):
    a = rgb.astype(np.float32).copy()
    for m, c in zip(masks, (RED, GREEN, BLUE)):
        a[m] = a[m] * .45 + np.array(c) * .55
    pair = np.hstack([rgb, a]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(pair).resize((pair.shape[1] * k // 100, pair.shape[0] * k // 100), Image.LANCZOS)


def say(name, d):
    at = lambda k: ", ".join(d["at"][k]) or "rải rác"
    pen = f", nét rộng {d['stroke']:.0f} px" if d["stroke"] else ""
    return (f"{name}: dày nét {d['dense']:.0%} ({at('dense')}{pen}) | giản lược {d['plain']:.0%} ({at('plain')}) | mềm {d['soft']:.0%} ({at('soft')})")


def crop(a, box):
    if not box:
        return a
    x, y, w, h = box
    return a[max(0, y):y + h, max(0, x):x + w]


def read(o):
    sys.path.insert(0, str(HERE.parents[1] / "vfx-pipeline-visualization" / "scripts"))
    import texture as T
    b = T.Book(o.folder)
    p, tracks, shots = b.need("parts"), {t["id"]: t for t in b.need("bbox")["tracks"]}, T.pictures(b)
    want = set(o.part.split(",")) if o.part else None
    out, rows = {}, []
    for q in p["parts"]:
        if want and q["id"] not in want:
            continue
        k, box = T.region(q, tracks)
        if k is None or min(box[2:]) < 12:
            continue
        x, y, w, h = (int(v) for v in box)
        m = max(4, int(.08 * max(w, h)))
        a = crop(shots[k], [x - m, y - m, w + 2 * m, h + 2 * m])
        d, masks = describe(a)
        out[q["id"]] = {"image": k + 1, "box": [x, y, w, h], **d}
        print(say(f"{q['id']} {q.get('name', '')} (ảnh {k + 1})", d))
        rows.append((q["id"], paint(a, masks, max(20, min(300, int(26000 / max(a.shape[1], a.shape[0])))))))
    Path(o.plan).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if o.out and rows:
        W, H, cols = 540, 290, 3
        S = Image.new("RGB", (W * cols, H * -(-len(rows) // cols)), (18, 18, 20))
        for n, (i, im) in enumerate(rows):
            im.thumbnail((W - 12, H - 28))
            S.paste(im, (n % cols * W + 6, n // cols * H + 22))
            ImageDraw.Draw(S).text((n % cols * W + 8, n // cols * H + 6), i, fill=(255, 230, 120))
        S.save(o.out)
        print("ảnh:", o.out)
    print("Chép ý vào `where` của từng part: dense, plain, soft. Số này chỉ nói ở đâu nhiều nét, tên của nét thì phải nhìn.")


def picture(o):
    a = crop(np.asarray(Image.open(o.src).convert("RGB")), [int(v) for v in o.box.split(",")] if o.box else None)
    d, masks = describe(a)
    print(say(Path(o.src).name, d))
    if o.out:
        paint(a, masks, 200 if a.shape[1] < 700 else 100).save(o.out)


def spots(g):
    """Các đốm sáng nhỏ rời nhau: hướng và độ kéo dài của từng đốm."""
    g = soft(g, .8)                                                                   # nối các vạch bị nén ảnh hay xen dòng cắt vụn
    t = g - soft(g, 7)
    m = t > max(28, .45 * np.percentile(t, 99.8))
    seen, out = np.zeros(m.shape, bool), []
    for y, x in zip(*np.where(m)):
        if seen[y, x]:
            continue
        stack, pts = [(y, x)], []
        seen[y, x] = True
        while stack and len(pts) < 400:
            v, u = stack.pop()
            pts.append((v, u))
            for dv in (-1, 0, 1):
                for du in (-1, 0, 1):
                    a, b = v + dv, u + du
                    if 0 <= a < m.shape[0] and 0 <= b < m.shape[1] and m[a, b] and not seen[a, b]:
                        seen[a, b] = True
                        stack.append((a, b))
        if 5 <= len(pts) <= 220:
            q = np.array(pts, float)
            w, v = np.linalg.eigh(np.cov(q.T) + np.eye(2) * .08)
            out.append((math.degrees(math.atan2(v[0, 1], v[1, 1])) % 180, math.sqrt(w[1] / w[0]), 4 * math.sqrt(w[1])))
    return out


def frames(d, o):
    fs = sorted(p for p in Path(d).iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
    num = lambda p: int("".join(c for c in p.stem if c.isdigit()) or 0)
    return {num(p): p for p in fs if (o.lo is None or num(p) >= o.lo) and (o.hi is None or num(p) <= o.hi)}


def smear(o):
    hit = []
    for n, p in frames(o.src, o).items():
        S = spots(grey(p))
        long = [s for s in S if s[1] > 1.7]
        if len(S) < 15 or len(long) < 8:
            print(f"{n}: {len(S)} đốm, {len(long)} đốm kéo dài: không đủ để kết luận")
            continue
        w = np.array([(s[1] - 1) * min(s[2], 24) for s in long])                       # vạch dài, rõ nói nhiều hơn đốm hơi méo
        v = (w * np.exp(2j * np.radians([s[0] for s in long]))).sum() / w.sum()
        r, a = abs(v), math.degrees(np.angle(v)) / 2 % 180
        share = len(long) / len(S)
        yes = r > .75 and share > .4
        print(f"{n}: {len(S)} đốm, {share:.0%} kéo dài, cùng hướng {r:.2f}, nghiêng {a:.0f}° (xuống phải), dài {np.median([s[2] for s in long]):.0f} px" + (" → CẢ KHUNG NHÒE MỘT HƯỚNG" if yes else ""))
        if yes:
            hit.append((n, a))
    if hit:
        print("Khung nhòe:", ", ".join(f"{n} ({a:.0f}°)" for n, a in hit), "\nCamera rung trong lúc phơi khung: đốm nào cũng kéo vạch song song dù bay hướng khác nhau. Hướng đổi từng khung là rung, giữ nguyên là lia máy.")
        print("Dựng: hiệu ứng `smear` của bước Màn hình cho cả khung, đừng vẽ vạch vào từng hạt. Hình đã nhấc từ khung nhòe thì mang sẵn vết nhòe, đừng nhòe thêm lần nữa.")


def match(a, b, m):
    """Nét của bản dựng có nằm đúng chỗ nét của ref không: độ trùng của phần nét nhỏ, chỉ xét trong vùng dày nét của ref."""
    if m.sum() < 50:
        return float("nan")
    x, y = (np.concatenate([(soft(q[..., k], .8) - soft(q[..., k], 4))[m] for k in range(3)]) for q in (a, b))
    return float(max(0, (x * y).sum() / math.sqrt(max(1e-6, (x * x).sum() * (y * y).sum()))))


def compare(o):
    A, B = frames(o.src, o), frames(o.build, o)
    box = [int(v) for v in o.box.split(",")] if o.box else None
    R = []
    for n in sorted(set(A) & set(B)):
        a, b = (crop(np.asarray(Image.open(q[n]).convert("RGB"), np.float32), box) for q in (A, B))
        if a.shape != b.shape:
            sys.exit(f"Dừng: khung {n} hai bên khác cỡ {a.shape[1::-1]} và {b.shape[1::-1]}")
        fa, dense, flat, mild = layers(a)
        fb = layers(b)[0]
        f = lambda m: float(np.median(fb[m] + .5) / np.median(fa[m] + .5)) if m.sum() > 50 else float("nan")
        R.append((n, f(dense), f(flat), f(mild), match(a, b, dense)))
    if not R:
        sys.exit("Dừng: hai thư mục không có số khung nào chung")
    for n, x, y, z, c in R:
        print(f"{n}: vùng dày nét ×{x:.2f} | vùng phẳng ×{y:.2f} | vùng mềm ×{z:.2f} | nét đúng chỗ {c:.0%}" + (" → nghèo nét" if x < .75 else " → gắt hơn ref" if x > 1.3 or z > 1.6 else ""))
    m = np.nanmedian([r[1:] for r in R], 0)
    print(f"trung vị {len(R)} khung: dày nét ×{m[0]:.2f}, phẳng ×{m[1]:.2f}, mềm ×{m[2]:.2f}, nét đúng chỗ {m[3]:.0%}. Đạt khi vùng dày nét từ 0,75 tới 1,3.")
    if m[3] < .5:
        print("Nét đủ nhiều hay không thì xem số đầu; nằm khác chỗ ref thì xem số cuối. Vẽ lại chứ không lấy từ ref thì số cuối thấp là thường: nhìn số nhánh, chỗ gãy, chỗ phình.")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = P.add_subparsers(dest="do", required=True)
    for name, fn, args in (("read", read, ("folder", "plan")), ("picture", picture, ("src",)), ("smear", smear, ("src",)), ("compare", compare, ("src", "build"))):
        q = sub.add_parser(name)
        for a in args:
            q.add_argument(a)
        q.add_argument("--out"), q.add_argument("--part"), q.add_argument("--box")
        q.add_argument("--from", dest="lo", type=int), q.add_argument("--to", dest="hi", type=int)
        q.set_defaults(fn=fn)
    o = P.parse_args()
    o.fn(o)
