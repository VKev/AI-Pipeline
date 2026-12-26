"""Ảnh màu → ảnh xám và dải màu. Dùng chung cho texture.py và bộ cọ của vfx-creator. Cần numpy.

Xám là vị trí trên dải màu (0 chỗ tối nhất của hình, 1 chỗ sáng nhất), alpha là chỗ có hình.
Dải màu ghi màu nhìn thấy trên màn hình (hex); linear() đổi sang số HDR mà runtime dùng.
"""
import math
import numpy as np

LUMA = np.float32([.299, .587, .114])
STOPS = (0, .2, .4, .6, .8, 1)


def linear(c):
    """Màu trên ảnh (0..255, sau tonemap) về HDR tuyến tính, cùng đường cong với runtime.js."""
    y = np.asarray(c, float) / 255
    y = np.minimum(np.where(y <= .04045, y / 12.92, ((y + .055) / 1.055) ** 2.4), .86)
    return np.where(y < .75, y, .75 + (np.exp((y - .75) / .25 * math.log(1 + 59.25 * 30)) - 1) / 30)


def split(rgb, a):
    """rgb (H, W, 3) và a (H, W) trong 0..1 → (xám 0..1, mốc, màu 0..255 ở từng mốc, độ lệch trung bình 0..255 sau khi tô lại)."""
    rgb, m = np.asarray(rgb, np.float32) * 255, np.asarray(a) > .06
    if not m.any():
        raise ValueError("ảnh không có chỗ nào đặc")
    L = rgb @ LUMA
    lo, hi = np.percentile(L[m], [1, 99.5])
    t = np.clip((L - lo) / max(1, hi - lo), 0, 1)
    near = [m & (abs(t - x) < .12) for x in STOPS]
    have = [(x, np.median(rgb[q], 0)) for x, q in zip(STOPS, near) if q.sum() > 8]
    pos, col = [x for x, _ in have], np.array([c for _, c in have])
    return t, pos, col, float(np.abs(tint(t, pos, col) - rgb).mean(-1)[m].mean())


def tint(t, pos, col):
    """Tô lại ảnh xám 0..1 theo dải màu, ra 0..255."""
    col = np.asarray(col, float)
    return np.stack([np.interp(t, pos, col[:, k]) for k in range(3)], -1)


hexes = lambda col: ["#%02x%02x%02x" % tuple(int(round(float(v))) for v in c) for c in col]
rgbs = lambda hx: np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hx], float)


def ramp(pos, col):
    """params.ramp của một lớp trong effect.json."""
    hot = [[round(float(v), 4) for v in linear(c)] for c in col]
    return {"pos": [round(float(x), 2) for x in pos], "hot": [[0, hot], [1, hot]]}
