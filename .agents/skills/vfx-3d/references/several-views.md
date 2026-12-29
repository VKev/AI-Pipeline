# The reference shows the attack from several cameras

**Kind:** Method.

Read this in step 1 when the reference has more than one view of the same attack: several clips, several screenshots of one moment, or a clip whose camera travels around. Paths are relative to this skill.

Contents: [why](#why-every-view-counts) · [workflow](#workflow) · [points to read](#which-points-to-read) · [reading depth off the views](#reading-depth-off-the-views) · [depth of loose pieces](#depth-of-loose-pieces) · [what goes where](#what-goes-where) · [when it does not close](#when-the-solution-does-not-close)

## Why every view counts

One picture never gives depth, so with one view anchors, ring axes and leans are guesses. Two views turn the guess into a measurement, and every further view tells whether the measurement is right. Use all of them **before** the anchors are fixed: a ring that is tilted wrong by 10° looks perfect in the view it was fitted to and costs a rebuild later. The same solved cameras serve the last step again, when `vfx-creator` compares the finished build with the reference from each view (`angles.py`).

## Workflow

1. One folder of pictures per view (`../vfx-bbox/scripts/frames.py`), all next to each other. Then put them on one clock:

   ```sh
   python scripts/views.py sync FOLDER SCRATCH/views.json --fps 30 --speed 0.125 --start 0.0375
   ```

   `--speed 0.125` is a clip eight times slower than the game. It finds the common event in every clip and drafts `views.json`. A view marked UNSURE must be checked by eye: compare the first frame of the flash. One picture of error at 240 pictures per second is nothing for smoke and a finger's width for a blade.
2. Write a `guess` for every camera (azimuth, height, distance, by eye) and mark one view `main`, the one the game shows or the one with the boxes.
3. Print the same moment from every view with a ruler, read 6 to 10 points at two or three moments, and write them in:

   ```sh
   python scripts/views.py sheet SCRATCH/views.json SCRATCH/points.png --at 0,45,75
   ```

4. Solve, then look:

   ```sh
   python scripts/views.py solve SCRATCH/views.json
   python scripts/views.py check SCRATCH/views.json SCRATCH/check.png
   ```

   `solve` prints the error per view in pixels, the readings to read again, and the `space.camera` values of the main view. Below 5 px on a 1280 px picture is good. `check` draws the floor grid, the points and the rings over the pictures: the grid must lie on the ground in **every** view.
5. Copy camera, points and rings into `space`: anchors from points, `axis`, centre and radius of a swing from `rings3d`.

The keys of `views.json` stand at the top of `scripts/views.py` (`--help`).

## Which points to read

- Things with a sharp corner that stand still or move slowly: head, hands, feet, weapon tips, a stone, a corner of the floor pattern. A point needs two views.
- Not the soft end of a trail, not a highlight, not the outline of a round shape: each view sees another place on it.
- Spread them: low and high, near and far. Six points on one body leave the distance of the camera loose.
- `fix` gives scale and floor: one foot at `y = 0`, one known height. Without a known size assume the figure and say so in the report.
- A ring needs no pairing. Click any visible stretch of its rim in each view, the outer or the inner edge, but the same one everywhere.

## Reading depth off the views

`flat` lays one plane out from every view and adds a column `ALL`, the median. What really lies on that plane sits at the same place in every column and stays sharp in `ALL`. What does not is smeared.

```sh
python scripts/views.py flat SCRATCH/views.json SCRATCH/ring.png  --on A --at 20,64
python scripts/views.py flat SCRATCH/views.json SCRATCH/floor.png --on floor --at 12,20,32 --y 0.17
```

| Question | How |
|---|---|
| Is the dust, the crack, the circle on the floor? | `--on floor`. The columns disagree by a shift: it floats. Raise `--y` until they agree, that is its height |
| Where is the centre, how fast does it grow? | read radius and centre in `ALL` at three or more moments |
| Is a ring flat, or a wall, or a bowl? | flat ring: full from above, a line from the side. Low wall: bright from the side, almost nothing from above. Bowl or cone: the near and the far side differ in width |
| Does the blade ribbon lie in the plane of the swing or lean out of it? | its two edges have the same width in every view only when the lean is right. The lean may change along the arc |
| Where do the thin late strokes sit? | read them in ring degrees and in distance from the rim, not in pixels. Written that way they are right from every side |

## Depth of loose pieces

Foam, debris and sparks are followed in the main view, so their distance is a guess: in that view every distance looks the same. The other views decide it.

```sh
python scripts/views.py depth SCRATCH/views.json SCRATCH/pieces.json --tone white
```

It slides each piece along the ray of the main view, scales it with the distance, and takes the place where the other views, at four moments of its life, also show something of that size. Multiply distance **and** size by `k`: the main view does not change by a pixel. `--tone white` is for foam, snow and sparks in front of a coloured body, `light` for anything else.

- Use the pieces marked `sure`, leave the others where they are. Pieces under 12 cm lock onto their neighbours, do not pass them in.
- It asks only whether something is there, never what it looks like, because at this point nobody knows whether the piece faces the camera. That question comes **after** the depth (`vfx-3d`, `angles.py turn`): with a wrong depth every way of facing scores equally badly, and the test seems to say it does not matter.
- Two views from nearly the same direction count as one. The view from above and the one from the side carry the most.

## What goes where

- The boxes stay in the **main** view, one ID per thing (`vfx-bbox`). A stroke that only another view shows gets its own entry in the inventory with the name of that view in the note.
- Motion judged by the main view alone (`ref` or `remake`) is judged again here: a path that looked flat may be a true circle seen from its edge.
- `vfx-3d` writes `turn` and the five sentences of `views` from the pictures of the other views instead of imagining them.
- Keep `views.json` and the picture folders until the build is published. `vfx-creator` needs them for `angles.py take` and `flat`.

## When the solution does not close

| Seen | Usually |
|---|---|
| one view has twice the error of the others | its clock is off by a picture or two, or its camera moves: run `../vfx-bbox/scripts/steady.py` on that folder |
| all points good, floor grid floats | the scale point is wrong, or the figure jumps at that moment |
| a ring is off along its axis but points are good | its rim was read on different edges in different views |
| the camera from above jumps between moments | too few points at the sides. Read one more on the floor |
| only two views, both from the front | depth stays weak. Say so, and let the turned views of the build decide |
