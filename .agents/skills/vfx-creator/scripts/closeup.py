"""Soi gần: tờ ảnh nhỏ luôn trông đạt. Script này phóng to, trải phẳng dải, và đo thứ mắt hay bỏ qua.

  python closeup.py zoom  effect.json RA.html INPUT_DIR SO.png --at 5,7 --box 760,130,420,300    ref trên, dựng dưới, cùng khung cắt
  python closeup.py strip effect.json RA.html INPUT_DIR SO.png --layer PA1 --at 4,5,6,7          trải phẳng dải theo đường 3D của lớp: ngang là quãng đường, dọc là bề ngang
  python closeup.py rich  effect.json RA.html INPUT_DIR --layer PA1 [--at 4,5,6,7]               trong lòng dải (bỏ viền ngoài): tương phản vân theo bậc cỡ, ngang dải và dọc dải, độ trắng, độ đậm màu
  python closeup.py flow  effect.json INPUT_DIR --layer PA1 [--at …]                             đọc từ ref: chất tới và rút ở từng quãng lúc nào, vân bên trong trượt bao nhiêu mét mỗi giây
  python closeup.py ride  effect.json INPUT_DIR SO.png --layer PA1 --at 4,5,7,10 [--box …]       vẽ đường 3D của lớp đè lên ref, có đánh dấu phần đường. Lệch là thấy ngay
  python closeup.py fit   effect.json CHAM.json --layer PA1                                      nắn đường theo các điểm chấm tay trên ảnh, in path, path2, morphCurve
  python closeup.py lift  effect.json OUT.json --layer PA1 --near 0:0,.31:0,.6:.11,.84:0,1:0     kéo đường về phía camera ref (mét) dọc tia nhìn: góc ref không đổi, xoay thì dòng tách khỏi tấm

CHAM.json: {"ring": {"at": [0,1.4,0], "axis": [0,1,0], "r": 1.8, "arc": [275,640]}, "rise": [0.03,0], "frames": {"4": [[x,y],…], "7": […]}}
  frames là số ảnh ref: các điểm trên đỉnh dải (nét sáng ở mép ngoài), đọc ở ảnh gốc. Chỗ khuất thì bỏ trống. Vòng tròn đầu lấy từ vfx-3d/scripts/arc.py fit
--at là số thứ tự ảnh ref, đếm từ 1. Lớp để trải phải là mesh "path". flow chạy được khi mới có đường đi, chưa cần dựng xong.
"""
import argparse, base64, io, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "vfx-pipeline-visualization" / "scripts"))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "vfx-bbox" / "scripts"))
import steady
N = lambda v: np.asarray(v, float) / np.linalg.norm(v, axis=-1, keepdims=True)


class Ref:
    def __init__(s, spec, folder, home=None):
        from book import Book
        s.im = [Image.open(io.BytesIO(base64.b64decode(q["src"].split(",", 1)[1]))).convert("RGB") for q in Book(folder).need("bbox")["images"]]
        s.t = [r["t"] for r in spec["refs"]]
        s.size = s.im[0].size
        A = np.stack([np.asarray(i, np.uint8) for i in s.im[:: max(1, len(s.im) // 12)]])
        s.base = np.median(A, 0).astype(np.float32)          # nền: điểm giữa của mọi khung. máy quay đứng yên thì vật đang chạy tự mất
        s.view, s.behind = spec.get("view"), {}
        s.plates = [(q["time"], np.asarray(Image.open(Path(home) / q["plate"]).convert("RGB").resize(s.size), np.float32)) for q in spec.get("shots") or [] if q.get("plate") and home]      # video cắt cảnh: nền sạch từng đoạn
        if s.view:                                            # máy quay đi: gỡ máy quay từng khung rồi mới lấy điểm giữa, nếu không nền nhòe và mép đá thành sợi giả
            s.go = steady.track(s.im)
            Q = [steady.undo(s.im[i], s.go[i]) for i in range(0, len(s.im), max(1, len(s.im) // 12))]
            Z = np.stack([np.asarray(i, np.float32) for i, _ in Q])
            Z[~np.stack([k for _, k in Q])] = np.nan
            with np.errstate(all="ignore"):
                m = np.nanmedian(Z, 0)
            s.still = np.where(np.isnan(m), Z[-1], m).astype(np.float32)

    def back(s, f):
        """nền sau lưng effect ở khung f, đúng chỗ máy quay đang đứng"""
        if s.plates:
            return min(s.plates, key=lambda z: max(z[0][0] - s.t[f - 1], s.t[f - 1] - z[0][1], 0))[1]
        if not s.view:
            return s.base
        if f not in s.behind:
            k, a, b = s.go[f - 1][:3]
            s.behind[f] = np.asarray(steady.undo(s.still, (1 / k, -a / k, -b / k))[0], np.float32)
        return s.behind[f]


class Built:
    def __init__(s, page, size):
        from page import Browser
        s.b, s.size = Browser(page), size

    def im(s, t, on=True, lamp=True):
        """lamp=False: bỏ quầng loang, chỉ còn thân nước. Đếm dòng tách rời thì dùng ảnh này, vì quầng lấp khe; quầng đo riêng bằng feel.py"""
        d = s.b.p.evaluate("([t,on,lamp,w,h])=>{const q=S.lamp,k=q&&q.k;if(q&&!lamp)q.k=0;lab.resize(w,h);lab.draw(t,{cam:lab.view(S.cameras.game||Object.values(S.cameras)[0],t),bg:'stage',person:true,post:on?null:false,show:on?undefined:()=>false});if(q)q.k=k;return $lab.toDataURL('image/png')}", [t, on, lamp, *s.size])
        return Image.open(io.BytesIO(base64.b64decode(d.split(",", 1)[1]))).convert("RGB")


class Eye:
    def __init__(s, cam, size):
        s.W, s.H = size
        s.p = np.array(cam["pos"], float)
        s.f = N(np.array(cam["target"], float) - s.p)
        s.r = N(np.cross(s.f, [0, 1, 0]))
        s.u = np.cross(s.r, s.f)
        s.F = s.H / 2 / math.tan(math.radians(cam["vfov"] / 2))

    def __call__(s, P):
        d = P - s.p
        z = d @ s.f
        return s.W / 2 + s.F * (d @ s.r) / z, s.H / 2 - s.F * (d @ s.u) / z


class Eyes:
    """mắt nhìn của từng khung: eye.at(t) là camera ở giây t, có tính máy quay đi (`view`)"""
    def __init__(s, spec, size):
        s.cam, s.view, s.size, s.kept = spec["cameras"].get("game") or next(iter(spec["cameras"].values())), spec.get("view"), size, {}

    def at(s, t):
        t = round(float(t), 5) if s.view else 0
        if t not in s.kept:
            s.kept[t] = Eye(steady.look(s.cam, steady.at(s.view, t)) if s.view else s.cam, s.size)
        return s.kept[t]


def curve(k, u):
    if not isinstance(k, list):
        return u
    k = np.array(k, float)
    return float(np.interp(u, k[:, 0], k[:, 1]))


def lay(L, t, cols=1800, rows=130, pad=.35):
    """lưới điểm 3D trên mặt dải ở giây t, và độ dài đường (m)"""
    p = L["emit"]["points"][0]
    u = float(np.clip((t - p.get("delay", L.get("delay", 0))) / (p.get("life") or L["life"]), 0, 1))
    P = np.array(p["path"], float)
    if "path2" in p:
        k = curve(L.get("morphCurve"), u)
        P = P * (1 - k) + np.array(p["path2"], float) * k
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, d[-1], cols)
    Q = np.stack([np.interp(s, d, P[:, i]) for i in range(3)], -1)
    b = L.get("band") or {}
    T, ax, at = N(np.gradient(Q, axis=0)), N(np.array(b.get("axis", [0, 1, 0]), float)), np.array(b.get("at", Q.mean(0)), float)
    O = N(np.cross(T, ax))
    w = np.where(((Q - at) * O).sum(1) < 0, -1, 1) * math.radians(b.get("lean", 0))
    D = O * np.cos(w)[:, None] - np.cross(O, T) * np.sin(w)[:, None]
    D *= np.sign(((Q - at) * D).sum(1))[:, None]
    return Q[None] + D[None] * ((np.linspace(pad, -(1 + pad), rows) + .5)[:, None, None] * p["wid"]), d[-1]


def unroll(im, L, t, eye, **k):
    G, ln = lay(L, t, **k)
    x, y = eye(G)
    A = np.asarray(im, np.float32)
    return np.stack([map_coordinates(A[..., c], [y, x], order=1, mode="nearest") for c in range(3)], -1), ln


grey = lambda A: A @ np.array([.3, .59, .11], np.float32)
BANDS = ((.7, 1.5), (1.5, 3), (3, 6), (6, 12))


def inside(U, V, top=14, bottom=84, block=60):
    """trong lòng dải trải phẳng: chỉ các điểm effect phủ, bỏ hai hàng sát viền. Lấy điểm giữa của từng khúc nên lớp khác cắt ngang không làm lệch số.
    Đo cả ảnh thì viền ngoài, nhân vật và nhiễu nén lấn hết: bản trơn và bản nhiều sợi ra số như nhau"""
    d = gaussian_filter(np.abs(U - V).max(-1), .8)
    m = d > 32
    m[:top], m[bottom:] = False, False
    c = m.copy()
    for k in (1, 2):
        c[k:] &= m[:-k]
        c[:-k] &= m[k:]
    g, out = grey(U), []
    cross = [gaussian_filter(g, (a, 2)) - gaussian_filter(g, (b, 2)) for a, b in BANDS[:3]]
    along = [gaussian_filter(g, (.8, a)) - gaussian_filter(g, (.8, b)) for a, b in ((3, 8), (8, 20), (20, 50))]
    hi, col = U.min(-1) > 225, U.max(-1) - U.min(-1)
    for x in range(0, U.shape[1] - block + 1, block):
        q = c[:, x:x + block]
        if q.sum() < 2.5 * block:
            out.append(None); continue
        out.append([float(z[:, x:x + block][q].std()) for z in cross + along] + [100 * float(hi[:, x:x + block][q].mean()), float(col[:, x:x + block][q].mean()), float(q.sum() / block)])
    return out


def crest(L, t, n=361):
    """đường mà mắt đọc: đỉnh dải với họ water (aura[3] tính từ mép ngoài), giữa dải với họ khác"""
    G, ln = lay(L, t, n, 3, 0)
    wid = L["emit"]["points"][0]["wid"]
    au = ((L.get("params") or {}).get("aura") or [0, 0, 0, wid / 2])[3] if L.get("family") == "water" else wid / 2
    return G[0] + (G[2] - G[0]) * (au / wid), ln


def fit(q, eye, times):
    """chỉnh bán kính và độ nhấc theo góc để đường chiếu lên ảnh trùng điểm chấm. Đo lệch trên ảnh: đo trên mặt phẳng vòng thì chỗ nhìn gần cạnh nổ số và đường bị gập"""
    from scipy.interpolate import CubicSpline
    from scipy.optimize import least_squares
    r = q["ring"]
    c, n, R, (a0, a1) = np.array(r["at"], float), N(np.array(r["axis"], float)), float(r["r"]), r["arc"]
    x = np.array([1., 0, 0]) if abs(n[0]) < .9 else np.array([0, 0, 1.])
    a = N(x - n * (x @ n))
    b = np.cross(n, a)
    th = np.linspace(a0, a1, 181)
    er = np.cos(np.radians(th))[:, None] * a + np.sin(np.radians(th))[:, None] * b
    F = {int(k): np.array(v, float) for k, v in q["frames"].items() if len(v) > 2}
    fr, K = sorted(F), max(6, round(abs(a1 - a0) / 26))
    kn, rise = np.linspace(a0, a1, K), q.get("rise", [0, 0])
    shape = lambda p: [CubicSpline(kn, p[i * K:(i + 1) * K])(th) for i in range(4)]
    def prog(p):
        g = np.cumsum(np.r_[0, np.abs(p[4 * K:])])
        return g / max(g[-1], 1e-6)
    def path(p, g):
        r1, r2, h1, h2 = shape(p)
        return c + er * (r1 * (1 - g) + r2 * g)[:, None] + n * (h1 * (1 - g) + h2 * g)[:, None]
    def off(p, i, g):
        P = np.stack(eye(path(p, g)), -1)
        u, d = P[:-1], np.diff(P, axis=0)
        w = F[fr[i]][:, None] - u[None]
        k = np.clip((w * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-9), 0, 1)
        return np.sqrt(((w - d * k[..., None]) ** 2).sum(-1)).min(1)
    def cost(p):
        g = prog(p)
        e = np.concatenate([off(p, i, g[i]) for i in range(len(fr))]) / 3
        X = p[:4 * K].reshape(4, K)                                       # trơn, gần vòng tròn gốc, hai dáng không rời nhau: thiếu là đường gập ở chỗ không có điểm
        return np.concatenate([e / np.sqrt(1 + (e / 4) ** 2), 20 * np.diff(X, 2, axis=1).ravel(), 14 * (X[:2] / R - 1).ravel(), 6 * (X[1] - X[0]), 8 * (X[2] - rise[0]), 8 * (X[3] - rise[1])])
    p = least_squares(cost, np.r_[np.full(2 * K, R), np.full(K, rise[0]), np.full(K, rise[1]), np.full(max(len(fr) - 1, 1), 1 / max(len(fr) - 1, 1))], x_scale=.1, max_nfev=60).x
    g = prog(p)
    flat = [[round(float(v), 4) for v in w] for w in path(p, 0)[::3]], [[round(float(v), 4) for v in w] for w in path(p, 1)[::3]]
    print("lệch (px), điểm giữa từng ảnh:", {f: round(float(np.median(off(p, i, g[i]))), 1) for i, f in enumerate(fr)})
    m = [abs(v / R - 1) * 100 for v in shape(p)[:2]]
    print(f"bán kính rời vòng tròn nhiều nhất {max(map(np.max, m)):.1f}%" + ("   XEM LẠI: quá 15%, vòng gốc sai mặt phẳng hoặc điểm chấm nhầm nét" if max(map(np.max, m)) > 15 else ""))
    print(json.dumps({"path": flat[0], "path2": flat[1], "morph (giây, 0 là path, 1 là path2)": [[times[f - 1], round(float(v), 3)] for f, v in zip(fr, g)]}))


def lift(L, cam, near, out):
    """dòng riêng nổi trên tấm: mọi điểm dời theo tia nhìn nên ảnh ở góc ref giữ nguyên"""
    c, got = np.array(cam["pos"], float), []
    k = np.array([[float(v) for v in q.split(":")] for q in near.split(",")])
    for q in L["emit"]["points"]:
        r = {}
        for n in ("path", "path2"):
            if q.get(n):
                P = np.array(q[n], float)
                d = np.linalg.norm(P - c, axis=1, keepdims=True)
                m = np.interp(np.linspace(0, 1, len(P)), k[:, 0], k[:, 1])[:, None]
                r[n] = np.round(c + (P - c) * (1 - m / d), 4).tolist()
        got.append(r)
    Path(out).write_text(json.dumps(got), encoding="utf-8")
    print(f"{out}: {len(got)} đường, dời nhiều nhất {k[:, 1].max() * 100:.0f} cm. Chép vào emit.points của lớp mới")


def sheet(cells, cols, out, tag):
    w, h = cells[0].size
    n = min(cols, len(cells))
    O = Image.new("RGB", (n * (w + 4), math.ceil(len(cells) / n) * (h + 22)), (28, 32, 38))
    g = ImageDraw.Draw(O)
    for i, c in enumerate(cells):
        x, y = i % n * (w + 4), i // n * (h + 22)
        g.text((x + 4, y + 5), tag[i], fill=(255, 226, 130))
        O.paste(c, (x, y + 20))
    O.save(out)
    print(out, O.size)


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("zoom", "strip", "rich", "flow", "ride", "fit", "lift"))
    ap.add_argument("src")
    ap.add_argument("rest", nargs="+")
    ap.add_argument("--at"), ap.add_argument("--box"), ap.add_argument("--layer"), ap.add_argument("--width", type=int, default=800), ap.add_argument("--near", default="0:0,.3:.05,.55:.1,.8:.05,1:0")
    a = ap.parse_args()
    spec = json.loads(Path(a.src).read_text(encoding="utf-8"))
    if a.cmd == "lift":
        q = next((q for q in spec["layers"] if q["id"] == a.layer and q.get("mesh") == "path"), None) or sys.exit("--layer phải là một lớp mesh path")
        return lift(q, spec["cameras"].get("game") or next(iter(spec["cameras"].values())), a.near, a.rest[0])
    if not spec.get("refs"):
        sys.exit("effect.json chưa có refs: [{t: giây}] cho từng ảnh ref")
    if a.cmd == "fit":
        cam = spec["cameras"].get("game") or next(iter(spec["cameras"].values()))
        q = json.loads(Path(a.rest[0]).read_text(encoding="utf-8"))
        return fit(q, Eye(cam, q.get("size") or spec.get("size") or [1280, 720]), [r["t"] for r in spec["refs"]])
    R = Ref(spec, a.rest[0] if a.cmd in ("flow", "ride") else a.rest[1])
    at = [int(v) for v in a.at.split(",")] if a.at else list(range(1, len(R.im) + 1))
    eyes = Eyes(spec, R.size)
    box = [int(v) for v in a.box.split(",")] if a.box else [0, 0, *R.size]
    cut = lambda i: i.crop((box[0], box[1], box[0] + box[2], box[1] + box[3]))
    L = next((q for q in spec["layers"] if q["id"] == a.layer), None)
    if a.cmd in ("strip", "flow", "ride") and (not L or L.get("mesh") != "path"):
        sys.exit("--layer phải là một lớp mesh path")

    if a.cmd == "ride":
        k, C, G = a.width / box[2], [], []
        for f in at:
            i = cut(R.im[f - 1]).resize((a.width, round(box[3] * k)), Image.LANCZOS)
            P, _ = crest(L, R.t[f - 1])
            x, y = ((v - o) * k for v, o in zip(eyes.at(R.t[f - 1])(P), box))
            g = ImageDraw.Draw(i)
            g.line([(float(p), float(q)) for p, q in zip(x, y)], fill=(255, 0, 60), width=1)
            for j in range(0, len(x), 18):
                g.ellipse((x[j] - 3, y[j] - 3, x[j] + 3, y[j] + 3), outline=(255, 0, 60)), g.text((x[j] + 5, y[j] - 5), f"{j / (len(x) - 1):.2f}", fill=(255, 0, 60))
            C.append(i), G.append(f"anh {f}  {R.t[f - 1]:.3f}s")
        return sheet(C, 2, a.rest[1], G)

    if a.cmd == "flow":
        B, K = [], []
        for f in at:
            eye = eyes.at(R.t[f - 1])
            U, ln = unroll(R.im[f - 1], L, R.t[f - 1], eye)
            V, _ = unroll(Image.fromarray(R.back(f).astype(np.uint8)), L, R.t[f - 1], eye)
            B.append(gaussian_filter(np.abs(U - V).max(-1), 1.5)), K.append(grey(U) - grey(V))      # trừ nền: nền đứng yên thấy xuyên qua sẽ kéo tốc độ về 0
        S = np.array([(b[14:84] > 30).sum(0) for b in B])                      # bề dày đọc được ở từng cột, từng khung
        seg = np.linspace(0, 1799, 25).astype(int)
        on = np.array([[np.median(s[max(0, c - 25):c + 26]) >= 3 for c in seg] for s in S])
        t = [R.t[f - 1] for f in at]
        print(f"{L['id']}: đường dài {ln:.2f} m. Cột là phần đường; dày tính bằng mm")
        print("phần   tới(s)  rút(s)  dày nhất(mm)")
        born, gone, mm = [], [], L["emit"]["points"][0]["wid"] * 1.7 / 130 * 1000
        for j, c in enumerate(seg):
            k = np.flatnonzero(on[:, j])
            if not len(k):
                continue
            best = max(np.split(k, np.flatnonzero(np.diff(k) > 2) + 1), key=len)        # đoạn liền dài nhất, bỏ đốm lẻ
            q = round(c / 1799, 3)
            born.append([q, round(t[best[0]], 3)]), gone.append([q, round(t[best[-1]], 3)])
            print(f"{q:5.2f}  {t[best[0]]:6.3f}  {t[best[-1]]:6.3f}  {S[best, c].max() * mm:6.0f}")
        print("born =", json.dumps(born), "\ngone =", json.dumps(gone), "\n(giây tuyệt đối; trừ delay của lớp trước khi ghi vào lớp)")
        print("vân trượt trong lòng, m/giây (dương: về cuối đường; chỉ in khi khớp rõ):")
        px = ln / 1800
        for i in range(len(at) - 1):
            row = []
            for c in range(150, 1650, 250):
                x, y = (gaussian_filter(q[20:100], (1, 2)) - gaussian_filter(q[20:100], (6, 30)) for q in (K[i], K[i + 1]))
                p = x[:, c - 110:c + 110]
                p = p - p.mean()
                r = []
                for s in range(-120, 121, 3):
                    if c - 110 + s < 0 or c + 110 + s > 1800:
                        r.append(-1); continue
                    q = y[:, c - 110 + s:c + 110 + s]
                    q = q - q.mean()
                    r.append(float((p * q).sum() / max(np.sqrt((p * p).sum() * (q * q).sum()), 1e-6)))
                s = int(np.argmax(r))
                row.append(f"{(s * 3 - 120) * px / (t[i + 1] - t[i]):6.1f}" if r[s] > .45 and on[i, np.abs(seg - c).argmin()] else "     .")
            print(f"  ảnh {at[i]}→{at[i + 1]}:", " ".join(row))
        return

    br = Built(a.rest[0], R.size)
    try:
        if a.cmd == "zoom":
            k, C, G = a.width / box[2], [], []
            for f in at:
                r, b = (cut(i).resize((a.width, round(box[3] * k)), Image.LANCZOS) for i in (R.im[f - 1], br.im(R.t[f - 1])))
                q = Image.new("RGB", (r.width, r.height * 2 + 3), (200, 0, 80))
                q.paste(r, (0, 0)), q.paste(b, (0, r.height + 3))
                C.append(q), G.append(f"anh {f}  {R.t[f - 1]:.3f}s  tren: ref  duoi: dung")
            sheet(C, 2, a.rest[2], G)
        elif a.cmd == "strip":
            C, G = [], []
            for f in at:
                for n, i in (("ref", R.im[f - 1]), ("dung", br.im(R.t[f - 1]))):
                    U, ln = unroll(i, L, R.t[f - 1], eyes.at(R.t[f - 1]))
                    C.append(Image.fromarray(np.clip(U, 0, 255).astype(np.uint8))), G.append(f"anh {f} {n}  ({ln:.2f} m)")
            sheet(C, 1, a.rest[2], G)
        else:
            if not L or L.get("mesh") != "path":
                sys.exit("rich cần --layer là một lớp mesh path")
            names = ["ngang dải 1–2 hàng", "ngang dải 2–4", "ngang dải 4–8", "dọc dải ngắn", "dọc dải vừa", "dọc dải dài", "trắng %", "đậm màu", "bề dày (hàng)"]
            X, Y = [], []
            for f in at:
                t = R.t[f - 1]
                eye, bare, back = eyes.at(t), br.im(t, False), Image.fromarray(R.back(f).astype(np.uint8))
                x, y = (inside(unroll(i, L, t, eye)[0], unroll(j, L, t, eye)[0]) for i, j in ((R.im[f - 1], back), (br.im(t), bare)))
                k = [i for i in range(len(x)) if x[i] and y[i]]
                if len(k) < 3:
                    continue
                X.append(np.median([x[i] for i in k], 0)), Y.append(np.median([y[i] for i in k], 0))
                print(f"ảnh {f:2d} ({len(k)} khúc chung)  " + "  ".join(f"{p:.1f}/{q:.1f}" for p, q in zip(X[-1], Y[-1])))
            if not X:
                sys.exit("không có khúc nào cả hai bên cùng phủ")
            print("\n(ref/dựng, điểm giữa mọi ảnh)")
            for n, p, q in zip(names, np.median(X, 0), np.median(Y, 0)):
                z = q / max(p, .5)
                print(f"{n:20s} {p:6.1f} / {q:6.1f}   ×{z:.2f}" + ("   XEM LẠI: nghèo hơn ref" if z < .65 else "   XEM LẠI: gắt hơn ref" if z > 1.55 else ""))
    finally:
        br.b.close()


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
