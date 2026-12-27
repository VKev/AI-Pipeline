---
name: vfx-motion
description: Designs, reviews and revises how a VFX moves in 3D. Finds the force vectors first, then the hard things they hit and the reactions that come back, then path, curve and timing per component, shown in a 3D scene that can be orbited and checked by a script. Use when the user asks about motion, motion 3D, hướng bay, quỹ đạo, hướng lực, vector lực, mũi tên, trường lực, vật cứng, va chạm, phản lực, impact, dội lại, giật, tụ lực, vật lý, lọn xoáy nhanh chậm, curve, kiểm tra chuyển động, bù frame, in-betweens, frame đen, held beams, inconsistent particles, says motion chưa đẹp, sai lực or bị phẳng khi xoay camera, or as the pipeline step after vfx-bbox and before vfx-parts. Keeps the look of the reference and remakes motion that is flat or wrong. Not for how the drawing on one particle changes shape (vfx-animation) and not for building the effect (vfx-creator).
compatibility: Python 3.10+ with Pillow and numpy. The sibling vfx-* skill folders must sit next to this one.
---

# VFX Motion

Answers one question: **what force moves each component, what does it hit, and what comes back?**

| | |
|---|---|
| Reads | step BBox of `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Missing: run `vfx-bbox` first |
| Writes | step Motion of the same page, nothing else. Make no other HTML, never touch the other steps |
| Plan file | `SCRATCH/review.json`, outside `.output` |
| Next | `vfx-parts`. The component IDs written here become its groups, keep them stable |

Write names and notes in the user's language. The UI is Vietnamese. Script paths are relative to this skill.

## Rules that always hold

- **The picture is the authority on how the effect looks, not on how it moves.** A 2D image has no depth, and it may be flat, badly drawn or simply wrong. Keep its shapes and colours, change direction, path and timing wherever that makes better 3D motion, and say what was changed.
- **Work from the whole to the detail:** overall force vector, then what it hits, then what comes back, then the force on each component, then the particles. Never start from particles.
- **Measured and proposed stay apart.** Keep observed boxes, notes, IDs and frame order intact. Never infer a measured vector from a missing box. A proposed trajectory is a hypothesis.

## Knowledge, method, experience

The line **Kind** at the top of every reference says which one it is:

| Kind | What it is | How to use it |
|---|---|---|
| **Knowledge** | true for VFX in general | always follow it |
| **Method** | a procedure, technique, tool or file format that works for many effects | follow it when its "read this when" fits |
| **Experience** | learnt from one finished effect, or counted in the library of one game. Inside a general file it is marked *(EXP: source)* | a starting point when the effect at hand has the **same material or type**. Measure again on the reference before settling |

Where experience disagrees with the user or with a measurement on the reference, drop the experience. If none fits the material, work from knowledge and method, do not borrow numbers from another material. Water, foam or another thrown liquid: [references/experience/water.md](references/experience/water.md).

## Workflow

Copy this checklist and tick it off:

- [ ] 1. Camera of the shot measured, or of every view when there are several, plan drafted or recovered
- [ ] 2. Measured tracks reviewed pair by pair
- [ ] 3. Camera and anchors set
- [ ] 4. Main force, hard things and reactions written, first render shown to the user
- [ ] 5. Three to seven components, each `ref` or `remake` with a reason
- [ ] 6. Chain of events, laws and curves
- [ ] 7. An own clock for every small stroke and mass
- [ ] 8. Choreographed until it is beautiful, not only correct
- [ ] 9. Every BAD line fixed, every component seen from all sides
- [ ] 10. Reported

### 1. Draft or recover the plan

For a video or a frame sequence measure the camera first, unless the BBox notes already state it. Subtract a moving camera before measuring any path, and record it as a force of the shot.

```sh
python ../vfx-bbox/scripts/steady.py INPUT_DIR
python scripts/motion.py init INPUT_DIR SCRATCH/review.json    # new analysis: draft
python scripts/motion.py plan INPUT_DIR SCRATCH/review.json    # revision: take the current plan out of the page
```

**The same attack is shown from several cameras:** read [references/several-views.md](references/several-views.md) now. `scripts/views.py` puts the clips on one clock and solves every camera, so that anchors, ring axes and leans are measured instead of guessed, and the finished build can be compared from every view.

`init` estimates a burst origin, roles, suspicious placements, candidate links and insertion counts. The default step target is 32 source pixels, `--step` changes it. It also drafts a `space` section with guessed numbers marked CHƯA SOÁT: replace all of them.

For a revision compare the IDs, source names and order of the plan with the current bbox, and keep the reviewed timing and overrides that still apply.

### 2. Review the measured tracks

Read [references/review-2d.md](references/review-2d.md) and go through each adjacent pair of pictures at native resolution: origin, roles, links, inserts, drops, poses. Uncertain matches stay marked as uncertain.

### 3. Camera and anchors

Write `space` with `"clock": "seconds"`. Keys: [references/space.md](references/space.md).

Several views solved: take camera, anchors and ring axes from `views.json`. Otherwise: horizon, a figure of known height, one anchor per attachment point. Every component hangs on its anchor, so a wrong anchor depth makes the whole component drift when the view turns.

Two cases have their own way of placing anchors and writing the force. Read the file **before** the anchors are fixed:

| Case | Read | Why |
|---|---|---|
| A swung weapon | [references/weapon-swing.md](references/weapon-swing.md) | the tip path is one flat circle (`scripts/arc.py`). Depth guessed point by point makes the band kink when the view turns |
| A tornado or any standing whirl | [references/whirl.md](references/whirl.md) | one wind in `space.winds` carries everything, and the body turns in `layers`: same direction, slow wide dark strands inside, fast thin bright ones outside. One speed for the whole wall is a painted cone |

### 4. Forces, hard things, reactions

Read [references/physics.md](references/physics.md) sections 1 to 3 before writing.

1. **Main force field.** Before any component, find the main vector on the picture: from where, to where, how strong, peaking when. Write it first in `vectors` with `main: 1` and a `why`. If the picture allows two readings of the main direction, show both to the user before building. `field` gives the reach of a force when it matters who is inside it.
2. **Hard things.** List in `solids` everything a thrown stone would bounce off or stop in: the floor, the body that is hit, the caster, the weapon that fires, walls, shields. Say what each is made of, how it is held and what it gives back. Light, smoke, fire, magic circles and the beam itself are never solids.
3. **Reactions.** Follow the main vector to the first solid. At its start the thing that fires is pushed back (`react`). At its end matter splashes off the surface (`hit`), runs along it (`spread`), bounces, and the body is knocked. Tie each to its solid with `on`, so that direction and contact point come from the surface. Then add what feeds the main force, weight and lift.

**Render now** (command in step 9), even with rough emitters, so that the user can reload and correct the reading of the force early.

### 5. Components, and how far to trust the picture

From here to step 8, do one component at a time and look at it from 0°, 45°, 90°, 180° and the top before starting the next.

1. Three to seven big components, named by what they do: gathering at the staff, recoil, beam, impact on the enemy. Each one lists the vectors that move it in `force`. Assign every track.
2. For each component ask whether the drawn motion goes against its force, is flat, contradicts its meaning, falls apart from another side, has too little evidence, or is dull. Questions and an example: [references/judge-picture.md](references/judge-picture.md).
3. Choose `ref` or `remake` and write `why`. A `remake` also writes `keep`: what the eye can count or trace in the picture (arms of a swirl, wisps, panes, points) keeps its number, direction of turn and proportion. Depth is added to that structure, it does not replace it.

### 6. Events, laws, curves

1. **Write the chain of events.** One line per event with a place and a second: pull, quiet beat, release, recoil, travel, impact, sustain, peak, linger, stop, settle. Every push has something pushing back. Put them in `forces`.
2. **Read laws and curves off the forces**, with [references/physics.md](references/physics.md) sections 4 to 9:
   - A pull accelerates into its sink. A release kicks backwards on the same frame.
   - An impact starts on the frame the front arrives, and the strongest one lands while its beam is still on.
   - Stones fall at 9.8 m/s². Nothing circles a character unless a force holds it there.
   - Loose pieces around an anchor (sparks, motes, chips) fill a sphere or cone, never one plane facing the camera.
   - A shape with structure keeps it: a spiral becomes a funnel with the same arms (law `vortex`), a ring stays a ring, a plate stays on the floor.
   - Cold vapour sinks and creeps (`seep`), hot smoke climbs (`rise`).
   - A beam runs on the line between two anchors, and its rings face that line.
3. For a path through given points, a stone that must land on a spot, a curve written as keys, drift without clumps or following without lag, read [references/curves.md](references/curves.md) and use `scripts/curve.py`.

### 7. A clock for every small stroke

`small` in `space` holds one entry per stroke family of the BBox step, masses too. A bolt appears whole within one or two frames and is redrawn elsewhere. A soft ray swells and overlaps the next one. A thorn stabs out and pulls back to its root. A spindle leaves at full speed and is braked. Give them one shared motion and they read as one flat texture. A wisp needs `change`, its outlines from birth to death, and `vary`, how it differs from its neighbour.

Read [references/small-strokes.md](references/small-strokes.md) for the limits per kind.

### 8. Choreograph

Read [references/choreography.md](references/choreography.md) and answer its six questions.

- Lead, overlap and follow-through between components.
- A body that keeps turning or flowing has layers at different speeds, and at each beat one place is busy while the rest is calm.
- Particles of one component differ in tilt, curl, reach and life. Smoke, dust and splash are born in `gusts`, not in an even stream.

Then look at the component from 0°, 45°, 90°, 180° and the top. Next component: back to step 5.

### 9. Render, check, fix, repeat

```sh
python scripts/motion.py render INPUT_DIR SCRATCH/review.json
python scripts/motion.py space  INPUT_DIR SCRATCH/space.json   # 3D motion alone, for the build
```

`render` replaces only the Motion step. On the page the upper pane shows what was measured on the picture, the lower pane shows the motion in metres and can be turned. Later steps that were made from the old motion are marked as older, not deleted. The original image bytes are kept, optional `--quality` 1..100 selects WebP.

1. **Read every line it prints**, with [references/checks.md](references/checks.md), and repeat until no BAD is left:

   | BAD on | Means |
   |---|---|
   | `vector` | the particles do not go where the force pushes |
   | `solid` | a force lands and nothing answers, the source is not pushed back, or pieces fly through the body |
   | `force` | the event is late, weak, reversed or missing |
   | `small` | a stroke family has no motion of its own |
   | a component | it collapses into a sheet, slides off its anchor or loses its meaning from another side |

   `đều như máy` means births, lives, speeds or sizes of a crowd are too alike: fix the ranges, do not explain it away.
2. **Look at the 3D pane.** Turn every component through 45°, 90°, 135° and 180° and look from the top. Where the reference has another view, turn to that view and compare with its picture instead of imagining it. At the camera of the picture, `ref` components must cover their boxes, and `remake` components must still read as the same effect.
3. **Look at the arrows** over each picture ("Vector lực", "Vật cứng") and ask whether they tell the attack on their own. "Bảng Motion" opens the full tables with arrows on every picture. Then freeze the contact frame, the two frames before the release and the frame after it, and look for the direction of the force yourself.
4. **Check births, deaths and opacity every 1/60 s**, since a jump between two black frames shows as a flicker in the game.
5. **Check the 2D pane** with the list at the end of [references/review-2d.md](references/review-2d.md).

### 10. Report

Tell the user to reload the page. Report the main force, the solids and what each gives back, measured problems, actual fixes, source versus inserted frame counts, which components were remade and why, assumed camera or depth values, and remaining ambiguity. Do not imply that an inserted frame or a match was observed.

## Gotchas

- Fix the emitter, not the threshold. A green table does not prove that the motion is beautiful: play it at full speed and at quarter speed.
- A single picture is enough for a plan: `preroll` builds up to it, `tail` ends it, `inserts` stays `[]`. Nothing about its movement is measured then, so say that in the report.
- With one view every depth is a guess. When the reference has a second view, an anchor that was not checked against it is a mistake waiting for the last step.
- A moving camera that nobody noticed is read as "the ring grows" or "the spark drifts".
- `poses` and `path` count in pictures from 0, everything else in `space` counts in seconds.
- A component that drifts when the view turns, a ring off its axis, or a measured piece that crosses a solid usually has a wrong anchor depth. Check the anchor before touching the emitter.

## Scripts

| Script | Use |
|---|---|
| `scripts/motion.py` | `init`, `plan`, `render`, `space`: the plan and the Motion step |
| `scripts/views.py` | `sync`, `sheet`, `solve`, `check`, `flat`, `depth`: one attack filmed from several cameras, and how far away each loose piece really is |
| `scripts/arc.py` | `fit`, `mesh`, `check`: one flat circle for a weapon swing |
| `scripts/curve.py` | `even`, `throw`, `ease`: path through points, throw at a target, curve as keys |

`cyclone.py`, `forces.py`, `small.py`, `solids.py`, `space.py` and `vectors.py` are modules of `motion.py`, not commands. Every command has `--help`.
