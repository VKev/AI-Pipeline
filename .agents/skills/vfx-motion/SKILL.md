---
name: vfx-motion
description: Analyses the forces of a VFX in 2D, on the pictures or video frames alone. Finds the main force, what it hits and what comes back, where each starts and lands in pixels, when it peaks, and for every part what really moves, the whole card, the texture sliding inside a mesh that stands still, a shape that is uncovered, or separate particles. Measures directions, growth, turn, slide and fall between pictures and checks every declared force against them. Use when the user asks about phân tích lực, lực trong video 2D, hướng lực, vector lực, mũi tên, hướng bay trên ảnh, cái gì đẩy cái gì, va chạm, phản lực, dội lại, giật, tụ lực, trọng lực, lực chính, part này chuyển động hay chỉ trượt vân, đo chuyển động giữa các ảnh, bù frame, in-betweens, frame đen, or as the pipeline step after vfx-parts and before vfx-3d. No metres, no camera, no depth. Rebuilding and simulating the motion in 3D is vfx-3d, how a drawing changes over its life is vfx-animation, building the effect is vfx-creator.
compatibility: Python 3.10+ with Pillow. The sibling vfx-* skill folders must sit next to this one.
---

# VFX Motion: forces on the picture

Answers one question: **what pushes what on this picture, when, and what comes back?**

| | |
|---|---|
| Reads | steps BBox and Part of `INPUT_DIR/.output/vfx-pipeline-visualization.html`, both with their gate passed. Missing: run `vfx-bbox`, then `vfx-parts` first |
| Writes | step Motion of the same page, nothing else. Make no other HTML, never touch the other steps |
| Plan file | `SCRATCH/motion.json`, outside `.output` |
| Gate | `python ../vfx-pipeline-visualization/scripts/gate.py motion INPUT_DIR --save`. `vfx-3d` cannot write before it passes |
| Next | `vfx-3d`. It takes the points, forces, bodies and laws written here, puts them into space and simulates the motion in 3D. A wrong split is repaired in `vfx-parts`, not here |

Write names and notes in the user's language. The UI is Vietnamese. Script paths are relative to this skill.

## Rules that always hold

- **Everything stays on the picture.** Pixels, picture numbers from 1, angles with 0 right and 90 up. No metres, no camera model, no guess about depth. When something can only be decided with depth, say so in `why` and leave it to `vfx-3d`.
- **From the whole to the detail:** main force, what it meets, what comes back, then the parts. Never start from sparks.
- **First ask who moves.** Strokes that race along a slash, a ring or a beam are nearly always a texture sliding on a mesh that stands still. The Part step measured this: `carrier` and `đo` on every part. A part with carrier `sheet` does not fly.
- **Measured and proposed stay apart.** Keep boxes, notes, IDs and picture order as they are. Never infer a measured direction from a missing box. When the machine measures something else than you see, look again, then correct the plan or write `against`.

## Knowledge, method, experience

The line **Kind** at the top of every reference says which one it is: **Knowledge** is true for VFX in general, **Method** is a procedure or file format to follow when its "read this when" fits, **Experience** was learnt from one effect and is only a starting point for the same material. Experience never beats the user or a measurement. **The effects already built in this project are old versions and may be wrong.** Analyse from the reference pictures of the effect at hand. Never copy parts, forms, forces or numbers from another effect's page, and never cite one as evidence.

## Workflow

Copy this checklist and tick it off:

- [ ] 1. Camera of the shot measured, plan drafted or recovered
- [ ] 2. Tracks reviewed pair by pair
- [ ] 3. Points, main force, bodies and answers written, first render shown
- [ ] 4. One law per part: what it does, which force does it
- [ ] 5. `check` without BAD, every arrow looked at on its picture
- [ ] 6. Gate passed, reported

### 1. Draft or recover the plan

For a video or a frame sequence measure the camera first, unless the BBox notes already state it. A camera that shakes or travels looks like a force: write the shift per picture into `shift`.

```sh
python ../vfx-bbox/scripts/steady.py INPUT_DIR
python scripts/motion.py init INPUT_DIR SCRATCH/motion.json    # new analysis: draft
python scripts/motion.py plan INPUT_DIR SCRATCH/motion.json    # revision: take the current plan out of the page
```

`init` drafts roles, a burst origin, candidate links, and one law per part from the measured boxes. Its forces are a placeholder marked CHƯA SOÁT. Nothing marked so passes the gate: every sentence has to be rewritten after looking.

### 2. Review the measured tracks

Read [references/review-2d.md](references/review-2d.md) and go through each adjacent pair of pictures at native resolution: origin, roles, links, inserts, drops, poses. Uncertain matches stay marked as uncertain. For a long sequence do this around birth, peak and end of every component first.

### 3. Forces, bodies, answers

Read [references/forces-2d.md](references/forces-2d.md): the chain of questions, nine forces and how they show, and every key.

1. **Name the points** where something starts or lands: staff tip, target, floor contact. Their names become the anchors in 3D.
2. **Write the main force** first: from where to where, strongest in which picture. If the picture allows two readings, show both to the user before going on.
3. **List the bodies**: floor, the one who strikes, weapon, the one who is hit, walls, shields. Each with what it gives back.
4. **Write the answers**: `react` at the source, `hit` and `spread` at the landing. Then `pull` before, `weight` and `lift` after.

Render now (step 5), with rough laws, so that the user can correct the reading of the force early.

### 4. One law per part

For each part write `does`, `force` and `why`:

- `does` is one to four of `move`, `grow`, `turn` (the quad does it), `scroll`, `sweep`, `erode`, `flash` (the texture does it), `fly` (particles), `follow`, `still`.
- `why` names pictures: "lộ dần từ trái ở ảnh 12–15, sau đó đường bao đứng yên". Not "beam moves".
- Several verbs in the order they happen. A slash is `["sweep", "scroll", "erode"]`.
- `curve` in words when the speed changes: bật nhanh rồi hãm, giữ, hai nhịp.

### 5. Check, look, repeat

```sh
python scripts/motion.py check  INPUT_DIR SCRATCH/motion.json    # measures, writes nothing
python scripts/motion.py render INPUT_DIR SCRATCH/motion.json    # the same, and writes the Motion step
```

| BAD on | Means |
|---|---|
| `force` … lệch … so với lực | parts that follow this force go another way on the picture. The arrow, the part's force or its `does` is wrong |
| `force` … không có gì đáp lại | a push lands and nothing comes back, or the source is not thrown back |
| `force` … hướng vào / ra | the marks go in where the plan says out, or the other way round |
| `body` … gives | a body promises an answer that no force carries |
| `law` … vân trượt | the outline stands still and the pattern slides, but the plan says the part moves |
| `law` … một tấm | the plan lets marks fly that are painted on one card |

`hộp không đủ để đo hướng` is not an error: the direction then rests on your eyes, so look twice.

Then open the page at step Motion and step through the pictures with the force arrows on. Ask of every picture whether the arrows alone tell the attack. Freeze the picture before the release, the release and the contact. Go through the list at the end of [references/review-2d.md](references/review-2d.md).

### 6. Report

Tell the user to reload the page. Report the main force, the bodies and what each gives back, which parts move and which only slide or erode, what was measured and what rests on the eye, and what cannot be known without depth.

## Gotchas

- A long thin shape that gets longer is `sweep`, not `move` and not `grow`: one end stays.
- A box that gets smaller because something covers the shape is not a movement.
- The centre of half a ring is not the centre of the ring.
- A crowd whose IDs change on every picture has no measurable flight. Repair the tracks in `vfx-bbox`, or say that it cannot be measured.
- A single picture is enough for a plan. Nothing about its movement is measured then, so say that in the report.
- A plan from before this skill became 2D has a `space` section. `vfx-3d/scripts/shape.py init` takes it over from the page by itself. Do not copy it by hand.

## Scripts

Run scripts with `INPUT_DIR`: what they print and the pictures they write go into this step's record on the page by themselves ([how it is kept](../vfx-pipeline-visualization/SKILL.md#hồ-sơ-của-từng-bước)).

| Script | Use |
|---|---|
| `scripts/motion.py` | `init`, `plan`, `check`, `render`: the plan and the Motion step |
| `scripts/force2d.py` | module of `motion.py`: what each part does, forces against measurement. Run alone it tests itself |
