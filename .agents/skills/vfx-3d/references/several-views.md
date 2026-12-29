# The reference shows the attack from several cameras

**Kind:** Method.

Read this in step 2 when the reference has more than one view of the same attack: several clips, several screenshots of one moment, or a clip whose camera travels around.

With one view, anchors, ring axes and leans are guesses. Two views turn the guess into a measurement, every further view tells whether it is right. Use all of them **before** the anchors are fixed: a ring tilted wrong by 10° looks perfect in the view it was fitted to. `vfx-creator` uses the same solved cameras at the end to compare the build (`angles.py`).

## Workflow

1. One folder of pictures per view (`../vfx-bbox/scripts/frames.py`), all next to each other. Put them on one clock:

   ```sh
   python scripts/views.py sync FOLDER SCRATCH/views.json --fps 30 --speed 0.125 --start 0.0375
   ```

   `--speed 0.125` is a clip eight times slower than the game. It finds the common event and drafts `views.json` (keys: `--help`). A view marked UNSURE is checked by eye: compare the first frame of the flash.
2. Write a `guess` for every camera (azimuth, height, distance, by eye) and mark one view `main`, the one with the boxes.
3. Print the same moment from every view with a ruler, read 6 to 10 points at two or three moments, write them in:

   ```sh
   python scripts/views.py sheet SCRATCH/views.json SCRATCH/points.png --at 0,45,75
   ```

4. Solve, then look:

   ```sh
   python scripts/views.py solve SCRATCH/views.json
   python scripts/views.py check SCRATCH/views.json SCRATCH/check.png
   ```

   `solve` prints the error per view, the readings to read again, and `space.camera` of the main view. Below 5 px on a 1280 px picture is good. `check` draws the floor grid, the points and the rings over the pictures: the grid must lie on the ground in **every** view.
5. Copy camera, points and rings into `space`: anchors from points, `axis`, centre and radius of a swing from `rings3d`. Write `turn` and `views` of the parts from the pictures of the other views instead of imagining them.

The boxes stay in the **main** view. A stroke only another view shows gets its own entry in the inventory of `vfx-bbox`, with the name of that view. Keep `views.json` and the picture folders until the build is published.

**Points to read.** Sharp corners that stand still or move slowly: head, hands, feet, weapon tips, a stone, a corner of the floor pattern. Not the soft end of a trail, a highlight or the outline of a round shape. Each point needs two views. Spread them low and high, near and far: six points on one body leave the distance loose. `fix` gives scale and floor: one foot at `y = 0`, one known height. A ring needs no pairing: click any visible stretch of its rim, the same edge in every view.

## Depth of planes

`flat` lays one plane out from every view and adds a column `ALL`, the median. What really lies on that plane sits at the same place in every column and stays sharp in `ALL`.

```sh
python scripts/views.py flat SCRATCH/views.json SCRATCH/ring.png  --on A --at 20,64
python scripts/views.py flat SCRATCH/views.json SCRATCH/floor.png --on floor --at 12,20,32 --y 0.17
```

| Question | How |
|---|---|
| Is the dust, the crack, the circle on the floor? | `--on floor`. The columns disagree by a shift: it floats. Raise `--y` until they agree, that is its height |
| Where is the centre, how fast does it grow? | radius and centre in `ALL` at three or more moments |
| Flat ring, wall or bowl? | flat ring: full from above, a line from the side. Wall: bright from the side, almost nothing from above. Bowl: near and far side differ in width |
| Does the ribbon lie in the plane of the swing? | its two edges have one width in every view only when the lean is right. The lean may change along the arc |
| Where do the thin late strokes sit? | read them in ring degrees and distance from the rim, not in pixels |

## Depth of loose pieces

Foam, debris and sparks are followed in the main view, where every distance looks the same. The other views decide it:

```sh
python scripts/views.py depth SCRATCH/views.json SCRATCH/pieces.json --tone white
```

It slides each piece along the ray of the main view and takes the place where the other views show something of that size too, at four moments of its life. Multiply distance **and** size by `k`: the main view does not change by a pixel. `--tone white` is for foam, snow and sparks in front of a coloured body, `light` for anything else.

- Use the pieces marked `sure`. Pieces under 12 cm lock onto their neighbours, do not pass them in.
- Whether a piece faces the camera is asked **after** the depth ([choose-form.md](choose-form.md#facing-or-fixed)).
- Two views from nearly the same direction count as one. The view from above and the one from the side carry the most.

## When the solution does not close

| Seen | Usually |
|---|---|
| one view has twice the error of the others | its clock is off by a picture or two, or its camera moves: `../vfx-bbox/scripts/steady.py` on that folder |
| points good, floor grid floats | the scale point is wrong, or the figure jumps at that moment |
| a ring is off along its axis but points are good | its rim was read on different edges |
| the camera from above jumps between moments | too few points at the sides, read one more on the floor |
| only two views, both from the front | depth stays weak. Say so in the report |
