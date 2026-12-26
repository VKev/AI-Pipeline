---
name: vfx-motion
description: Design and audit VFX motion in 3D from the BBox step of the shared pipeline page, or revise its Motion step. Overall force vectors come first, then the hard things they meet (floor, body, weapon, wall) and the reactions those give back (recoil, splash, spread, bounce, knock), then pull, impact, gravity and curves per component. The motion runs in a 3D scene that can be orbited, and a checker reports forces that push nothing, solids that do not answer and particles that fly through a body. When the reference is flat, wrong or ugly, keep its look and remake the motion. Also covers in-betweens, spark decay, debris, smoke, shockwaves, held beams. Use for motion, motion 3D, hướng bay, quỹ đạo, hướng lực, vector lực, trường lực, vật cứng, va chạm, phản lực, dội lại, vật lý, impact, giật, tụ lực, curve, kiểm tra chuyển động, mũi tên, frame đen, bù frame, xoay camera bị phẳng or inconsistent particles. Writes into the one shared HTML. Run vfx-bbox first if its step is missing.
---

# VFX Motion

All VFX skills share one page, `INPUT_DIR/.output/vfx-pipeline-visualization.html`. This skill reads its BBox step and writes its Motion step. The user reloads the page to see it. Keep observed boxes, notes, IDs and frame order intact. Never infer a measured vector from a missing box. A proposed trajectory is a hypothesis.

The result is motion in 3D. The upper pane shows what was measured on the picture, the lower pane shows the motion in metres and can be turned. **The picture is the authority on how the effect looks, not on how it moves.** A 2D image has no depth, and it may be flat, badly drawn or simply wrong. Keep its shapes and colours, and change direction, path and timing wherever that makes better 3D motion. Say what was changed.

Make no other HTML. Use the user's language for names and notes. The UI is Vietnamese.

## Prepare a plan

Use Python 3.10+ and Pillow. Resolve scripts relative to this skill and store plans outside the output folder. For a revision, first take the current plan out of the page. Compare its IDs, source names and order to the current bbox. Keep the reviewed timing and overrides where still applicable.

```sh
python scripts/motion.py plan INPUT_DIR SCRATCH/review.json
```

For a new analysis use the draft command. It estimates a burst origin, roles, suspicious placements, candidate links and insertion counts. The default step target is 32 source pixels. Use --step to change it. It also drafts a `space` section with guessed numbers marked CHƯA SOÁT. Replace all of them.

```sh
python scripts/motion.py init INPUT_DIR SCRATCH/review.json
```

## Review actual frames and edit JSON

Inspect each adjacent pair at native resolution. Compare object centers, signed displacement, orientation, extent, brightness and neighboring particles. Check the first frame and the last frame too. For radial movement compare distance to origin before and after. Look for synchronized reversals, repeated positions, unintended second bursts, abrupt scale changes, particles floating or vanishing mid-flight, and dropped or misclassified tracks.

- Confirm the origin is inside the effect. For a directional effect or several simultaneous origins, use individual paths. Check for camera movement before interpreting screen displacement as object motion.
- Keep preroll separate from inserts. The former adds hypothetical poses before source 1. The latter is a list of counts between each adjacent pair, each 0–60. The draft stays within 8. Use more for a phase that has to last, such as a beam held for three seconds. Choose by displacement, emergence and decay, not by count mismatch alone.
- Roles by type are in roles. Override through tracks.ID.role. Use burst for sparks, debris for ballistic fragments, drift for late embers, ray for attached streaks, smoke for rising plumes, ring for waves, mass for the main body, static for fixed elements and ignore for background. Match by meaning, never by the ID prefix alone.
- Keep uncertain observations marked. candidates are inert. Move only visually supported consecutive pairs into links. Revisit inherited links on revisions. Reject weak matches, occlusions, incompatible appearance and implausible speeds. Never merge source IDs. A gap remains empty unless explicitly reviewed and marked with fill true. Missing projectiles are not evidence of a continuous shot.
- drop lists zero-based observations to bypass in the simulation. Retain at least one trusted sample. A reversed burst can extinguish before a dropped key. Keep debris distinct from sparks. Inspect heights, landings, rebound and settling. Give important debris explicit poses and a surface height. Ensure late particles emerge locally. Keep a ring on an anchor, avoid treating a partial arc as its new center. Give the main mass and residual smoke overlapping lifetimes when the smoke opens.
- Use tracks.ID.poses to author a full replacement path. Each point is [sourceTime, centerX, centerY, width, height, opacity], in source pixels. Time 0 means image 1, time 1 means image 2, time 1.5 is halfway between images 2 and 3. Negative time covers preroll. Time is strictly increasing. Between points, geometry is shape-preserving cubic and alpha is linear. The path is invisible outside the endpoints. Use opacity 0 to leave a gap. An empty list hides only the proposal. Never combine poses and links on the same ID. Add a note explaining important changes. Keep drop metadata for rejected original positions.

Example of a track override, with a small bounce before image 4:

```json
{"D01":{"role":"debris","poses":[[1,410,222,15,9,1],[2,448,214,15,9,1],[2.5,463,234,15,9,1],[2.75,469,230,15,9,1],[3,474,234,15,9,1]],"note":"Chạm sàn, nảy thấp rồi dừng."}}
```

## Build the motion in 3D

Read `references/physics.md` and `references/space.md`, then write the `space` section of the plan in this order. Use `"clock": "seconds"`. Work from the whole to the detail: overall force vector, then what it hits, then what comes back, then the force on each component, then the motion of the particles. Never start from particles.

1. **Camera and anchors.** Horizon, a figure of known height, one anchor per attachment point. Every component hangs on its anchor, so a wrong anchor depth makes the whole component drift when the view turns.
2. **Main force field.** Before any component, find the main vector on the picture: from where, to where, how strong, peaking when. Write it first in `vectors` with `main: 1` and a `why`. If the picture allows two readings of the main direction, show both to the user before building. `field` gives the reach of a force when it matters who is inside it.
3. **Hard things.** List in `solids` everything a thrown stone would bounce off or stop in: the floor, the body that is hit, the caster, the weapon that fires, walls, shields. Say what each is made of, how it is held and what it gives back. Light, smoke, fire, magic circles and the beam itself are never solids. Section 2 of `references/physics.md` has the tables.
4. **Reactions.** Follow the main vector to the first solid. At its start the thing that fires is pushed back (`react`). At its end matter splashes off the surface (`hit`), runs along it (`spread`), bounces, and the body is knocked. Tie each to its solid with `on`, so that direction and contact point come from the surface. Then add what feeds the main force, weight and lift.
5. **Big components from the forces.** Three to seven, named by what they do: gathering at the staff, recoil, beam, impact on the enemy. Each one lists the vectors that move it in `force`. Assign every track.
6. **Judge the picture.** For each component ask whether the drawn motion goes against its force, is flat, contradicts its meaning, falls apart from another side, has too little evidence, or is dull. Choose `ref` or `remake` and write `why`. A `remake` also writes `keep`: what the eye can count or trace in the picture (arms of a swirl, wisps, panes, points) keeps its number, direction of turn and proportion. Depth is added to that structure, it does not replace it.
7. **Write the chain of events.** One line per event with a place and a second: pull, quiet beat, release, recoil, travel, impact, sustain, peak, linger, stop, settle. Every push has something pushing back. Put them in `forces`.
8. **Read laws and curves off the forces.** A pull accelerates into its sink. A release kicks backwards on the same frame. An impact starts on the frame the front arrives, and the strongest one lands while its beam is still on. Stones fall at 9.8 m/s². Nothing circles a character unless a force holds it there. Loose pieces around an anchor (sparks, motes, chips) fill a sphere or cone, never one plane facing the camera. A shape with structure keeps it: a spiral becomes a funnel with the same arms (law `vortex`), a ring stays a ring, a plate stays on the floor. Cold vapour sinks and creeps (`seep`), hot smoke climbs (`rise`). A beam runs on the line between two anchors, and its rings face that line.
9. **Give every small stroke its own clock.** `small` in `space` holds one entry per stroke family of the BBox step. A bolt appears whole within one or two frames and is redrawn elsewhere. A soft ray swells and overlaps the next one. A thorn stabs out and pulls back to its root. A spindle leaves at full speed and is braked. Give them one shared motion and they read as one flat texture. Masses get an entry too: a wisp needs `change`, its outlines from birth to death, and `vary`, how it differs from its neighbour. See section 10 of `references/physics.md`.
10. **Choreograph.** Lead, overlap and follow-through between components. Particles of one component differ in tilt, curl, reach and life. Smoke, dust and splash are born in `gusts`, not in an even stream. `render` prints `đều như máy` for a crowd whose births, lives, speeds or sizes are too alike: fix the ranges, do not explain it away.

Do one component at a time and look at it from 0°, 45°, 90°, 180° and the top before starting the next.

## Render into the shared page, then check

```sh
python scripts/motion.py render INPUT_DIR SCRATCH/review.json
python scripts/motion.py space INPUT_DIR SCRATCH/space.json   # 3D motion alone, for the build
```

render replaces only the Motion step. Later steps that were made from the old motion are marked as older, not deleted. Render as soon as the vectors and solids stand, even with rough emitters, so that the user can reload and correct the reading of the force early. The original image bytes are kept, optional --quality 1..100 selects WebP. In the page, "Vector lực" and "Vật cứng" switch the drawing of forces and solids, "Bảng Motion" opens the full tables with arrows on every picture.

- Compare all measured frames to the input. Upper arrows require two adjacent observations, including incoming arrows for the last frame. Rejected positions remain visible. Questionable IDs are dashed. A partial ring must not generate arrows across the entire image.
- Step through every black frame and play the loop. Inspect warnings in issues for large center jumps or returning sparks. Check a linked pair across the ID change, a gap, late births, occlusion, terminal opacity, ring expansion and at least one landing. Inspect tracks with explicit poses independently. Black-frame counts may differ from source counts. Explain each intentional difference using basis, notes and track roles.
- In the 3D pane turn every component through 45°, 90°, 135° and 180° and look from the top. Nothing may collapse into a sheet, slide off its anchor or lose its meaning. render prints BAD with the reason for each component that does. At the camera of the picture, `ref` components must cover their boxes, and `remake` components must still read as the same effect.
- Read the `vector`, `solid` and `force` lines. BAD on a vector means the particles do not go where the force pushes. BAD on a solid means a force lands and nothing answers, the source is not pushed back, or pieces fly through the body. BAD on a force means the event is late, weak, reversed or missing. BAD on `small` means a stroke family has no motion of its own. Fix the emitter, not the threshold. Look at the arrows over each picture and ask whether they tell the attack on their own. Then freeze the contact frame, the two frames before the release and the frame after it, and look for the direction of the force yourself. Check births, deaths and opacity every 1/60 s, since a jump between two black frames shows as a flicker in the game.
- Test type, search, ID selection, original-position overlay, stepping, speed, synchronized zoom and JSON download. Verify the recovered plan can reproduce the step. Never touch the other steps.
- Report the main force, the solids and what each gives back, measured problems, actual fixes, source versus inserted frame counts, which components were remade and why, assumed camera or depth values, and remaining ambiguity. Do not imply that an inserted frame or a match was observed.
