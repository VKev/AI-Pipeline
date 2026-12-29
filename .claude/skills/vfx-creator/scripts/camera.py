"""Đưa số đo pixel trên ảnh ref về mét trong cảnh 3D.

  python camera.py solve --size 1344 756 --ring 650,410,407,107 --ring 558,391,651,193:TRB \
      --vanish 5146 --person 560,682,393,1.75 --origin 841,450 -o camera.json
  python camera.py lift BBOX.html camera.json --mode air --ids S01,S02 --centre 0.62 -o diem.json
  python camera.py lift BBOX.html camera.json --mode ground --ids D01,D02
  python camera.py fall roi.json --size 1280 678 --fps 30 --start 160 --origin 635,391 --ring 561,342,150,98 -o camera.json

solve  Góc cúi lấy từ hộp bao của các vòng tròn nằm trên sàn (x,y,rộng,cao; mỗi --ring một vòng, coi như đồng tâm).
       Vòng bị che một phần: thêm các cạnh dùng được sau dấu hai chấm, T trên, B dưới, L trái, R phải. Ví dụ 558,391,651,193:TRB
       Tiêu cự lấy từ --vanish (tung độ điểm tụ của các cạnh đứng) hoặc --vfov (độ). Thiếu cả hai thì giải bằng hai vòng, kém chắc hơn.
       --person x,y_chân,y_đầu,cao_mét cho tỉ lệ mét. --origin x,y là điểm chạm trên sàn, thành gốc tọa độ.
lift   Đổi hộp trong báo cáo vfx-bbox thành emit.points. air: hạt bay, đặt ở độ sâu của tâm nổ rồi trải ra trước sau
       một cách cố định theo id, vì một ảnh không cho biết độ sâu. ground: vật nằm trên sàn, độ sâu là thật.
fall   Video không có thước đo (không người, không cạnh đứng) mà có đá, mảnh vỡ văng ra rồi rơi: trọng lực 9,8 m/s² chính là thước.
       roi.json: {"da1": [[khung, x, y], …], …}, đọc tâm từng viên bằng mắt ở 5 khung trở lên, từ 4 viên trở lên, cả trái lẫn phải, gần lẫn xa.
       --start khung vật bắt đầu văng, --origin điểm chúng văng ra trên sàn. Thêm --ring (vòng nằm sàn quanh gốc) thì chắc hơn nhiều.
       Tin được khi sai số dưới 1% bề ngang ảnh. Đá có hãm, có nảy sớm thì bỏ viên đó.
Cần numpy và scipy.
"""
import argparse, json, re, sys
from pathlib import Path
import numpy as np


class Camera:
    """Camera không nghiêng ngang, nhìn về −Z, cúi xuống pitch radian; gốc tọa độ là điểm chạm trên sàn."""

    def __init__(s, d):
        s.W, s.H, s.F, s.pitch, s.h = d["size"][0], d["size"][1], d["focal_px"], np.radians(d["pitch_deg"]), d["height_m"]
        s.c, s.s = np.cos(s.pitch), np.sin(s.pitch)
        s.pos = np.array([0, s.h, 0.0])
        s.pos = np.array([0, s.h, 0.0]) - s.ground(*d["origin_px"]) * [1, 0, 1]

    def ray(s, x, y):
        a, b = (x - s.W / 2) / s.F, (s.H / 2 - y) / s.F
        return np.array([a, -s.s + b * s.c, -(s.c + b * s.s)])

    def ground(s, x, y, h=0.0):
        r = s.ray(x, y)
        return s.pos + r * (h - s.pos[1]) / r[1]

    def plane(s, x, y, z=0.0):
        r = s.ray(x, y)
        return s.pos + r * (z - s.pos[2]) / r[2]

    def px(s, P):
        P = np.atleast_2d(P) - s.pos
        d = -P[:, 1] * s.s - P[:, 2] * s.c
        return np.stack([s.W / 2 + s.F * P[:, 0] / d, s.H / 2 - s.F * (P[:, 1] * s.c - P[:, 2] * s.s) / d, d], 1)


def nums(v):
    return [float(x) for x in v.split(",")]


def solve(a):
    from scipy.optimize import least_squares
    W, H = a.size
    rings = [nums(r.split(":")[0]) for r in a.ring]
    use = np.array([side in (r.split(":")[1].upper() if ":" in r else "LRTB") for r in a.ring for side in "LRTB"])
    t = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    known = H / 2 / np.tan(np.radians(a.vfov / 2)) if a.vfov else None

    def focal(p, q):
        return known or ((a.vanish - H / 2) * np.tan(p) if a.vanish else q[-1] * 1000)

    def res(q):
        p = q[0]
        F, c, s = focal(p, q), np.cos(p), np.sin(p)
        out = []
        for i, (x, y, w, h) in enumerate(rings):
            X, Z = q[1] + q[3 + i] * np.cos(t), q[2] + q[3 + i] * np.sin(t)
            d = s - Z * c
            u, v = W / 2 + F * X / d, H / 2 - F * (-c - Z * s) / d
            out += [u.min() - x, u.max() - x - w, v.min() - y, v.max() - y - h]
        return np.array(out)[use]

    best = None
    for p0 in (12, 25, 40, 60):
        x, y, w, h = rings[0]
        q0 = [np.radians(p0), 0, -1 / np.tan(np.radians(p0))] + [0.5 * r[2] / rings[0][2] for r in rings] + ([1.0] if not (known or a.vanish) else [])
        lo = [np.radians(3), -20, -40] + [0.01] * len(rings) + ([0.3] if len(q0) > 3 + len(rings) else [])
        hi = [np.radians(88), 20, 0] + [20] * len(rings) + ([6] if len(q0) > 3 + len(rings) else [])
        r = least_squares(res, np.clip(q0, lo, hi), bounds=(lo, hi), loss="soft_l1", f_scale=3)
        if best is None or r.cost < best.cost:
            best = r
    p = best.x[0]
    F, c, s = focal(p, best.x), np.cos(p), np.sin(p)
    err = float(np.abs(res(best.x)).max())
    unit = Camera(dict(size=(W, H), focal_px=F, pitch_deg=np.degrees(p), height_m=1.0, origin_px=(W / 2, H * .75)))
    height = a.height
    if a.person:
        x, foot, head, m = nums(a.person)
        g = unit.ground(x, foot)
        lo, hi = 0.0, 0.999
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if unit.px([g[0], mid, g[2]])[0, 1] > head else (lo, mid)
        height = m / lo
    d = dict(size=[W, H], focal_px=round(float(F), 2), pitch_deg=round(float(np.degrees(p)), 3), height_m=round(float(height), 3), origin_px=nums(a.origin))
    k = Camera(d)
    look = k.pos + np.array([0, -s, -c]) * 10
    d["ring_radius_m"] = [round(float(r) * height, 2) for r in best.x[3:3 + len(rings)]]
    d["ring_error_px"] = round(err, 1)
    d["camera"] = dict(pos=[round(float(v), 4) for v in k.pos], target=[round(float(v), 4) for v in look], vfov=round(float(2 * np.degrees(np.arctan(H / 2 / F))), 3), aspect=W / H)
    save(d, a.out)


def fall(a):
    from scipy.optimize import least_squares
    W, H = a.size
    T, (ox, oy) = json.loads(Path(a.tracks).read_text(encoding="utf-8")), nums(a.origin)
    rocks = {k: np.array(sorted(v), float) for k, v in T.items() if len(v) >= 3}
    if len(rocks) < 3:
        sys.exit("cần ít nhất 3 vật, mỗi vật 3 khung")
    rings = [nums(q.split(":")[0]) for q in a.ring or []]
    k = lambda q: Camera(dict(size=(W, H), focal_px=H / 2 / np.tan(np.radians(q[0] / 2)), pitch_deg=q[1], height_m=q[2], origin_px=(ox, oy)))

    def res(q):
        c, out = k(q), []
        for i, v in enumerate(rocks.values()):                                   # mỗi vật: chỗ rơi, khung chạm sàn, khung và độ cao lúc văng
            x, z, end, t0, y0 = q[3 + 5 * i:8 + 5 * i]
            P0, P1, D = np.array([0, y0, 0]), np.array([x, .1, z]), max(.05, (end - t0) / a.fps)
            t = np.clip((v[:, 0] - t0) / a.fps, 0, D)[:, None]
            P = P0 + ((P1 - P0) / D + np.array([0, 4.905 * D, 0])) * t - np.array([0, 4.905, 0]) * t * t
            out.append((c.px(P)[:, :2] - v[:, 1:3]).ravel())
        for x, y, w, h in rings:
            d = c.px([0, 0, 0])[0, 2]
            m = w / 2 * d / c.F
            out.append([(c.px([0, 0, m])[0, 1] - c.px([0, 0, -m])[0, 1] - h) * 1.5])
        return np.concatenate(out)

    lo, hi = [20, 12, 1.5], [85, 60, 25]
    for v in rocks.values():
        lo, hi = lo + [-15, -15, v[:, 0].min() + 2, a.start - 3, 0], hi + [15, 15, v[:, 0].max() + 25, a.start + 6, 3]
    best = None
    for fov in (32, 45, 62):
        for h in (4, 8):
            q = [fov, 35, h]
            for v in rocks.values():
                m = h / (H * .8)
                q += [(v[-1, 1] - ox) * m, (v[-1, 2] - oy) * m * 1.6, v[-1, 0], a.start, 1]
            s = least_squares(res, np.clip(q, np.array(lo) + 1e-3, np.array(hi) - 1e-3), bounds=(lo, hi), loss="soft_l1", f_scale=6, max_nfev=100)
            best = s if best is None or s.cost < best.cost else best
    c, q = k(best.x), best.x
    err = np.hypot(*res(q)[:2 * sum(map(len, rocks.values()))].reshape(-1, 2).T)
    look = c.pos + np.array([0, -c.s, -c.c]) * 10
    d = dict(size=[W, H], focal_px=round(float(c.F), 2), pitch_deg=round(float(q[1]), 3), height_m=round(float(q[2]), 3), origin_px=[ox, oy], fall_error_px=round(float(err.mean()), 1),
             camera=dict(pos=[round(float(v), 4) for v in c.pos], target=[round(float(v), 4) for v in look], vfov=round(float(q[0]), 3), aspect=W / H))
    i = 0
    for n, v in rocks.items():
        e = err[i:i + len(v)].mean()
        i += len(v)
        print(f"{n}: lệch trung bình {e:.1f} px" + ("  ← kiểm lại số đọc hoặc bỏ vật này" if e > 2 * err.mean() else ""), file=sys.stderr)
    print(f"sai số trung bình {err.mean():.1f} px ({err.mean() / W:.1%} bề ngang)" + ("" if err.mean() < .012 * W else ": CHƯA TIN ĐƯỢC"), file=sys.stderr)
    save(d, a.out)


def spread(i):
    n = 0
    for ch in i:
        n = (n * 131 + ord(ch)) % 100003
    return ((n * 7919) % 10007) / 10007


def tracks(page):
    m = re.search(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', Path(page).read_text(encoding="utf-8"), re.S)
    if not m:
        sys.exit(f"{page}: không thấy dữ liệu bbox.")
    return {t["id"]: t for t in json.loads(m[1])["tracks"]}


def lift(a):
    k, T = Camera(json.loads(Path(a.camera).read_text(encoding="utf-8"))), tracks(a.page)
    out = []
    for i in a.ids.split(","):
        if i not in T:
            sys.exit(f"Không có id {i} trong báo cáo bbox.")
        seen = [(n + 1, b) for n, b in enumerate(T[i]["boxes"]) if b and (not a.frame or n + 1 <= a.frame)]
        if not seen:
            print(f"bỏ {i}: không thấy trong ảnh được chọn", file=sys.stderr)
            continue
        n, b = seen[-1]
        x, y, w, h = b[0] + b[2] / 2, b[1] + b[3] / 2, b[2], b[3]
        if a.mode == "ground":
            P = k.ground(x, y + h * .35)
            m = k.px(P)[0, 2] / k.F
            out.append(dict(id=i, frame=n, rest=[round(float(v), 3) for v in P], size=round(max(w, h) * m, 3), flat=round(min(w, h) / max(w, h), 2)))
            continue
        C = np.array([0, a.centre, 0.0])
        P = k.plane(x, y)
        P = k.plane(x, y, np.linalg.norm((P - C)[:2]) * np.tan((spread(i) - .5) * 1.7) * .8)
        if P[1] < .04:
            P = k.ground(x, y, .04)
        m = k.px(P)[0, 2] / k.F
        out.append(dict(id=i, frame=n, to=[round(float(v), 3) for v in P], len=round(float(np.hypot(w, h) * .9 if min(w, h) > 8 else max(w, h)) * m, 3), wid=round(min(w, h) * m, 3)))
    save(out, a.out)


def save(d, out):
    s = json.dumps(d, ensure_ascii=False, indent=1)
    if out:
        Path(out).write_text(s, encoding="utf-8")
        print(out)
    else:
        print(s)


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("solve")
    p.add_argument("--size", type=int, nargs=2, required=True)
    p.add_argument("--ring", action="append", required=True)
    p.add_argument("--vanish", type=float)
    p.add_argument("--vfov", type=float)
    p.add_argument("--person")
    p.add_argument("--height", type=float, default=3.0, help="độ cao camera (m) khi không có --person")
    p.add_argument("--origin", required=True)
    p.add_argument("-o", "--out")
    p = sub.add_parser("fall")
    p.add_argument("tracks")
    p.add_argument("--size", type=int, nargs=2, required=True)
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--start", type=float, required=True)
    p.add_argument("--ring", action="append")
    p.add_argument("--origin", required=True)
    p.add_argument("-o", "--out")
    p = sub.add_parser("lift")
    p.add_argument("page")
    p.add_argument("camera")
    p.add_argument("--ids", required=True)
    p.add_argument("--mode", choices=("air", "ground"), default="air")
    p.add_argument("--frame", type=int, help="chỉ xét tới ảnh số này")
    p.add_argument("--centre", type=float, default=.6, help="độ cao tâm nổ (m)")
    p.add_argument("-o", "--out")
    a = ap.parse_args()
    if a.cmd == "solve" and len(a.ring) < 2 and not (a.vanish or a.vfov):
        ap.error("một vòng thì cần thêm --vanish hoặc --vfov")
    dict(solve=solve, lift=lift, fall=fall)[a.cmd](a)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
