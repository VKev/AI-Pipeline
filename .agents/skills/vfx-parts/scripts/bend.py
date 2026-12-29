"""Is the background BENT somewhere, although nothing is drawn there? Heat haze, a shock ring, a refracting card, a screen warp.
Measured on what the background holds: tiles, floor lines, wall edges, outlines. An empty background cannot show it.

  python bend.py scan INPUT_DIR [--clean 1] [--range 20 60] [--json OUT.json] [--sheet OUT.png]
                                          every place that bends in the pictures of the page, with boxes for an invisible part
  python bend.py read FRAMES_DIR bend.json [OUT.png]     one known hit measured: shift by radius, ripple or outward ring
  python bend.py test                                    self test on a checkered floor that it bends itself

bend.json  {"cases": [{"name": "shot 1", "at": [378, 331], "clean": 18, "still": 17, "frames": [20, 21, 22, 24]}], "build": "DIR_OF_SHOTS"}
  at      centre of that hit on the picture, px;  clean  a frame of the SAME camera before anything happens, as near as possible;  still  another clean frame, it gives the error of the measurement
  build   optional, shots of the build with the same numbers: printed side by side to tune `amount` and `radius` of a `warp`
measure.py gives one number for the whole frame, so local bending drowns in it: 95% of the tiles stand still. The eye sees it at
once: open the frame of the hit and follow one row of tiles. Places covered by fire are skipped, so the innermost ring is often
empty ("-"). A number there is fire that runs, do not tune to it.
"""
import argparse, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts")]

import cv2
import numpy as np

STEP = .035                                                      # width of one measured ring, share of the frame width


def flow(a, b, at, raw=False):
    """shift of the background from the clean frame a to frame b, px, without the part the camera causes, and a mask of the places
    that can be trusted: a line to hold on to, no fire over it. at None: no known centre, the camera is fitted on the whole frame"""

    eq, dis = cv2.createCLAHE(6, (16, 12)), cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(0)
    g = [eq.apply(cv2.GaussianBlur(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY), (0, 0), 1.2)) for q in (a, b)]; u = whole = dis.calc(*g, None)
    A, B = a.astype(np.float32), b.astype(np.float32); sat = lambda q: q.max(2) - q.min(2)
    hot = (sat(B) > 38) | (B.max(2) > A.max(2) + 60) | (sat(A) > 30); hot = cv2.dilate(hot.astype(np.uint8), np.ones((11, 11), np.uint8)) > 0
    s = cv2.GaussianBlur(g[0], (0, 0), 1.5); edge = np.hypot(cv2.Sobel(s, 3, 1, 0), cv2.Sobel(s, 3, 0, 1)) > 70
    ok = edge & ~hot
    # a shaking camera moves a 3D floor unevenly (near more, far less). One common number would leave a false wave, so a projection is fitted FAR from the centre and removed
    H, W = ok.shape; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); y, x = np.nonzero(ok if at is None else ok & (np.hypot(X - at[0], Y - at[1]) > .27 * W)); M = None
    if len(x) > 800:
        k = np.random.default_rng(0).choice(len(x), min(6000, len(x)), False); p = np.stack([x[k], y[k]], 1).astype(np.float32); M, _ = cv2.findHomography(p, p + u[y[k], x[k]], cv2.RANSAC, 1.)
    if M is not None:
        d = M[2, 0] * X + M[2, 1] * Y + 1; u = u - np.stack([(M[0, 0] * X + M[0, 1] * Y + M[0, 2]) / d - X, (M[1, 0] * X + M[1, 1] * Y + M[1, 2]) / d - Y], 2)
    return (u, ok, whole, lambda: dis.calc(g[1], g[0], None)) if raw else (u, ok)


def rings(u, ok, at):
    """per ring round the centre: [radius px, typical shift, outward share]. A large shift with a share near 0 is a ripple, near ±1 a pushing wave"""

    H, W = ok.shape; Y, X = np.mgrid[0:H, 0:W]; dx, dy = X - at[0], Y - at[1]; r = np.hypot(dx, dy) + 1e-3; m = np.hypot(u[..., 0], u[..., 1]); out = []
    for k in range(2, 12):
        z = ok & (r >= k * STEP * W) & (r < (k + 1) * STEP * W)
        out.append((round((k + .5) * STEP * W), float(np.percentile(m[z], 60)), float(np.sum((u[..., 0] * dx + u[..., 1] * dy)[z] / r[z]) / max(1e-3, m[z].sum()))) if z.sum() > 160 else (round((k + .5) * STEP * W), None, 0))
    return out


def read(folder, spec, out=None):
    pic = lambda d: {int(re.findall(r"\d+", p.stem)[-1]): p for p in Path(d).iterdir() if p.suffix.lower() in (".png", ".jpg", ".webp") and re.search(r"\d", p.stem)}
    load = lambda p: cv2.imdecode(np.fromfile(p, np.uint8), 1); S = [("video", pic(folder))] + ([("build", pic(spec["build"]))] if spec.get("build") else []); rows = []
    line = lambda R: " ".join(f"{r}:{'-' if m is None else f'{m:.1f}'}" for r, m, _ in R)
    for c in spec["cases"]:
        print(f"{c['name']}, centre {c['at']}, shift in px by radius in px")
        base = 0
        if c.get("still") is not None:
            R = rings(*flow(load(S[0][1][c["clean"]]), load(S[0][1][c["still"]]), c["at"]), c["at"]); base = max([m for _, m, _ in R if m is not None] or [0]); print(f"  two clean frames (error)  {line(R)}")
        seen = []
        for f in c["frames"]:
            for tag, F in S:
                if f not in F or c["clean"] not in F:
                    continue
                a, b = load(F[c["clean"]]), load(F[f]); u, ok = flow(a, b, c["at"]); R = rings(u, ok, c["at"]); print(f"  frame {f} {tag:5} {line(R)}")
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
        # local bending has to fade outward. When a far ring moves more than a near one the camera has turned or debris flew past: no number to trust
        odd = [f for f, R in zip(c["frames"], seen) for v in [[m for _, m, _ in R if m is not None]] if len(v) > 4 and max(v[len(v) // 2:]) > max(3, .8 * max(v[:len(v) // 2]))]
        if odd:
            print(f"  → NOT TO BE TRUSTED in frame {', '.join(map(str, odd))}: far rings move more than near ones. Choose a nearer `clean`, or judge this place by eye")
            continue
        if hit:
            W = load(next(iter(S[0][1].values()))).shape[1]; far = max(r for r, _, _ in hit); o = float(np.median([q[2] for q in hit]))
            print(f"  → BENT: up to {max(m for _, m, _ in hit):.0f} px, out to {far} px ({far / W:.2f} of the frame width). " + ("All outward: a ring that grows (`shock`)" if abs(o) > .6 else "Every place its own way: a ripple (`warp`)"))
        else:
            print(f"  → not bent (below {lim:.1f} px)")
    if out and rows:
        cv2.imencode(".png", np.vstack(rows[:6]))[1].tofile(out); print(out)
    return


TILE = 20


def areas(a, b, least=1.6):
    """every area where frame b bends the background of the clean frame a: [{box, px, way, tiles}]. It has to end somewhere: a frame that moves as a whole is the camera"""
    u, ok, whole, back = flow(a, b, None, True); H, W = ok.shape; ok[:, :W // 32] = ok[:, -(W // 32):] = ok[:H // 32] = ok[-(H // 32):] = False; gh, gw = H // TILE, W // TILE; v, sure = np.zeros((gh, gw, 2), np.float32), np.zeros((gh, gw), bool)
    for j in range(gh):
        for i in range(gw):
            z = ok[j * TILE:(j + 1) * TILE, i * TILE:(i + 1) * TILE]
            if z.sum() > .06 * TILE * TILE: v[j, i], sure[j, i] = np.median(u[j * TILE:(j + 1) * TILE, i * TILE:(i + 1) * TILE][z], 0), True
    if sure.sum() < 30: return []
    m = np.hypot(v[..., 0], v[..., 1]); lim = max(least, 4 * float(np.median(m[sure]))); hot = sure & (m > lim)
    near = cv2.filter2D(hot.astype(np.float32), -1, np.ones((3, 3), np.float32), borderType=cv2.BORDER_CONSTANT); hot &= near >= 3                # one tile alone is debris
    if hot.sum() < 6: return []
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32); r = cv2.remap(back(), X + whole[..., 0], Y + whole[..., 1], cv2.INTER_LINEAR); wrong = np.hypot(*(whole + r).transpose(2, 0, 1)) > 1.5     # there and back again has to end where it began
    hot &= cv2.resize(wrong.astype(np.float32), (W // TILE * TILE, H // TILE * TILE))[:gh * TILE, :gw * TILE].reshape(gh, TILE, gw, TILE).mean((1, 3)) < .5
    n, tag = cv2.connectedComponents(cv2.dilate(hot.astype(np.uint8), np.ones((5, 5), np.uint8))); out = []
    for k in range(1, n):
        j, i = np.nonzero((tag == k) & hot)
        if len(j) < 6: continue
        x0, y0, x1, y1 = i.min(), j.min(), i.max() + 1, j.max() + 1; ring_ = np.zeros_like(hot); ring_[max(0, y0 - 3):y1 + 3, max(0, x0 - 3):x1 + 3] = True; ring_[y0:y1, x0:x1] = False; ring_ &= sure
        if ring_.sum() < 6 or (m[ring_] > lim).mean() > .35 or (x1 - x0) * (y1 - y0) > .6 * gw * gh: continue                                          # does not fade: no local bend
        dx, dy = i + .5 - (x0 + x1) / 2, j + .5 - (y0 + y1) / 2; o = float(((v[j, i, 0] * dx + v[j, i, 1] * dy) / (np.hypot(dx, dy) + 1e-3)).sum() / m[j, i].sum())
        out.append(dict(box=[int(q) for q in (x0 * TILE, y0 * TILE, (x1 - x0) * TILE, (y1 - y0) * TILE)], px=round(float(np.percentile(m[j, i], 90)), 1), way="outward" if abs(o) > .6 else "ripple", tiles=int(len(j))))
    return out


def scan(folder, clean, span, to, sheet):
    from book import Book
    from measure import decode
    b = Book(folder); pics = [decode(q["src"]) for q in b.need("bbox")["images"]]; n = len(pics); first, last = span or (1, n)
    if not 1 <= clean <= n: sys.exit(f"error: --clean is a picture number, 1 to {n}")
    tracks, todo = [], [i for i in range(max(1, first), min(n, last) + 1) if i != clean]
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool: found = list(pool.map(lambda i: areas(pics[clean - 1], pics[i - 1]), todo))
    for i, got in zip(todo, found):
        for q in got:
            x, y, w, h = q["box"]; lap = lambda r: max(0, min(x + w, r[0] + r[2]) - max(x, r[0])) * max(0, min(y + h, r[1] + r[3]) - max(y, r[1])) / min(w * h, r[2] * r[3])
            t = next((t for t in tracks if i - t["seen"][-1][0] <= 3 and lap(t["seen"][-1][1]["box"]) > .3), None)
            if t: t["seen"].append((i, q))
            else: tracks.append(dict(seen=[(i, q)]))
    keep = [t for t in tracks if len(t["seen"]) > 1 or t["seen"][0][1]["px"] > 4]; rows, out = [], []
    spot = lambda t: [t["seen"][0][1]["box"][k] + t["seen"][0][1]["box"][k + 2] / 2 for k in (0, 1)]; H, W = pics[0].shape[:2]
    for t in list(keep):                                         # the same place again and again, all through the sequence: a person, a cloth, a flag
        same = [q for q in keep if np.hypot(spot(q)[0] - spot(t)[0], spot(q)[1] - spot(t)[1]) < .08 * W]
        if t in keep and len(same) >= 4 and same[-1]["seen"][-1][0] - same[0]["seen"][0][0] > .5 * len(todo):
            print(f"moves by itself all along, no bending: {len(same)} times around [{spot(t)[0]:.0f}, {spot(t)[1]:.0f}], pictures {same[0]['seen'][0][0]} to {same[-1]['seen'][-1][0]}"); keep = [q for q in keep if q not in same]
    for t in [q for q in keep if max(v["px"] for _, v in q["seen"]) > .08 * H]:
        print(f"too far for bending, something flies or walks there: pictures {t['seen'][0][0]}–{t['seen'][-1][0]}, {max(v['px'] for _, v in t['seen'])} px"); keep.remove(t)
    for k, t in enumerate(keep, 1):
        s = t["seen"]; boxes = [None] * n
        for i, q in s: boxes[i - 1] = q["box"]
        way = max(("ripple", "outward"), key=[q["way"] for _, q in s].count); top = max(s, key=lambda x: x[1]["px"]); out.append(dict(name=f"bend {k}", pictures=[i for i, _ in s], px=top[1]["px"], way=way, boxes=boxes))
        print(f"bend {k}: pictures {s[0][0]}–{s[-1][0]} ({len(s)} seen), strongest in {top[0]}: {top[1]['px']} px in box {top[1]['box']}, " + ("all outward → kind shock" if way == "outward" else "every place its own way → kind warp"))
        if sheet and len(rows) < 6: x, y, w, h = top[1]["box"]; q = [p.copy() for p in (pics[clean - 1], pics[top[0] - 1])]; [cv2.rectangle(p, (x, y), (x + w, y + h), (90, 255, 120), 2) for p in q]; rows.append(np.hstack(q))
    if not keep: print(f"nothing bends against picture {clean}. An empty or covered background cannot show it: then judge by eye")
    else: print("Look at each place yourself: smoke, thin glow and a camera that turns can look like bending. A real one becomes a part with carrier warp and these boxes.")
    if to: Path(to).write_text(json.dumps(out), encoding="utf-8"); print(to)
    if sheet and rows: cv2.imencode(".png", np.vstack(rows))[1].tofile(sheet); print(sheet, "| clean picture left, strongest picture right")


def test():
    Y, X = np.mgrid[0:720, 0:1280].astype(np.float32); floor = lambda x, y: (40 + 22 * ((np.floor(x / 46) + np.floor((y + .2 * x) / 38)) % 2))
    im = lambda x, y: cv2.merge([cv2.GaussianBlur(floor(x, y).astype(np.float32), (0, 0), .8)] * 3).clip(0, 255).astype(np.uint8); a = im(X, Y); r = np.hypot(X - 600, Y - 360); w = np.clip(1 - r / 300, 0, 1); n = np.random.default_rng(1); ok = True
    N = [cv2.resize(n.normal(size=(18, 32)).astype(np.float32), (1280, 720), interpolation=cv2.INTER_CUBIC) for _ in range(2)]
    for name, dx, dy, cam, want in (("still", 0 * X, 0 * X, 0, 0), ("camera shake only", 0 * X, 0 * X, 3, 0), ("ripple", 9 * w * N[0], 9 * w * N[1], 0, 1), ("ripple + shake", 9 * w * N[0], 9 * w * N[1], 3, 1), ("ring", 8 * w * (X - 600) / (r + 1), 8 * w * (Y - 360) / (r + 1), 0, 2)):
        R = [q for q in rings(*flow(a, im(X - dx - cam * (Y / 200), Y - dy - cam), (600, 360)), (600, 360)) if q[1] is not None]; near, far = [q for q in R if q[0] < 230], [q for q in R if q[0] > 330]; top, o = max(q[1] for q in near), float(np.median([q[2] for q in near]))
        got = 0 if top < 1 else 2 if abs(o) > .6 else 1; ok &= got == want and max(q[1] for q in far) < 1.5; print(f"{name}: near the centre up to {top:.1f} px, outward {o:+.2f}, far away {max(q[1] for q in far):.1f} px", "right" if got == want else "WRONG")
        found = areas(a, im(X - dx - cam * (Y / 200), Y - dy - cam)); mine = [q for q in found if q["box"][0] < 600 < q["box"][0] + q["box"][2] and q["box"][1] < 360 < q["box"][1] + q["box"][3]]; good = bool(mine) if want else not found; ok &= good
        print(f"   scan: {', '.join(str(q['box']) + ' ' + q['way'] for q in found) or 'nothing'}", "right" if good else "WRONG")
    print("PASS" if ok else "FAIL")
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=("scan", "read", "test")); ap.add_argument("rest", nargs="*", help="scan: INPUT_DIR. read: FRAMES_DIR bend.json [OUT.png]"); ap.add_argument("--clean", type=int, default=1, help="scan: a picture without the effect, same camera"); ap.add_argument("--range", type=int, nargs=2, metavar=("FIRST", "LAST"), help="scan: only these pictures"); ap.add_argument("--json", help="scan: write the boxes per picture"); ap.add_argument("--sheet", help="scan: write clean and bent picture side by side"); a = ap.parse_args()
    if a.cmd == "test":
        sys.exit(0 if test() else 1)
    if a.cmd == "scan":
        if len(a.rest) != 1:
            ap.error("scan needs INPUT_DIR")
        return scan(a.rest[0], a.clean, a.range, a.json, a.sheet)
    if len(a.rest) < 2:
        ap.error("read needs FRAMES_DIR bend.json")
    read(a.rest[0], json.loads(Path(a.rest[1]).read_text(encoding="utf-8")), a.rest[2] if len(a.rest) > 2 else None)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
