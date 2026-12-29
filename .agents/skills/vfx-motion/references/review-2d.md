# Review the measured tracks

**Kind:** Method.

Read this in step 2, when going through the draft of `motion.py init`, or when revising `roles`, `links`, `inserts`, `drop` or `poses`.

Look at each neighbouring pair at native resolution, the first and the last picture too. Compare centre, displacement, orientation, size, brightness and neighbours. For radial movement compare the distance to the origin before and after. Look for reversals, repeated positions, a second burst nobody meant, sudden jumps in size, and particles that vanish in mid-flight.

## Keys of the plan

| Key | Meaning |
|---|---|
| `origin` | burst origin on the picture, inside the effect. For a directional effect or several origins use single paths |
| `preroll` | hypothetical pictures added before picture 1, kept apart from inserts |
| `inserts` | black frames between each neighbouring pair, 0–60 each. **Consecutive frames of a video keep 0 everywhere** (`init --fps 30`): nothing is missing. For loose pictures choose by displacement, emergence and decay, not by count mismatch alone |
| `tail` | 0–60 frames after the last picture. All of it is a proposal |
| `roles`, `tracks.ID.role` | role by type, and the override for one ID. Match by meaning, never by the ID prefix alone |
| `candidates` | uncertain matches, inert. Move only visually supported consecutive pairs into `links` |
| `links` | accepted ID changes. Reject weak matches, occlusions, unlike looks and implausible speeds. A gap stays empty unless reviewed and marked `"fill": true` |
| `drop` | observations to skip in the simulation, counted from 0. Keep at least one trusted one |
| `tracks.ID.poses` | a full replacement path, below |
| `points`, `forces`, `bodies`, `laws` | [forces-2d.md](forces-2d.md#keys) |

## Roles

| Role | For |
|---|---|
| `burst` | sparks |
| `debris` | ballistic fragments. Look at heights, landings, rebound. Give important ones explicit poses |
| `drift` | late embers, which emerge locally |
| `ray` | attached streaks |
| `smoke` | rising plumes |
| `ring` | waves. A ring stays on its anchor: a partial arc is not its new centre |
| `mass` | the main body |
| `static`, `ignore` | fixed elements, background |

## `poses`: a path written by hand

Each point is `[sourceTime, centreX, centreY, width, height, opacity]` in source pixels. Time 0 is picture 1, 1 is picture 2, 1.5 is halfway between pictures 2 and 3, negative time covers the preroll. Time strictly increases. Between points the geometry follows a smooth curve and opacity is linear. Outside the end points the path is invisible, opacity 0 leaves a gap, an empty list hides only the proposal. Never combine poses and links on one ID. A small bounce before picture 4:

```json
{"D01":{"role":"debris","poses":[[1,410,222,15,9,1],[2,448,214,15,9,1],[2.5,463,234,15,9,1],[2.75,469,230,15,9,1],[3,474,234,15,9,1]],"note":"Lands, one low hop, then rests."}}
```

## After rendering

- Compare all measured frames with the input. Rejected positions stay visible, questionable IDs are dashed.
- Step through every black frame and play the loop. Look at the warnings in `issues`: large jumps of the centre, sparks that return.
- Check one linked pair across the ID change, one gap, one late birth, one landing, and every track with explicit poses.
