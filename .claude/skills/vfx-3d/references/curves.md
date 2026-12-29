# Paths, throws and time curves

**Kind:** Method.

Read this when a path has to pass through given points, when something is thrown at a target, or when a curve has to be written as numbers. [physics.md](physics.md#8-curves) decides **which** force and curve, this page gives exact values.

```sh
python scripts/curve.py even  path.json --n 24 --width .4        # smooth, evenly spaced, warns about overshoot and folding
python scripts/curve.py throw --from 0,1,0 --to 3,0,1 --top 1.6   # velocity, peak, track
python scripts/curve.py ease  out --k 4 --from .3 --to 1          # keys for effect.json
python scripts/curve.py ease  list                                # every curve and its use
```

## Path through points

The parameter of a spline runs fast where points are far apart. Always go through distance: ask for the point at 0, 1/24, 2/24 … of the length. The runtime does this for `path`; do the same for anything placed by hand.

- Knots: uniform (`knot` 0, the default) for evenly spaced points; `"knot": 0.5` for traced points, uneven spacing and sharp turns, it never loops inside a segment.
- 4–8 points for a ribbon. A point every few pixels copies the shake of the hand.
- A weapon swing is **not** a spline: `scripts/arc.py`. Lightning wants its corners: `sharp`.
- **Folding.** A ribbon whose half width is larger than the radius of the bend folds over. `--width` prints the tightest radius and its place. Narrow it there with `profile`, or open the bend.
- **Frame.** Fixed "up" flips where the path runs vertically, a frame that follows the bend flips in the middle of every S. Use the frame that turns as little as possible from point to point; fixed "up" only near the ground.

## Throw at a target

| Known | Option | Typical |
|---|---|---|
| when it must land | `--time` | the hit frame is fixed by gameplay, the usual case |
| how high it may go | `--top` | readable lobs, a coin, a bomb |
| how hard it is thrown | `--speed` | several stones from one burst, each its own target. Gives the low arc |

- The least speed that reaches a distance `d` on the same height is `sqrt(9.8 d)`, at 45°: 4 m needs 6.3 m/s.
- `--drag 1` to `3` for light debris. Spread `--time` by ±25 %, or everything lands as one object.
- Peak 0.4–1.2 m above the start for stones from a hit, more only for a big blast.
- Paste the printed `track` into the emitter point (`points[].track`). It contains gravity already, so leave `gravity` out of `move`.

## Curves as numbers

`ease` prints as few keys as the runtime needs for less than 0.8 % error (`bounce` about 2 %). Peaks and valleys are always keys, because the runtime does not overshoot its keys.

| Curve | Feels like | Use | Avoid |
|---|---|---|---|
| `out` k 3–5 | thrown, then braked | burst distance, shock radius, reveal | gathering |
| `in` k 2–3 | pulled, falling | gathering, wind-up, implosion | burst |
| `inout`, `smooth` | carried by hand | an object moved from A to B | anything that is hit |
| `smoother` | no jerk at either end | camera, values handed between layers | short effects |
| `lift` k .1–.3 | motor: starts, runs evenly, stops | beam sweep, following camera, scan line | impacts |
| `expo` | cooling | heat, light, speed in air | area of smoke |
| `flash` | lamp | brightness of a hit | size |
| `hump` | one breath | width along a ribbon, a pulse | |
| `back` k 1–2 | snaps past and returns | spikes, circles, icons that appear | smoke, water, pulled things |
| `spring` | mounted, pushed | camera kick, shield that takes a blow | anything free in the air |
| `bounce` | floor | height only | size, opacity |
| `puff` | volume grows evenly | radius of a smoke ball | |
| `gain` k < 1 | hangs in the middle | slow-motion beat, hitstop | |

1. **Scale by ratio.** `size = a * pow(b/a, u)`. From 0.1 to 10 a linear curve looks big almost all the time. The same for zoom and HDR brightness.
2. **Chase a moving target with a critically damped spring**, or `1 - exp(-k*dt)`. `x += (target-x)*0.1` depends on the frame rate.
3. **Join velocities, not only positions.** A corner in speed is seen as a hit: right at the contact frame, wrong everywhere else.
4. **Random is rarely flat.** Many small, few large: `min + (max-min)*pow(r, 2..3)`. Scatter around an aim: the sum of three randoms.

## Drift without clumps

Noise added to a position trembles, noise added to a velocity gathers in clumps. Take a smooth noise as a height map and move **along** its contour lines: the flow only swirls (curl noise).

- Field size 0.5–1.5 times the size of the cloud. Speed 0.1–0.4 m/s for smoke, 0.3–0.8 for sparks, faded in over the first third of the life.
- All particles read the **same** field, moved slowly upwards or with the main force.
- The swirl inside one sprite is `params.curl`, see [techniques.md](../../vfx-creator/references/techniques.md) of `vfx-creator`.

Even spacing, knots, throw formulas, exponential interpolation and damping follow ideas in [Mathfs](https://github.com/FreyaHolmer/Mathfs) (MIT, Freya Holmér); licence text in `../../vfx-creator/references/licenses.md`.
