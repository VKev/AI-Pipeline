"""Nhấc cả chuỗi khung của video người dùng thành tờ phim xám nằm đúng chỗ trong không gian 3D.

  python film.py init   film.json                                  ghi khung cấu hình để điền
  python film.py flat   film.json SO.jpg --at 40,104 [--y 0] [--r 2.5]   trải khung video lên mặt sàn, có vòng chuẩn: vòng thật tròn đồng tâm chưa?
  python film.py height film.json --at 40,80,104 [--r 0.3,2.2]     vòng trên ref cao hơn sàn bao nhiêu, tâm lệch bao nhiêu
  python film.py make   film.json THU_MUC [--only ID]              ra tex/ID.png + tex/index.csv, mesh/ID.obj, layers.json (dán vào effect.json)
  python film.py peel   film.json SO.jpg --at 40,104               từng phim ĐỨNG MỘT MÌNH, rồi ghép lại đặt cạnh khung video

Cấu hình (đơn vị mét, giây tính từ khung zero):
  frames  "khung/%03d.png"      camera  tệp của `camera.py solve`      fps, zero   khung ứng với giây 0
  plate   khung nền sạch: số khung, [từ, tới] để lấy trung bình, hoặc đường dẫn ảnh
  films   danh sách, viết từ XA tới GẦN camera. Mỗi phim:
    id, face   "floor" vật nằm trên sàn | "stand" vật đứng quay về camera
    at         [x,y,z] tâm. Vật trượt: [[khung,[x,y,z]], …]
    frames     [từ, tới] hoặc [từ, tới, bước]
    floor      r nửa cạnh (m) · z "fit": vật DÍNH SÀN, giữ sát sàn và tự dời tâm từng khung cho vòng khít (mặc định 0: không dời)
               y "fit" hoặc một số: CHỈ cho ký hiệu bay lơ lửng thật · hide [nửa bề rộng (m), độ cao (m) của vật đứng che nó]
               fill "spin" lấp chỗ khuất bằng bản xoay cùng bán kính | "rings" từng vòng tự tìm nhịp lặp | "none"
    stand      w rộng, h cao (m) · with "ID phim sàn": chân đứng theo tâm đã khít của phim đó · clean cao bao nhiêu m kể từ chân thì hết dính vật nằm sàn ở phía sau (0: không dính)
               top true: cột, tia tròn quanh trục: ra thêm phim ID_tren là mặt cắt tròn, tự thay chỗ khi nhìn từ trên
    solid      true: vật đục, che thứ phía sau. false: ánh sáng, tách độ phủ nhỏ nhất
    owns       vùng của phim này trên ảnh: "all" hoặc đa giác px [[x,y],…] hoặc {khung: đa giác}
    fade       tan ở mép ngoài, phần của nửa cạnh (0.14)      px  số điểm ảnh một mét (tự tính)     cols  số cột của tờ

Luật: một điểm ảnh của video chỉ thuộc MỘT phim. Chạy `peel` trước khi dựng, nhìn từng ô: ô nào có hình của vật khác là hỏng.
Quy trình đầy đủ: references/film-from-video.md. Cần numpy, opencv. Chỉ dùng với video của chính người dùng.
"""
import argparse
import csv
import json
import math
import sys
import unicodedata
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from camera import Camera

TK, TW, TS, CAP = .75, 60., 30., .95                                             # khớp `TONE` trong assets/web/runtime.js
STOPS = np.float32([0, .04, .09, .15, .22, .3, .4, .5, .6, .69, .77, .84, .9, .95, 1])


def ss(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def g(a, s, sy=None):
    return cv2.GaussianBlur(np.ascontiguousarray(a, dtype=np.float32), (0, 0), sigmaX=s, sigmaY=sy or s)


def dec(a):
    """màu trên màn hình → ánh sáng mà máy vẽ trộn (ngược phép đổi tông của trang). Trộn, tách độ phủ phải làm ở thang này"""
    a = np.asarray(a, np.float64)
    y = np.minimum(np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4), CAP)
    return np.where(y < TK, y, TK + (np.exp((np.maximum(y, TK) - TK) / (1 - TK) * math.log(1 + (TW - TK) * TS)) - 1) / TS).astype(np.float32)


def enc(c):
    c = np.maximum(np.asarray(c, np.float64), 0)
    y = np.where(c < TK, c, np.minimum(1, TK + (1 - TK) * np.log(1 + (np.maximum(c, TK) - TK) * TS) / math.log(1 + (TW - TK) * TS)))
    return np.where(y <= .0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - .055).astype(np.float32)


def over(col, al, under):
    """đặt một lớp lên nền, trộn ở thang của máy vẽ"""
    return enc(dec(col) * al[..., None] + dec(under) * (1 - al[..., None]))


def thin(V, B, top=.5):
    """vật sáng trong suốt: độ phủ nhỏ nhất mà đặt lên nền B vẫn ra đúng V, nên không che thứ nằm sau nó.
    Tính ở thang sRGB thì quầng thành tấm đục; top gần 1 thì vùng nhạt bị xám bẩn"""
    l, b = dec(np.clip(V, 0, 1)), dec(np.clip(B, 0, .8))
    m = float(dec(np.float32([top]))[0])
    a = np.clip(((l - b) / np.maximum(m - b, 1e-3)).max(-1), 0, 1)
    a = np.where(a < .004, 0, a).astype(np.float32)
    return np.clip(enc(b + (l - b) / np.maximum(a, .01)[..., None]), 0, 1).astype(np.float32), a


def clean(col, al, top, y0, band):
    """phần dưới y0 (m) của phim đứng dính vật nằm sàn ở phía sau: thay bằng đoạn sạch ngay trên nó, soi gương qua lại"""
    h = al.shape[0]
    y = np.linspace(top, 0, h)
    src = np.where(y < y0, y0 + band - np.abs(((y0 - y) % (2 * band)) - band), y)
    X, Y = np.meshgrid(np.arange(al.shape[1], dtype=np.float32), ((top - src) / top * (h - 1)).astype(np.float32))
    return cv2.remap(col.astype(np.float32), X, Y, cv2.INTER_LINEAR), cv2.remap(al.astype(np.float32), X, Y, cv2.INTER_LINEAR)


# ---------- vòng đồng tâm: mọi thứ tính trên lưới [bán kính, góc], góc 0 là phía camera
def polar(R, nr=150, na=360, r0=.02):
    return np.meshgrid(np.linspace(0, 2 * np.pi, na, endpoint=False, dtype=np.float32), np.linspace(r0, R, nr, dtype=np.float32))


def ringfit(shot, r0, r1, heights, shifts=(0,), hide=.3):
    """độ cao và độ lệch tâm (theo trục trước sau) làm các vòng khít nhất: đúng tâm thì mức trung bình theo bán kính đổi gắt nhất"""
    T, Q = polar(r1, 120, 240, r0)
    w = ((np.abs(np.sin(T) * Q) > hide) | (np.cos(T) > 0)).astype(np.float32)
    best = (-1, 0, 0)
    for z in shifts:
        for h in heights:
            p = shot(Q * np.sin(T), h, z + Q * np.cos(T))
            m = (p * w).sum(1) / np.maximum(w.sum(1), 1)
            best = max(best, (float((np.diff(m) ** 2).sum()), float(h), float(z)))
    return best


def turns(P, V, lo=20):
    """P [khung, bán kính, góc], V [bán kính, góc] chỗ thấy → mỗi khung, mỗi bán kính xoay bao nhiêu ô thì hình lặp lại khít nhất"""
    n, hid = P.shape[2], 1 - V
    near = np.stack([cv2.GaussianBlur(np.r_[h, h, h][None].astype(np.float32), (0, 0), n / 14)[0][n:2 * n] for h in hid])
    K = np.arange(lo * n // 360, n - lo * n // 360)
    C = np.zeros((P.shape[0], P.shape[1], len(K)), np.float32)
    for j, k in enumerate(K):
        V2 = np.roll(V, -k, 1)
        w = V * V2 * (.05 + near)
        C[:, :, j] = (np.abs(P - np.roll(P, -k, 2)) * w).sum(2) / np.maximum(w.sum(1), 1e-3)[None] + (.6 * (hid * (1 - V2)).sum(1) / np.maximum(hid.sum(1), 1))[None]
    for j in range(C.shape[2]):
        C[..., j] = cv2.GaussianBlur(C[..., j], (0, 0), sigmaX=4, sigmaY=2)
    return K[np.argmin(C, 2)]


def turned(A, V, k):
    """lấp chỗ khuất của từng bán kính bằng chính nó, xoay k ô"""
    n = A.shape[1]
    i, r = (np.arange(n)[None] + k[:, None]) % n, np.arange(A.shape[0])[:, None]
    v = V if A.ndim == 2 else V[..., None]
    return A * v + A[r, i] * (1 - v)


def bridge(A, V, win=10):
    """quầng mờ không có nhịp lặp: nối trơn từ bờ này sang bờ kia của chỗ khuất. Lấy trung vị theo bán kính thì để lại khía tối"""
    n, B, v = A.shape[1], A.copy(), V if A.ndim == 2 else V[..., None]
    for i in range(A.shape[0]):
        bad = np.where(np.roll(V[i], n // 2) < .5)[0]                            # chỗ khuất nằm phía sau, giữa mảng sau khi cuộn nửa vòng
        if not len(bad) or len(bad) > n * .7:
            continue
        a, b, row = bad[0], bad[-1], np.roll(A[i], n // 2, 0)
        L, R = np.median(row[np.arange(a - win, a) % n], 0), np.median(row[np.arange(b + 1, b + 1 + win) % n], 0)
        t = ss(0, 1, (np.arange(a, b + 1) - a) / max(1, b - a))
        t = t if A.ndim == 2 else t[:, None]
        row[a:b + 1] = L * (1 - t) + R * t
        B[i] = np.roll(row, n // 2, 0)
    return B * (1 - v) + A * v


def flatten(A, R, n):
    """[bán kính, góc] → ảnh vuông nhìn từ trên"""
    x = np.linspace(-R, R, n, dtype=np.float32)
    X, Z = np.meshgrid(x, x)
    t = (np.arctan2(X, Z) % (2 * np.pi)) / (2 * np.pi) * A.shape[1]
    r = np.clip((np.hypot(X, Z) - .02) / (R - .02) * (A.shape[0] - 1), 0, A.shape[0] - 1)
    return cv2.remap(np.concatenate([A, A[:, :2]], 1).astype(np.float32), t.astype(np.float32), r.astype(np.float32), cv2.INTER_LINEAR)


def spin(C, val, R, seed=3):
    """lấp kín mặt sàn: chỗ camera ref không thấy lấy từ chỗ thấy được ở CÙNG bán kính, xoay quanh tâm. C [(màu, phủ)], val [0–1 chỗ thấy thật]"""
    n = val[0].shape[0]
    x = np.linspace(-R, R, n, dtype=np.float32)
    X, Z = np.meshgrid(x, x)
    st, rs = g(np.clip(np.mean(val, 0) * 1.15 - .15, 0, 1), n / 110), np.random.default_rng(seed)
    SC, MP = [], []
    for j, (d, m) in enumerate([(180, 0), (180, 1), (0, 1), (60, 0), (-60, 0), (90, 0), (-90, 0), (120, 0), (-120, 0), (150, 1), (-150, 1), (35, 0), (-35, 0)]):
        c, s, Xm = math.cos(math.radians(d)), math.sin(math.radians(d)), -X if m else X
        mp = tuple((((q / R + 1) / 2) * (n - 1)).astype(np.float32) for q in (c * Xm - s * Z, s * Xm + c * Z))
        v = cv2.remap(st, *mp, cv2.INTER_LINEAR, borderValue=0)
        noise = cv2.resize(rs.random((6, 6)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) - .5
        SC.append(g(v, n / 70) * (1 - .012 * j) + .1 * noise * (v > .05) - (v < .35) * .8), MP.append(mp)
    SC = np.stack(SC)
    W = np.stack([g(w, n / 200) for w in np.exp((SC - SC.max(0)) / .035)])
    W /= np.maximum(W.sum(0), 1e-4)
    out = []
    for (c, a), v in zip(C, val):
        v = np.clip(v, 0, 1)
        v = v * ss(.5, .97, g(v, n * .03))                                       # nối êm: bỏ dải sát mép chỗ khuất, nếu không thì hiện một đường thẳng
        num, al, wt, cv_, av = np.zeros_like(c), np.zeros_like(a), np.zeros_like(a), c * (a * v)[..., None], a * v
        for w, mp in zip(W, MP):
            if w.max() > .05:
                s = lambda q: cv2.remap(np.ascontiguousarray(q), *mp, cv2.INTER_LINEAR, borderValue=0)
                num, al, wt = num + s(cv_) * w[..., None], al + s(av) * w, wt + s(v) * w
        fa, fc = al / np.maximum(wt, .02) * ss(.02, .2, wt), num / np.maximum(al, 1e-3)[..., None]
        na = a * v + fa * (1 - v)
        out.append((np.clip((c * (a * v)[..., None] + fc * (fa * (1 - v))[..., None]) / np.maximum(na, 1e-3)[..., None], 0, 1), np.clip(na, 0, 1)))
    return out


# ---------- xuất tờ phim
def fit(s, c, a, prior):
    """dải màu theo độ xám, bình phương nhỏ nhất, có dải chung kéo lại chỗ ít điểm ảnh"""
    m = a.ravel() > .05
    s, c, a = s.ravel()[m], c.reshape(-1, 3)[m], a.ravel()[m]
    k = np.clip(np.searchsorted(STOPS, s, side="right") - 1, 0, len(STOPS) - 2)
    t = (s - STOPS[k]) / (STOPS[k + 1] - STOPS[k])
    A, B = np.zeros((len(STOPS),) * 2), np.zeros((len(STOPS), 3))
    for i, j, w in ((k, k, (1 - t) ** 2), (k + 1, k + 1, t * t), (k, k + 1, t * (1 - t)), (k + 1, k, t * (1 - t))):
        np.add.at(A, (i, j), a * w)
    np.add.at(B, k, (a * (1 - t))[:, None] * c), np.add.at(B, k + 1, (a * t)[:, None] * c)
    return np.clip(np.linalg.solve(A + 4 * np.eye(len(STOPS)), B + 4 * prior), 0, 1)


def atlas(path, fs, C, cols):
    """tờ xám + alpha, mỗi khung một ô; dải màu đo lại theo tuổi. Trả về phần cần cho effect.json"""
    grey = lambda c: (c.mean(-1) + c.max(-1)) / 2        # trung bình ba kênh thì quầng nhạt (.5 .2 .45) và vạch đỏ gắt (1 .1 .1) cùng một độ xám: quầng bị tô màu của vạch, cháy lên
    al, co = np.concatenate([a.ravel()[::7] for _, a in C]), np.concatenate([c.reshape(-1, 3)[::7] for c, _ in C])
    glob, rows, cells, err = fit(grey(co), co, al, np.repeat(STOPS[:, None], 3, 1)), [], [], []
    for c, a in C:
        s = grey(c)
        r = fit(s, c, a, glob)
        rows.append(r)
        err.append(float((np.abs(np.stack([np.interp(s, STOPS, r[:, i]) for i in range(3)], -1) - c).mean(-1) * a).sum() / max(1, a.sum())))
        w, w2, m = g(a, 3) + 1e-4, g(a, 14) + 1e-5, np.ones_like(a)
        m[:2] = m[-2:] = m[:, :2] = m[:, -2:] = 0                                 # viền trống để ô bên không lem sang
        cells.append((np.where(a > .02, s, np.where(w > .01, g(s * a, 3) / w, g(s * a, 14) / w2)), a * m))
    while len(cells) % cols:
        cells.append((cells[0][0] * 0, cells[0][1] * 0))
    page = lambda i: (np.clip(np.vstack([np.hstack([t[i] for t in cells[k:k + cols]]) for k in range(0, len(cells), cols)]), 0, 1) * 255 + .5).astype(np.uint8)
    s, a = page(0), page(1)
    cv2.imencode(".png", np.dstack([s, s, s, a]))[1].tofile(str(path))
    n = fs[-1] - fs[0] + (fs[-1] - fs[-2] if len(fs) > 1 else 1)
    age, pick = [(f + .5 - fs[0]) / n for f in fs], np.unique(np.linspace(0, len(fs) - 1, min(len(fs), 16)).round().astype(int))
    hot = [[round(age[i], 4), dec((rows[max(0, i - 1)] + 4 * rows[i] + rows[min(len(rows) - 1, i + 1)]) / 6).round(3).tolist()] for i in pick]
    hot = hot if len(hot) > 1 else [[0, hot[0][1]], [1, hot[0][1]]]
    return dict(n=int(n), grid=[cols, len(cells) // cols], count=len(fs), size=s.shape[::-1], err=round(255 * float(np.mean(err)), 1),
                film=[[0, 0]] * (age[0] > 0) + [[round(q, 4), i] for i, q in enumerate(age)], ramp=dict(pos=[round(float(x), 3) for x in STOPS], hot=hot, cool=hot))


class Video:
    def __init__(s, path):
        path = Path(path)
        s.at, s.cfg = path.parent, json.loads(path.read_text(encoding="utf-8"))
        s.cam, s.fps, s.zero, s.kept = Camera(json.loads((s.at / s.cfg["camera"]).read_text(encoding="utf-8"))), float(s.cfg.get("fps", 30)), float(s.cfg.get("zero", 0)), {}
        s.films = s.cfg.get("films", [])
        p = s.cfg.get("plate", 1)
        s.plate = s.read(s.at / p) if isinstance(p, str) else np.mean([s.frame(f) for f in (range(p[0], p[1] + 1) if isinstance(p, list) else [p])], 0)
        s.plate = g(s.plate.astype(np.float32), 4)

    def read(s, p):
        im = cv2.imdecode(np.fromfile(str(p), np.uint8), 1)
        if im is None:
            sys.exit(f"không đọc được ảnh {p}")
        if im.shape[1::-1] != (s.cam.W, s.cam.H):
            sys.exit(f"{p} cỡ {im.shape[1]}x{im.shape[0]} mà camera giải cho ảnh {s.cam.W}x{s.cam.H}: giải lại camera hoặc trích khung đúng cỡ")
        return im[..., ::-1].astype(np.float32) / 255

    def frame(s, f):
        if f not in s.kept:
            s.kept[f] = s.read(s.at / (s.cfg["frames"] % int(f)))
        return s.kept[f]

    def map(s, P):
        q = s.cam.px(np.asarray(P, np.float64).reshape(-1, 3)).astype(np.float32)
        return q[:, 0].reshape(P.shape[:-1]) - .5, q[:, 1].reshape(P.shape[:-1]) - .5

    def look(s, im, P):
        return np.clip(cv2.remap(im.astype(np.float32), *s.map(P), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)

    def inside(s, P):
        """trong khung là 1; ngoài khung tan dần để xoay camera không thấy cạnh cắt thẳng"""
        x, y = s.map(P)
        return 1 - ss(0, .12 * s.cam.W, np.maximum.reduce([-x, x - s.cam.W + 1, -y, y - s.cam.H + 1, np.zeros_like(x)]))

    def shot(s, f, cx=0., cz=0.):
        """hàm đọc độ sáng khung f theo tọa độ quanh tâm (cx, cz), ở độ cao h"""
        im = g(s.frame(f).mean(-1), .8)
        return lambda X, h, Z: s.look(im, np.stack([X + cx, X * 0 + h, Z + cz], -1).astype(np.float32))

    def centre(s, F, f):
        a = F.get("at", [0, 0, 0])
        if isinstance(a[0], (list, tuple)):
            return [float(np.interp(f, [k for k, _ in a], [v[i] for _, v in a])) for i in range(3)]
        return [float(v) for v in a]

    def ids(s, F):
        a = F["frames"]
        return list(range(a[0], a[1] + 1, a[2] if len(a) > 2 else 1))

    def mine(s, F, f):
        """phần ảnh thuộc về phim này"""
        o = F.get("owns", "all")
        if isinstance(o, dict):
            o = o[min(o, key=lambda k: abs(int(k) - f))]
        if o == "all":
            return np.ones((s.cam.H, s.cam.W), np.float32)
        m = np.zeros((s.cam.H, s.cam.W), np.uint8)
        cv2.fillPoly(m, [np.int32(o)], 255, cv2.LINE_AA)
        return g(m / 255., 1.5)

    def scale(s, F):
        """điểm ảnh một mét ở tâm phim"""
        c = np.float64(s.centre(F, s.ids(F)[0]))
        x, _ = s.map(np.stack([c - [.5, 0, 0], c + [.5, 0, 0]])[None])
        return float(abs(x[0, 1] - x[0, 0]))

    # ---- từng mặt
    def floor(s, F):
        fs, R = s.ids(F), float(F["r"])
        n = int(F.get("px", 1.15 * s.scale(F)) * 2 * R) // 2 * 2
        c = [s.centre(F, f) for f in fs]
        y = np.zeros(len(fs))
        if F.get("y") == "fit":
            got = [ringfit(s.shot(f, q[0], q[2]), .3, R * .95, np.arange(0, .4, .01), hide=(F.get("hide") or [.3])[0])[1] for f, q in zip(fs, c)]
            y = np.array([np.median(got[max(0, i - 2):i + 3]) for i in range(len(got))])
        elif F.get("y"):
            y[:] = float(F["y"])
        if F.get("z") == "fit":
            got = [ringfit(s.shot(f, q[0], q[2]), .3, R * .95, [0.], np.arange(-.5, .51, .02), hide=(F.get("hide") or [.3])[0])[2] for f, q in zip(fs, c)]
            c = [[q[0], q[1], q[2] + float(np.median(got[max(0, i - 2):i + 3]))] for i, q in enumerate(c)]
        F["_y"], F["_c"] = y, c
        s.kept_c = getattr(s, "kept_c", {}) | {F["id"]: dict(zip(fs, c))}
        x = np.linspace(-R, R, n, dtype=np.float32)
        X, Z = np.meshgrid(x, x)
        rr, e = np.hypot(X, Z), float(F.get("fade", .14))
        rim, out, val, pol = 1 - ss(R * (1 - e), R * .99, rr), [], [], F.get("fill", "spin") == "rings"
        T, Q = polar(R, int(R * F.get("px", 1.15 * s.scale(F))), 720)
        hw, tall = (F.get("hide") or [0, 0])[:2]

        def seen(P):
            """0–1: camera ref có thấy mặt này không: trong khung, trong vùng của phim, không khuất sau vật đứng"""
            v = s.look(own, P) * (s.inside(P) > .999)
            if hw:
                d = np.float64(P) - s.cam.pos                                     # tia nhìn cắt trục đứng của vật che ở độ cao nào
                k = (ctr[2] - s.cam.pos[2]) / np.minimum(d[..., 2], -1e-6)
                at_x, at_y = s.cam.pos[0] + d[..., 0] * k - ctr[0], s.cam.pos[1] + d[..., 1] * k
                v = v * (1 - (1 - ss(hw * .8, hw * 1.2, np.abs(at_x))) * (k < 1) * (at_y < tall))
            return v.astype(np.float32)
        for f, ctr, h in zip(fs, c, y):
            own, im, bare = s.mine(F, f), s.frame(f), s.plate
            A, B = (T, Q) if pol else (None, None)
            P = np.stack([ctr[0] + Q * np.sin(T), Q * 0 + h, ctr[2] + Q * np.cos(T)], -1) if pol else np.stack([X + ctr[0], X * 0 + h, Z + ctr[2]], -1)
            V, U = s.look(im, P), s.look(bare, P)
            col, a = thin(V, U) if not F.get("solid") else (V, ss(.02, .08, np.abs(V - U).max(-1)))
            out.append((col, a * s.inside(P))), val.append(seen(P))
        if pol:
            v = np.min(val, 0)
            k = turns(np.stack([(c_.mean(-1) * a) for c_, a in out]).astype(np.float32), v)
            done = []
            for (c_, a), t in zip(out, k):
                pre = turned(c_ * a[..., None], v, t)
                a2 = turned(a, v, t)
                done.append((flatten(pre / np.maximum(a2, 1e-3)[..., None], R, n), flatten(a2, R, n)))
            out = done
        elif F.get("fill", "spin") == "spin":
            out = spin(out, val, R)
        return [(np.clip(c_, 0, 1), np.clip(a, 0, 1) * rim) for c_, a in out]

    def stand(s, F):
        w, h, k, out = float(F["w"]), float(F["h"]), float(F.get("px", 1.15 * s.scale(F))), []
        nw, nh, low = int(w * k) // 2 * 2, int(h * k) // 2 * 2, float(F.get("clean", 0))
        e = float(F.get("fade", .14))
        X, Y = np.meshgrid(np.linspace(-w / 2, w / 2, nw, dtype=np.float32), np.linspace(h, 0, nh, dtype=np.float32))
        side = 1 - ss(1 - e, .99, np.abs(X) / (w / 2))
        led = getattr(s, "kept_c", {}).get(F.get("with"), {})
        if F.get("with") and not led:
            sys.exit(f"{F['id']}: phim sàn {F['with']} phải đứng trước nó trong films")
        F["_c"] = [led[min(led, key=lambda k: abs(k - f))] if led else s.centre(F, f) for f in s.ids(F)]
        for f, c in zip(s.ids(F), F["_c"]):
            P = np.stack([X + c[0], Y + c[1], X * 0 + c[2]], -1)
            V, U = s.look(s.frame(f), P), s.look(s.plate, P)
            col, a = (V, ss(.02, .08, np.abs(V - U).max(-1))) if F.get("solid") else thin(V, U)
            a = a * s.look(s.mine(F, f), P) * s.inside(P)
            if low:
                col, a = clean(col, a, h, low, min(.5, h - low))
            out.append((np.clip(col, 0, 1), np.clip(a, 0, 1) * side * (1 - ss(h * (1 - e * .5), h, Y))))
        return out

    def cells(s, F):
        if F["face"] not in ("floor", "stand"):
            sys.exit(f"{F['id']}: face chỉ có floor hoặc stand. Mặt cầu, vành, dải cong: xem mục Mặt khác trong references/film-from-video.md")
        return getattr(s, F["face"])(F)

    def back(s, F, C, i, under):
        """vẽ lại một khung của phim qua camera ref"""
        x, y = np.meshgrid(np.arange(s.cam.W) + .5, np.arange(s.cam.H) + .5)
        c, f = F["_c"][i], s.ids(F)[i]
        O = s.cam.pos
        D = np.moveaxis(s.cam.ray(x, y), 0, -1)
        col, a = C[i]
        if F["face"] == "floor":
            k = (F["_y"][i] - O[1]) / np.minimum(D[..., 1], -1e-6)
            u, v, w, h = O[0] + D[..., 0] * k - c[0], O[2] + D[..., 2] * k - c[2], 2 * F["r"], 2 * F["r"]
            mx, my, ok = (u / w + .5) * (a.shape[1] - 1), (v / h + .5) * (a.shape[0] - 1), (D[..., 1] < 0)
        else:
            k = (c[2] - O[2]) / np.minimum(D[..., 2], -1e-6)
            u, v = O[0] + D[..., 0] * k - c[0], O[1] + D[..., 1] * k - c[1]
            mx, my, ok = (u / F["w"] + .5) * (a.shape[1] - 1), (1 - v / F["h"]) * (a.shape[0] - 1), (D[..., 2] < 0)
        q = lambda m: cv2.remap(m.astype(np.float32), mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
        al = np.clip(q(a) * ok, 0, 1)
        return over(np.clip(q(col * a[..., None]) / np.maximum(q(a), 1e-3)[..., None], 0, 1), al, under)


def mesh(path, F):
    """tấm phẳng đúng cỡ thật; sàn trải theo hướng nhìn từ trên, tấm đứng có gốc ở chân"""
    if F["face"] == "floor":
        r = F["r"]
        V, T = [(-r, 0, -r), (r, 0, -r), (r, 0, r), (-r, 0, r)], [(0, 1), (1, 1), (1, 0), (0, 0)]
        path.write_text("".join(f"v {a} {b} {c}\n" for a, b, c in V) + "".join(f"vt {a} {b}\n" for a, b in T) + "f 4/4 3/3 2/2 1/1\n")
        return True


def above(C):
    """mặt cắt ngang của cột, xoay tròn quanh trục: dùng khi nhìn dọc trục từ trên xuống, lúc tấm đứng chỉ còn một vệt"""
    h, w = C[0][1].shape
    x = np.linspace(-1, 1, 64, dtype=np.float32)
    r = np.hypot(*np.meshgrid(x, x))
    mx, my = ((r + 1) / 2 * w - .5).astype(np.float32), np.full_like(r, h * .45)
    q = lambda m: cv2.remap(m.astype(np.float32), mx, my, cv2.INTER_LINEAR)
    return [(q(c), q(a) * (1 - ss(.8, 1, r))) for c, a in C]


def layer(s, F, A, order):
    fs = s.ids(F)
    sec = lambda f: round((f - .5 - s.zero) / s.fps + .5 / s.fps - .0005, 4)
    c, life = F["_c"], round(A["n"] / s.fps, 4)
    y = F.get("_y", [0] * len(fs))
    pos = [[round(q[0], 3), round((q[1] + F["h"] / 2) if F["face"] == "stand" else float(h) + .004, 3), round(q[2], 3)] for q, h in zip(c, y)]
    p = dict(at=pos[0], size=2 * F["r"] if F["face"] == "floor" else 1, seed=0, film=A["film"], frame=0)
    if len({tuple(q) for q in pos}) > 1:                                          # vật trượt, vòng bay lên: cả phim đi theo
        p["track"] = [[round(i * life / len(pos), 4), q] for i, q in enumerate(pos)]
    L = dict(id=F["id"], name=F.get("name", F["id"]), family="gradient", mesh=F["id"] if F["face"] == "floor" else "quad", orient="fixed" if F["face"] == "floor" else "upright",
             blend="alpha", size=1, count=1, delay=sec(fs[0]), life=life, emit={"points": [p]}, alphaCurve=[[0, 1], [1, 1]], hdr=[1, 1, 1],
             tex=dict(main=F["id"], erode="white", mask="white", warp="white"), wrap={"main": "Clamp"}, frame=dict(grid=A["grid"], frames=A["count"], run=A["count"], blend=True, empty=True),
             params=dict(ramp=A["ramp"], soft=0, fade=True, shade=[.02, 0]), order=order)
    if F["face"] == "stand":
        L["aspect"] = [F["w"], F["h"]]
    return L


def listed(path, layers):
    """khai các tờ phim vào tex/index.csv, giữ nguyên dòng của texture khác"""
    head, rows = "id,file,slots,grid,frames,wrap,foot,even,comp".split(","), []
    if path.exists():
        with open(path, encoding="utf-8-sig", newline="") as f:
            head, *rows = [q for q in csv.reader(f) if q]
    new = {L["id"]: dict(id=L["id"], file=L["id"] + ".png", slots="main", grid="x".join(map(str, L["frame"]["grid"])), frames=L["frame"]["frames"], wrap="Clamp") for L in layers}
    rows = [q for q in rows if q[0] not in new] + [[d.get(h, "") for h in head] for d in new.values()]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([head] + rows)


INIT = {"frames": "khung/%03d.png", "camera": "camera.json", "fps": 30, "zero": 1, "plate": [1, 10],
        "films": [{"id": "vong_san", "face": "floor", "at": [0, 0, 0], "r": 2.2, "z": "fit", "frames": [40, 60], "fill": "rings", "hide": [.3, 6]},
                  {"id": "cot_dung", "face": "stand", "at": [0, 0, 0], "with": "vong_san", "w": 1.6, "h": 6, "clean": 1.2, "frames": [40, 60]}]}


def tag(im, text):
    text = "".join(q for q in unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D")) if ord(q) < 128)      # chữ của opencv không có dấu
    im = np.ascontiguousarray((np.clip(im, 0, 1)[..., ::-1] * 255).astype(np.uint8))
    cv2.putText(im, text, (6, 16), 0, .5, (190, 255, 190), 1, cv2.LINE_AA)
    return im


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["init", "flat", "height", "make", "peel"]), ap.add_argument("config", type=Path), ap.add_argument("out", nargs="?", type=Path)
    ap.add_argument("--at", default=""), ap.add_argument("--y", type=float, default=0), ap.add_argument("--r", default=""), ap.add_argument("--only", default=""), ap.add_argument("--w", type=int, default=420)
    ap.add_argument("--centre", default="0,0", help="flat, height: x,z của tâm")
    a = ap.parse_args()
    if a.cmd == "init":
        if a.config.exists():
            sys.exit(f"{a.config} đã có, không ghi đè")
        a.config.write_text(json.dumps(INIT, ensure_ascii=False, indent=1), encoding="utf-8")
        return print(f"{a.config}: điền frames, camera, plate, zero rồi chạy flat")
    s, T = Video(a.config), [int(x) for x in a.at.split(",") if x]
    cx, cz = [float(x) for x in a.centre.split(",")]
    num = [float(x) for x in a.r.split(",") if x]
    if a.cmd in ("flat", "height", "peel") and not T:
        ap.error(f"{a.cmd} cần --at SỐ_KHUNG,…")
    if a.cmd in ("flat", "make", "peel") and not a.out:
        ap.error(f"{a.cmd} cần nơi ghi")
    if a.cmd == "flat":
        R, row = num[-1] if num else 2.5, []
        x = np.linspace(-R, R, a.w, dtype=np.float32)
        X, Z = np.meshgrid(x, x)
        for f in T:
            im = tag(s.look(s.frame(f), np.stack([X + cx, X * 0 + a.y, Z + cz], -1)), f"khung {f} y {a.y:g}")
            for q in np.arange(.5, R, .5):
                cv2.circle(im, (a.w // 2, a.w // 2), int(q / R * a.w / 2), (90, 200, 90), 1, cv2.LINE_AA)
            row.append(im)
        cv2.imencode(".jpg", np.hstack(row), [1, 92])[1].tofile(str(a.out))
        return print(f"{a.out}: trên là phía xa, dưới là phía camera. Vòng của effect phải chạy song song vòng xanh ở mọi phía; nửa xa lệch thì chạy height")
    if a.cmd == "height":
        r0, r1 = (num + [2.2])[:2] if len(num) > 1 else (.3, num[0] if num else 2.2)
        for f in T:
            shot = s.shot(f, cx, cz)
            A, B = ringfit(shot, r0, r1, np.arange(-.06, .6, .01)), ringfit(shot, r0, r1, [0.], np.arange(-.8, .81, .02))
            base = ringfit(shot, r0, r1, [0.])[0]
            print(f"khung {f}: vòng lơ lửng → cao {A[1]:.2f} m (gắt gấp {A[0] / max(base, 1e-9):.2f} lần y=0) | vòng dính sàn → dời tâm {B[2]:+.2f} m theo z (gấp {B[0] / max(base, 1e-9):.2f} lần)")
        return print("Một góc quay không phân biệt được hai cách. Vòng sóng, vũng, vết cháy là thứ DÍNH SÀN: giữ y=0, ghi z: \"fit\". Ký hiệu, vòng phép bay lên thật thì ghi y: \"fit\".")
    films, order = [F for F in s.films if not a.only or F["id"] in a.only.split(",")], 10
    if a.cmd == "make":
        for d in ("tex", "mesh"):
            (a.out / d).mkdir(parents=True, exist_ok=True)
        L = []
        for i, F in enumerate(films):
            C, fs = s.cells(F), s.ids(F)
            A = atlas(a.out / "tex" / f"{F['id']}.png", fs, C, int(F.get("cols", max(1, round(math.sqrt(len(fs) * C[0][1].shape[0] / C[0][1].shape[1]))))))
            mesh(a.out / "mesh" / f"{F['id']}.obj", F)
            L.append(layer(s, F, A, order + i))
            if F.get("top") and F["face"] == "stand":
                B, foot = atlas(a.out / "tex" / f"{F['id']}_tren.png", fs, above(C), max(1, round(math.sqrt(len(fs))))), F["_c"][len(fs) // 2]
                T = layer(s, dict(F, id=F["id"] + "_tren", name=F.get("name", F["id"]) + " nhìn từ trên"), B, order + i + .5)
                eye = [round(foot[0], 3), round(foot[1] + .6, 3), round(foot[2], 3)]
                T.update(orient="billboard", aspect=[F["w"], F["w"]], blend="add", hdr=[1.6] * 3, ztest=False, sight=dict(at=eye, up=[58, 76]))
                for q in [T["emit"]["points"][0]["at"]] + [v for _, v in T["emit"]["points"][0].get("track", [])]:
                    q[1] = round(foot[1] + .3, 3)
                L[-1]["sight"] = dict(at=eye, flat=[60, 78])
                L.append(T)
            print(f"{F['id']}: {A['count']} khung, tờ {A['size'][0]}x{A['size'][1]}, lệch màu {A['err']}/255" + (f", cao {F['_y'].min():.2f}–{F['_y'].max():.2f} m, tâm z {min(q[2] for q in F['_c']):+.2f}–{max(q[2] for q in F['_c']):+.2f}" if F["face"] == "floor" else "") + (" — TỜ QUÁ 4096, giảm px hoặc bước khung" if max(A["size"]) > 4096 else ""))
        listed(a.out / "tex" / "index.csv", L)
        (a.out / "layers.json").write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
        return print(f"{a.out / 'layers.json'}: dán vào layers của effect.json, khai comp, tier, phase, job rồi page.py check")
    rows = []
    for f in T:                                                                   # peel: khung | từng phim trên nền xám | ghép lại | chỗ lệch
        im, row, stack = s.frame(f), [], s.plate.copy()
        row.append(tag(im, f"khung {f}"))
        for F in films:
            G = dict(F, frames=[f, f])
            if not F["frames"][0] <= f <= F["frames"][1]:
                row.append(tag(im * 0 + .2, F["id"] + " (không có)"))
                continue
            C = s.cells(G)
            row.append(tag(s.back(G, C, 0, im * 0 + .22), F["id"] + (f" cao {G['_y'][0]:.2f} z {G['_c'][0][2]:+.2f}" if F["face"] == "floor" else ""))), (stack := s.back(G, C, 0, stack))
        d = np.abs(stack - im).mean(-1)
        row += [tag(stack, f"ghép lại, lệch {255 * float(d.mean()):.1f}"), tag(np.repeat(np.clip(d * 4, 0, 1)[..., None], 3, -1), "lệch x4")]
        rows.append(np.hstack([cv2.resize(q, (a.w, round(a.w * s.cam.H / s.cam.W)), interpolation=cv2.INTER_AREA) for q in row]))
    cv2.imencode(".jpg", np.vstack(rows), [1, 92])[1].tofile(str(a.out))
    print(f"{a.out}: ô nào có hình của vật khác (nửa vòng sàn dính trên tấm đứng) là hỏng: chỉnh owns, clean, hide rồi chạy lại")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
