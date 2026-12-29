# Meshes: stock, UV direction, building a new one

**Kind:** Method.

Read this when the form is a mesh: to pick one from the stock, build a new one, or write a `band`. The arc of a slash: [weapon-swing.md](weapon-swing.md). How to write the UV: [uv.md](uv.md).

The stock is 35 OBJ files in `../vfx-creator/assets/meshes/`, drawn in `sheet.png` (red grows with u, green with v). `index.csv` lists vertices, size in metres, pivot, UV axes and the sweep of arcs. Y is up. X is mirrored in the OBJ so that Unity imports it the right way round.

## Pick a mesh

| Job | Mesh | Vertices |
|---|---|---|
| floor, crack, glow on the floor, standing flipbook | `plane` | 4 |
| wide slash | `arc-twist`, `arc-flat` (288°) | 370 |
| claw, thin edge | `arc-claw` (242°), `arc-thin` (307°) | 330–520 |
| half circle slash · slash with height | `arc-crescent` (184°) · `arc-band` (157°) | 240 · 75 |
| ground wave, smoke in a ring, full circle sweep | `flat-ring`, `flat-ring-dense` | 195–264 |
| thin ring | `flat-ring-narrow`, `flat-ring-thin`, `torus` | 258–845 |
| standing wave, spikes round the feet | `wall-ring-bulge`, `wall-ring-straight` | 195–231 |
| thrown up from the ground, fire cone, wind funnel (`cone`) | `wall-ring-bowl`, `cone`, `cylinder-taper` | 114–1060 |
| column, aura round a person | `wall-ring-tall`, `cylinder-taper` | 74–130 |
| rolling wind | `wall-ring-roll`, `wall-ring-sweep`, `helix`, `helix-blades` | 72–360 |
| burst shell, shield | `dome`, `dome-cup`, `sphere` | 296–560 |
| toon smoke | `blob` | 559 |
| `cross` | `cross-planes`, `cross-planes-vertical` | 8 |
| `flower` | `cross-planes` for the sides plus one `plane` across the axis | 12 |
| energy thread | `line-wave` | 262 |
| shell round a beam, tube open at both ends | `tube` | 637 |
| debris | `rock`, `ice`, `diamond` | 64–944 |

`plane`, `flat-ring`, `wall-ring-bulge`, `arc-twist`, `dome` and `sphere` carry most uses: a change of style is a change of the texture on them.

**Pivot.** A sprite with a direction (spike, pillar, ray, flame) has its pivot in the middle of the lower edge: its foot stands still at the contact and it grows in its own direction. A pivot in the middle is only for glows, stars and discs. In a recipe `pivot_uv` is that point on the picture, v = 0 at the lower edge.

## UV of the stock

- Arcs and rings: u around, v from inside out. Sliding u races, sliding v spreads.
- Standing rings, domes, columns: u around, v upwards. `dome` uses only v 0.5–1, the upper half of a sphere, so a horizontal band belongs into the upper half of the cell.
- Exceptions: `cylinder-taper` and `torus` have v upside down, `line-wave` has v along the line, `helix` has u along the strip.
- `tube` and `dome` face opposite ways: the outside of `dome` is `cull:"back"`, of `tube` `cull:"front"`. A white shell over the whole body means the wrong side is drawn.

## Build a new one

1. Centre of rotation on the pivot, outer radius about 1.7 m or 0.5 m, scaled by the particle.
2. An arc has 32–72 segments along u and 4–8 along v, or its outer edge shows corners. Leave 50–120° open so that head and tail do not meet. A full sweep uses `flat-ring`.
3. Domes and standing rings have an inside: keep the mesh double sided, choose the side in the material.
4. UV 0–1 with even squares.

**A shape people recognise needs its own outline.** A hand drawn shell on a round tube still looks like plastic. For ice, stone or broken armour:

- Put `mesh/<id>.obj` next to `effect.json` and write `"mesh": "<id>"` in the layer. The page scales the largest width of a mesh to 1: set `scale3` to that width on all axes to keep metres.
- Cut faces: for each direction the nearest tangent plane round the body plus 1–5 cm of uneven thickness, never less than the body plus 2 cm.
- Draw the texture with the **same function** as the geometry, so that bright edges fall on the edges of the mesh.
- Bright rim: the same mesh grown by 2–3 cm, drawn from its inside.
- **The back.** The reference shows only the front. Do not mirror it: from the side the seam makes a face. Use two more copies of the front, turned ±130°, each shifted and bent, joined along a crack with `lift.seam`.

## A wide band: `band`

A strip along a path that does **not** face the camera, its section cupped like a gutter. The build makes it from `mesh: path` plus `band: {lean, curl}`: the path is the bend, the texture is straight.

- `lean`: 0 lies on the floor, 90 stands like the rim of a cone, over 90 leans along the wall of a funnel. The outer edge is always lower than the inner one.
- `curl`: total angle of the section. Under 40 it still looks like paper, 50–90 is a sash of wind, 140–170 a round roll of dust.
- Several bands in one circle: **each its own `lean`**, 15–60° apart, or all are thin from one direction.
- UV: u along the path, tail 0, head 1. A cell 3–8 times as long as wide, drawn straight, accepted by `turn.py --form strip`.

## Faults

| Seen | Why | Do |
|---|---|---|
| dark and light swapped after mirroring | negative scale turns the normals | mirror the UV, or export a mirrored mesh |
| a soft shell shows its faces, ice looks like jelly | wrong kind of normals | soft: per vertex, cut: per face |
| a ground mark flickers in stripes | same depth as the floor | lift 1–2 cm, each mark its own height, the widest lowest |
| the inner edge of a bent strip folds | half its width is more than the radius of the bend | `python scripts/curve.py even path.json --width .5` shows where |
| texture broken diagonally where a strip gets thin | two triangles interpolate on their own | mesh of even width, thin drawing; or 4 columns and 3 times the rows |
