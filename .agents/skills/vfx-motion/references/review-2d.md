# Review the measured tracks and edit the plan

**Kind:** Method.

Read this when going through the draft of `motion.py init`, or when revising `roles`, `links`, `inserts`, `drop` or `poses`.

Inspect each adjacent pair at native resolution. Compare object centers, signed displacement, orientation, extent, brightness and neighboring particles. Check the first frame and the last frame too. For radial movement compare distance to origin before and after. Look for synchronized reversals, repeated positions, unintended second bursts, abrupt scale changes, particles floating or vanishing mid-flight, and dropped or misclassified tracks.

## Keys of the plan

| Key | Meaning |
|---|---|
| `origin` | burst origin on the picture. Confirm that it is inside the effect. For a directional effect or several simultaneous origins use individual paths. Check for camera movement before interpreting screen displacement as object motion |
| `preroll` | hypothetical poses added before source 1. Keep it separate from inserts |
| `inserts` | list of counts between each adjacent pair, each 0–60. The draft stays within 8. **Consecutive frames of a video keep 0 everywhere** (`init --fps 30`): nothing is missing between them. Use more for a phase that has to last, such as a beam held for three seconds. Choose by displacement, emergence and decay, not by count mismatch alone |
| `roles`, `tracks.ID.role` | role by type, and the override for one ID. Match by meaning, never by the ID prefix alone |
| `candidates` | uncertain matches, inert. Move only visually supported consecutive pairs into `links` |
| `links` | accepted ID changes. Revisit inherited links on revisions. Reject weak matches, occlusions, incompatible appearance and implausible speeds. Never merge source IDs. A gap remains empty unless explicitly reviewed and marked with `fill` true |
| `drop` | zero-based observations to bypass in the simulation. Retain at least one trusted sample. A reversed burst can extinguish before a dropped key. Keep the drop metadata for rejected original positions |
| `tracks.ID.poses` | a full replacement path, see below |
| `tail` | 0–60 frames after the last picture. All of it is a proposal |
| `points`, `forces`, `bodies`, `laws` | the forces, see [forces-2d.md](forces-2d.md#keys) |

Missing projectiles are not evidence of a continuous shot.

## Roles

| Role | For |
|---|---|
| `burst` | sparks |
| `debris` | ballistic fragments. Keep them distinct from sparks. Inspect heights, landings, rebound and settling. Give important debris explicit poses and a surface height |
| `drift` | late embers. Ensure late particles emerge locally |
| `ray` | attached streaks |
| `smoke` | rising plumes. Give the main mass and residual smoke overlapping lifetimes when the smoke opens |
| `ring` | waves. Keep a ring on an anchor, avoid treating a partial arc as its new center |
| `mass` | the main body |
| `static` | fixed elements |
| `ignore` | background |

## `poses`: a path written by hand

Each point is `[sourceTime, centerX, centerY, width, height, opacity]`, in source pixels. Time 0 means image 1, time 1 means image 2, time 1.5 is halfway between images 2 and 3. Negative time covers preroll. Time is strictly increasing. Between points, geometry is shape-preserving cubic and alpha is linear. The path is invisible outside the endpoints. Use opacity 0 to leave a gap. An empty list hides only the proposal. Never combine poses and links on the same ID. Add a `note` explaining important changes.

Example with a small bounce before image 4:

```json
{"D01":{"role":"debris","poses":[[1,410,222,15,9,1],[2,448,214,15,9,1],[2.5,463,234,15,9,1],[2.75,469,230,15,9,1],[3,474,234,15,9,1]],"note":"Chạm sàn, nảy thấp rồi dừng."}}
```

## Check the 2D pane after rendering

- Compare all measured frames to the input. Upper arrows require two adjacent observations, including incoming arrows for the last frame. Rejected positions remain visible. Questionable IDs are dashed. A partial ring must not generate arrows across the entire image.
- Step through every black frame and play the loop. Inspect warnings in `issues` for large center jumps or returning sparks. Check a linked pair across the ID change, a gap, late births, occlusion, terminal opacity, ring expansion and at least one landing. Inspect tracks with explicit poses independently.
- Black-frame counts may differ from source counts. Explain each intentional difference using basis, notes and track roles.
- Test type, search, ID selection, original-position overlay, stepping, speed, synchronized zoom and JSON download. Verify the recovered plan can reproduce the step.
