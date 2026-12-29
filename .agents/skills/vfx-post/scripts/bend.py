"""Nền có bị MÉO CỤC BỘ quanh một cú nổ, cú trúng, cú bắn không? Đo từng ô gạch, vạch sàn, mép tường, chứ không đo cả khung.

  python bend.py read KHUNG_DIR bend.json [SO.png]     độ dời của nền theo bán kính quanh từng cú, và mỗi chỗ dời một hướng (nhiễu) hay cùng tỏa ra (sóng)
  python bend.py test                                  tự kiểm: tự bẻ một sàn ca rô rồi đo lại

bend.json  {"cases": [{"name": "phát 1", "at": [378, 331], "clean": 18, "still": 17, "frames": [20, 21, 22, 24]}], "build": "THU_MUC_CHUP"}
  at      tâm cú đó trên màn hình, px;  clean  khung CÙNG MÁY QUAY, chưa có gì, gần nhất;  still  một khung sạch khác, để biết sai số của phép đo
  build   (tùy chọn) ảnh chụp bản dựng cùng số khung: in cạnh nhau để chỉnh `amount`, `radius` của hiệu ứng `warp`
measure.py đo cả khung một con số nên méo cục bộ chìm mất: 95% ô gạch đứng yên. Mắt nhìn thì thấy ngay: mở khung lúc nổ, lần theo một hàng gạch.
Chỗ có lửa che thì bỏ, nên vòng sát tâm hay trống ("-"). Số ở đó dù có cũng là lửa chạy, đừng chỉnh theo.
"""
import argparse, json, re, sys
from pathlib import Path

import cv2
import numpy as np

STEP = .035                                                      # bề rộng một vòng đo, phần bề ngang khung


def flow(a, b, at):
    """dời của nền từ khung sạch a sang khung b, px, đã bỏ phần do camera; mặt nạ những chỗ tin được: có vạch để bám, không bị lửa che"""
    eq, dis = cv2.createCLAHE(6, (16, 12)), cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(0)
    g = [eq.apply(cv2.GaussianBlur(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY), (0, 0), 1.2)) for q in (a, b)]; u = dis.calc(*g, None)
    A, B = a.astype(np.float32), b.astype(np.float32); sat = lambda q: q.max(2) - q.min(2)
    hot = (sat(B) > 38) | (B.max(2) > A.max(2) + 60) | (sat(A) > 30); hot = cv2.dilate(hot.astype(np.uint8), np.ones((11, 11), np.uint8)) > 0
    s = cv2.GaussianBlur(g[0], (0, 0), 1.5); edge = np.hypot(cv2.Sobel(s, 3, 1, 0), cv2.Sobel(s, 3, 0, 1)) > 70
    ok = edge & ~hot
    # camera rung thì sàn 3D dời không đều (gần dời nhiều, xa dời ít), trừ một con số chung sẽ để lại một "sóng" giả: khớp phép chiếu từ vùng XA tâm rồi trừ
    H, W = ok.shape; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); y, x = np.nonzero(ok & (np.hypot(X - at[0], Y - at[1]) > .27 * W)); M = None
    if len(x) > 800:
        k = np.random.default_rng(0).choice(len(x), min(6000, len(x)), False); p = np.stack([x[k], y[k]], 1).astype(np.float32); M, _ = cv2.findHomography(p, p + u[y[k], x[k]], cv2.RANSAC, 1.)
    if M is not None:
        d = M[2, 0] * X + M[2, 1] * Y + 1; u = u - np.stack([(M[0, 0] * X + M[0, 1] * Y + M[0, 2]) / d - X, (M[1, 0] * X + M[1, 1] * Y + M[1, 2]) / d - Y], 2)
    return u, ok


def rings(u, ok, at):
    """mỗi vòng quanh tâm: [bán kính px, độ dời điển hình, phần cùng tỏa ra]. phần tỏa ra gần 0 mà độ dời lớn là nhiễu bẻ, gần ±1 là sóng đẩy"""
    H, W = ok.shape; Y, X = np.mgrid[0:H, 0:W]; dx, dy = X - at[0], Y - at[1]; r = np.hypot(dx, dy) + 1e-3; m = np.hypot(u[..., 0], u[..., 1]); out = []
    for k in range(2, 12):
        z = ok & (r >= k * STEP * W) & (r < (k + 1) * STEP * W)
        out.append((round((k + .5) * STEP * W), float(np.percentile(m[z], 60)), float(np.sum((u[..., 0] * dx + u[..., 1] * dy)[z] / r[z]) / max(1e-3, m[z].sum()))) if z.sum() > 160 else (round((k + .5) * STEP * W), None, 0))
    return out


def read(folder, spec, out=None):
    pic = lambda d: {int(re.findall(r"\d+", p.stem)[-1]): p for p in Path(d).iterdir() if p.suffix.lower() in (".png", ".jpg", ".webp") and re.search(r"\d", p.stem)}
    load = lambda p: cv2.imdecode(np.fromfile(p, np.uint8), 1); S = [("video", pic(folder))] + ([("dựng", pic(spec["build"]))] if spec.get("build") else []); rows = []
    line = lambda R: " ".join(f"{r}:{'-' if m is None else f'{m:.1f}'}" for r, m, _ in R)
    for c in spec["cases"]:
        print(f"{c['name']}, tâm {c['at']}, độ dời px theo bán kính px")
        base = 0
        if c.get("still") is not None:
            R = rings(*flow(load(S[0][1][c["clean"]]), load(S[0][1][c["still"]]), c["at"]), c["at"]); base = max([m for _, m, _ in R if m is not None] or [0]); print(f"  hai khung sạch (sai số)   {line(R)}")
        seen = []
        for f in c["frames"]:
            for tag, F in S:
                if f not in F or c["clean"] not in F:
                    continue
                a, b = load(F[c["clean"]]), load(F[f]); u, ok = flow(a, b, c["at"]); R = rings(u, ok, c["at"]); print(f"  khung {f} {tag:5} {line(R)}")
                if tag == "video":
                    seen.append(R)
                    if out:
                        d = b.copy()
                        for y in range(12, b.shape[0], 16):
                            for x in range(12, b.shape[1], 16):
                                if ok[y - 6:y + 6, x - 6:x + 6].any():
                                    v = np.median(u[y - 6:y + 6, x - 6:x + 6][ok[y - 6:y + 6, x - 6:x + 6]], 0); cv2.arrowedLine(d, (x, y), (int(x + 3 * v[0]), int(y + 3 * v[1])), (90, 255, 120), 1, cv2.LINE_AA, tipLength=.3)
                        rows.append(d)
        lim = max(1.5, 3 * base); hit = [(r, m, o) for R in seen for r, m, o in R if m is not None and m > lim]
        # méo cục bộ phải nhỏ dần ra ngoài. Vòng xa lại dời nhiều hơn vòng gần là máy quay đã đổi góc, hoặc mảnh vụn bay qua: số không tin được
        odd = [f for f, R in zip(c["frames"], seen) for v in [[m for _, m, _ in R if m is not None]] if len(v) > 4 and max(v[len(v) // 2:]) > max(3, .8 * max(v[:len(v) // 2]))]
        if odd:
            print(f"  → KHÔNG TIN ĐƯỢC ở khung {', '.join(map(str, odd))}: vòng xa dời nhiều hơn vòng gần. Chọn `clean` gần hơn, hoặc chỗ này để mắt xem")
            continue
        if hit:
            W = load(next(iter(S[0][1].values()))).shape[1]; far = max(r for r, _, _ in hit); o = float(np.median([q[2] for q in hit]))
            print(f"  → CÓ MÉO: tới {max(m for _, m, _ in hit):.0f} px, ra xa {far} px ({far / W:.2f} bề ngang). " + ("Cùng tỏa ra: sóng nở (`shock`)" if abs(o) > .6 else "Mỗi chỗ một hướng: nhiễu bẻ (`warp`)"))
        else:
            print(f"  → không méo (dưới {lim:.1f} px)")
    if out and rows:
        cv2.imencode(".png", np.vstack(rows[:6]))[1].tofile(out); print(out)
    return


def test():
    Y, X = np.mgrid[0:720, 0:1280].astype(np.float32); floor = lambda x, y: (40 + 22 * ((np.floor(x / 46) + np.floor((y + .2 * x) / 38)) % 2))
    im = lambda x, y: cv2.merge([cv2.GaussianBlur(floor(x, y).astype(np.float32), (0, 0), .8)] * 3).clip(0, 255).astype(np.uint8); a = im(X, Y); r = np.hypot(X - 600, Y - 360); w = np.clip(1 - r / 300, 0, 1); n = np.random.default_rng(1); ok = True
    N = [cv2.resize(n.normal(size=(18, 32)).astype(np.float32), (1280, 720), interpolation=cv2.INTER_CUBIC) for _ in range(2)]
    for name, dx, dy, cam, want in (("đứng yên", 0 * X, 0 * X, 0, 0), ("chỉ rung camera", 0 * X, 0 * X, 3, 0), ("nhiễu bẻ", 9 * w * N[0], 9 * w * N[1], 0, 1), ("nhiễu bẻ + rung", 9 * w * N[0], 9 * w * N[1], 3, 1), ("sóng nở", 8 * w * (X - 600) / (r + 1), 8 * w * (Y - 360) / (r + 1), 0, 2)):
        R = [q for q in rings(*flow(a, im(X - dx - cam * (Y / 200), Y - dy - cam), (600, 360)), (600, 360)) if q[1] is not None]; near, far = [q for q in R if q[0] < 230], [q for q in R if q[0] > 330]; top, o = max(q[1] for q in near), float(np.median([q[2] for q in near]))
        got = 0 if top < 1 else 2 if abs(o) > .6 else 1; ok &= got == want and max(q[1] for q in far) < 1.5; print(f"{name}: gần tâm tới {top:.1f} px, tỏa {o:+.2f}, xa tâm {max(q[1] for q in far):.1f} px", "đúng" if got == want else "SAI")
    print("ĐẠT" if ok else "HỎNG")
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=("read", "test")); ap.add_argument("rest", nargs="*"); a = ap.parse_args()
    if a.cmd == "test":
        sys.exit(0 if test() else 1)
    if len(a.rest) < 2:
        ap.error("read cần KHUNG_DIR bend.json")
    read(a.rest[0], json.loads(Path(a.rest[1]).read_text(encoding="utf-8")), a.rest[2] if len(a.rest) > 2 else None)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
