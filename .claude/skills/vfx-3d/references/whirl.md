# A standing whirl: tornado, water spout, spinning funnel

**Kind:** Knowledge in the first part, Method (keys) in the second. The factors in the layer table, the squeeze to 0.55 and the numbers in the example are Experience from one tornado: keep the order, tune the numbers.

Read this when a body of air, water or fire turns in place, and also when a mouth, dome, shield, beam or portal has to turn in layers. The first part says how a whirl behaves, the second part gives the keys of `space.winds`, `layers` and law `cyclone`.

## How it behaves: one wind, and it breaks along its own tangent

1. **Find the turn once.** Look at the strokes in front of the body: do they climb to the left or to the right? That gives one direction for the whole effect. Pictures often mirror the left and right bands for symmetry. Copied, half of the wind blows against the other half. Remake those and say so.
2. **Three forces keep it alive**, besides the turning: air is pulled in along the floor (`pull` at the foot), it climbs in the core (`lift`), and it leaves over the rim. Without the pull it is a spinning cone, not a tornado.
3. **It grows from the foot up**, slow and narrow first. Then hold the full whirl as long as was asked, counted from the second it reaches full size. During the hold the speed creeps up a little, and bands, dust and lightning keep separate clocks.
4. **It tightens before it bursts.** Half a second in which the radius drops to about 0.55 and the speed nearly doubles, then two or three quiet frames. Without it the blast comes from nowhere.
5. **The blast does not start from rest.** Each piece keeps part of its tangent speed and gets the push on top, so from above the burst is a pinwheel, not a star. The floor below answers with a ring of dust.
6. **The body turns in layers, not in one piece.** This is what makes a whirl look alive. One wall at one speed is a painted cone on a lathe, however good the texture. Air in a real whirl shears: the heavy middle lags, the light outside runs. Give the wind three to five `layers`, all turning the same way:

   | Layer | Share of the wind | Look | Climb |
   |---|---|---|---|
   | base, innermost | 0.5–0.6 | dark, wide masses, no gaps, carries the outline | slow |
   | big strands | 0.75–0.9 | mid tone, wide, gaps between them so that the base shows | a little faster |
   | bright strands | 1.0–1.15 | saturated or light, half as wide, few | faster |
   | hairlines, outermost | 1.35–1.6 | near white, a tenth as wide, the fewest | fastest |

   Neighbours differ by a factor of 1.2 to 1.6. Below that nobody sees them slide, above 2.2 they read as two objects. Fast is thin, bright and outside; slow is wide, dark and inside. Swap one of these and the depth turns inside out.
   - **Count against the frame rate.** A layer of `n` strands may turn at most a third of `360 / n` degrees per frame. At half it seems to run backwards, like a wagon wheel. Fast layers therefore have few strands.
   - **They do not start or end together.** The base is there first, hairlines come last. At the release the hairlines tear first, the base holds a few frames longer.
   - **Rest for the eye.** Leave wide dark stretches where nothing bright passes for a moment. If every part of the body is busy at every moment, no strand can be followed and the depth is gone.
   - The mouth, a dome, a shield, a beam and a portal follow the same rule with two or three layers.
   - Loose bands and dust outside the body are pieces with their own flight. They are not layers.
7. **The air goes on turning.** A second, wider and slower `wind` in the same direction carries what is left while it thins out. Dust climbs, stones land and lie still, cracks go last.

## Keys: `space.winds` and law `cyclone`

A tornado is one wind that carries everything, not a set of rings. Write the wind once in `space.winds`, and let bands, dust, stones and lightning ride it. They then speed up, tighten and break together, and none can turn against its neighbour.

```json
"winds": [{"id": "LOC", "at": "CHAN", "height": 2.95, "slow": 0.6, "tilt": [16, [0, 0, 1]], "sway": 0.12, "release": 4.0,
  "profile": [[0, 0.06], [0.27, 0.36], [0.53, 0.65], [0.78, 1.22], [1, 1.92], [1.12, 2.25]],
  "keys": [[0, 0.42, 0.05, 60], [1.0, 1, 1, 450], [3.4, 1, 1, 560], [3.92, 0.55, 1.12, 900], [4.05, 0.54, 1.12, 920]], "why": "Bán kính đo theo mép thân."}]
```

- `profile`: `[height fraction, wall radius in metres]`, measured on the picture. Above 1 is the rim that hangs over.
- `keys`: `[second, radius scale, height scale, degrees per second at one metre]`. The picture has scale 1. Positive turns counter clockwise from above, and the sign may not change.
- `slow`: the inside turns faster, speed falls with radius to this power. `tilt` leans the mouth, `sway` is the S bend of the axis in metres, `release` is the second at which the whirl breaks.

- `layers`: the body from the inside out, `[{"id": "nen", "name": "Nền chàm", "share": 0.55, "climb": 0.2, "lift": 0, "strands": 8, "width": 0.17, "start": 0, "rip": 4.22, "why": "…"}, …]`. `share` is the part of the wind speed, `lift` the distance off the wall as a share of the radius, `strands` how many are seen round the axis, `width` metres of one strand, `start` and `rip` the seconds at which it appears and tears. An emitter with `"layer": "nen"` takes speed, climb, distance, number of arms and size from it. The checker reports layers that turn as one plate, layers that seem to run backwards at 60 frames per second, wide strands that outrun thin ones, and layers that no emitter shows. The page lists them under "Tầng lọn trong thân xoáy". The build reads `share` as `shell.flow`.

| Key of a `cyclone` emitter | Meaning |
|---|---|
| `wind`, `f`, `climb`, `top` | which wind, `[lowest, highest]` height fraction of birth, fractions climbed per second, where the climb ends |
| `off`, `from` | metres outside the wall. With `from` the piece is born that much further out and swept in |
| `arms`, `pitch`, `loose`, `bundle` | arms counted in the picture, degrees an arm winds from foot to top, scatter around the arm, and 0–1 how far the pieces of one arm share height and distance so that it reads as one band |
| `dish` | `[[place, height fraction, radius], ...]`, a second surface in the same wind, such as the inside of the mouth seen from above. `f` and `climb` then run along it |
| `grip` | share of the wind speed it takes on. Dust near 1, stones 0.3. A range keeps a crowd from turning like a plate |
| `release` | what happens when the whirl breaks: `keep` of its own tangent speed, `out` and `up` in m/s, `from` an anchor or the axis when left out, `drag`, `gravity`, `floor`, `turn`, `life`. Without it the piece is gone within 0.08 s |

Law `bolt` with a `wind` strikes over the wall: `span` is its height fraction, `wrap` its degrees round the axis. In `fly`, kind `swirl` carries a measured piece: `wind`, `born`, `grip`, `depth` (metres it may sit in front of or behind the axis plane), `bob`, `sweep`, `squeeze`, `release`.

Upper pieces of a tall whirl should not be thrown `from` its waist: they leave the top of the frame. Leave `from` out and they go sideways. The checker reports BAD when a dense whirl leaves more than 175° open seen from the top.
