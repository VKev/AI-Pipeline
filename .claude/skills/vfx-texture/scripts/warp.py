"""Lấy texture thẳng từ ảnh hoặc video ref: gỡ hiệu ứng màn hình, tách đúng một part bằng mask, nắn thẳng (warp), đổi sang xám.

  python warp.py grid  warp.json SOI.png "KHUNG,x,y,w,h;…" [--cols 3]   phóng to có lưới toạ độ px gốc, để chấm điểm và chọn khung
  python warp.py mask  warp.json SOI.png "KHUNG,x,y,w,h;…" [--by g --key .4,.5]   xem trước mask: mỗi mảng rời một số, kèm điểm seed dán được
  python warp.py make  warp.json [ID …]                                  ra ID.png (xám + alpha), so.png để soát, place.json để đặt lớp
  python warp.py match warp.json ID ANH.png --grid 3,2                   một texture vẽ tay giống hình thật tới đâu, từng ô

warp.json:
  {"folder": INPUT_DIR, "video": "clip.mp4" | "frames": "khung/{:03d}.png", "fps": 30, "out": "tex", "plate": "nen.png",
   "cam": {"C": {"pos":[…], "f":[…], "r":[…], "u":[…], "focal":565, "size":[1280,720]}},
   "tex": [{"id": "mui", "grid": [3,2], "cell": [512,512], "tones": 2, "cells": [CELL, …]}]}
"level": .6 ở từng tex kéo mọi ô về cùng độ sáng giữa: cần khi các ô lấy ở tuổi khác nhau, vì nguội dần là việc của dải màu theo tuổi.
Không ghi video, frames thì "at" là số thứ tự ảnh ref trong trang chung, đếm từ 1.

CELL = khung + mask + cách nắn. Mask gồm ba tầng, nhân với nhau:
  at     khung lấy hình. Danh sách khung thì lấy trung vị: vật đứng yên (vết nứt, vòng sàn) sạch hết hạt bay ngang
  move   {"khung": [dx, dy], …} part đã dời bao nhiêu px so với khung đầu của at. Trung vị bám theo part, nên hạt nằm đè (đứng chỗ khác so với part ở mỗi khung) tự mất. take: .3 thay trung vị khi thứ đè lên sáng hơn, .7 khi tối hơn
  keep   đa giác giữ lại, px gốc. drop: danh sách đa giác bỏ đi. Cần khi hai part dính nhau
  torn   bề rộng px: mép do đa giác cắt là mép giả, cho nó rách theo nhiễu như mép thật. Dùng khi tách một cánh ra khỏi mảng liền
  by     kênh tách lớp màu: g (lửa: quầng đỏ thấp, thân cam và lõi kem cao), r, b, lum, sat, dark (gai đen, khói), diff (khác nền)
  key    [thấp, cao] độ phủ chạy từ 0 tới 1. Bỏ trống thì tự tìm mức có mép sắc nhất: mép nét vẽ, không phải mép quầng
  seed   [[x, y], …] chỉ giữ mảng liền chứa các điểm này. Nhanh hơn vẽ đa giác
  soft   true: độ phủ lấy từ độ khác nền thay cho cắt ngưỡng. Dùng cho khói, vệt nhòe, quầng
  heal   danh sách đa giác bị vật khác đè: coi như có hình, tông lấp từ xung quanh. fill, crumb: px² của lỗ được lấp, vụn bị bỏ
Nhiều part đè lên nhau thì mỗi part một ô riêng, ghi "part": ID. Trước hết chọn "at" là khung part đó đứng một mình (lệnh cover của vfx-parts chỉ khung). Không có khung nào thì gỡ lớp nằm trên:
  over   {"by": "b", "key": [.6,.7], "reach": 12}: lớp sáng hơn mức này nằm trên. Bỏ nó ra, phần bị che bên dưới lấp lại trong tầm reach px
  thin   px: bỏ kim, tia mảnh hơn chừng này vắt ngang, lấp lại chỗ nó che
Lấy chính lớp nằm trên thì tách bằng by, key của riêng nó (gai vàng trên cánh cam: by b).
  core   true: vật có viền sáng, ruột tối (than, vòng cháy): ruột là phần của nó, giữ đặc với màu tối của chính nó, không để thủng
  trim   0–1: nét dài bị tia, mũi nhọn của part khác vắt ngang cùng tông, không tách màu được. Mép hai bên chỉ được đổi từ từ dọc nét, trong tầm trim × bề dài; nhánh chìa ra khỏi mép đó là của part kia, bỏ. .15–.3, dùng với strip, ring
  comb   px: chải dọc dải. Thân tia, vệt sáng không có chi tiết ngang, nên chải là hết viền của hạt từng đè lên
  burn   "rim": không đo được vì bị che, thì cháy từ mép và khe tối vào. Hoặc [khung đầu, khung cuối] cho hình bị ăn dần: "at" là khung đầy nhất, mọi khung sau chỉ ghi vào MỘT bản đồ cháy (chỗ sáng cháy sau cùng).
         Ra thêm ID-chay.png cùng lưới và curve dpx trong place.json. Không chép từng khung thành flipbook
Cách nắn, "as":
  cut    một mảnh, đặt thẳng: root (chân), tip (ngọn) → ngọn lên trên; bỏ trống thì giữ nguyên hướng. foot: true cho chân chạm đáy ô
  strip  dải theo path [[x,y],…], width (số hoặc danh sách) → u dọc đường, v ngang. loop: true cho ghép liền hai đầu
  ring   center, r [trong, ngoài], axes [[ax,ay],[bx,by]] cho vòng bị nghiêng → u quanh vòng, v từ trong ra. from, sweep: độ
  quad   bốn góc trên trái, trên phải, dưới phải, dưới trái → hết phối cảnh
  floor  cam, at3 [x, z] mét, size mét, turn độ → nhìn thẳng từ trên xuống sàn (cần cam)
"""
import argparse, base64, hashlib, io, json, math, sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in ("vfx-pipeline-visualization", "vfx-parts", "vfx-creator"):
    sys.path.insert(0, str(ROOT / p / "scripts"))
sys.path.insert(0, str(ROOT / "vfx-texture" / "scripts"))
import grey as shades
import lift
from lift import S

K = 4                                                                       # phóng bốn lần trước khi cắt, để mép mịn
CHANNEL = {"r": lambda c: c[..., 0], "g": lambda c: c[..., 1], "b": lambda c: c[..., 2], "lum": lambda c: c @ np.float32([.299, .587, .114]),
           "sat": lambda c: c.max(-1) - c.min(-1), "dark": lambda c: 1 - c @ np.float32([.299, .587, .114])}


def stop(text):
    sys.exit("Dừng: " + text)


class Source:
    """ảnh ref ở một khung, đã gỡ hiệu ứng màn hình khi trang có bước Màn hình"""
    def __init__(s, spec, base):
        s.spec, s.base, s.keep, s.cap, s.told = spec, base, {}, None, set()
        s.post, s.pages, s.clock = None, None, None
        if spec.get("folder"):
            from book import Book
            b = Book(base / spec["folder"])
            s.post = (b.get("post") or {}).get("effects")
            if s.post is None:
                print("XEM LẠI trang chưa có bước Màn hình: chạy screen.py của vfx-parts trước, không thì khung bị méo, bị nhòe vẫn lọt vào texture")
            if not spec.get("video") and not spec.get("frames"):
                from measure import seconds
                s.pages = b.need("bbox")["images"]; s.clock = seconds(b, len(s.pages))[0]

    def path(s, p):
        return (s.base / p) if not Path(p).is_absolute() else Path(p)

    def raw(s, at):
        if s.pages:
            q = s.pages[int(at) - 1]["src"]; im = cv2.imdecode(np.frombuffer(base64.b64decode(q.split(",", 1)[1]), np.uint8), cv2.IMREAD_COLOR)
        elif s.spec.get("frames"):
            f = s.path(s.spec["frames"].format(int(at))); im = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_COLOR) if f.exists() else None
        else:
            s.cap = s.cap or cv2.VideoCapture(str(s.path(s.spec["video"]))); s.cap.set(cv2.CAP_PROP_POS_FRAMES, int(at)); im = s.cap.read()[1]
        if im is None: stop(f"không đọc được khung {at}")
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255

    def second(s, at):
        return s.clock[int(at) - 1] if s.clock else at / s.spec.get("fps", 30) + s.spec.get("zero", 0)

    def get(s, at):
        if at not in s.keep:
            im = s.raw(at)
            if s.post:
                from clean import judge, restore
                fx, rim = judge(s.post, s.second(at), im.shape[0]); hurt = [q for q in fx if q["how"] in ("go", "tranh", "giua")]
                if hurt and at not in s.told:
                    s.told.add(at); print(f"   khung {at}: " + "; ".join(f"{q['id']} {q['say']} → {'đã gỡ' if q['how'] == 'go' else 'KHÔNG gỡ được, chọn khung khác' if q['how'] == 'tranh' else 'chỉ dùng phần giữa'}" for q in hurt))
                im = restore(im, s.post, s.second(at))
            s.keep[at] = im
        return s.keep[at]

    def plate(s, at):
        p = s.spec.get("plate")
        if isinstance(p, dict): p = next((v for k, v in p.items() if int(k.split("-")[0]) <= int(np.ravel(at)[0]) <= int(k.split("-")[1])), None)
        return lift.load(s.path(p)) if p else None


def window(c, shape):
    """vùng ảnh gốc đủ chứa mảnh này, dư một viền"""
    P = [*map(list, c.get("keep") or []), *map(list, c.get("path") or []), *map(list, c.get("quad") or [])]
    pad = 10 + float(np.max(c.get("width") or 0)) / 2
    if c.get("as") == "ring":
        a, b = np.float32(c.get("axes") or [[1, 0], [0, 1]]) * c["r"][1]; w, h = np.hypot(a[0], b[0]), np.hypot(a[1], b[1]); P += [[c["center"][0] - w, c["center"][1] - h], [c["center"][0] + w, c["center"][1] + h]]
    if c.get("win"):
        x, y, w, h = c["win"]; P, pad = [[x, y], [x + w, y + h]], 0
    if not P:
        r = c.get("reach", 90); P = [[x + a * r, y + b * r] for x, y in c.get("seed") or stop("cell cần keep, seed, win, path, center hoặc quad") for a, b in ((-1, -1), (1, 1))]
    P = np.float32(P); lo, hi = P.min(0) - pad, P.max(0) + pad
    return int(max(0, lo[0])), int(max(0, lo[1])), int(min(shape[1], math.ceil(hi[0]))), int(min(shape[0], math.ceil(hi[1])))


def crisp(im, cache={}):
    """phóng K lần giữ nét cọ"""
    k = hashlib.sha1(np.uint8(im * 255).tobytes() + str(im.shape).encode()).hexdigest()
    if k not in cache: cache[k] = lift.upscale(im, K, detail=.15, grain=.35)
    return cache[k]


def level(F, on):
    """mức của kênh có mép sắc nhất: mép nét vẽ dốc, mép quầng thoải. Trong các mức dốc gần bằng nhau thì lấy mức thấp, là đường bao ngoài"""
    f = cv2.GaussianBlur(F, (0, 0), 1.2); g = np.hypot(cv2.Sobel(f, cv2.CV_32F, 1, 0), cv2.Sobel(f, cv2.CV_32F, 0, 1)); v = f[on]
    lo, hi = np.percentile(v, 4), np.percentile(v, 99); L = np.linspace(lo, hi, 40)[3:-3]; s = np.array([g[on & (abs(f - x) < (hi - lo) * .02)].mean() if (on & (abs(f - x) < (hi - lo) * .02)).sum() > 60 else 0 for x in L])
    s = np.convolve(np.pad(s, 1, mode="edge"), [.25, .5, .25], "valid"); k = int(np.argmax(s >= s.max() * .86)); w = (hi - lo) * .07
    return float(max(0, L[k] - w)), float(min(1, L[k] + w))


def poly(P, X, Y):
    return lift.polymask(P, X, Y, .3)


def flame(src, c, M, org, key, X, Y, fps, tone=None):
    """các khung sau của một hình đang cháy, cùng chỗ cùng ô → bản đồ cháy, curve ngưỡng, độ phồng mỗi khung, phần lệch"""
    if c["burn"] == "rim":
        A = np.clip(read(M, X, Y, org), 0, 1); d = cv2.distanceTransform(np.uint8(A > .5), cv2.DIST_L2, 5); d = d / max(1, d.max()); g = cv2.GaussianBlur(tone, (0, 0), 2) if tone is not None else d; m = np.where(A > .3, .05 + .95 * np.clip(.65 * d ** .6 + .35 * g, 0, 1), 0).astype(np.float32); v = np.sort(m[m > 0]); m = np.where(m > 0, .02 + .98 * np.searchsorted(v, m) / max(1, len(v)), 0).astype(np.float32); return m, [[0, 1.], [.25, .92], [.6, .6], [1, -.05]], 0, 0., 0.
    from noisefit import burn
    a, b = c["burn"]; fr = list(range(int(c["at"]), b + 1)); h, w = M.shape; x0, y0 = org; near = cv2.dilate(np.uint8(M > .4), np.ones((K * 4 + 1,) * 2, np.uint8)).astype(np.float32); near = cv2.GaussianBlur(near, (0, 0), 3); Z = []
    for f in fr[1:]:
        im = cv2.resize(src.get(f)[y0:y0 + h // K, x0:x0 + w // K], (w, h), interpolation=cv2.INTER_CUBIC); F = cv2.GaussianBlur(CHANNEL[c.get("by", "lum")](im), (0, 0), 1.); Z.append(S(F, *key))
    cx, cy = (c["root"] if c.get("root") else [float(np.nanmean(X)), float(np.nanmean(Y))]); best = None
    for g in ([c["grow"]] if "grow" in c else [0, .02, .045, .08, .12]):
        A = [read(M, X, Y, org)] + [np.clip(read(np.float32(z * (1 if g else near)), cx + (X - cx) * (1 + g) ** (i + 1), cy + (Y - cy) * (1 + g) ** (i + 1), org), 0, 1) for i, z in enumerate(Z)]; A = np.stack(A); A[1:] *= np.clip(cv2.GaussianBlur(cv2.dilate(np.uint8(A[0] > .4), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 2), 0, 1)
        m = burn(np.stack([cv2.resize(z, (128, max(16, 128 * z.shape[0] // z.shape[1])), interpolation=cv2.INTER_AREA) for z in A]))[4]
        if best is None or m < best[0] - .01: best = (m, g, A)
    m, g, A = best; t, born, top, lv, e = burn(A[: ]); return t, [[round((top + u * (len(A) - 1 - top)) / max(1, len(A) - 1), 3), round(1 - th, 3)] for u, th in lv], g, e, (fr[-1] - fr[0]) / fps


def fetch(src, c):
    """một mảnh: (màu, độ phủ) ở vùng ảnh gốc phóng K lần, góc trên trái của vùng, mức key đã dùng, tỉ lệ mép bị đa giác cắt ngang"""
    ats = c["at"] if isinstance(c["at"], list) else [c["at"]]; first = src.get(ats[0]); x0, y0, x1, y1 = window(c, first.shape); G = [src.get(a)[y0:y1, x0:x1] for a in ats]
    if c.get("move"):                                                                             # các khung bám theo part: hạt đè lên đứng chỗ khác nhau so với part nên trung vị xóa sạch
        G = [cv2.warpAffine(src.get(a), np.float32([[1, 0, float(np.interp(a, *zip(*[(float(k), v[0]) for k, v in sorted(c["move"].items(), key=lambda z: float(z[0]))]))) + x0], [0, 1, float(np.interp(a, *zip(*[(float(k), v[1]) for k, v in sorted(c["move"].items(), key=lambda z: float(z[0]))]))) + y0]]), (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE) for a in ats]
    im = np.clip((np.quantile if c.get("take") else np.median)(np.stack(G), *([c["take"], 0] if c.get("take") else [0])), 0, 1).astype(np.float32); up = crisp(im); H, W = up.shape[:2]
    X, Y = np.meshgrid((np.arange(W, dtype=np.float32) + .5) / K - .5 + x0, (np.arange(H, dtype=np.float32) + .5) / K - .5 + y0)
    zone = poly(c["keep"], X, Y) if c.get("keep") else np.ones((H, W), np.float32)
    if c.get("keep") and c.get("torn"):
        import noise
        n = np.float32(noise.draw("smoke", size=256, seed=len(c["keep"]) + int(np.ravel(c["at"])[0]), even=True)); g = 256 / (c["torn"] * 7); n = cv2.remap(n, np.float32((X * g) % 256), np.float32((Y * g) % 256), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); z = cv2.copyMakeBorder(zone, 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=0)
        zone = S(cv2.GaussianBlur(z, (0, 0), c["torn"] * K * .5)[60:-60, 60:-60] - .5 - (n - .3) * .55, -.03, .03)
    for p in c.get("drop") or []: zone = zone * (1 - poly(p, X, Y))
    by, back = c.get("by", "lum"), src.plate(ats[0]); back = None if back is None else cv2.resize(back[y0:y1, x0:x1], (W, H), interpolation=cv2.INTER_CUBIC)
    if c.get("soft"):
        B = back if back is not None else np.broadcast_to(np.float32(c.get("back") or np.median(im.reshape(-1, 3)[np.argsort(im.reshape(-1, 3).sum(1))[: max(20, im[..., 0].size // 8)]], 0)), up.shape)
        if by == "dark": M = np.clip(1 - (up @ shades.LUMA) / np.maximum(B @ shades.LUMA, .02), 0, 1); rgb = up
        else: rgb, M = lift.unmix(up, B, lo=c.get("lo", .02), top=c.get("top", .9), solid=c.get("solid", 1.))
        if c.get("key"): M = np.clip((M - c["key"][0]) / (c["key"][1] - c["key"][0]), 0, 1)
        key = c.get("key") or [0, 1]; M = M * zone; whole = M
    else:
        F = np.abs(up - back).max(-1) if by == "diff" and back is not None else CHANNEL[by if by != "diff" else "lum"](up); F = cv2.GaussianBlur(F, (0, 0), 1.); on = zone > .5
        key = c.get("key") or level(F, on); whole = S(F, *key); M = whole * zone; rgb = up
    cutline = 0.
    if c.get("keep"):
        rim = (zone > .3) & (zone < .7); cutline = float((whole[rim] > .5).mean()) if rim.any() else 0.
    if c.get("seed"):
        n, lab = cv2.connectedComponents(np.uint8(M > .4)); ids = {int(lab[int(np.clip((y - y0 + .5) * K, 0, H - 1)), int(np.clip((x - x0 + .5) * K, 0, W - 1))]) for x, y in c["seed"]} - {0}
        if not ids: stop(f"khung {c['at']}: seed {c['seed']} không rơi vào mảng nào ở key {[round(v, 2) for v in key]} của kênh {by}. Xem bằng lệnh mask")
        M = M * cv2.dilate(np.uint8(np.isin(lab, list(ids))), np.ones((5, 5), np.uint8))
    heal = np.zeros((H, W), np.float32); disk = lambda px: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(px * K) | 1),) * 2)
    if c.get("over"):                                                                             # lớp nằm trên, sáng hơn: gỡ ra, phần dưới nó lấp lại nếu còn nằm giữa hình
        o = c["over"]; T = S(cv2.GaussianBlur(CHANNEL[o.get("by", "b")](up), (0, 0), 1.), *o["key"]); T = cv2.dilate(T, disk(o.get("grow", 2))); rest = M * (1 - T); full = cv2.morphologyEx(np.uint8(rest > .5), cv2.MORPH_CLOSE, disk(o.get("reach", 12))).astype(np.float32); full = cv2.GaussianBlur(full, (0, 0), K * .5) * (T > .3); M = np.maximum(rest, full); heal = np.maximum(heal, full)
    if c.get("thin"):                                                                             # kim và tia mảnh vắt ngang
        t = c["thin"]; low = cv2.GaussianBlur(up.max(-1) * .3 + up[..., 2] * .7, (0, 0), 1.); line = low - cv2.morphologyEx(low, cv2.MORPH_OPEN, disk(t)); M = M * cv2.GaussianBlur(cv2.dilate(cv2.morphologyEx(np.uint8(M > .5), cv2.MORPH_OPEN, disk(t)), disk(t * .5)).astype(np.float32), (0, 0), 1.5); heal = np.maximum(heal, cv2.dilate(np.float32(line > .05), disk(1)) * (M > .5))
    for p in c.get("heal") or []:                                                                 # chỉ vá phần nằm trong hình: đa giác vẽ rộng tay cũng không đẻ ra mảng thừa
        q = poly(p, X, Y); r = math.sqrt(max(1., q.sum())) / K * .8; heal = np.maximum(heal, q * cv2.GaussianBlur(cv2.morphologyEx(np.uint8(M * (1 - q) > .5), cv2.MORPH_CLOSE, disk(r + 6)).astype(np.float32), (0, 0), 2))
    M = np.maximum(M, heal)
    if not c.get("soft"):
        n, lab, st, _ = cv2.connectedComponentsWithStats(np.uint8(M < .5))                      # lỗ nhỏ do hạt bay ngang: lấp
        for i in range(1, n):
            if c.get("core") and st[i, 0] > 0 and st[i, 1] > 0 and st[i, 0] + st[i, 2] < W and st[i, 1] + st[i, 3] < H: M[cv2.dilate(np.uint8(lab == i), np.ones((7, 7), np.uint8)) > 0] = 1; continue      # ruột tối là của chính nó: đặc, giữ nguyên màu
            if st[i, 4] < c.get("fill", 14) * K * K and st[i, 0] > 0 and st[i, 1] > 0 and st[i, 0] + st[i, 2] < W and st[i, 1] + st[i, 3] < H: q = cv2.dilate(np.uint8(lab == i), np.ones((7, 7), np.uint8)) > 0; M[q] = 1; heal[q] = 1
        n, lab, st, _ = cv2.connectedComponentsWithStats(np.uint8(M > .5))
        for i in range(1, n):
            if st[i, 4] < c.get("crumb", 6) * K * K: M[cv2.dilate(np.uint8(lab == i), np.ones((5, 5), np.uint8)) > 0] = 0
    if heal.max() > .5:
        q = cv2.inpaint(np.uint8(np.clip(rgb, 0, 1)[::2, ::2] * 255), np.uint8(heal[::2, ::2] > .4) * 255, 9, cv2.INPAINT_TELEA); q = cv2.resize(q, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255; rgb = rgb * (1 - heal[..., None]) + q * heal[..., None]
    if M.max() < .3: stop(f"khung {c['at']}: mask trống ở key {[round(v, 2) for v in key]} của kênh {by}")
    return rgb, np.float32(M), (x0, y0), [round(float(v), 3) for v in key], cutline


def trim(a, k):
    """cắt nhánh của part khác chìa ra khỏi hai mép một nét đã trải thẳng: mép thật đổi từ từ dọc nét, nhánh thì vọt lên rồi tụt ngay"""
    from scipy.ndimage import median_filter
    H, W = a.shape; on = a > .4; has = on.any(0); x = np.arange(W)
    if has.sum() < 8: return a
    mid = np.median(np.nonzero(on)[0]); top, bot = np.zeros(W), np.zeros(W)
    for i in x[has]:                                                          # đoạn liền gần trục nhất, không lấy vụn rời
        y = np.nonzero(on[:, i])[0]; cut = np.split(y, np.nonzero(np.diff(y) > 1)[0] + 1); q = min(cut, key=lambda z: abs(z.mean() - mid)); top[i], bot[i] = q[0], q[-1]
    n = int(k * W) | 1; e = [median_filter(np.interp(x, x[has], z[has]), n, mode="nearest") for z in (top, bot)]
    e = [cv2.GaussianBlur(np.float32(z)[None], (0, 0), max(1., n * .12), borderType=cv2.BORDER_REPLICATE)[0] for z in e]
    y = np.arange(H, dtype=np.float32)[:, None]; slack = max(1.5, H * .02)
    return a * np.clip(y - e[0] + slack + .5, 0, 1) * np.clip(e[1] + slack + .5 - y, 0, 1)


def lay(c, M, org, cell, cams):
    """toạ độ px gốc của từng điểm trong ô, và chỗ đứng của ô trên ảnh"""
    W, H = cell; how = c.get("as", "cut"); u, v = (np.arange(W, dtype=np.float32) + .5) / W, (np.arange(H, dtype=np.float32) + .5) / H
    if how == "cut":
        ys, xs = np.nonzero(M > .15); P = np.stack([(xs + .5) / K - .5 + org[0], (ys + .5) / K - .5 + org[1]], 1)
        if c.get("root") and c.get("tip"): r, t = np.float32(c["root"]), np.float32(c["tip"]); up = (t - r) / np.hypot(*(t - r))
        else: a = math.radians(c.get("angle", 0)); up = np.float32([math.sin(a), -math.cos(a)]); r = P.mean(0)
        side = np.float32([-up[1], up[0]]); a, b = (P - r) @ up, (P - r) @ side; pad = c.get("pad", .04); foot = bool(c.get("foot"))
        lo, hi = (min(0, a.min()) if not foot else np.percentile(a, .5)), a.max(); mid = (b.min() + b.max()) / 2; tall = (hi - lo) / (1 - (pad if foot else 2 * pad)); wide = (b.max() - b.min()) / (1 - 2 * pad)
        s = max(tall / H, wide / W); s = max(s, c.get("scale", 0)); tall, wide = s * H, s * W
        base = lo if foot else (lo + hi) / 2 - tall / 2; al, ac = base + (1 - v) * tall, mid + (u - .5) * wide
        X = r[0] + al[:, None] * up[0] + ac[None] * side[0]; Y = r[1] + al[:, None] * up[1] + ac[None] * side[1]; mc = r + up * (base + tall / 2) + side * mid
        return X, Y, {"center": [round(float(q), 1) for q in mc], "size": [round(float(wide), 1), round(float(tall), 1)], "angle": round(math.degrees(math.atan2(up[0], -up[1])), 1), "foot": [round(float(q), 1) for q in r + up * base + side * mid]}
    if how == "strip":
        C, L = lift.spline(c["path"], W); T = np.gradient(C, axis=0); T /= np.hypot(*T.T)[:, None] + 1e-9; w = np.interp(u, np.linspace(0, 1, np.size(c["width"])), np.atleast_1d(c["width"])); q = (v - .5)[:, None] * w[None]
        return C[None, :, 0] - q * T[None, :, 1], C[None, :, 1] + q * T[None, :, 0], {"path": c["path"], "width": c["width"], "length": round(L, 1), "center": [round(float(q), 1) for q in C[W // 2]]}
    if how == "ring":
        a, b = np.float32(c.get("axes") or [[1, 0], [0, 1]]); th = np.radians(c.get("from", 0) + u * c.get("sweep", 360)); r = c["r"][1] + (c["r"][0] - c["r"][1]) * v
        X = c["center"][0] + r[:, None] * (np.cos(th) * a[0] + np.sin(th) * b[0])[None]; Y = c["center"][1] + r[:, None] * (np.cos(th) * a[1] + np.sin(th) * b[1])[None]
        return X, Y, {"center": c["center"], "r": c["r"], "axes": c.get("axes") or [[1, 0], [0, 1]], "from": c.get("from", 0), "sweep": c.get("sweep", 360)}
    if how == "quad":
        A = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(c["quad"])); U, V = np.meshgrid(u, v); q = np.stack([U, V, np.ones_like(U)], -1) @ A.T.astype(np.float32)
        return q[..., 0] / q[..., 2], q[..., 1] / q[..., 2], {"quad": c["quad"], "center": [round(float(z), 1) for z in np.mean(c["quad"], 0)]}
    if how == "floor":
        X, Y = project(cams[c["cam"]], *plane(c, u, v)); return X, Y, {"cam": c["cam"], "at": [c["at3"][0], c.get("y", 0), c["at3"][1]], "size": c["size"], "turn": c.get("turn", 0), "center": [round(float(X[H // 2, W // 2]), 1), round(float(Y[H // 2, W // 2]), 1)]}
    stop(f"as là cut, strip, ring, quad hoặc floor, không có {how}")


def plane(c, u, v):
    """điểm trên sàn: u sang phải (x), v xuống dưới (z), xoay turn độ"""
    a = math.radians(c.get("turn", 0)); U, V = np.meshgrid((u - .5) * c["size"], (v - .5) * c["size"]); return c["at3"][0] + U * math.cos(a) - V * math.sin(a), np.full_like(U, c.get("y", 0)), c["at3"][1] + U * math.sin(a) + V * math.cos(a)


def project(cam, x, y, z):
    q = np.stack([x, y, z], -1) - np.float32(cam["pos"]); d = q @ np.float32(cam["f"]); d = np.where(d > .05, d, np.nan)
    return np.float32(cam["size"][0] / 2 + cam["focal"] * (q @ np.float32(cam["r"])) / d), np.float32(cam["size"][1] / 2 - cam["focal"] * (q @ np.float32(cam["u"])) / d)


def read(a, X, Y, org):
    """đọc ảnh đã phóng tại toạ độ px gốc; thu nhỏ thì nhòe trước cho khỏi răng cưa"""
    st = float(np.nanmedian(np.hypot(np.diff(X, axis=1), np.diff(Y, axis=1)))) * K; a = cv2.GaussianBlur(a, (0, 0), st * .42) if st > 1.3 else a
    X, Y = np.nan_to_num(X, nan=-9e3), np.nan_to_num(Y, nan=-9e3)
    return cv2.remap(a, np.float32((X - org[0] + .5) * K - .5), np.float32((Y - org[1] + .5) * K - .5), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def flat(t, a, n):
    """dồn về n tông phẳng, ranh giới vẫn mịn: xóa nhiễu nén của video trong lòng mảng"""
    v = t[a > .6]
    if len(v) < 50: return t
    c = np.quantile(v, (np.arange(n) + .5) / n)
    for _ in range(20): k = np.abs(v[:, None] - c[None]).argmin(1); c = np.array([v[k == i].mean() if (k == i).any() else c[i] for i in range(n)])
    c = np.sort(c); c = c[np.r_[True, np.diff(c) > .07]]; o = np.full_like(t, c[0])
    for x, y in zip(c, c[1:]): m = (x + y) / 2; o += (y - x) * S(t, m - .05, m + .05)
    return o


def weld(a, w=.1):
    """ghép liền hai đầu theo u: đoạn cuối trộn dần sang đoạn đầu"""
    n = max(2, int(a.shape[1] * w)); k = np.linspace(0, 1, n, dtype=np.float32)[None]; k = k[..., None] if a.ndim == 3 else k; o = a[:, :-n].copy(); o[:, :n] = a[:, :n] * k + a[:, -n:] * (1 - k); return cv2.resize(o, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)


def build(src, T, cams):
    gx, gy = T.get("grid", [1, 1]); W, H = T.get("cell", [512, 512]); out = []
    base = {k: v for k, v in T.items() if k not in ("id", "grid", "cell", "cells", "tones", "ramp", "note", "level")}
    for n, c in enumerate(T["cells"]):
        c = {**base, **c}; rgb, M, org, key, cutline = fetch(src, c); X, Y, where = lay(c, M, org, (W, H), cams); a = np.clip(read(M, X, Y, org), 0, 1); m3 = np.repeat(M[..., None], 3, 2)
        col = lift.bleed(np.float32(np.clip(rgb, 0, 1)), np.float32(M > .6)); q = np.clip(read(np.where(m3 > .6, rgb, col).astype(np.float32), X, Y, org), 0, 1)
        if c.get("trim"): a = trim(a, c["trim"])
        if c.get("comb"): r = c["comb"] * W / max(1., where.get("length") or W); a, q = (cv2.GaussianBlur(z, (0, 0), sigmaX=r, sigmaY=.5, borderType=cv2.BORDER_REPLICATE) for z in (a, q))
        if c.get("loop"): a, q = weld(a), weld(q)
        if c.get("ends"): e = c["ends"]; u = np.linspace(0, 1, W, dtype=np.float32)[None]; a = a * S(u, 0, max(e[0], 1e-3)) * S(1 - u, 0, max(e[1], 1e-3))
        if c.get("sides"): v = np.linspace(0, 1, H, dtype=np.float32)[:, None]; a = a * S(v, 0, c["sides"]) * S(1 - v, 0, c["sides"])
        fire = flame(src, c, M, org, key, X, Y, src.spec.get("fps", 30), np.float32((q @ shades.LUMA) / max(1e-3, float((q @ shades.LUMA).max())))) if c.get("burn") else None
        out.append({"rgb": q, "a": a, "fire": fire, "where": {"cell": n, **({"part": c["part"]} if c.get("part") else {}), "frame": c["at"], "t": round(src.second(np.ravel(c["at"])[0]), 4), "as": c.get("as", "cut"), **where, **({"dpx": fire[1], "grow": fire[2], "life": round(fire[4], 3), "miss": round(fire[3], 2)} if fire else {})}, "key": key, "cut": cutline, "org": org, "M": M, "c": c, "XY": (X, Y)})
    A = np.concatenate([q["a"] for q in out], 1); C = np.concatenate([q["rgb"] for q in out], 1); L = (C @ shades.LUMA) * 255; on = A > .6
    span = np.percentile(L[on], 97) - np.percentile(L[on], 4)
    if T.get("tone") == "mask" or span < 18: t = np.ones_like(L); pos, col = [0, 1], np.array([np.median(C[on], 0) * 255 * .75, np.median(C[on], 0) * 255])
    else: t, pos, col, _ = shades.split(C, A)
    for i, q in enumerate(out):
        x = np.float32(t[:, i * W:(i + 1) * W]); x = flat(cv2.bilateralFilter(x, 7, .12, 3), q["a"], T["tones"]) if T.get("tones") and span >= 18 else x
        if T.get("level"): on = q["a"] > .6; x = np.clip(x - float(np.median(x[on])) + T["level"], 0, 1) if on.any() else x      # các ô lấy ở tuổi khác nhau: sáng tối theo tuổi là việc của dải màu
        q["t"] = np.clip(lift.bleed(np.repeat(x[..., None], 3, 2), np.float32(q["a"] > .5))[..., 0] * (q["a"] <= .5) + x * (q["a"] > .5), 0, 1); q["span"] = float(np.ptp(x[q["a"] > .6])) if (q["a"] > .6).any() else 0
    sheet = np.zeros((gy * H, gx * W, 2), np.float32)
    for i, q in enumerate(out[: gx * gy]): sheet[i // gx * H:(i // gx + 1) * H, i % gx * W:(i % gx + 1) * W] = np.dstack([q["t"], q["a"]])
    return out, sheet, pos, col


def proof(src, T, out, pos, col, side=250):
    """mỗi ô một hàng: ref | mask chồng lên ref | ô xám | ô tô lại màu, đặt trả về đúng chỗ trên ref"""
    rows = []
    for n, q in enumerate(out):
        x0, y0 = q["org"]; h, w = q["M"].shape[0] // K, q["M"].shape[1] // K; im = np.median(np.stack([src.get(a)[y0:y0 + h, x0:x0 + w] for a in np.ravel(q["c"]["at"])]), 0).astype(np.float32); f = min(side * 1.5 / w, side / h); size = (max(8, int(w * f)), max(8, int(h * f)))
        big = cv2.resize(im, size, interpolation=cv2.INTER_CUBIC); m = cv2.resize(q["M"], size, interpolation=cv2.INTER_AREA)[..., None]; over = big * (.25 + .75 * m) + np.float32([0, .35, .5]) * (1 - m) * .5
        tint = np.float32(shades.tint(q["t"], pos, col) / 255); bg = np.full_like(im, .12); X, Y = q["XY"]; back = splat(tint, q["a"], X, Y, bg, x0, y0, f, size)
        g = np.dstack([q["t"]] * 3) * q["a"][..., None] + np.float32([.13, .17, .24]) * (1 - q["a"][..., None]); s = min(side * 1.5 / g.shape[1], side / g.shape[0]); g = cv2.resize(g, (max(8, int(g.shape[1] * s)), max(8, int(g.shape[0] * s))), interpolation=cv2.INTER_AREA)
        row = np.full((side + 20, int(side * (7.6 if any(z["fire"] for z in out) else 6.1)), 3), .1, np.float32); shots = [big, over, g, back] + ([cv2.resize(np.dstack([q["fire"][0]] * 3), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_AREA)] if q["fire"] else [])
        for k, z in enumerate(shots): z = np.clip(z, 0, 1); row[20:20 + z.shape[0], int(k * side * 1.52) + 2:int(k * side * 1.52) + 2 + z.shape[1]] = z
        row = np.uint8(row * 255); cv2.putText(row, f"{T['id']} o{n} f{np.ravel(q['c']['at'])[0]} {q['c'].get('by', 'lum')} {q['key'][0]:.2f}-{q['key'][1]:.2f}" + (f"  CAT NGANG {q['cut']:.0%}" if q["cut"] > .3 else ""), (4, 14), 0, .42, (255, 225, 120), 1, cv2.LINE_AA); rows.append(row)
    return rows


def splat(tint, a, X, Y, bg, x0, y0, f, size):
    """đặt ô trả về ảnh: tìm ô nào nằm ở mỗi điểm ảnh bằng cách rải điểm rồi lấp"""
    o = np.zeros((size[1], size[0], 4), np.float32); x, y = np.round((X - x0 + .5) * f - .5), np.round((Y - y0 + .5) * f - .5); ok = np.isfinite(x) & (x >= 0) & (x < size[0]) & np.isfinite(y) & (y >= 0) & (y < size[1]); xi, yi = x[ok].astype(int), y[ok].astype(int)
    np.add.at(o, (yi, xi), np.concatenate([tint[ok] * a[ok][:, None], a[ok][:, None]], 1)); n = np.zeros(o.shape[:2], np.float32); np.add.at(n, (yi, xi), 1); s = .8 if n[n > 0].size and np.median(n[n > 0]) > 1 else 1.3
    o, n = cv2.GaussianBlur(o, (0, 0), s), cv2.GaussianBlur(n, (0, 0), s); o /= np.maximum(n, .02)[..., None]; b = cv2.resize(bg, size); return b * (1 - np.clip(o[..., 3:], 0, 1)) + o[..., :3]


def boxed(a):
    ys, xs = np.nonzero(a > .4)
    return None if len(ys) < 20 else (cv2.resize(np.float32(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]), (96, 96), interpolation=cv2.INTER_AREA) > .4, (np.ptp(xs) + 1) / (np.ptp(ys) + 1))


def alike(p, q):
    """độ trùng đường bao của hai hình đã đưa về cùng khung, thử cả lật"""
    if p is None or q is None: return 0.
    return max(float((p[0] & z).sum() / max(1, (p[0] | z).sum())) for z in (q[0], q[0][:, ::-1], q[0][::-1], q[0][::-1, ::-1])) * min(p[1] / q[1], q[1] / p[1]) ** .5


def cells_of(f, grid):
    im = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_UNCHANGED); a = im[..., -1] if im.ndim == 3 and im.shape[2] in (2, 4) else im if im.ndim == 2 else im.max(-1); h, w = a.shape[0] // grid[1], a.shape[1] // grid[0]
    return [np.float32(a[j * h:(j + 1) * h, i * w:(i + 1) * w]) / 255 for j in range(grid[1]) for i in range(grid[0])]


def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("grid", "mask"):
        q = sub.add_parser(n); q.add_argument("spec", type=Path); q.add_argument("out", type=Path); q.add_argument("where"); q.add_argument("--cols", type=int, default=3); q.add_argument("--width", type=int, default=600)
        if n == "mask": q.add_argument("--by", default="lum"); q.add_argument("--key", default="")
    q = sub.add_parser("make"); q.add_argument("spec", type=Path); q.add_argument("ids", nargs="*"); q.add_argument("--part", default="", help="chạy nhiều nhóm song song: mỗi nhóm ghi place-TÊN.json và so-TÊN.png riêng")
    q = sub.add_parser("match"); q.add_argument("spec", type=Path); q.add_argument("id"); q.add_argument("image", type=Path); q.add_argument("--grid", default="1,1"); a = ap.parse_args()
    spec = json.loads(a.spec.read_text(encoding="utf-8-sig")); base = a.spec.resolve().parent; src = Source(spec, base); out = base / spec.get("out", "."); out.mkdir(parents=True, exist_ok=True); cams = spec.get("cam") or {}
    if a.cmd in ("grid", "mask"): return view(src, a)
    todo = [T for T in spec["tex"] if (not getattr(a, "ids", None) or T["id"] in a.ids) and (a.cmd != "match" or T["id"] == a.id)]
    if not todo: stop("không có texture nào mang ID đó")
    if a.cmd == "match":
        mine, his = [boxed(q["a"]) for q in build(src, todo[0], cams)[0]], cells_of(a.image, [int(v) for v in a.grid.split(",")]); tot = []
        for i, h in enumerate(his): v = [alike(boxed(h), m) for m in mine]; tot.append(max(v)); print(f"ô {i}: giống nhất là ô {int(np.argmax(v))} của ref, trùng {max(v):.0%}")
        print(f"Trung bình {np.mean(tot):.0%}. Dưới 75% là hình khác, không phải hình của ref: lấy bằng make."); return
    f = out / ("place.json" if not a.part else f"place-{a.part}.json"); place = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}; rows = []
    for T in todo:
        q, sheet, pos, col = build(src, T, cams)
        if any(z["fire"] for z in q):
            gx, gy = T.get("grid", [1, 1]); w, h = T.get("cell", [512, 512]); fire = np.zeros((gy * h, gx * w), np.float32)
            for i, z in enumerate(q): fire[i // gx * h:(i // gx + 1) * h, i % gx * w:(i % gx + 1) * w] = z["fire"][0] if z["fire"] else 1.
            cv2.imencode(".png", np.uint8(np.clip(fire, 0, 1) * 255))[1].tofile(str(out / f"{T['id']}-chay.png")); print(f"{T['id']}: bản đồ cháy, dựng lại lệch " + ", ".join(("từ mép vào (không đo)" if z["c"].get("burn") == "rim" else f"{z['fire'][3]:.0%}") if z["fire"] else "-" for z in q))
        lift.save(out / f"{T['id']}.png", np.dstack([sheet[..., :1]] * 3 + [sheet[..., 1:]])); rows += proof(src, T, q, pos, col)
        place[T["id"]] = {"grid": T.get("grid", [1, 1]), "cell": T.get("cell", [512, 512]), "ramp": [[round(float(x), 2), h] for x, h in zip(pos, shades.hexes(col))], "cells": [z["where"] for z in q]}
        warn = [f"ô {i} bị đa giác cắt ngang {z['cut']:.0%} chu vi" for i, z in enumerate(q) if z["cut"] > .3] + [f"ô {i} chỉ {min(z['M'].shape) // K} px ref" for i, z in enumerate(q) if (z["M"] > .5).sum() < 150 * K * K] + ([f"thiếu {T.get('grid', [1, 1])[0] * T.get('grid', [1, 1])[1] - len(q)} ô"] if len(q) < T.get("grid", [1, 1])[0] * T.get("grid", [1, 1])[1] else [])
        two = [(alike(boxed(x["a"]), boxed(y["a"])), i, j) for i, x in enumerate(q) for j, y in enumerate(q) if j > i and x["c"].get("as", "cut") == "cut"]
        if two and max(two)[0] > .8: warn.append(f"ô {max(two)[1]} và ô {max(two)[2]} trùng dáng {max(two)[0]:.0%}")
        print(f"{T['id']}: {len(q)} ô, dải màu {' '.join(shades.hexes(col))}" + ("  << " + "; ".join(warn) if warn else ""))
    f.write_text(json.dumps(place, ensure_ascii=False, indent=1), encoding="utf-8"); P = out / (f"so-{a.part}.png" if a.part else "so.png"); per = 9
    for n in range(0, len(rows), per): z = P if n == 0 else P.with_name(f"{P.stem}-{n // per + 1}{P.suffix}"); cv2.imencode(".png", cv2.cvtColor(np.vstack([cv2.copyMakeBorder(r, 0, 0, 0, max(q.shape[1] for q in rows) - r.shape[1], cv2.BORDER_CONSTANT, value=(25, 25, 25)) for r in rows[n:n + per]]), cv2.COLOR_RGB2BGR))[1].tofile(str(z)); print(z)
    print("Cột 1 ref, 2 mask, 3 ô xám, 4 ô đặt trả về ref, 5 bản đồ cháy. Đạt: cột 2 không dính vật khác và không cụt, cột 4 nhìn ra đúng part ở cột 1. Không đạt: sửa key, keep, drop, seed; hoặc đổi at sang khung part đứng một mình.")


def view(src, a):
    T = []
    for w in a.where.split(";"):
        at, x, y, ww, hh = [float(v) for v in w.split(",")]; at, x, y, ww, hh = int(at), int(x), int(y), int(ww), int(hh); im = src.get(at)[y:y + hh, x:x + ww]; k = a.width / ww
        if a.cmd == "mask":
            up = crisp(im); F = cv2.GaussianBlur(CHANNEL[a.by](up), (0, 0), 1.); key = [float(v) for v in a.key.split(",")] if a.key else level(F, np.ones(F.shape, bool)); n, lab, st, ce = cv2.connectedComponentsWithStats(np.uint8(S(F, *key) > .5)); rnd = np.random.default_rng(4).uniform(.35, 1, (n, 3)).astype(np.float32); rnd[0] = .1
            im = up * .45 + rnd[lab] * .55 * (lab > 0)[..., None]; big = sorted((i for i in range(1, n) if st[i, 4] > 14 * K * K), key=lambda i: -st[i, 4])[:40]; print(f"khung {at} {a.by} {key[0]:.2f}-{key[1]:.2f}: ", end=""); marks = []
            for m, i in enumerate(big): d = cv2.distanceTransform(np.uint8(lab == i), cv2.DIST_L2, 3); yy, xx = np.unravel_index(int(d.argmax()), d.shape); marks.append((m, xx / K, yy / K)); print(f"{m}:[{x + xx / K:.0f},{y + yy / K:.0f}] {st[i, 4] // K // K}px²", end="  ")
            print()
        b = np.uint8(np.clip(cv2.resize(im, (a.width, int(hh * k)), interpolation=cv2.INTER_CUBIC), 0, 1) * 255); st_ = next((s for s in (5, 10, 20, 25, 50, 100, 200) if s * k >= 46), 200)
        for v in range((x // st_ + 1) * st_, x + ww, st_): X = int((v - x) * k); b[:, X] = b[:, X] // 4 * 3 + np.uint8([30, 50, 60]); cv2.putText(b, str(v), (X + 2, 10), 0, .36, (150, 235, 255), 1, cv2.LINE_AA)
        for v in range((y // st_ + 1) * st_, y + hh, st_): Y = int((v - y) * k); b[Y] = b[Y] // 4 * 3 + np.uint8([30, 50, 60]); cv2.putText(b, str(v), (1, Y + 11), 0, .36, (150, 235, 255), 1, cv2.LINE_AA)
        if a.cmd == "mask":
            for m, xx, yy in marks: cv2.putText(b, str(m), (int(xx * k) - 5, int(yy * k) + 5), 0, .5, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(b, str(m), (int(xx * k) - 5, int(yy * k) + 5), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(b, f"{at}", (a.width - 44, b.shape[0] - 6), 0, .5, (255, 255, 110), 1, cv2.LINE_AA); T.append(b)
    rows = [T[i:i + a.cols] for i in range(0, len(T), a.cols)]; o = np.full((sum(max(t.shape[0] for t in r) + 4 for r in rows), min(a.cols, len(T)) * (a.width + 4), 3), 32, np.uint8); y = 0
    for r in rows:
        for i, t in enumerate(r): o[y:y + t.shape[0], i * (a.width + 4):i * (a.width + 4) + a.width] = t
        y += max(t.shape[0] for t in r) + 4
    cv2.imencode(a.out.suffix, cv2.cvtColor(o, cv2.COLOR_RGB2BGR))[1].tofile(str(a.out)); print(a.out, o.shape[1::-1])


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
