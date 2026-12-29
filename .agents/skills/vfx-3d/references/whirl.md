# A standing whirl, and bodies that turn in layers

**Kind:** Knowledge in the first part, Method (keys) in the second. The factors of the layer table, the squeeze to 0.55 and the numbers of the example are Experience (EXP) from one tornado: keep the order, tune the numbers.

Read this when a body of air, water or fire turns in place, and when a mouth, dome, shield, beam or portal has to turn in layers.

## How it behaves

1. **One direction for all.** Do the strokes in front of the body climb to the left or to the right? Pictures often mirror the left and right bands for symmetry. Copied, half of the wind blows against the other half: remake those and say so.
2. **Three forces keep it alive** besides the turning: air is pulled in along the floor (`pull` at the foot), climbs in the core (`lift`), leaves over the rim. Without the pull it is a spinning cone.
3. **It grows from the foot up**, slow and narrow first. Hold the full whirl as long as was asked, counted from full size. Meanwhile the speed creeps up, and bands, dust and lightning keep separate clocks.
4. **It tightens before it bursts**: half a second in which the radius drops to about 0.55 and the speed nearly doubles, then two or three quiet frames.
5. **The blast does not start from rest.** Each piece keeps part of its tangent speed: from above a pinwheel, not a star. The floor answers with a ring of dust.
6. **The body turns in layers.** One wall at one speed is a painted cone on a lathe, however good the texture. Three to five `layers`, all the same way:

   | Layer | Share of the wind | Look | Climb |
   |---|---|---|---|
   | base, innermost | 0.5–0.6 | dark, wide masses, no gaps, carries the outline | slow |
   | big strands | 0.75–0.9 | mid tone, wide, gaps so that the base shows | a little faster |
   | bright strands | 1.0–1.15 | saturated or light, half as wide, few | faster |
   | hairlines, outermost | 1.35–1.6 | near white, a tenth as wide, the fewest | fastest |

   - Neighbours differ by a factor of 1.2 to 1.6. Below that nobody sees them slide, above 2.2 they are two objects. Fast is thin, bright, outside; slow is wide, dark, inside.
   - **Count against the frame rate.** A layer of `n` strands turns at most a third of `360 / n` degrees per frame, or it seems to run backwards. Fast layers have few strands.
   - The base is there first, hairlines come last. At the release the hairlines tear first, the base holds a few frames longer.
   - Leave wide dark stretches where nothing bright passes for a moment, or no strand can be followed.
   - A mouth, dome, shield, beam or portal follows the same rule with two or three layers. Loose bands and dust outside are pieces with their own flight, not layers.
7. **The air goes on turning.** A second, wider and slower `wind` in the same direction carries what is left. Dust climbs, stones lie still, cracks go last.

## Keys: `space.winds` and law `cyclone`

Write the wind once and let bands, dust, stones and lightning ride it. They then speed up, tighten and break together.

```json
"winds": [{"id": "TOR", "at": "FOOT", "height": 2.95, "slow": 0.6, "tilt": [16, [0, 0, 1]], "sway": 0.12, "release": 4.0,
  "profile": [[0, 0.06], [0.27, 0.36], [0.53, 0.65], [0.78, 1.22], [1, 1.92], [1.12, 2.25]],
  "keys": [[0, 0.42, 0.05, 60], [1.0, 1, 1, 450], [3.4, 1, 1, 560], [3.92, 0.55, 1.12, 900], [4.05, 0.54, 1.12, 920]],
  "layers": [{"id": "base", "name": "Dark base", "share": 0.55, "climb": 0.2, "lift": 0, "strands": 8, "width": 0.17, "start": 0, "rip": 4.22, "why": "Carries the outline."}],
  "why": "Radius measured along the edge of the body."}]
```

| Key of a wind | Meaning |
|---|---|
| `profile` | `[height fraction, wall radius in metres]`, measured on the picture. Above 1 is the rim that hangs over |
| `keys` | `[second, radius scale, height scale, degrees per second at one metre]`. The picture has scale 1. Positive turns counter clockwise from above, the sign may not change |
| `slow` | speed falls with radius to this power |
| `tilt`, `sway` | how the mouth leans, S bend of the axis in metres |
| `release` | second at which the whirl breaks |
| `layers` | from the inside out. `share` of the wind speed, `climb`, `lift` off the wall as a share of the radius, `strands` round the axis, `width` of one strand in metres, `start` and `rip` in seconds |

An emitter with `"layer": "base"` takes speed, climb, distance, arms and size from that layer. The checker reports layers that turn as one plate, seem to run backwards at 60 frames per second, wide strands that outrun thin ones, and layers no emitter shows.

| Key of a `cyclone` emitter | Meaning |
|---|---|
| `wind`, `f`, `climb`, `top` | which wind, `[lowest, highest]` height fraction of birth, fractions climbed per second, where the climb ends |
| `off`, `from` | metres outside the wall. With `from` the piece is born that much further out and swept in |
| `arms`, `pitch`, `loose`, `bundle` | arms counted in the picture, degrees an arm winds from foot to top, scatter around it, 0–1 how far its pieces share height and distance |
| `dish` | `[[place, height fraction, radius], …]`, a second surface in the same wind, such as the inside of the mouth. `f` and `climb` then run along it |
| `grip` | share of the wind speed it takes on. Dust near 1, stones 0.3. A range keeps a crowd from turning like a plate |
| `release` | when the whirl breaks: `keep` of its tangent speed, `out` and `up` in m/s, `from` an anchor or, left out, the axis, `drag`, `gravity`, `floor`, `turn`, `life`. Without it the piece is gone within 0.08 s |

Law `bolt` with a `wind` strikes over the wall: `span` is its height fraction, `wrap` its degrees round the axis. In `fly`, kind `swirl` carries a measured piece: `wind`, `born`, `grip`, `depth` (metres in front of or behind the axis plane), `bob`, `sweep`, `squeeze`, `release`.

Upper pieces of a tall whirl are not thrown `from` its waist, or they leave the top of the frame. BAD also when a dense whirl leaves more than 175° open seen from the top.
