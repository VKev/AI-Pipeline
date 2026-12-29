"""Đo cảm giác: so theo thời gian, không so ảnh đứng yên. Từng khung khớp mà chạy lên vẫn khác ref thì lỗi nằm ở đây.

  python feel.py power   effect.json RA.html INPUT_DIR [--at 1,2,…]                      mỗi khung: phủ, trắng, tổng sáng, quầng loãng, độ gắt. ref / dựng. Kết quả ghi vào effect.json, publish đòi
  python feel.py glow    effect.json RA.html INPUT_DIR --layer PA1 --cut .4-.5,.6-.7 [--at 4,5,6]   mặt cắt ngang dải theo cm tính từ đỉnh: quầng loang xa tới đâu, nguội nhanh cỡ nào
  python feel.py slip    effect.json RA.html INPUT_DIR --layer PA1 [--at …] [--write MOI.json]      dải lệch ref bao nhiêu cm ở từng khúc, từng khung; --write nắn path, path2 rồi ghi ra
  python feel.py between effect.json RA.html SO.png --from 5 --to 8 [--step 4] [--box x,y,w,h]      các nhịp giữa hai khung ref, và mỗi đoạn là nước đi hay chỉ hai ảnh trộn nhau
  python feel.py cause   effect.json                                                                 mảnh nào sinh ra trước khi đầu dải quét tới chỗ nó

--at, --from, --to là số thứ tự ảnh ref đếm từ 1. Nhân vật (khối capsule nới rộng) được bỏ khỏi phép đo.
Trang quy trình chạy chậm bốn lần, nên người xem nhìn đoạn giữa hai khung nhiều gấp ba nhìn khung ref.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parent))
from closeup import Built, Eyes, Ref, curve, lay, sheet, unroll

SMALL = 454                                                        # đo ở cỡ này: nhỏ thì nhiễu nén của video mất, quầng và mảng vẫn còn


def low(im):
    im = im if isinstance(im, Image.Image) else Image.fromarray(np.asarray(im).clip(0, 255).astype(np.uint8))
    return np.asarray(im.resize((SMALL, round(im.height * SMALL / im.width)), Image.BOX), np.float32)


def power(S, B, R, at, base=None):
    print("khung  phủ             trắng           tổng sáng/1000  quầng loãng     độ gắt")
    T = []
    for f in at:
        t = R.t[f - 1]
        plate, bare = low(R.back(f)), low(B.im(t, False))
        man = binary_dilation(np.abs(bare - plate).max(-1) > 34, iterations=9)          # khối nhân vật và phần ref thò ra quanh nó
        q = []
        for a, c in ((low(R.im[f - 1]), plate), (low(B.im(t)), bare)):
            d = a - c
            up, m = np.abs(d).max(-1), ~man
            on = m & (up > 26) & (d[..., 2] > 14)
            haze = m & (d[..., 2] > 9) & (d[..., 2] <= 60) & (a.min(-1) < 205)
            g = np.hypot(*np.gradient(a.mean(-1)))
            q.append((on.sum(), (on & (a.min(-1) > 205)).sum(), np.clip(d, 0, None).mean(-1)[m & (up > 9)].sum() / 1000, haze.sum(), g[on].mean() if on.any() else 0))
        T.append(q)
        print(f"{f:4d}  " + "   ".join(f"{x:6.0f}/{y:6.0f}" if x > 50 or y > 50 else f"{x:6.1f}/{y:6.1f}" for x, y in zip(*q)))
    T = np.array(T, float)
    k = T[:, 1].sum(0) / np.maximum(T[:, 0].sum(0), 1e-6)
    print("cả đoạn, dựng/ref: " + ", ".join(f"{n} {v:.2f}" for n, v in zip(("phủ", "trắng", "tổng sáng", "quầng", "gắt"), k)))
    e = T[:, :, 2]
    n = e / np.maximum(e.max(0), 1e-6)
    print("đường năng lượng (phần của đỉnh)\n  ref  " + " ".join(f"{v:.2f}" for v in n[:, 0]) + "\n  dựng " + " ".join(f"{v:.2f}" for v in n[:, 1]))
    bad = []
    if abs(np.argmax(e[:, 0]) - np.argmax(e[:, 1])) > 0:
        bad.append(f"nhịp: ref mạnh nhất ở khung {at[int(np.argmax(e[:, 0]))]}, bản dựng ở khung {at[int(np.argmax(e[:, 1]))]}")
    for i, a, less, more in ((0, "phủ", "effect chiếm ít chỗ hơn", "effect loang rộng hơn"), (2, "tổng sáng", "tối hơn", "sáng hơn"), (3, "quầng", "thiếu sương, quầng quanh hình", "quầng quá tay"), (4, "gắt", "nhòe hơn", "mép gắt hơn: đổi kiểu nét, thêm blur, tách lớp mềm")):
        if not .8 <= k[i] <= (1.3 if i == 4 else 1.25):
            bad.append(f"{a} {k[i]:.2f} lần ref, {less if k[i] < 1 else more}")
    for t in bad:
        print("LỆCH", t)
    if len(at) == len(S["refs"]):                                      # đo đủ mọi khung mới tính; publish đòi mục này
        from likeness import seal
        S["power"] = {"seal": seal(S, base), "say": ", ".join(f"{n} {v:.2f}" for n, v in zip(("phủ", "trắng", "tổng sáng", "quầng", "gắt"), k)) + " lần ref.", "bad": bad}


def pair(S, B, R, E, L, f, **k):
    """hiệu với nền của ref và của bản dựng, trải phẳng"""
    t, e = R.t[f - 1], E.at(R.t[f - 1])
    return [unroll(a, L, t, e, **k)[0] - unroll(c, L, t, e, **k)[0] for a, c in ((R.im[f - 1], Image.fromarray(R.back(f).astype(np.uint8))), (B.im(t), B.im(t, False)))]


def glow(S, B, R, E, L, at, cuts):
    W, au, pad, rows = L["emit"]["points"][0]["wid"], (L.get("params", {}).get("aura") or [0, 0, 0, 0])[3], .7, 200
    d = (np.linspace(-pad, 1 + pad, rows) * W - au) * 100
    bins = [(-28, -18), (-18, -12), (-12, -8), (-8, -5), (-5, -2.5), (-2.5, 0), (0, 2.5), (2.5, 5), (5, 8), (8, 12), (12, 18), (18, 26)]
    print("cm từ đỉnh, âm là phía ngoài   " + " ".join(f"{(a + b) / 2:5.0f}" for a, b in bins) + "   (kênh lam cộng thêm so với nền)")
    for f in at:
        D = pair(S, B, R, E, L, f, cols=900, rows=rows, pad=pad)
        for a, b in cuts:
            for n, q in zip(("ref ", "dựng"), D):
                q = q[:, int(a * 900):int(b * 900), 2].mean(1)
                print(f"khung {f:2d}  khúc {a:.2f}-{b:.2f}  {n}   " + " ".join(f"{q[(d >= x) & (d < y)].mean():5.0f}" for x, y in bins))


def slip(S, B, R, E, L, at, write=None, N=36, rows=240, pad=.7, src=None):
    p = L["emit"]["points"][0]
    step = (1 + 2 * pad) * p["wid"] / (rows - 1)
    M, D, Q = int(.11 / step), np.full((len(at), N), np.nan), np.zeros((len(at), N))
    for a, f in enumerate(at):
        im = pair(S, B, R, E, L, f, cols=N * 40, rows=rows, pad=pad)
        for j in range(N):
            r, b = [np.stack([(lambda g: g - gaussian_filter1d(g, .09 / step))(gaussian_filter1d(i[:, j * 40:j * 40 + 40, c].mean(1), .008 / step)) for c in range(3)]) for i in im]
            if min(np.abs(b).max(), np.abs(r).max()) < 14:
                continue
            best = (-1, 0)
            for m in range(-M, M + 1):
                x, y = r[:, max(0, m):rows + min(0, m)], b[:, max(0, -m):rows + min(0, -m)]
                best = max(best, ((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-6) - abs(m) / M * .12, m))
            Q[a, j], D[a, j] = best[0], best[1] * step if best[0] > .62 else np.nan
    print(f"{L['id']}: lệch ngang, cm. dương là ref nằm sâu vào lòng hơn, chấm là không đủ giống để so")
    for a, f in enumerate(at):
        print(f"{f:4d} " + " ".join("  ." if np.isnan(v) else f"{v * 100:3.0f}" for v in D[a]))
    ok = ~np.isnan(D)
    if not ok.any():
        return print("không so được khúc nào: kiểm camera, view, hoặc dải chưa hiện ở các khung này")
    print(f"trung bình {100 * np.abs(D[ok]).mean():.1f} cm, so được {ok.sum()}/{ok.size} khúc" + (". Trên 1,5 cm thì nắn (--write), kéo thẳng lại texture (trace.py take) rồi đo lại" if np.abs(D[ok]).mean() > .015 else ""))
    if not write:
        return
    k = np.array([curve(L.get("morphCurve"), (R.t[f - 1] - p.get("delay", L.get("delay", 0))) / L["life"]) if "path2" in p else 0. for f in at])
    A, y = [], []
    row = lambda at_, v, h: (A.append(np.bincount(at_, v, 2 * N)), y.append(h))
    for a in range(len(at)):
        for j in np.flatnonzero(ok[a]):
            w = max(.2, Q[a, j])
            row([j, N + j], [w * (1 - k[a]), w * k[a]], D[a, j] * w)
    for s in (0, N):
        for j in range(N):
            row([s + j], [.35], 0)
            if 0 < j < N - 1:
                row([s + j - 1, s + j, s + j + 1], [2.2, -4.4, 2.2], 0)
    z = np.clip(np.linalg.lstsq(np.array(A), np.array(y), rcond=None)[0], -.09, .09) * .85
    for key, v in (("path", z[:N]), ("path2", z[N:])):
        if key in p:
            P = np.array(p[key], float)
            G, _ = lay(dict(L, emit={"points": [{"path": p[key], "wid": 1.}]}, morphCurve=None), 0, cols=len(P), rows=2, pad=0)
            o = G[1] - G[0]
            p[key] = (P + o / np.linalg.norm(o, axis=1, keepdims=True) * np.interp(np.linspace(0, 1, len(P)), (np.arange(N) + .5) / N, v)[:, None]).round(4).tolist()
    Path(write).write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf8")
    print("đã ghi", write)


def between(S, B, out, a, b, step, box):
    T = [r["t"] for r in S["refs"]]
    cells, tag = [], []
    x, y, w, h = box or (0, 0, *B.size)
    cut = lambda im: im.crop((x, y, x + w, y + h)).resize((620, round(620 * h / w)), Image.LANCZOS)
    print("đoạn     đi hay trộn (0: hai ảnh mờ chồng nhau, trên .5: hình thật sự đi)")
    for f in range(a, b):
        t0, t1 = T[f - 1], T[f]
        P = [B.im(t0 + (t1 - t0) * i / step) for i in range(step + 1)]
        L = [low(q) for q in P]
        far = np.abs(L[-1] - L[0]).max(-1)
        m = far > 18
        go = [np.abs(L[i] - (L[0] * (1 - i / step) + L[-1] * i / step)).max(-1)[m].mean() / far[m].mean() for i in range(1, step)] if m.any() else [0]
        v = 2 * max(go)
        print(f"{f:2d}→{f + 1:<2d}    {v:.2f}{'   TRỘN: đoạn này hình đứng yên mà mờ dần sang hình khác, cho nó trôi theo dòng' if v < .35 and far[m].size > 400 else ''}")
        cells += [cut(q) for q in P[: step if f < b - 1 else step + 1]]
        tag += [f"khung {f + i / step:.2f}" for i in range(step if f < b - 1 else step + 1)]
    sheet(cells, step, out, tag)


def cause(S):
    """đầu dải tới điểm gần nhất lúc nào, mảnh sinh lúc nào"""
    W = []
    for L in S["layers"]:
        p = L["emit"]["points"][0] if L.get("emit", {}).get("points") else {}
        if L.get("born") and "path" in p:
            q, P = np.array(L["born"], float), np.array(p["path"], float)
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            W.append((L["id"], P, p.get("delay", L.get("delay", 0)) + np.interp(d / d[-1], q[:, 0], q[:, 1])))
    if not W:
        return print("không có dải nào ghi `born`: phép này chỉ dùng cho cú quét")
    head = min(w[2].min() for w in W)
    W = [w for w in W if w[2].min() < head + .08]                   # dải phụ sinh sau (dòng bện, lá cuối) không phải thứ quét tới
    n = bad = 0
    for L in S["layers"]:
        if L.get("family") not in ("splash", "gradient") or L.get("orient") == "held":
            continue
        for i, p in enumerate(L["emit"].get("points", [])):
            c = p["track"][0][1] if "track" in p else p.get("at")
            if c is None:
                continue
            n += 1
            t = p.get("delay", L.get("delay", 0))
            near = [(float(T[j]), k) for k, P, T in W for r in [np.linalg.norm(P - c, axis=1)] for j in [int(np.argmin(r))] if r[j] < .6]
            when, who = min(near) if near else (head, None)         # nhiều dải đi qua thì tính dải tới trước; xa mọi dải thì chỉ cần sau lúc cú quét bắt đầu
            due = when
            if t < due - .012:
                bad += 1
                print(f"  {L['id']} mảnh {i}: sinh {t:.3f} s, {'dải ' + who + ' tới đó' if who else 'cú quét bắt đầu'} lúc {due:.3f} s")
    print(f"{n} mảnh, {bad} mảnh có trước nguyên nhân" + (". Ref là đoạn cắt giữa trận thì khung đầu còn tàn dư đòn trước: bỏ, hoặc cho sinh sau" if bad else ""))


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("power", "glow", "slip", "between", "cause")), ap.add_argument("src"), ap.add_argument("rest", nargs="*")
    ap.add_argument("--at"), ap.add_argument("--layer"), ap.add_argument("--cut", default=".35-.45,.55-.65,.7-.8"), ap.add_argument("--write"), ap.add_argument("--box")
    ap.add_argument("--from", dest="a", type=int, default=1), ap.add_argument("--to", dest="b", type=int, default=4), ap.add_argument("--step", type=int, default=4)
    a = ap.parse_args()
    S = json.loads(Path(a.src).read_text(encoding="utf8"))
    if a.cmd == "cause":
        return cause(S)
    R = Ref(S, a.rest[1], Path(a.src).parent) if a.cmd != "between" else None
    B = Built(a.rest[0], R.size if R else tuple(S.get("size") or (1362, 792)))
    at = [int(x) for x in a.at.split(",")] if a.at else list(range(1, len(S["refs"]) + 1))
    if a.cmd == "between":
        between(S, B, a.rest[1], a.a, a.b, a.step, [int(v) for v in a.box.split(",")] if a.box else None)
    elif a.cmd == "power":
        power(S, B, R, at, Path(a.src).parent)
        Path(a.src).write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf8")
    else:
        L = next((l for l in S["layers"] if l["id"] == a.layer), None)
        if not L or L.get("mesh") != "path":
            sys.exit("--layer phải là một lớp mesh path")
        if a.cmd == "glow":
            glow(S, B, R, Eyes(S, R.size), L, at, [tuple(map(float, c.split("-"))) for c in a.cut.split(",")])
        else:
            slip(S, B, R, Eyes(S, R.size), L, at, a.write)
    B.b.close()


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
