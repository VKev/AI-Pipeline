# Paths, throws and time curves

**Kind:** Method.

Read this when a path has to pass through given points, when something is thrown at a target, or when a curve has to be written as numbers. [physics.md](physics.md) decides **which** force and curve. This page turns the decision into exact values.

```sh
python scripts/curve.py even  path.json --n 24 --width .4        # smooth, evenly spaced, warns about overshoot and folding
python scripts/curve.py throw --from 0,1,0 --to 3,0,1 --top 1.6   # velocity, peak, track
python scripts/curve.py ease  out --k 4 --from .3 --to 1          # keys for effect.json
python scripts/curve.py ease  list                                # every curve and its use
```

## Path through points

A spline is not travelled evenly. Its parameter runs fast where points are far apart and slow where they are close, so a particle that takes `path(u)` with a steady `u` speeds up and slows down for no reason. Always go through distance: measure the length first, then ask for the point at 0, 1/24, 2/24 … of the length. The runtime does this for `path`; do the same for anything you place by hand.

| Knots | Shape | Use |
|---|---|---|
| uniform (`knot` 0, runtime default) | soft, overshoots and can loop when spacing is uneven | points evenly spaced |
| centripetal (`knot` .5) | stays close to the points, never loops inside a segment | traced points, uneven spacing, sharp turns. Set `"knot": 0.5` on the layer |
| chordal (`knot` 1) | wide swings on long segments | rarely |

- Few points, well placed: 4–8 for a ribbon. A point every few pixels copies the shake of the hand.
- A weapon swing is **not** a spline. Fit a circle with `arc.py`.
- Lightning wants its corners: `sharp`, no spline.

**Folding.** A ribbon whose half width is larger than the radius of the bend folds over on the inside. `--width` prints the tightest radius and where it is. Narrow the ribbon there with `profile`, or open the bend.

**Frame along a path.** The ribbon needs a direction for its width at every point. Fixed "up" flips where the path runs vertically. A frame that only follows the bend flips where the bend changes side, in the middle of every S. The frame that turns as little as possible from one point to the next does neither. Use fixed "up" only for paths that stay near the ground.

## Throw at a target

Three ways to choose, one of them fixes the rest:

| Known | Option | Typical |
|---|---|---|
| when it must land | `--time` | the hit frame is fixed by gameplay. The usual case |
| how high it may go | `--top` | readable lobs, a coin, a bomb |
| how hard it is thrown | `--speed` | several stones from one burst, each its own target |

- Without air, the least speed that reaches a point at distance `d` on the same height is `sqrt(9.8 d)`, at 45°. 4 m needs 6.3 m/s. Below this the script says the target is out of reach.
- For a given speed there are two arcs, a low one and a high one. The script gives the low one. Use `--top` for the high one.
- `--drag 1` to `3` for light debris: it starts faster, falls steeper than it rose.
- Debris that all lands at the same time looks like one object. Spread `--time` by ±25 %.
- Peak height in a game shot is what the eye reads. 0.4–1.2 m above the start for stones from a hit, more only for a big blast.

Paste the printed `track` into the emitter point (`points[].track`). It already contains gravity, so leave `gravity` out of `move`.

## Curves as numbers

`ease` prints as few keys as the runtime needs to play the curve back with less than 0.8 % error (`bounce` about 2 %). Peaks and valleys are always keys, because the runtime does not overshoot its keys: a `back` curve without a key at its top loses the overshoot.

| Curve | Feels like | Use | Avoid |
|---|---|---|---|
| `out` k 3–5 | thrown, then braked | burst distance, shock radius, reveal | gathering |
| `in` k 2–3 | pulled, falling | gathering, wind-up, implosion | burst |
| `inout`, `smooth` | carried by hand | an object moved from A to B | anything that is hit |
| `smoother` | no jerk at either end | camera, values handed from one layer to the next | short effects: the first and the last fifth hardly move |
| `lift` k .1–.3 | motor: starts, runs evenly, stops | beam sweep, following camera, scan line | impacts |
| `expo` | cooling | heat, light, speed in air | area of smoke |
| `flash` | lamp | brightness of a hit | size |
| `hump` | one breath | width along a ribbon, a pulse | |
| `back` k 1–2 | snaps past and returns | spikes, circles, icons that appear | smoke, water, pulled things |
| `spring` | mounted, pushed | camera kick, shield that takes a blow | anything free in the air |
| `bounce` | floor | height only | size, opacity |
| `puff` | volume grows evenly | radius of a smoke ball: jumps, then nearly stops | |
| `gain` k < 1 | hangs in the middle | slow-motion beat, hitstop | |

Four rules that numbers do not show:

1. **Scale by ratio, not by difference.** From 0.1 to 10 a linear curve spends almost the whole time looking big. Interpolate the logarithm: `size = a * pow(b/a, u)`. The same holds for zoom, brightness in HDR and frequency.
2. **Follow without lag or shake.** To chase a moving target use a critically damped spring: it keeps position and velocity, arrives without overshoot, and does not depend on the frame rate. `x += (target-x)*0.1` per frame does depend on it. Frame-rate-free form: `1 - exp(-k*dt)`.
3. **Join velocities, not only positions.** When one curve hands over to another, match the slope. A corner in speed is seen as a hit. That is right at the contact frame and wrong everywhere else.
4. **Random is rarely flat.** Sizes, speeds and lifetimes from a flat random look like a carpet. Take many small and few large: `min + (max-min)*pow(r, 2..3)`. For scatter around an aim use the sum of three randoms, which gathers in the middle.

## Drift without clumps

Smoke, dust and sparks that float need a wind. Adding noise to the position makes them tremble. Adding noise to the velocity makes them gather in clumps, because noise has places where everything flows in. Take a smooth noise as a height map and move **along** its contour lines, at right angles to the slope: the flow only swirls, nothing piles up.

- Field size 0.5–1.5 times the size of the cloud. Smaller looks like shaking.
- Speed 0.1–0.4 m/s for smoke, 0.3–0.8 for sparks. Fade it in over the first third of the life, so the burst stays clean.
- All particles read the **same** field, moved slowly upwards or with the main force. One field per particle is random again.
- For the swirl inside one sprite see `params.curl` in [techniques.md](../../vfx-creator/references/techniques.md#trôi-theo-xoáy) of `vfx-creator`.

## Sources

Rewritten for this skill. Even spacing by length, knot spacing, throw formulas, exponential interpolation and damping follow ideas in [Mathfs](https://github.com/FreyaHolmer/Mathfs) (MIT, Freya Holmér); licence text in `../../vfx-creator/references/licenses.md`.
