# One source, many places

**Kind:** Method.

Read this before the inventory of a second component, and again in step 6, to find what the reference uses more than once and to write `reuse`.

A finished effect is built from few sources and many placements, and the picture shows the placements. For every part ask: **is this a new source, or one we already have, put somewhere else?** Read every copy as new and it is drawn, animated and tuned again, and the copies no longer look like one hand made them. About two thirds of finished effects share a texture between parts (EXP, one game), yet most neighbours are not copies: reuse is found by looking, never assumed.

Contents: [five levels](#five-levels) · [recognise it](#how-to-recognise-it) · [not reuse](#looks-like-reuse-is-not) · [write it down](#write-it-down) · [what it changes later](#what-it-changes-later)

## Five levels

Name the highest level that holds. A level includes the ones below it.

| `level` | The same thing is | Seen as |
|---|---|---|
| `component` | several parts that keep their arrangement | the same burst on three targets, the same flash at both ends of a beam |
| `part` | one emitter or mesh with its material | claws, crossed arcs, two hand blades, rocks around a crater |
| `drawing` | the texture, on another mesh, size, colour or clock | an arc drawn on the ring and on the hit mark |
| `mesh` | the surface, with another texture | one dome for the shield and for the shock wave |
| `noise` | the grain or strand sheet that slides inside | two bands whose holes have the same length and rhythm. Rarely provable from pictures: `confidence: low` |

## How to recognise it

Go through the parts in pairs: inside a family, then across components, then across time.

1. **Take away what a copy may change.** Compare both enlarged, without colour, on the same long axis, scaled to the same length. Then mirror one of them: a mirrored or turned copy is the one most often missed.
2. **Match odd marks, not the outline.** A notch, a hole at the same third, a broken neck, a hook. Two or three odd marks in the same order: same drawing. Only the general outline agrees: same family, another drawing.
3. **Compare at the same age, not in the same picture.** Shift one life against the other by one, two, three pictures. The same shapes in the same order with a constant delay settle it.
4. **Look at the arrangement.** Three or more parts with the same distances and angles in two places are one component.
5. **Along a band, look for the period.** The same knot at equal distances is one tile repeating.
6. **Ask the makers' question.** Things that come in twos and rows (hands, blades, claws, targets, both ends of a beam) are copies until a difference proves otherwise. A single hero shape is new until an odd mark proves otherwise.

A piece under about 12 source pixels has no marks. Do not claim a drawing match for dots, plain glows and smooth ellipses.

## Looks like reuse, is not

| Seen | Why not |
|---|---|
| the same object under two IDs in neighbouring pictures | one object that moved. Repair the track in `vfx-bbox` |
| wisps of one smoke, panes of one shell | one material, several drawings: list them in `shapes` |
| a reflection or light on the ground | follows the source at every moment, no delay, squeezed by the surface |
| body, rim and glow at one place | layers on one shape. The drawing may still be shared |
| a ring in front of and behind the body | one ring seen twice |

## Write it down

```json
"reuse": [
  {"id": "R1", "name": "Torn foam patch", "level": "drawing", "source": "PS1", "confidence": "medium",
   "same": "Both have a narrow neck at one third and a hook at the tip",
   "uses": [
     {"part": "PS1", "ids": ["S03"], "where": "behind the right shoulder"},
     {"part": "PS4", "ids": ["S07"], "where": "under the feet", "change": {"rotate": -90, "scale": 1.4, "mirror": true, "delay": 1, "tint": "whiter"}}
   ]},
  {"id": "R2", "name": "Hit cluster", "level": "component", "source": "HIT1", "confidence": "high",
   "same": "Star, ring and three rays keep their distances and angles",
   "uses": [{"group": "HIT2", "where": "second target", "map": {"H21": "H11", "H22": "H12"}, "change": {"delay": 3, "scale": 0.8}}]}
],
"reuseNote": "Pairs of the same family compared. The bodies of the two rings differ, not reused."
```

- `source`: the clearest and largest one, the one to draw. A part ID, or a group ID for `component`.
- `uses`: **every** place, with where it sits. Several places inside one part are several uses with the same `part` and other `ids`. `map` of a `component` says which part here is which part of the source.
- `change`: only what differs. `rotate` (degrees, clockwise on the picture), `scale`, `stretch`, `mirror`, `delay` (in pictures), `speed`, `tint`, `crop`, `age`.
- `same` names the odd marks. "Look alike" is not an answer.
- `confidence`: high for three odd marks or a constant delay over several pictures, medium for two, low for one.
- Nothing found: `"reuse": []` with a `reuseNote`.

Reuse does not merge parts. They keep their own clock, place and layer, they only stop needing two drawings.

## What it changes later

Motion: same law in its own frame, the force turns with the copy. 3D: same form, size times `scale`, its own axis. Texture: `need: "shared"`. Animation: same technique, its own start, seed and speed. Build: finish the source alone, then place the copies.

Two copies in one glance must differ in at least three of angle, mirror, size, start, speed, crop, tint. Copies that are meant to be equal (both hands, every target, corners of a zone) stay equal.
