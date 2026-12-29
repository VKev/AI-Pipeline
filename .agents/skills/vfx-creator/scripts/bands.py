"""Bậc nhiệt: mỗi component, mỗi ảnh ref, diện tích từng bậc nóng của ref so với bản dựng.
  python bands.py measure SPEC.json PAGE.html INPUT_DIR [--only COMP,COMP]    đo và ghi `bands` vào SPEC
  python bands.py test
So màu trung bình thì cú nổ nguội trễ hai khung vẫn đạt, vì tổng sáng gần bằng nhau. Chia bậc thì thấy ngay bậc nào dư, bậc nào thiếu, và tên lỗi:
nguội muộn, nguội sớm, tắt muộn, tắt sớm, quá to, quá nhỏ. Lỗi đọc theo dãy khung chứ không theo một khung.
"""
import base64, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "vfx-pipeline-visualization" / "scripts")]
CUT = (.24, .40, .56, .72, .86)      # than, đỏ, cam, kem, cháy trắng
NAME = ("than", "đỏ", "cam", "kem", "trắng")
MEAN, WORST = 12., 26.               # lệch trung bình một component, lệch của một khung (phần trăm khung bao)


def split(a, b):
    x, y, w, h = [int(v) for v in b]
    q = a[max(0, y):y + h, max(0, x):x + w].astype(np.float32)
    v = q @ np.float32([.114, .587, .299]) / 255
    lit = (q.max(-1) - q.min(-1) > 46) | (q.min(-1) > 215)
    v = np.where(lit, v, -1)
    return np.array([((v >= lo) & (v < hi)).mean() * 100 for lo, hi in zip(CUT, (*CUT[1:], 9))])


def dark(a, b):
    """[mảng thẫm, viền quầng] tính bằng phần trăm khung bao. Năm bậc ở trên không đếm tới chỗ tối.
    Cả hai đều tối và có màu, khác nhau ở độ no: mảng thẫm là mực vẽ thật nên no màu; viền quầng là ánh sáng đỏ cộng lên sàn xám nên nhạt màu hơn"""
    x, y, w, h = [int(v) for v in b]
    q = a[max(0, y):y + h, max(0, x):x + w].astype(np.float32)
    hi, lo = q.max(-1), q.min(-1)
    on, full = (q @ np.float32([.114, .587, .299]) / 255 < CUT[0]) & (hi - lo > 46), (hi - lo) / np.maximum(hi, 1) > .72
    return [round(float((on & k).mean() * 100), 1) for k in (full, ~full)]


def lack(d):
    """d: [ref, dựng], mỗi bên [mảng, viền]. Trả về các câu lỗi"""
    (a, e), (m, f) = d
    out = []
    if a >= 2 and m < .6 * a:
        out.append(f"thiếu mảng thẫm: ref {a}%, dựng {m}%. Tìm part tối bị bỏ sót hoặc đang nằm sau lớp sáng")
    if e >= 4 and f < .4 * e:
        out.append(f"quầng cụt: viền đỏ thẫm của ref {e}%, dựng {f}%. Quầng phải loang ra tới đỏ sẫm; lõi quá nóng thì bloom ngả vàng cam, hạ hdr của lõi")
    return out


def word(r, m):
    """tên của lỗi, đọc từ hai dãy bậc"""
    R, M = r.sum(), m.sum()
    if M < R * .6 and R > 4:
        return "tắt sớm hoặc quá nhỏ"
    if M > R * 1.6 and M > 4:
        return "tắt muộn hoặc quá to"
    c = lambda v: (v @ np.arange(5)) / max(v.sum(), 1e-6)
    return "nóng hơn ref (nguội muộn)" if c(m) - c(r) > .35 else "nguội hơn ref (nguội sớm)" if c(r) - c(m) > .35 else "lệch diện tích"


def shoot(job):
    page, ts = job
    from page import Browser
    b, out = Browser(Path(page)), []
    for t in ts:
        d = b.p.evaluate("([t])=>{lab.resize(1280,720);lab.draw(t,{cam:lab.view(S.cameras.game,t),bg:'stage',person:true,post:true});return $lab.toDataURL('image/png')}", [t])
        out.append((t, base64.b64decode(d.split(",", 1)[1])))
    b.close()
    return out


def measure(spec, page, folder, only=None):
    from book import Book
    import gate
    b = Book(folder)
    r, B, d = gate.Ref(b), gate.boxes_of(b.need("parts")), b.need("parts")
    of = {p["id"]: p["group"] for p in d["parts"]}
    ts = [q["t"] for q in spec["refs"]]
    want = {}
    for i in range(min(r.n, len(ts))):
        for p, w in B.items():
            if i in w and (not only or of[p] in only):
                want.setdefault((of[p], i), []).extend(w[i])
    need = sorted({ts[i] for _, i in want})
    with ProcessPoolExecutor(4) as ex:
        got = dict(q for part in ex.map(shoot, [(str(page), need[k::4]) for k in range(4)]) for q in part)
    im = {t: cv2.imdecode(np.frombuffer(v, np.uint8), 1) for t, v in got.items()}
    out = {}
    for (g, i), bs in sorted(want.items(), key=lambda v: (v[0][0], v[0][1])):
        x, y, w, h = gate.hull(bs)
        box = (x - 10, y - 10, w + 20, h + 20)
        a, m = split(r.im(i), box), split(im[ts[i]], box)
        if a.sum() < 1.5 and m.sum() < 1.5:
            continue
        v = float(np.abs(a - m).sum())
        out.setdefault(g, []).append(dict(f=r.t[i], v=round(v, 1), ref=a.round(1).tolist(), made=m.round(1).tolist(), say=word(a, m), dark=[dark(r.im(i), box), dark(im[ts[i]], box)]))
    return {g: dict(mean=round(float(np.mean([q["v"] for q in w])), 1), worst=max(w, key=lambda q: q["v"]), n=len(w), dark=np.mean([q["dark"] for q in w], 0).round(1).tolist(), rows=w) for g, w in out.items()}


def show(R):
    for g, q in sorted(R.items(), key=lambda v: -v[1]["mean"]):
        far = sorted((z for z in q["rows"] if z["v"] > WORST), key=lambda z: -z["v"])[:4]
        print(f"{'LỆCH' if q['mean'] > MEAN or far else 'đạt '} {g:5} trung bình {q['mean']:5.1f} trên {q['n']} ảnh" + "".join(f" | f{z['f']} {z['v']:.0f} {z['say']}" for z in far) + "".join(f" | {z}" for z in lack(q["dark"])))


def test():
    y, x = np.mgrid[:200, :200]
    disc = lambda r, c: np.where((np.hypot(x - 100, y - 100) < r)[..., None], np.float32(c[::-1]), 30.).astype(np.uint8)
    a, late, small = disc(70, (252, 141, 70)), disc(70, (252, 214, 146)), disc(40, (252, 141, 70))
    s = lambda q: split(q, (0, 0, 200, 200))
    assert np.abs(s(a) - s(a)).sum() == 0
    assert "nguội muộn" in word(s(a), s(late)) and "quá nhỏ" in word(s(a), s(small))
    assert min(np.abs(s(a) - s(late)).sum(), np.abs(s(a) - s(small)).sum()) > WORST - 4
    n = disc(70, (110, 16, 14)); B_ = (0, 0, 200, 200)
    ring = np.clip(36 + np.float32([2, 3, 62]) * np.clip(1 - np.abs(np.hypot(x - 100, y - 100) - 60) / 40, 0, 1)[..., None], 0, 255)
    assert dark(n, B_)[0] > 35 and dark(n, B_)[1] < 1 and sum(dark(a, B_)) < 1 and split(n, B_).sum() < 1
    assert dark(ring, B_)[1] > 10 and dark(ring, B_)[0] < 1, dark(ring, B_)      # quầng đỏ hắt lên sàn xám không được tính là mảng tối
    assert len(lack([[5, 8], [1, 1]])) == 2 and not lack([[5, 8], [4, 5]]) and not lack([[.5, 1], [0, 0]])
    print("ĐẠT: nguội muộn và quá nhỏ đều gọi đúng tên")


def main():
    if sys.argv[1:2] == ["test"]:
        return test()
    _, _, src, page, folder, *rest = sys.argv
    spec = json.loads(Path(src).read_text("utf-8"))
    only = set(rest[rest.index("--only") + 1].split(",")) if "--only" in rest else None
    R = measure(spec, page, folder, only)
    show(R)
    if not only:
        spec["bands"] = {g: {k: q[k] for k in ("mean", "worst", "n", "dark")} | {"lack": lack(q["dark"])} | {"far": sum(z["v"] > WORST for z in q["rows"])} for g, q in R.items()}
        Path(src).write_text(json.dumps(spec, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    main()
