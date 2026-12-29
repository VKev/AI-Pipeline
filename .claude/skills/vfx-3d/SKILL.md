---
name: vfx-3d
description: Rebuilds a VFX in 3D space from its BBox, Part and Motion steps. Solves the camera, places anchors, forces, solid bodies and lamps in metres, simulates the flight paths, then gives every part one kind of geometry, camera facing quad, axis locked quad, flat mesh that does not face the camera, crossed planes, stretched 3D mesh such as cone, cylinder, dome or band, or solid, with its UV, so that the effect holds from every angle. Light on a floor or body and its reflection become a lamp plus the material of that surface. Use when the user asks where a billboard, mesh, cone, cylinder, crossed planes or 3D model is needed, how to unwrap UVs, for 3D paths, positions in metres, lights or the camera of a reference, when an effect looks flat, shows its cards, sits beside its axis or disappears as the camera turns, or as the pipeline step after vfx-motion and before vfx-texture. Analysis and simulation only. Forces on the 2D picture are vfx-motion, the drawing inside a card is vfx-texture, building is vfx-creator.
compatibility: Python 3.10+ with Pillow, numpy for arc.py, turn.py and views.py. The sibling vfx-* skill folders must sit next to this one.
---

# VFX 3D

Answers three questions, in this order: **where does everything stand and how does it fly? What geometry does each part exist as? How does its UV run?** Every answer has to hold when the camera walks around, not only in the view of the reference.

| | |
|---|---|
| Reads | steps BBox, Part and Motion of `INPUT_DIR/.output/vfx-pipeline-visualization.html`. A step is missing: run its skill first |
| Writes | step 3D of the same page. No other HTML |
| Working file | `SCRATCH/3d.json`, outside `.output` |
| Gate | `python ../vfx-pipeline-visualization/scripts/gate.py d3 INPUT_DIR --save`. Later steps cannot write before it passes |
| Next | `python ../vfx-parts/scripts/screen.py settle INPUT_DIR`, which hangs the screen effects on the forces and anchors found here. Then `vfx-texture` |

Paths are relative to this skill. Write names, reasons and notes in the user's language: they are shown on the page.

## Rules that always hold

- **The number of parts is settled in `vfx-parts`.** Forty sparks that the Part step calls one part are **one** line here: one quad, one mesh with a sliding texture, or one emitter. `carrier` and `copies` say which. Wrong split: repair the Part step.
- **Matching the reference view proves nothing.** Every point on one line of sight looks the same there, and a sphere, a shallow dome and a flat card give one and the same picture. Turn the view before believing a place or a form.
- **Effects already built in this project are old and may be wrong.** Analyse the pictures at hand, never copy forms or numbers from another effect's page and never cite one in `why`. The **Kind** line on top of a reference says how far to trust it: *Knowledge* and *Method* hold for every effect, *Experience* (EXP) comes from one effect or one game and is measured again before use.

## Seven kinds of geometry

Ask: *what stands still when the camera walks around it?*

| `face` | Kind | Choose it when | Forms | Usual UV | Where it breaks |
|---|---|---|---|---|---|
| `cam` | **Camera facing quad** | round or without direction: glow, flash, puff, torn burst | `sprite` `card` `bulge` | one cell over the card, clamp | never, but one large card alone shows that it is a card |
| `axis` | **Axis locked quad**, only its width turns to the eye | a real direction: spark, spike, flame, thin beam, tail | `streak` `spike` `upright` `plume` `strip` `trail` | v from root to tip; strips u along the path | shrinks to a dot along its axis |
| `flat` | **Flat mesh, does not face the camera** | lies in a real plane: ground mark, magic circle, wave, slash | `ring` `disc` `ground` `arc` | polar: u around, v from inside out | a line when seen on edge |
| `cross` | **Crossed planes**, fixed | long, with an outline, seen from around its axis: flame spike, muzzle fire | `cross` `flower` | one cell per plane, root v = 0 | `cross` shows an X along the axis, `flower` has a front plane against that |
| `stretch` | **3D mesh stretched along an axis, shell, bent band** | wraps an axis or a body, its inside or far half is seen: fire cone, cylinder, shield, whirl | `tube` `cone` `wall` `dome` `shell` `helix` `band` `vortex` | wrap: u around (repeat, whole number), v along | open ends show a cut rim |
| `solid` | **Solid** | hides what is behind, has a lit and a dark side: rock, ice | `solid` `prop` | its own unwrap | |
| `none` | no geometry of its own | drawn into another part, light made by a lamp, effect on the frame | `painted` `screen` | | |

## Workflow

Copy the list and tick it off:

- [ ] 1. `3d.json` drafted, or recovered from the page
- [ ] 2. `space` reviewed: camera, anchors, vectors, solids, emitters, lamps. Nothing says `NOT REVIEWED`
- [ ] 3. Every part has a form, `why`, `turn`; what faces the camera has `bake`; every hero has its six `views`
- [ ] 4. Every part has its `uv`, the scroll agrees with the Motion step
- [ ] 5. Every angle where something thins out has a `fill` or a `thin`
- [ ] 6. `check` stops at nothing, every `REVIEW` line looked at on the picture
- [ ] 7. Rendered, turned by hand, gate passed, reported

### 1. Draft

```sh
python scripts/shape.py init INPUT_DIR SCRATCH/3d.json            # new draft. --fresh ignores the simulation already in the page
python scripts/shape.py plan INPUT_DIR SCRATCH/3d.json            # revision: take the current plan out of the page
```

`init` does the mechanical part: picture points become anchors at a provisional depth, arrows become vectors, picture numbers become seconds, flying parts become emitters, words of the Part step become a first form and UV. It has no reasons yet and will not render.

### 2. Space first

Wrong places spoil every form, so settle `space` before touching `parts`. Keys: [references/space.md](references/space.md). Which force makes which curve: [references/physics.md](references/physics.md).

1. **Camera.** Solve it from the floor and one thing of known size (a person is 1.75 m). More than one view of the attack: [references/several-views.md](references/several-views.md).
2. **Anchors.** The draft puts all of them at one depth. Give each its own: on the floor, project it onto the floor; on a person, take the person's depth; on the path of a force, put it on that path. The target of a blow lies on the **surface** of the body, not in its middle.
3. **Vectors.** Motion gave the direction on the picture, add the depth. The evidence is perspective: growing, flattening, being covered. `check` projects each vector back and rejects more than 25° from its arrow.
4. **Solids.** Floor, wall, people as plane, box, capsule, sphere. Whatever a force hits says what comes back.
5. **Emitters.** One for each part that `fly`s, along its vector, filling a cone or a sphere and not a sheet of paper. `like` names the boxes it has to cover.
6. **Lamps.** Every `cast` or `mirror` part of the Part step needs one lamp in `lights`, standing where its **source** stands, and the solid it falls on needs its `material`. One lamp serves all parts with the same source.
7. **Parts that do not fly** need no emitter: size, shift, turn and opacity over time are read from their boxes.

### 3. A form for every part

Open the reference at full size, and its other views when there are any. Read [references/choose-form.md](references/choose-form.md) and go in this order: turn the drawing in your mind (`bake`), choose the kind, climb the four rungs of "round", check the list of common mistakes, set the place. Parameters, weak angles and names in Unity, Niagara and Bevy: [references/geometry.md](references/geometry.md). A mesh: [references/meshes.md](references/meshes.md).

What the Part step marked as light, warp or screen effect is settled first:

| Part step | `form` here |
|---|---|
| `light.kind: glow` | `sprite` or `bulge` at its source, `painted` when the texture of the source or bloom does it |
| `cast` | `screen`: the lamp makes it. A soft pool on a flat floor may be a `ground` card |
| `mirror` | `screen`: the lamp and the gloss of the surface make it. A card is wrong from every other angle |
| `warp.as: object` | a real quad or mesh that bends what is behind it: `sprite` for heat, `dome` or `ring` for a shock front, `tube` round a beam |
| `warp.as: spot`, carrier `screen` | `screen`: nothing stands in the scene |

```json
{"id": "PT12", "form": "ring", "anchor": "MUZ", "offset": [0, 0, 0], "axis": [0.77, 0.12, -0.63],
 "size": [2.1, 0.3], "place": "fixed", "count": 1, "mesh": "flat-ring",
 "uv": {"map": "polar", "u": "0 on the right of the axis, once around", "v": "0 inner edge, 1 outer edge", "wrap": ["repeat", "clamp"], "tile": [4, 1],
        "scroll": {"axis": "v", "way": 1, "once": true}},
 "why": "It surrounds the shot axis, the ellipse on the picture is as flat as the angle of the beam demands.",
 "turn": "From the side of the beam it flattens to a line, as a real ring does.", "fill": ["PT09", "PT14"], "confidence": "high"}
```

Every part needs `why` (evidence on the picture, not the name of the form again), `turn` (what is seen after turning 90° and from above: no sentence means no decision yet), `size` in metres, and `place`: `fixed`, or `particles` when the places come from the simulation. By case:

| Case | Also write |
|---|---|
| kind `cam` or `axis` | `bake`, what is **painted into the cell**. `round` and `axis` may turn. `bend`, `tail`, `view`, `wrap`, `contact` may not: change the form or take the drawing apart |
| `hero` part | `views`: `{"0", "45", "90", "180", "top", "low"}`, one sentence each on what the eye sees there: how many arms, where it is thick, what covers what. `low` is close to the floor. Reads like "thin card" or "comb" anywhere: change the form |
| `hero` with `stages` | `stages`: `{"birth", "peak", "fade"}`, size and outline of the **volume** at each. A ball at the peak and shreds at the end do not fit one mesh |
| `dome` | `proof`: `{"key": "which picture, what is seen"}`, two of `closed`, `far`, `flow`, `inside`, or `angle` alone. Not enough: `card` or `bulge` |
| `card` | `count` 2–3 around one centre |
| two layers in one place | `bias`: metres towards the eye **that is looking**, usually 0.05–0.3, negative is behind. Never `offset` |
| a part that truly stands off its anchor or force axis | `offset` and `aside`: which picture shows it, where the depth comes from |
| `vortex`, or a whirl painted on a `sheet` or `card` | `arms`: exactly the count of the BBox step |
| `ground` | `foot`: `[width, towards the camera, away from it]`. `check` prints the numbers |
| `arc` | `from` and `sweep`, taken from `scripts/arc.py fit` ([references/weapon-swing.md](references/weapon-swing.md)) |
| `band` | `lean` (0 lies on the floor, 90 stands), `curl` (how much its section is cupped) |
| `strip` that wraps an axis | `around`: the radius it wraps, in metres |
| joins two anchors · lies round an axis | `to` · `axis` |
| `painted` | `into`: the part that contains it |
| far more or fewer pieces than the reference shows | `rhythm`: where they are added or left out |
| part in `reuse` | same `form` and `mesh`, `size` times `scale`, its **own** axis |
| the Motion step measured it wrongly | `against`: why |

### 4. UV

Read [references/uv.md](references/uv.md). Three things decide:

- **What runs chooses the unwrap.** Spreads out: `polar`, scroll v. Runs around: `polar`, scroll u. Winds in: `spiral`. Along a beam: `along`. Climbs round a body: `wrap`.
- **Motion says `scroll` or `sweep`**: the mesh stands still and only the texture slides, so `uv.scroll` is required.
- A direction that closes on itself is `repeat` with a whole `tile`. A single pass is `clamp`. Open ends need `ends`.

### 5. Walk around it

`check` computes how much of every part is left from 60 angles, 12 directions × 5 eye heights. Answer each angle where a part thins out, trying in this order:

1. `fill`: IDs of parts that are still full at that angle. The script verifies them.
2. Another form: `cross` to `flower`, a standing `wall` next to a `ring`, `strip` to `band`, a `disc` at the end of a beam.
3. `thin`: the real thing is thin there too, in five words or more. A ground mark seen from the floor **is** a line. Do not add a standing card for it.

A component that opens up at some angle is rejected even when every part has an excuse.

### 6. Check

```sh
python scripts/shape.py check INPUT_DIR SCRATCH/3d.json
```

It runs the simulation, prints OK or BAD per component, vector and solid, and stops on missing or contradicting keys, wrong counts, parts that stand off their axis, were pushed along the view of the reference or burst out of nothing, and light without a lamp or a surface. Each lamp is projected back: its pool and its mirrored image have to fall on their boxes. `REVIEW` lines are questions: look at the picture, then change the plan or keep it and say why in `note`. Do not change a form only to silence a line. Reading the motion lines, and what makes motion good and not only correct: [references/review-motion.md](references/review-motion.md).

### 7. Render, turn, report

```sh
python scripts/shape.py render INPUT_DIR SCRATCH/3d.json
python ../vfx-pipeline-visualization/scripts/pipeline.py shot INPUT_DIR SCRATCH/p.png --step mesh --part PT12 --yaw 90 --pitch -30
```

- Reference view: the wire frames lie on the drawing, particles fly the right way at the right time, lamps (yellow stars) sit in what shines.
- A full turn at three heights: no group flattens into a sheet, rings keep surrounding their axis, ground marks stay on the ground.
- From above and at 90°: the centre of every glow, ring and flash lies **on** the axis.
- UV grid on: squares are square, red grows towards the tip, the pattern runs the way it does in the reference.

Tell the user to reload the page. Report how many parts of each kind, which were close calls and what the alternative is, which angles are thin and what covers them, what needs a mesh of its own, and where depth is only a guess.

## Gotchas

- "3D" does not mean solid. More than 30 % solids is nearly always a mistake.
- A component of nothing but camera facing quads is the same painting from everywhere. It needs one thing that stands still: ring, ground mark, cone, band, debris. The other way round, smoke and fire made only of meshes look like plastic.
- Ten emitters for ten rays that are painted on one card. Read `carrier`.
- Dust, cloud or gas that runs in a circle is nearly always two parts: long rolls as `band` for the wind, a few round `sprite` puffs for the body.
- A form that loses the arms, wisps or gaps that can be counted in the reference is wrong, however full it looks.
- When `vfx-creator` finds another form while testing all angles, repair it here too, not only in the build.

## Files

| Read | When |
|---|---|
| [references/space.md](references/space.md) | step 2, for the keys of `space` |
| [references/physics.md](references/physics.md) | step 2, before writing vectors, solids and emitters |
| [references/several-views.md](references/several-views.md) | the reference shows the attack from more than one camera |
| [references/weapon-swing.md](references/weapon-swing.md) | a sword or another held weapon is swung |
| [references/whirl.md](references/whirl.md) | a tornado, spout or funnel, or a mouth, dome, shield, portal that turns in layers |
| [references/small-strokes.md](references/small-strokes.md) | writing `small`: the clock of each stroke and mass family |
| [references/curves.md](references/curves.md) | a path through given points, a throw that must land, a curve as numbers |
| [references/choose-form.md](references/choose-form.md) | step 3, for every part |
| [references/geometry.md](references/geometry.md) | step 3 and 5: parameters and weak angles of a form, names in an engine |
| [references/meshes.md](references/meshes.md) | the form is a mesh |
| [references/uv.md](references/uv.md) | step 4 |
| [references/review-motion.md](references/review-motion.md) | step 6 and 7 |
| [references/experience/electric.md](references/experience/electric.md) | glowing core wrapped in electricity, torn burst, forked bolts |
| [references/experience/water.md](references/experience/water.md) | water, foam |

| Script | Use |
|---|---|
| `scripts/shape.py` | `init`, `plan`, `check`, `render`; `space` exports the simulation alone |
| `scripts/views.py` | cameras from several views, floor laid flat, depth of loose pieces |
| `scripts/arc.py` | arc of a swing: plane, centre, radius, mesh |
| `scripts/curve.py` | path through points, throw at a target, curves as keys |
| `scripts/turn.py` | measures and turns a texture: which drawing survives facing the camera |

Every script here has `--help`, and what it prints goes into this step's record on the page by itself. The other files in `scripts/` are modules of `shape.py`.
