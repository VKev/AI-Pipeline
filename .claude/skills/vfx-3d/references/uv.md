# UV of every part

**Kind:** Knowledge for the conventions and the rules of closing. The JSON and the way to unwrap a ring are Method.

Read this in step 4 when writing `uv`, and when a pattern runs backwards, a seam shows, or a tube shows its cut end.

Contents: [how to write it](#how-to-write-it) · [eight maps](#eight-maps) · [u and v per form](#u-and-v-per-form) · [repeat or clamp](#repeat-or-clamp) · [scrolling](#scrolling) · [open ends](#open-ends) · [unwrap a ring](#unwrap-a-ring) · [faults](#faults)

v = 0 is at the **bottom**, as in Unity and OBJ. Unreal puts it at the top: flip v on the way there.

## How to write it

```json
"uv": {"map": "polar",
       "u": "0 on the right of the axis, once around counter clockwise",
       "v": "0 at the inner edge, 1 at the outer edge",
       "wrap": ["repeat", "clamp"], "tile": [3, 1],
       "scroll": {"axis": "v", "way": 1, "once": true},
       "uv2": "0–1 over the whole ring, a mask that fades both edges"}
```

| Key | Meaning |
|---|---|
| `map` | one of the eight below, and one the form allows |
| `u`, `v` | where 0 and 1 are **on the real thing**, not "left to right" |
| `wrap` | of u, then of v: `repeat`, `clamp`, `mirror` |
| `tile` | how often it repeats along u and v |
| `scroll` | the sliding texture. `axis` is `u` or `v`, `way` is the side the pattern **runs to**, 1 or −1, then `speed` (cells per second) or `once: true` |
| `ends` | required for open forms: how the cut stays hidden |
| `uv2` | a second UV that does not slide, for masks |
| `warp` | noise that bends the UV, or a sweeping mask instead of a slide |

On the page, step 3D, pick a part and switch the UV grid on: red grows with u, green with v, and the squares run along `scroll`. That has to be the way the pattern runs in the reference.

## Eight maps

| `map` | Unwraps | The cell holds |
|---|---|---|
| `card` | one cell over the whole card | the whole drawing with a transparent margin |
| `grid` | an atlas, one cell per particle | 4–16 variants, or frames by age |
| `along` | u along the path, v across the strip | a strip **drawn straight**, root left, tip right |
| `polar` | u round the centre, v from inside out | a straight strip whose left and right ends meet |
| `spiral` | as `polar`, u shifted with the radius | as `polar`: straight lines become a spiral |
| `wrap` | u round the body, v along the axis | a strip whose ends meet, upright |
| `planar` | floor or world coordinates | a pattern that tiles both ways |
| `atlas` | a place for every face | drawn for the mesh |

Choose by **what has to run**: round or outwards `polar`, winding in `spiral`, along `along`, climbing a body `wrap`. Nothing runs: `card`.

## u and v per form

| Form | Usual `map` | u | v |
|---|---|---|---|
| `sprite` `card` `bulge` | `card` | left to right on the screen | up |
| `streak` | `card` | across | tail 0, flying head 1 |
| `spike` `upright` `plume` | `card` | across | root 0, tip 1 |
| `strip` `trail` | `along` | root 0, tip 1. `trail`: tail 0, mover 1 | across |
| `ring` `ground` `disc` | `polar` | round the centre | inside 0, outside 1 |
| `ground` `disc` with a pattern that is not round | `card` | across | along |
| `arc` | `along` | start of the slash 0, blade 1 | inner edge 0, outer 1 |
| `tube` `cone` | `wrap` | round the axis | root 0, other mouth 1 |
| `wall` `dome` `shell` | `wrap` | round the upright axis | foot 0, top 1 |
| `helix` | `along` | along the strip from the root | across |
| `band` | `along` | tail 0, head 1 | across |
| `vortex` | `along` | rim 0, centre 1 | across an arm |
| `cross` | `card` | across | along the axis, root 0 |
| `flower` | `card` | side planes: across. Front plane: its own drawing, its own cell | side planes: root 0 |
| `solid` `prop` | `atlas` | per face | per face |

## Repeat or clamp

- u goes all the way round (`polar`, `spiral`, `wrap`): **`repeat` with a whole `tile`**. `clamp` shows a seam, `tile` 2.5 breaks the pattern where it closes. The cell must close left to right.
- A texture that slides forever: `repeat` in that direction, `clamp` drags the last pixel into stripes.
- A texture that slides once: `clamp` in that direction, with a transparent margin at both ends. With `repeat` the tail comes back at the other end.
- Proportion: circumference divided by the width of the rim gives the number of square cells. A ring of 2 m with a rim of 0.3 m is 6.3 m long: about 21 squares. With cells four times as long as high `tile` u is 5. Skip this and the pattern is stretched.

## Scrolling

In the shader `uv = uv0 * tile − way · speed · t` on exactly one axis. Minus, because the pattern moves towards 1 when the sample moves back towards 0.

- **Once**: the offset goes from −1 to 1 over the life. At −1 and 1 the cell lies outside the mesh, so a slash appears, races through and leaves without any change of opacity ([curved meshes with straight UV](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987)).
- **Forever** (`speed`): beam, shield, waterfall. Two layers at different speeds, multiplied, hide the repeat. The speeds are no multiples of each other.
- **Measure `speed`**: `python ../vfx-parts/scripts/one.py scroll INPUT_DIR X1,Y1 X2,Y2 --from 24 --to 96 --out SCRATCH/k.png` with the two ends of the beam body. It prints direction, repeat period (`speed` = fps / period) and the length of a cell. Look at the picture when the match is below 0.5: slanted stripes slide, upright ones stand still.
- **Against each other**: a pattern one way and a noise the other way give rolling fire that does not seem to drift.
- **Every particle starts elsewhere**: add its random number to u. Two crossed strips with one cell and one u look mirrored.
- **Faster at one end**: `v' = pow(v, k)`. k below 1 stretches the pattern towards the tip.

When Motion says `scroll` or `sweep`, `scroll` is required here: it is the only motion that part has.

## Open ends

`strip`, `trail`, `tube`, `cone`, `band`, `arc`, `helix`, `wall` and `vortex` have them. Write into `ends` one of:

1. A transparent margin in the cell. Only where that direction does not `repeat`.
2. **Vertex colour**, alpha 0 at the end rows, 1 in the middle. Cheap, and works for a texture that repeats.
3. `uv2` from 0 to 1 that does not slide, times a `smoothstep` at both ends.
4. Another part covers it, `disc` or `sprite` at the mouth. Give its ID.

## Unwrap a ring

A `ring` with straight UV, without moving vertices by hand:

1. Build a tube without caps, 48–64 segments around, 3–5 along. Its UV is a straight rectangle already.
2. Scale the upper row of vertices to the inner radius.
3. Move all vertices onto one plane. The UV does not change: u is still around, v still from edge to edge.
4. Fit the UV to exactly 0–1. For `spiral` shear it along u first.

Or in the shader: `u = atan2(y, x) / 2π`, `v = (r − r_in) / (r_out − r_in)`. Take the derivatives before `atan2` jumps from 1 to 0, or a line of one pixel shows at the seam.

## Faults

| Seen | Why | Repair |
|---|---|---|
| a straight line across a ring | `clamp` round the circle, or a cell that does not close | `repeat`, repair the cell |
| the pattern breaks at one place of a ring | `tile` is not whole | whole number |
| long stripes | slides forever on `clamp` | `repeat`, or `once` |
| the head of a slash flashes at its root again | slides once on `repeat` | `clamp` and a margin |
| runs backwards | `way`, or a mesh with v upside down (`cylinder-taper`, `torus` of the stock) | UV grid on, turn `way` |
| crowded at the top of a dome, stretched at its foot | pole of the sphere | fade the top, or `polar` from above |
| broken diagonally where a strip gets thin | the two triangles interpolate on their own | mesh of even width, let the cell get thin |
| cut rim at the mouth of a tube | `ends` missing | vertex colour or `uv2` |
| two crossed planes look mirrored | same u, same cell | shift u, or another cell |
