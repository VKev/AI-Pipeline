---
name: vfx-motion
description: Analyses the forces of a VFX in 2D, on the pictures or video frames alone. Finds the main force, what it hits and what comes back, where each starts and lands in pixels, when it peaks, and for every part what really moves, the whole card, the texture sliding inside a mesh that stands still, a shape that is uncovered, or separate particles. Measures directions, growth, turn, slide and fall between pictures and checks every declared force against them. Use when the user asks about forces, directions, arrows, impact, recoil, splash, gathering, gravity, whether a part moves or only its texture slides, how to measure motion between pictures, in-betweens or black frames, or as the pipeline step after vfx-parts and before vfx-3d. No metres, no camera, no depth. Simulating the motion in 3D is vfx-3d, how a drawing changes over its life is vfx-animation, building is vfx-creator.
compatibility: Python 3.10+ with Pillow. The sibling vfx-* skill folders must sit next to this one.
---

# VFX Motion: forces on the picture

Answers one question: **what pushes what on this picture, when, and what comes back?**

| | |
|---|---|
| Reads | steps BBox and Part of `INPUT_DIR/.output/vfx-pipeline-visualization.html`, both gates passed. Missing: run `vfx-bbox`, then `vfx-parts` |
| Writes | step Motion of the same page. No other HTML, never the other steps |
| Working file | `SCRATCH/motion.json`, outside `.output` |
| Gate | `python ../vfx-pipeline-visualization/scripts/gate.py motion INPUT_DIR --save`. `vfx-3d` cannot write before it passes |
| Next | `vfx-3d`, which puts the points, forces, bodies and laws written here into space and simulates them |

Paths are relative to this skill. Write names and notes in the user's language: they are shown on the page.

## Rules that always hold

- **Everything stays on the picture.** Pixels, picture numbers from 1, angles with 0 right and 90 up. What only depth can decide goes into `why` and is left to `vfx-3d`.
- **From the whole to the detail:** main force, what it meets, what comes back, then the parts. Never start from sparks.
- **First ask who moves.** Strokes that race along a slash, a ring or a beam are nearly always a texture sliding on a mesh that stands still. The Part step measured this in `carrier`: a `sheet` does not fly.
- **Measured and proposed stay apart.** Keep boxes, IDs and picture order as they are, and never infer a direction from a missing box. When the machine measures something else than you see, look again, then correct the plan or write `against`. A wrong split is repaired in `vfx-parts`, not here.
- **Effects already built in this project are old and may be wrong.** Analyse the pictures at hand, never copy forces or numbers from another effect's page.

## Workflow

Copy the list and tick it off:

- [ ] 1. Camera of the shot measured, plan drafted or recovered
- [ ] 2. Tracks reviewed pair by pair
- [ ] 3. Points, main force, bodies and answers written, first render shown
- [ ] 4. One law per part
- [ ] 5. `check` without BAD, every arrow looked at on its picture
- [ ] 6. Gate passed, reported

### 1. Draft or recover the plan

```sh
python ../vfx-bbox/scripts/steady.py INPUT_DIR                 # did the camera move, unless the BBox notes already say so
python scripts/motion.py init INPUT_DIR SCRATCH/motion.json    # new analysis. Video frames: add --fps 30
python scripts/motion.py plan INPUT_DIR SCRATCH/motion.json    # revision: take the current plan out of the page
```

A camera that shakes or travels looks like a force: write its shift per picture into `shift`, and it is taken out of every measurement.

`init` drafts roles, a burst origin, candidate links and one law per part from the boxes. Its sentences are placeholders marked `NOT REVIEWED`. Nothing with that mark passes the gate: rewrite each one after looking.

### 2. Review the measured tracks

Read [references/review-2d.md](references/review-2d.md) and go through each neighbouring pair at native resolution: origin, roles, links, inserts, drops, poses. For a long sequence start with birth, peak and end of every component.

### 3. Forces, bodies, answers

Read [references/forces-2d.md](references/forces-2d.md): the chain of questions, nine forces and how they show, every key.

1. **Name the points** where something starts or lands: staff tip, target, floor contact. They become the anchors in 3D.
2. **Write the main force first**: from where to where, strongest in which picture. If the picture allows two readings, show both to the user before going on.
3. **List the bodies**: floor, the one who strikes, weapon, the one who is hit, walls, shields, each with what it gives back.
4. **Write the answers**: `react` at the source, `hit` and `spread` at the landing. Then `pull` before, `weight` and `lift` after.

Render now, with rough laws, so that the user can correct the reading early.

### 4. One law per part

- `does`: one to four words in the order they happen. The quad does `move`, `grow`, `turn`. The texture does `scroll`, `sweep`, `erode`, `flash`. Particles `fly`. Attached is `follow`, nothing is `still`. A slash is `["sweep", "scroll", "erode"]`.
- `force`: which force drives it, or `none`.
- `why`: names pictures. "Uncovered from left to right on pictures 12–15, then the outline stands still", not "beam moves".
- `curve`, in words, when the speed changes: fast then braked, held, two beats.

### 5. Check, look, repeat

```sh
python scripts/motion.py check  INPUT_DIR SCRATCH/motion.json    # measures, writes nothing
python scripts/motion.py render INPUT_DIR SCRATCH/motion.json    # the same, and writes the Motion step
```

| BAD on | Means |
|---|---|
| `force`: off by so many degrees | the parts that follow this force go another way. The arrow, the part's `force` or its `does` is wrong |
| `force`: nothing answers | a push lands and nothing comes back, or the source is not thrown back |
| `force`: inward / outward | the marks go in where the plan says out, or the other way round |
| `body`: gives | a body promises an answer that no force carries |
| `law`: the texture slides | the outline stands still and the pattern runs, but the plan says the part moves |
| `law`: one card | the plan lets marks fly that are painted on one card |

`too few boxes to measure a direction` is no error: the direction then rests on your eyes, so look twice.

Open the page at step Motion and step through the pictures with the force arrows on. Do the arrows alone tell the attack? Freeze the picture before the release, the release and the contact.

### 6. Report

Tell the user to reload the page. Report the main force, the bodies and what each gives back, which parts move and which only slide or erode, what was measured and what rests on the eye, and what cannot be known without depth.

## Gotchas

- A long thin shape that gets longer is `sweep`, not `move` and not `grow`: one end stays.
- A box that gets smaller because something covers the shape is not a movement, and the centre of half a ring is not the centre of the ring.
- A crowd whose IDs change on every picture has no measurable flight. Repair the tracks in `vfx-bbox`, or say that it cannot be measured.
- A single picture is enough for a plan. Nothing about its movement is measured then: say so in the report.

## Files

| Read | When |
|---|---|
| [references/review-2d.md](references/review-2d.md) | step 2, and after rendering |
| [references/forces-2d.md](references/forces-2d.md) | step 3, before writing points, forces, bodies, laws |

Every command has `--help`. What it prints goes into this step's record on the page by itself. `scripts/force2d.py` is the measuring module of `motion.py`; run alone it tests itself.
