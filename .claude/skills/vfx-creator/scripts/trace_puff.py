"""Vẽ texture theo nét tay của một ảnh ref: cụm lửa, cụm khói, gai, tia, vệt khói.

  python trace_puff.py net.json[+net2.json…] puff-fire       # ra puff-fire.png (lưới ô) và puff-fire.json (chỗ, cỡ từng hình theo px của ảnh ref)
  python trace_puff.py net.json x --over so.png              # vẽ đường bao đè lên ảnh ref để soát nét

net.json
  image    ảnh ref (bỏ trống khi mọi hình đều tự vẽ bằng ink hoặc grad)
  grid, cell   số ô và cỡ một ô (px)
  ramp     [[0.1,[58,42,42]], …, [1,[252,232,160]]]  màu đo trong ảnh, từ nguội tới nóng. Có thể là {"tên": dải,…} rồi chọn bằng "ramp" của từng hình
  erase    [[[x,y],…],…]  vùng bị tia, đá, đốm sáng đè lên, sẽ được lấp
  wobble   độ rung của đường bao (px ảnh ref), 0,8–1,8
  calm     ảnh mờ, nhiễu thì tăng lên 2–4;  tones: [.12,.3,…] ép về vài tông phẳng;  inset: bỏ mép lẫn nền (px)
  clusters xếp từ TRƯỚC ra SAU, mỗi hình:
    id, shape:[[x,y],…]     đường bao đầy đủ, kể cả phần bị hình trước che; đi qua mọi điểm bằng đường cong
    also, hole:[[[x,y],…]]  mảng nối thêm, lỗ khoét
    ink:[nền,[tông,[[x,y],…]],…], blend   tự vẽ các mảng; blend .4 = trộn 40% nét dò từ ảnh cho bớt tròn
    soft:3                  mép nhòe (px), chỉ dùng cho bụi và quầng
    axis:[[x,y] chân,[x,y] mũi]           hình dài: xoay cho mũi hướng lên, chân sát đáy ô
    grad:[tông ở chân, tông ở mũi], halo:[bán kính px, độ đậm, tông]

Mỗi điểm ảnh được quy về một số 0..1 trên dải màu, nên texture vẫn xám và đổi màu được; bóng dáng nằm ở kênh alpha.
Cần numpy, opencv-python, Pillow.
"""
import argparse, json, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

UP = 6                                                            # phóng ảnh ref trước khi đồ


def shake(P, amp):
    """Rung nét: đường bao lệch nhẹ như tay kéo, không còn cung tròn đều."""
    if not amp:
        return P
    x, y = P[:, 0], P[:, 1]
    f = lambda a, b, c, w, p: np.sin((x * a + y * b) * 2 * np.pi / w + p) * c
    dx = f(.8, .6, .6, 19, .4) + f(-.5, .9, .4, 11, 2.1) + f(.3, -1, .22, 6.3, 4.4)
    dy = f(-.7, .7, .6, 17, 1.3) + f(1, .2, .4, 12, 5.2) + f(-.6, -.8, .22, 6.9, .9)
    return P + np.stack([dx, dy], 1) * amp


def spline(P, amp=0, k=12):
    """Đường cong khép kín đi qua mọi điểm (Catmull-Rom)."""
    P = np.asarray(P, float)
    a, b, c, d = np.roll(P, 1, 0), P, np.roll(P, -1, 0), np.roll(P, -2, 0)
    t = np.arange(k)[:, None, None] / k
    q = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
    return shake(q.transpose(1, 0, 2).reshape(-1, 2), amp)


def mask(P, box, amp=0, up=UP):
    x0, y0, x1, y1 = box
    m = np.zeros(((y1 - y0) * up, (x1 - x0) * up), np.uint8)
    cv2.fillPoly(m, [np.round((spline(P, amp) - [x0, y0]) * up * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return m


def heat_of(rgb, ramp):
    """Vị trí gần nhất trên dải màu, đo trong Lab."""
    pos, col = np.array([p for p, _ in ramp]), np.array([c for _, c in ramp], np.float32) / 255
    s = np.linspace(pos[0], pos[-1], 160)
    line = np.stack([np.interp(s, pos, col[:, i]) for i in range(3)], 1).astype(np.float32)
    L = cv2.cvtColor(line[None], cv2.COLOR_RGB2LAB)[0]
    X = cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
    out = np.empty(X.shape[:2], np.float32)
    for y in range(0, X.shape[0], 64):
        b = X[y:y + 64].reshape(-1, 3)
        out[y:y + 64] = s[((b[:, None] - L[None]) ** 2).sum(2).argmin(1)].reshape(-1, X.shape[1])
    return out


def ink(s, r=3, n=7):
    """Làm sắc mép giữa các mảng như nét mực mà không làm phẳng chỗ chuyển màu mềm."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    for _ in range(n):
        hi, lo = cv2.dilate(s, k), cv2.erode(s, k)
        edge = np.clip((hi - lo - .06) / .06, 0, 1)
        s = s + (np.where(hi - s < s - lo, hi, lo) - s) * edge
        s = cv2.GaussianBlur(s, (0, 0), .9)
    return s


def flat(s, tones, soft=3):
    T = np.array(tones, np.float32)
    s = T[np.abs(cv2.GaussianBlur(s, (0, 0), soft)[..., None] - T).argmin(-1)]
    return cv2.GaussianBlur(cv2.medianBlur((s * 255).astype(np.uint8), 13).astype(np.float32) / 255, (0, 0), 1.6)


def read(cfg, base, box):
    """Ảnh ref trong khung box, đã lấp chỗ bị che và quy về dải màu: một ảnh xám cho mỗi dải."""
    if not cfg.get("image"):
        return {}
    x0, y0, x1, y1 = box
    src = np.asarray(Image.open(base / cfg["image"]).convert("RGB"))[y0:y1, x0:x1].copy()
    hole = np.zeros(src.shape[:2], np.uint8)
    for e in cfg.get("erase", []):
        cv2.fillPoly(hole, [np.round((np.array(e) - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_8, 4)
    big = cv2.resize(cv2.inpaint(src, hole, 3, cv2.INPAINT_TELEA), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    calm = cfg.get("calm", 1)
    for _ in range(calm):
        big = cv2.bilateralFilter(big, 9, 16 + 8 * (calm > 1), 5)
    out = {}
    for name, ramp in (cfg["ramp"].items() if isinstance(cfg["ramp"], dict) else [("", cfg["ramp"])]):
        s = (heat_of(big, ramp) * 255).astype(np.uint8)
        for _ in range(calm):
            s = cv2.medianBlur(s, 7 + 4 * (calm > 1))
        s = s.astype(np.float32) / 255
        out[name] = flat(s, cfg["tones"]) if cfg.get("tones") else ink(np.clip(s + .7 * (s - cv2.GaussianBlur(s, (0, 0), 7)), 0, 1))
    return out


def trace(cfg, base):
    n, amp = cfg.get("cell", 512), cfg.get("wobble", 0)
    pts = lambda c: [c["shape"], *c.get("also", [])]
    P = np.concatenate([np.array(q, float) for c in cfg["clusters"] for q in pts(c)])
    pad = 10 + int(max(c.get("halo", [0])[0] for c in cfg["clusters"]) * 2)
    box = (*(np.floor(P.min(0)).astype(int) - pad).tolist(), *(np.ceil(P.max(0)).astype(int) + pad).tolist())
    if cfg.get("image"):
        W, H = Image.open(base / cfg["image"]).size
        box = (max(box[0], 0), max(box[1], 0), min(box[2], W), min(box[3], H))
    S = read(cfg, base, box)
    x0, y0, x1, y1 = box
    size = ((y1 - y0) * UP, (x1 - x0) * UP)
    yy, xx = np.mgrid[0:size[0], 0:size[1]].astype(np.float32)
    xx, yy = xx / UP + x0, yy / UP + y0
    front, cells, info = np.zeros(size, np.uint8), [], []
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    inset = int(cfg.get("inset", 2) * UP)
    for c in cfg["clusters"]:
        full = np.maximum.reduce([mask(q, box, amp) for q in pts(c)])
        for h in c.get("hole", []):
            full = np.minimum(full, 255 - mask(h, box, amp))
        s = S.get(c.get("ramp", ""))
        fill = None
        if s is not None:
            seen = (cv2.erode(full, disc(inset)) > 127) & (cv2.dilate(front, disc(UP)) < 128)
            if not seen.any():
                sys.exit(f"Hình {c['id']} bị che hết.")
            far, lab = cv2.distanceTransformWithLabels((~seen).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            val = np.zeros(lab.max() + 1, np.float32)
            val[lab[seen]] = s[seen]
            near = val[lab]
            soft = cv2.GaussianBlur(near, (0, 0), UP * 5)
            fill = np.where(seen, s, near + (soft - near) * np.clip((far - inset * 1.6) / (UP * 6), 0, 1))   # phần bị che: kéo màu gần nhất sang
        if c.get("ink"):
            t = np.full(size, c["ink"][0], np.float32)
            for tone, shape in c["ink"][1:]:
                w = cv2.GaussianBlur(mask(shape, box, amp).astype(np.float32) / 255, (0, 0), .8)
                t = t + (tone - t) * w
            b = c.get("blend", cfg.get("blend", 0))
            if b and fill is not None:                            # mảng vẽ tay cộng nét dò, rồi làm sắc lại mép
                t = ink(cv2.GaussianBlur(t, (0, 0), 5) * (1 - b) + cv2.GaussianBlur(fill, (0, 0), 2) * b)
            fill = t
        a = cv2.GaussianBlur(full.astype(np.float32) / 255, (0, 0), max(1.3, c.get("soft", 0) * UP))
        front = np.maximum(front, full)
        q = np.concatenate([spline(k, amp) for k in pts(c)])
        if c.get("axis"):
            A, B = np.array(c["axis"], float)
            u = (B - A) / np.hypot(*(B - A))
            v = np.array([-u[1], u[0]])                           # sang phải khi mũi hướng lên
            along, side = (q - A) @ u, (q - A) @ v
            m = c.get("halo", [0])[0] * 1.6 + .6
            lo, hi, hw = along.min() - m, along.max() + m, np.abs(side).max() + m
            if c.get("grad"):
                g = np.clip(((xx - A[0]) * u[0] + (yy - A[1]) * u[1]) / np.hypot(*(B - A)), 0, 1)
                fill = c["grad"][0] + (c["grad"][1] - c["grad"][0]) * g
                rim = cv2.GaussianBlur(a, (0, 0), UP * .55)       # sát mép ngả màu, giữa sáng
                fill = fill - .16 * np.clip((.86 - rim) / .4, 0, 1)
            if c.get("halo"):
                r, k, tone = c["halo"]
                h = np.clip(cv2.GaussianBlur(a, (0, 0), r * UP * .75) * 2.2, 0, 1) * k
                fill, a = (fill * a + tone * h * (1 - a)) / np.maximum(a + h * (1 - a), 1e-4), a + h * (1 - a)
            O = A + u * hi - v * hw
            M = np.array([[v[0] * 2 * hw / n, -u[0] * (hi - lo) / n, O[0] - x0], [v[1] * 2 * hw / n, -u[1] * (hi - lo) / n, O[1] - y0]], np.float32) * UP
            F, T = A + u * lo, A + u * hi
            info.append(dict(id=c["id"], foot=[round(float(k), 2) for k in F], tip=[round(float(k), 2) for k in T], wid=round(float(2 * hw), 2)))
        else:
            lo, hi = q.min(0), q.max(0)
            cen, sz = (lo + hi) / 2, float((hi - lo).max()) * 1.08
            M = np.array([[sz / n, 0, cen[0] - sz / 2 - x0], [0, sz / n, cen[1] - sz / 2 - y0]], np.float32) * UP
            info.append(dict(id=c["id"], x=round(float(cen[0]), 2), y=round(float(cen[1]), 2), size=round(sz, 2)))
        put = lambda z, edge: cv2.warpAffine(z.astype(np.float32), M, (n, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=edge, borderValue=0)
        al = put(a, cv2.BORDER_CONSTANT)
        al[[0, -1]] = 0
        al[:, [0, -1]] = 0
        cells.append(np.stack([put(fill, cv2.BORDER_REPLICATE), al], 2))
    return cells, info


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("net", help="một hoặc nhiều tệp nối bằng dấu +, ghép chung một lưới")
    ap.add_argument("out", help="tên tệp ra, không đuôi")
    ap.add_argument("--over", help="chỉ vẽ đường bao đè lên ảnh ref")
    a = ap.parse_args()
    nets = [(json.loads(Path(p).read_text(encoding="utf-8")), Path(p).parent) for p in a.net.split("+")]
    cfg, base = nets[0]
    if a.over:
        im = cv2.resize(np.asarray(Image.open(base / cfg["image"]).convert("RGB")), None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
        for i, c in enumerate(cfg["clusters"]):
            col = [(0, 255, 255), (255, 255, 0), (0, 255, 0), (255, 0, 255), (90, 160, 255)][i % 5]
            cv2.polylines(im, [np.round(spline(c["shape"], cfg.get("wobble", 0)) * 4).astype(np.int32)], True, col, 2, cv2.LINE_AA)
            x, y = np.mean(c["shape"], 0) * 4
            cv2.putText(im, c["id"], (int(x), int(y)), 0, 1, col, 2, cv2.LINE_AA)
        for e in cfg.get("erase", []):
            cv2.polylines(im, [(np.array(e) * 4).astype(np.int32)], True, (255, 255, 255), 1, cv2.LINE_AA)
        P = np.concatenate([np.array(c["shape"]) for c in cfg["clusters"]]) * 4
        (x0, y0), (x1, y1) = P.min(0).astype(int) - 40, P.max(0).astype(int) + 40
        Image.fromarray(im[max(0, y0):y1, max(0, x0):x1]).save(a.over)
        print(a.over)
        return
    cells, info = [], []
    for c, b in nets:
        x, y = trace({**c, "cell": cfg.get("cell", 512)}, b)
        cells, info = cells + x, info + y
    (gx, gy), n = cfg["grid"], cfg.get("cell", 512)
    if len(cells) > gx * gy:
        sys.exit(f"{len(cells)} hình, lưới chỉ có {gx * gy} ô.")
    sheet = np.zeros((gy * n, gx * n, 2), np.float32)
    for i, t in enumerate(cells):
        sheet[i // gx * n:(i // gx + 1) * n, i % gx * n:(i % gx + 1) * n] = t
        info[i]["frame"] = i
    Image.fromarray(np.clip(sheet * 255 + .5, 0, 255).astype(np.uint8), "LA").save(a.out + ".png", optimize=True)
    Path(a.out + ".json").write_text(json.dumps(dict(grid=[gx, gy], cells=info), ensure_ascii=False, indent=1), encoding="utf-8")
    print(a.out + ".png", (gx * n, gy * n), len(cells), "hình")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
