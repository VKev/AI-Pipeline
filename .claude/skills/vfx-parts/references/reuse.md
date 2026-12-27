# One component, many places

**Kind:** Method. The counts under "How common it is" are Experience from the library of one game.

Read this before drafting the inventory of a second component, and again once the parts stand, to find what the reference uses more than once and to write `reuse`.

A finished effect is built from few sources and many placements. The picture shows the placements. Read it as a list of new things and every copy is drawn, animated and tuned again, and the copies no longer look like one hand made them. So for every part ask: **is this a new source, or a source we already have, put somewhere else?**

Mục: [How common it is](#how-common-it-is) · [Five levels](#five-levels) · [How to recognise it](#how-to-recognise-it) · [Looks like reuse, is not](#looks-like-reuse-is-not) · [Write it down](#write-it-down) · [What it changes later](#what-it-changes-later)

## How common it is

**Experience.** Measured on 334 finished effects with two or more live parts:

| Inside one effect | |
|---|---|
| have parts that share the main texture | 63% |
| have parts that share the whole material | 60% |
| pairs that share a texture: same material | 78% |
| … same mesh or renderer | 79% |
| … start more than one frame apart | 28% |
| … life differs 1.5 times or more | 28% |
| … count differs 1.5 times or more | 22% |
| … other blend | 6% |

Across effects: 424 main textures, 239 of them in at least two effects, 97 in five or more. 44 textures cover half of all uses. Noise and masks are shared far more than drawings: one mask sits in 285 of 367 effects, one noise in 165.

So a copy usually keeps its material and mesh. What changes is place, angle, size, start, life and colour. The other way round, six parts still hold about five different drawings: most neighbours are **not** copies. Reuse is found by looking, never assumed.

## Five levels

Name the highest level that holds. A level includes the ones below it.

| `level` | The same thing is | Seen as | Built as |
|---|---|---|---|
| `component` | several parts that keep their arrangement | the same burst on three targets, the same flash at both ends of a beam, two blades each with body, rim, strands and foam | one prefab, placed again with its own start |
| `part` | one emitter or mesh with its material | claws, crossed arcs, two hand blades, rocks around a crater | one layer with several placed copies |
| `drawing` | the texture, on another mesh, size, colour or clock | an arc drawn on the ring and on the hit mark, a wisp that is smoke in one place and dust in another | one texture, two layers |
| `mesh` | the solid or surface, with another texture | one dome for the shield and for the shock wave | one mesh, two materials |
| `noise` | the grain, mask or strand sheet that slides inside | two bands whose holes have the same length and rhythm | one tiling sheet, other tiling, speed, offset |

`noise` can rarely be proven from pictures. Write it as `confidence: low`, as a proposal for the build.

## How to recognise it

Go through the parts in pairs, first inside a stroke or mass family, then across components, then across time.

1. **Take away what a copy may change.** Enlarge both four times and compare them in your mind, or side by side on one sheet, without colour, turned to the same long axis, scaled to the same length. Then mirror one of them, along each axis. A copy that was mirrored or turned is the one most often missed.
2. **Match odd marks, not the outline.** Two leaves always look alike. Look for what nobody draws twice by accident: a notch, a hole at the same third, a broken neck, a hook, two spurs of the same length, the place where the crisp edge gets lost. **Two or three odd marks in the same order: same drawing.** Only the general outline agrees: same family, another drawing.
3. **Compare at the same age, not in the same picture.** Two bursts of one flipbook that start 0.08 s apart never look alike in one frame. Shift one life against the other by one, two, three pictures and compare again. The same shapes in the same order with a constant delay settle it.
4. **Look at the arrangement.** Three or more parts that keep the same distances and angles to one another in two places are one component, even when each single part is too small to judge.
5. **Along a band, look for the period.** Straighten it. The same knot, hole or bright patch at equal distances is one tile repeating. Two bands with the same period and the same sequence share the strip.
6. **Follow the crop.** A copy can be hidden in part: behind the body, faded at one end, cut by a sweep. Compare only what both show.
7. **Ask the makers' question.** Would anybody draw this again? Things that come in twos and rows (hands, feet, blades, claws, targets, combo hits, both ends of a beam, corners of a zone) are copies until a difference proves otherwise. A single hero shape is new until an odd mark proves otherwise.

Too small to tell: a piece under about 12 pixels of the original video has no marks. Do not claim a drawing match for dots, plain glows and smooth ellipses. They may still share an emitter, that is `merge`, not reuse.

## Looks like reuse, is not

| Seen | Why not |
|---|---|
| the same object under two IDs in neighbouring pictures | one object that moved. Repair the track in `vfx-bbox` |
| wisps of one smoke, panes of one shell | same material, several drawings. List them in `shapes` |
| a reflection or a light on the ground | follows the source at every moment, no delay, squeezed by the surface |
| body, rim and glow at one place | layers on one shape. Split reason `layer`. The drawing may still be shared |
| perspective copies of a ring | one ring seen twice, for example in front of and behind the body |

## Write it down

```json
"reuse": [
  {"id": "R1", "name": "Mảng bọt xé", "level": "drawing", "source": "PS1", "confidence": "medium",
   "same": "Hai mảng cùng có cổ hẹp ở 1/3 và một móc quặp ở ngọn",
   "uses": [
     {"part": "PS1", "ids": ["S03"], "where": "sau vai phải"},
     {"part": "PS4", "ids": ["S07"], "where": "dưới chân", "change": {"rotate": -90, "scale": 1.4, "mirror": true, "delay": 1, "tint": "trắng hơn"}}
   ]},
  {"id": "R2", "name": "Cụm trúng đòn", "level": "component", "source": "HIT1", "confidence": "high",
   "same": "Sao, vòng, ba tia giữ nguyên khoảng cách và góc",
   "uses": [{"group": "HIT2", "where": "mục tiêu thứ hai", "map": {"H21": "H11", "H22": "H12"}, "change": {"delay": 3, "scale": 0.8}}]}
],
"reuseNote": "Đã so các cặp cùng họ. Thân hai vòng khác hình, không dùng lại."
```

- `source` is the clearest and largest one, the one to draw. A part ID, or a group ID for `component`.
- `uses` lists **every** place, with where it sits. Several places inside one part are several uses with the same `part` and other `ids`.
- `change` holds only what differs: `rotate` (degrees, clockwise on the picture), `scale`, `stretch`, `mirror`, `delay` (in pictures), `speed`, `tint`, `crop`, `age`. An empty change means an exact copy at another place.
- `map` of a `component` says which part here is which part of the source.
- `same` names the odd marks. "Look alike" is not an answer.
- `confidence`: high for three odd marks or a constant delay over several pictures, medium for two, low for one or for `noise`.
- Nothing found is a result too: `"reuse": []` with `reuseNote` that says which pairs were compared.

Reuse does not merge parts. PS1 and PS4 above keep their own clock, place and layer. They only stop needing two drawings.

## What it changes later

| Step | A use of an existing source |
|---|---|
| Motion | same law of flight in its own frame: turn the force with the copy, do not aim both the same way in the world |
| 3D | same form, size times `scale`, its own axis. Two arcs of one drawing can lie on two planes |
| Texture | `need: "shared"`, `share` the source. `same` comes from here |
| Animation | same technique and noise, its own start, seed and speed. Never two copies in step |
| Build | draw and polish the source alone until it is right, then place the copies. A fix on the source reaches every place |

**Make copies hard to see.** Two copies in one glance must differ in at least three of: angle, mirror, size, start, speed, crop, tint. Where the reference itself shows the bare copy, a flat stamp repeated in a row, keep the drawing, change the placement and note it. Copies that are meant to be equal (both hands, every target, corners of a zone) stay equal.
