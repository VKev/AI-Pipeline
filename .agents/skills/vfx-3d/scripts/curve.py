"""3D paths, throws and curves over time: works out numbers to paste into space.json or effect.json.

  python curve.py even  path.json [--n 24] [--knot .5] [--width .4] [--out OUT.json]
        smooths a path through the points, divides it evenly by length, reports overshoot and bends tighter than half the strip
        path.json: [[x,y,z], …] or {"path": [...]}. --knot 0 uniform, .5 hugs the points (use this), 1 wide loops
  python curve.py throw --from 0,1,0 --to 3,0,1 (--time .7 | --top 1.6 | --speed 6) [--drag 0] [--gravity 9.8] [--n 8]
        velocity that lands on the target, top of the arc, and a track [[second, [x,y,z]], …] for emit.points
  python curve.py ease  NAME [--k 2] [--from 0 --to 1] [--tol .008]
        a standard curve in as few keys as the runtime needs to play it back correctly: [[age, value], …]
  python curve.py ease  list

Standard library only. Which one when: ../references/curves.md.
Catmull-Rom with knots by the root of the distance, arc length table, throw formulas and the lift curve are rewritten after
Mathfs (MIT, Copyright (c) Freya Holmér; https://github.com/FreyaHolmer/Mathfs). Full licence: ../../vfx-creator/references/licenses.md.
"""
import argparse
import json
import math
import sys
from pathlib import Path

add = lambda a, b: [x + y for x, y in zip(a, b)]
sub = lambda a, b: [x - y for x, y in zip(a, b)]
mul = lambda a, k: [x * k for x in a]
size = lambda a: math.sqrt(sum(x * x for x in a))
mix = lambda a, b, t: a + (b - a) * t


# ---------- paths ----------

def spline(P, knot=.5, per=24):
    """Catmull-Rom through every point. knot is the power of the distance between keys: 0 overshoots and ties loops when points are unevenly spaced, .5 never does."""
    P = [list(map(float, p)) for p in P]
    P = [p for i, p in enumerate(P) if not i or size(sub(p, P[i - 1])) > 1e-6]
    if len(P) < 3:
        return P
    Q = [sub(mul(P[0], 2), P[1])] + P + [sub(mul(P[-1], 2), P[-2])]
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        t = [0.]
        for p, q in ((a, b), (b, c), (c, d)):
            t.append(t[-1] + max(size(sub(q, p)) ** knot, 1e-5))
        for k in range(per):
            x = mix(t[1], t[2], k / per)
            w = lambda p, q, m, n: [mix(u, v, (x - t[m]) / (t[n] - t[m])) for u, v in zip(p, q)]
            A, B, C = w(a, b, 0, 1), w(b, c, 1, 2), w(c, d, 2, 3)
            out.append(w(w(A, B, 0, 2), w(B, C, 1, 3), 1, 2))
    return out + [P[-1]]


def table(Q):
    """Accumulated length. The parameter of a spline is not proportional to the way travelled, this table is needed to divide it evenly."""
    S = [0.]
    for a, b in zip(Q, Q[1:]):
        S.append(S[-1] + size(sub(b, a)))
    return S


def evenly(Q, n):
    S, out, j = table(Q), [], 0
    for i in range(n + 1):
        x = S[-1] * i / n
        while j < len(S) - 2 and S[j + 1] < x:
            j += 1
        k = (x - S[j]) / ((S[j + 1] - S[j]) or 1e-9)
        out.append([mix(a, b, k) for a, b in zip(Q[j], Q[j + 1])])
    return out


def bend(E):
    """Radius of the bend at every point (circle through three neighbours)."""
    out = [math.inf]
    for a, b, c in zip(E, E[1:], E[2:]):
        u, v, w = size(sub(b, a)), size(sub(c, b)), size(sub(c, a))
        s = (u + v + w) / 2
        area = math.sqrt(max(0., s * (s - u) * (s - v) * (s - w)))
        out.append(u * v * w / (4 * area) if area > 1e-9 else math.inf)
    return out + [math.inf]


def even(a):
    src = json.loads(Path(a.what).read_text(encoding="utf-8"))
    P = src["path"] if isinstance(src, dict) else src
    Q = spline(P, a.knot)
    E = evenly(Q, a.n)
    L = table(Q)[-1]
    print(f"Length {L:.3f} m, {a.n} even pieces of {L / a.n:.3f} m.")
    gaps = [size(sub(q, p)) for p, q in zip(P, P[1:])]
    if len(P) > 2 and max(gaps) > 2.5 * min(gaps):
        off = max(min(size(sub(p, q)) for q in Q) for p in spline(P, 0.))
        print(f"The spacing of the points differs {max(gaps) / max(min(gaps), 1e-9):.1f} times: the runtime default (knot 0) leaves this path by up to {off:.3f} m. Paste the evenly divided path, or set \"knot\": {a.knot:g} on the layer.")
    R = bend(E)
    if a.width:
        half, tight = a.width / 2, [i for i, r in enumerate(R) if r < a.width / 2]
        r = min(R)
        print(f"Tightest bend: radius {r:.3f} m at {R.index(r) / a.n:.0%} of the path. Half the strip is {half:.3f} m.",
              f"THE INNER EDGE FOLDS at {', '.join(f'{i / a.n:.0%}' for i in tight)}: make the strip narrower there (profile) or open the bend." if tight else "The edge does not fold.")
    up = [i / a.n for i, (p, q) in enumerate(zip(E, E[1:])) if abs(sub(q, p)[1]) / (size(sub(q, p)) or 1) > .97]
    if up:
        print(f"The path runs upright near {', '.join(f'{x:.0%}' for x in up[:6])}: a frame built from the up axis flips there, use the frame that turns least (leave lay empty, the runtime does it).")
    out = [[round(x, 4) for x in p] for p in E]
    if a.out:
        Path(a.out).write_text(json.dumps(out), encoding="utf-8")
        print(a.out)
    else:
        print(json.dumps(out))


# ---------- throws ----------

def shot(d, T, g, k):
    """Starting velocity to cover d in T seconds with drag proportional to speed (k per second)."""
    if k < 1e-6:
        return [d[0] / T, d[1] / T + g * T / 2, d[2] / T]
    s = (1 - math.exp(-k * T)) / k                                    # distance covered with a start of 1 m/s
    return [d[0] / s, (d[1] + g / k * (T - s)) / s, d[2] / s]


def flown(v, t, g, k):
    if k < 1e-6:
        return [v[0] * t, v[1] * t - g * t * t / 2, v[2] * t]
    s = (1 - math.exp(-k * t)) / k
    return [v[0] * s, v[1] * s - g / k * (t - s), v[2] * s]


def time_of(d, a):
    """Seconds of flight from the height of the top or from the speed."""
    g, k = a.gravity, a.drag
    if a.time:
        return a.time
    if a.top is not None:
        up = a.top - a.start[1]
        if up <= 0 or a.top < a.end[1]:
            sys.exit("--top is the world height of the top of the arc, it has to be above both the start and the target.")
        peak = lambda T: max(flown(shot(d, T, g, k), T * i / 200, g, k)[1] for i in range(201))
        lo, hi = 1e-2, 20.
        for _ in range(60):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if peak(m) < up else (lo, m)
        return hi
    need = lambda T: size(shot(d, T, g, k))
    grid = [.02 * 1.03 ** i for i in range(240)]
    best = min(grid, key=need)
    if need(best) > a.speed:
        sys.exit(f"{a.speed:g} m/s does not reach the target. At least {need(best):.2f} m/s, {best:.2f} s of flight.")
    lo, hi = .005, best                                               # the low solution; for a high arc use --top
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if need(m) > a.speed else (lo, m)
    return hi


def throw(a):
    d = sub(a.end, a.start)
    T = time_of(d, a)
    v = shot(d, T, a.gravity, a.drag)
    at = [T * i / 400 for i in range(401)]
    top = max(at, key=lambda t: flown(v, t, a.gravity, a.drag)[1])
    hit = sub(flown(v, T, a.gravity, a.drag), flown(v, T - 1e-3, a.gravity, a.drag))
    P = [[round(T * i / a.n, 3), [round(x, 3) for x in add(a.start, flown(v, T * i / a.n, a.gravity, a.drag))]] for i in range(a.n + 1)]
    print(f"Flies {T:.3f} s. Thrown with {size(v):.2f} m/s along ({v[0]:.2f}, {v[1]:.2f}, {v[2]:.2f}), {math.degrees(math.asin(v[1] / (size(v) or 1))):.0f}° up. "
          f"Top at {a.start[1] + flown(v, top, a.gravity, a.drag)[1]:.2f} m after {top:.2f} s. Lands with {size(hit) / 1e-3:.2f} m/s.")
    if size(v) > 30:
        print("Above 30 m/s the eye sees only a streak: use a stretched card or let it land later.")
    print(json.dumps({"track": P}))


# ---------- curve ----------

def bounce(u):
    n, d = 7.5625, 2.75
    for a, b, c in ((1, 0, 0), (2, 1.5, .75), (2.5, 2.25, .9375), (9, 2.625, .984375)):
        if u < a / d:
            return n * (u - b / d) ** 2 + c
    return 1.


def lift(u, k):
    """Lift: steady in the middle, soft at both ends only; k is the share of time for speeding up (0..0.5)."""
    k = min(max(k, 1e-3), .5)
    v = 1 / (1 - k)
    soft = lambda x: v * (x ** 3 / k ** 2 - x ** 4 / (2 * k ** 3))    # no acceleration at both ends
    return soft(u) if u < k else 1 - soft(1 - u) if u > 1 - k else v * (u - k / 2)


def spring(u, k):
    """Damped spring: arrives, overshoots, returns. k is the number of swings in its life."""
    return 1 - math.exp(-5.5 * u) * math.cos(2 * math.pi * k * u)


# name: (function, default k, use it for)
EASE = {
    "out":    (lambda u, k: 1 - (1 - u) ** k, 3, "bursts and brakes: way of a fragment, radius of a wave. k 2 soft, 4–5 very hard"),
    "in":     (lambda u, k: u ** k, 3, "pulled in, wind up, fall: slow, then faster"),
    "inout":  (lambda u, k: (2 * u) ** k / 2 if u < .5 else 1 - (2 - 2 * u) ** k / 2, 2, "something heavy moves from here to there"),
    "smooth": (lambda u, k: u * u * (3 - 2 * u), 0, "joins two values, no speed at both ends"),
    "smoother": (lambda u, k: u ** 3 * (u * (u * 6 - 15) + 10), 0, "like smooth, no acceleration either: camera, movements in a row"),
    "lift":   (lift, .2, "steady with soft ends only: sweeping beam, following camera. k is the share for speeding up"),
    "expo":   (lambda u, k: (1 - math.exp(-k * u)) / (1 - math.exp(-k)), 5, "cooling, fading, braking in air: every stretch loses the same share"),
    "gain":   (lambda u, k: .5 * (2 * u) ** k if u < .5 else 1 - .5 * (2 - 2 * u) ** k, 3, "hard in the middle (k > 1) or slow in the middle, holding (k < 1): thresholds, hitstop"),
    "hump":   (lambda u, k: (4 * u * (1 - u)) ** k, 1, "up and back to 0: brightness, one pulse of size. A larger k is sharper"),
    "flash":  (lambda u, k: (u / .06 if u < .06 else 1) * math.exp(-k * max(0, u - .06)), 6, "flash: full at once, then fades by shares, long tail"),
    "back":   (lambda u, k: 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2, 1.7, "overshoots once and comes back: spikes, rune circles appearing"),
    "spring": (spring, 2.5, "swings back into place: jerked camera, shield that was hit. k is the number of swings"),
    "bounce": (lambda u, k: bounce(u), 0, "bounces on the floor. For height only"),
    "puff":   (lambda u, k: ((u + .02) ** (1 / 3) - .02 ** (1 / 3)) / (1.02 ** (1 / 3) - .02 ** (1 / 3)), 0, "radius of smoke whose volume grows steadily: jumps at first, nearly stands later"),
}


def slopes(K):
    """Monotone cubic slope at every key, the way runtime.js does it, so that printed keys play back the same."""
    d = [(b[1] - a[1]) / ((b[0] - a[0]) or 1e-6) for a, b in zip(K, K[1:])]
    m = [d[0]]
    for i in range(1, len(K) - 1):
        a, b = d[i - 1], d[i]
        h, g = K[i][0] - K[i - 1][0], K[i + 1][0] - K[i][0]
        w, v = 2 * g + h, g + 2 * h
        m.append(0. if a * b <= 0 else (w + v) / (w / a + v / b))
    return m + [d[-1]]


def play(K, u):
    if len(K) < 3:
        return mix(K[0][1], K[-1][1], u)
    m, i = slopes(K), 0
    while i < len(K) - 2 and u > K[i + 1][0]:
        i += 1
    (x, a), (y, b) = K[i], K[i + 1]
    h = (y - x) or 1e-6
    q = min(max((u - x) / h, 0), 1)
    return a * (2 * q ** 3 - 3 * q * q + 1) + b * (3 * q * q - 2 * q ** 3) + h * (m[i] * (q ** 3 - 2 * q * q + q) + m[i + 1] * (q ** 3 - q * q))


def fit(f, tol, most=16):
    N = 240
    G = [i / N for i in range(N + 1)]
    F = [f(u) for u in G]
    span = max(F) - min(F) or 1
    turn = [i for i in range(1, N) if (F[i] - F[i - 1]) * (F[i + 1] - F[i]) < 0]          # peaks and valleys have to be keys
    pick = sorted({0, N, *turn})
    while len(pick) < most:
        K = [[G[i], F[i]] for i in pick]
        err = [abs(play(K, u) - v) for u, v in zip(G, F)]
        worst = max(range(N + 1), key=err.__getitem__)
        if err[worst] <= tol * span or worst in pick:
            break
        pick = sorted({*pick, worst})
    K = [[round(G[i], 3), round(F[i], 4)] for i in pick]
    return K, max(abs(play(K, u) - v) for u, v in zip(G, F)) / span


def ease(a):
    if a.what == "list" or a.what not in EASE:
        for n, (_, k, use) in EASE.items():
            print(f"{n:9}{'k=%-5g' % k if k else '       '} {use}")
        return None if a.what == "list" else sys.exit(f"There is no curve {a.what}.")
    f, k, use = EASE[a.what]
    k = a.k if a.k is not None else k
    g = lambda u: mix(a.lo, a.hi, f(u, k))
    K, err = fit(g, a.tol)
    print(f"{a.what}{f' k={k:g}' if k else ''}: {use}. {len(K)} keys, at most {err:.1%} off. " + (f"The first half of its life covers {abs(g(.5) - g(0)) / abs(g(1) - g(0)):.0%}." if abs(g(1) - g(0)) > .5 * abs(a.hi - a.lo) else ""))
    print(json.dumps(K))


def main():
    p3 = lambda s: [float(x) for x in s.split(",")]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("even", "throw", "ease"))
    ap.add_argument("what", nargs="?")
    ap.add_argument("--n", type=int)
    ap.add_argument("--knot", type=float, default=.5)
    ap.add_argument("--width", type=float)
    ap.add_argument("--out")
    ap.add_argument("--from", dest="start", default="0")
    ap.add_argument("--to", dest="end", default="1")
    ap.add_argument("--time", type=float)
    ap.add_argument("--top", type=float)
    ap.add_argument("--speed", type=float)
    ap.add_argument("--drag", type=float, default=0.)
    ap.add_argument("--gravity", type=float, default=9.8)
    ap.add_argument("--k", type=float)
    ap.add_argument("--tol", type=float, default=.008)
    a = ap.parse_args()
    if a.cmd == "throw":
        a.start, a.end, a.n = p3(a.start), p3(a.end), a.n or 8
        if len(a.start) != 3 or len(a.end) != 3 or not (a.time or a.top is not None or a.speed):
            sys.exit("throw needs --from x,y,z --to x,y,z and one of --time, --top, --speed.")
        return throw(a)
    if not a.what:
        sys.exit("The name of a curve or a path file is missing. See --help.")
    if a.cmd == "ease":
        a.lo, a.hi = float(a.start), float(a.end)
        return ease(a)
    a.n = a.n or 24
    even(a)


if __name__ == "__main__":
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    sys.stdout.reconfigure(encoding="utf-8")
    main()
