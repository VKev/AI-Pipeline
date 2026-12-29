---
name: vfx-bbox
description: Boxes and tracks everything visible in the reference pictures or video of a VFX. Every component and every spark that can be told apart gets a tight bounding box, a stable ID, a stroke or mass family, and a state per picture (new, continuing, missing, uncertain). Use as the first step whenever the user gives pictures, video frames, a sprite sequence or screenshots of an effect to analyse or rebuild, when a later step finds a detail that nobody boxed, or when they ask to label, count or track sparks and components and to tell new marks from old ones. Annotation and tracking only. How many parts there are is vfx-parts, forces are vfx-motion, building is vfx-creator.
compatibility: Python 3.10+ with Pillow, numpy and scipy. opencv-python for frames.py, playwright for the optional grid.py. The sibling vfx-* skill folders must sit next to this one.
---

# VFX BBox

Answers one question: **what is in each picture, and which of it is the same thing as in the picture before?** What gets no box here never becomes a part and is never built.

| | |
|---|---|
| Reads | the pictures in `INPUT_DIR`, in natural filename order unless the user gives another |
| Writes | the reference and BBox steps of `INPUT_DIR/.output/vfx-pipeline-visualization.html`, the one page all VFX skills share. No other HTML |
| Working file | `SCRATCH/manifest.json`, outside `INPUT_DIR` |
| Gate | `python ../vfx-pipeline-visualization/scripts/gate.py bbox INPUT_DIR --save`: effect pixels that no box holds. Later steps cannot write before it passes |
| Next | `vfx-parts` |

Paths are relative to this skill. Write names and notes in the user's language: they are shown on the page.

## Rules that always hold

- **One effect per `INPUT_DIR`.** Do not read or change the folders of other effects next to it. Leave the source pictures as they are.
- **Boxes are evidence, not parts.** Forty sparks may turn out to be one billboard with forty sparks painted on it. Box all of them anyway, and never report the number of IDs as a number of parts. `vfx-parts` decides, and needs three things for it: the **outline** of the crowd as a box of its own, **the same marks followed** from picture to picture, and boxes tight enough to show whether **a single mark grows**.
- **IDs stay stable.** Every later step refers to them. Revise with `--plan`, never by starting over.
- **Nothing is invented.** No boxes under something that covers, no in-between pictures, `?` on whatever is uncertain.
- **Effects already built in this project are old and may be wrong.** Analyse the pictures at hand, never copy from another effect's page. The **Kind** line on top of a reference says how far to trust it: *Knowledge* and *Method* hold for every effect, *Experience* comes from one effect and is measured again before use.

## Workflow

Copy the list and tick it off:

- [ ] 1. Sources checked: camera, enlargement, leftovers, other views, scenery
- [ ] 2. Every picture inventoried on its own
- [ ] 3. Inside of every big shape swept on enlarged tiles, `gaps` reports 0
- [ ] 4. Every stroke and mass in a family, `lines`, `soft` and `count` clean
- [ ] 5. IDs matched between neighbours, `moves` written for every crowd
- [ ] 6. Rendered, looked at on the page, gate passed, reported

### 1. Check the sources

For a video take out **every** frame, never a sparse sample: the tip of a sweep, the moment a piece snaps and the fade are measured between neighbouring frames. Cut only what lies before and after the attack.

```sh
python scripts/frames.py CLIP.mp4 INPUT_DIR            # optional: --from 0.4 --to 1.6 (seconds). Prints the fps
python scripts/steady.py INPUT_DIR                     # did the camera move
python ../vfx-animation/scripts/life.py scale INPUT_DIR    # was the picture enlarged
```

Write five answers into `notes`. Every later step inherits a mistake made here.

| Question | Why it matters |
|---|---|
| Does the camera move, how far, when? Near and far scenery growing by different amounts means it travels, not zooms | a camera move that nobody noticed is read as "the ring grows", "the spark drifts" |
| Was the picture enlarged? | in a 454 px video saved at 1362 px a thin crisp strand looks like a soft grey smear. Give strand widths in **source pixels** |
| Are there leftovers of an earlier attack on the first picture? | give them their own type and a note, so that nobody launches them with this attack |
| What stands on the same pixels in every picture? | white dots that never move are flowers: scenery, not drops |
| Is the same attack shown from other cameras? | boxes and IDs belong to **one** main view, the one the game shows. Take each other clip out into its own folder and go through it in step 2 as well: what only that view shows gets an ID with `?` and the name of the view. `vfx-3d` measures depth with these views |

### 2. Inventory every picture on its own

Read [references/manifest.md](references/manifest.md) before the first entry.

- Large shapes first, then sparks. A hundred boxed dots do not make up for a wisp that nobody described.
- A box ends where the body ends. The halo, mist or light around it gets **its own track**: a missing haze is the first thing a viewer calls "different".
- Give a mark its own ID when it can be followed through three pictures or a player would name it. Never put several marks that can be told apart under one group box.
- Specks too small to follow go into one track with `"count"`, how many there are. "A few sparks" is later built as five where the picture shows a hundred.
- A diagonal beam is cut into slices along its length (`B1a`, `B1b`, …), each a short box tight to the beam. One box around all of it is mostly background.
- An aggregate and its parts are both named. Never stop at the aggregate.
- Doubtful background points get a type of their own.

### 3. Sweep the inside of every big shape

This is where most details are lost: a box around a beam says nothing about the lightning, curls and brush strokes painted in it. Everything a person can point at inside a container gets its own ID, with `in` (the container) and `look` (shape, thick and thin, which edge is crisp, colours from dark to light).

```sh
python scripts/sweep.py tiles INPUT_DIR SCRATCH/manifest.json SCRATCH/tiles --image 2 --rect 690 330 540 270
python scripts/sweep.py gaps  INPUT_DIR SCRATCH/manifest.json --sheet SCRATCH/gaps.png      # video: add --hold 3
```

1. Walk through every tile with the list in [references/inside-big-shapes.md](references/inside-big-shapes.md).
2. Run `gaps`. It lists bright, busy spots that only a container covers. Box each one, or put it into `skip` with the reason (the character, scenery, a plain gradient). `"solid": true` marks a large box that really is one plain shape.
3. Repeat until it reports 0 spots. It measures contrast, not meaning, so a clean run does not replace the tiles. `--hold 3` keeps only spots that last three pictures: what flickers for one is a sliding texture.

### 4. Put every stroke and mass into a family

Read [references/families.md](references/families.md): nine kinds of strokes, ten kinds of masses, and what to say about each.

```sh
python scripts/families.py spray                # what every piece of a kind asks
python scripts/sweep.py lines INPUT_DIR SCRATCH/manifest.json --sheet SCRATCH/lines.png
python scripts/sweep.py soft  INPUT_DIR SCRATCH/manifest.json --base 1 --sheet SCRATCH/soft.png
python scripts/sweep.py count INPUT_DIR SCRATCH/manifest.json --base 1
```

- `lines` reports families that mix two kinds and strokes without a family. On its sheet the member that does not fit its row goes elsewhere.
- `soft` finds smoke, frost and films that `gaps` cannot see, by comparing with the picture that has no effect (`--base`, camera standing still), and prints LOOK for descriptions that say nothing. Repeat until both report nothing, or `skip` with the reason.
- `count` compares the specks in the picture with what the boxes account for, and measures how wide the edge of every large shape is. Write that as `edge`. A wide edge next to crisp lines in the same picture was painted soft, it is not compression.

### 5. Match IDs between neighbours

Compare neighbouring pictures in both directions.

- Pair by path, angle, shape, brightness, size and neighbours, not by nearness alone. Keep the ID through a clear movement. Leave a gap when it is absent, reuse a returning ID only with evidence, write splits and merges into the notes.
- Doubtful link: keep it with a note that starts with `?`. No plausible match: a new ID with `?`.
- **The same drawing elsewhere is not the same ID.** Games place one drawing in many spots, turned, mirrored, scaled, started later. A copy gets its own ID and says so in `look`: "same drawing as S03, turned 90°, one picture later".

Then say for every family of five marks or more how the crowd moves **together**. This is the evidence that tells one painted card from many particles:

| `moves` | The pictures show |
|---|---|
| `["whole", "…"]` | the marks keep their arrangement. The bunch grows, turns or shifts as one, and a single mark grows with it |
| `["slides", "…"]` | the outline that holds them stays. The marks run along inside, appear at one end and vanish at the other |
| `["own", "…"]` | each goes its own way, at its own speed, or dies at its own moment |
| `["unsure", "…"]` | two pictures or fewer, or too fast to follow. Say which |

- Give the crowd an **outline track**, a container that covers in every picture exactly what the crowd covers: the fan of a burst, the arc of a slash, the ring.
- Follow **at least six marks spread over the whole crowd**, starting with the odd ones: the longest, the bent one, the pair that touches.
- Keep every box tight to the same edge of the mark, so that growth from 8 to 11 px is real.

### 6. Render, look, report

```sh
python scripts/render.py INPUT_DIR SCRATCH/manifest.json                # write the step. More than 60 pictures: add --quality 92
python scripts/render.py INPUT_DIR SCRATCH/manifest.json --plan         # revision: take the current manifest out of the page
```

Open the page at step BBox. The colour of a box says new, continuing, returning or just missing, the buttons filter by it, a click shows that ID in the pictures before and after. Go through every picture, zoom into the dense areas with the boxes on and off, and fix shifted, doubled and missing boxes. Run the four `sweep.py` checks once more on the final manifest, then the gate.

Tell the user to reload the page. Report counts per picture, what is new and missing from one to the next, details found inside containers, and everything uncertain. Keep what was seen apart from what is guessed.

## Gotchas

- Foam filed as a spark is later built as a spark. Thrown water is `spray`, never `spindle`.
- Strokes on a slash, a ring or a whirl that get a new ID on every picture: check whether the outline stands still. Then they are marks sliding inside it, `slides`.
- Tiles, floor lines or outlines that bend for a few pictures although nothing is drawn there: give the bent area its own box (type `Warp`). It is an invisible part, and `bend.py scan` of `vfx-parts` finds the ones the eye missed.
- What only the back or the top view shows is lost first, and nobody misses it until the build is turned.
- A bunch that comes back turned or mirrored, three spikes with the same spacing four times round a ring, is one card used again. Say so in `look`.

## Files

| Read | When |
|---|---|
| [references/manifest.md](references/manifest.md) | step 2, before writing the first entry |
| [references/inside-big-shapes.md](references/inside-big-shapes.md) | step 3, with the tiles open |
| [references/families.md](references/families.md) | step 4 |
| [references/experience/water.md](references/experience/water.md) | the pictures show water, foam or another thrown liquid |

Every script has `--help`. What a script prints and the pictures it writes go into this step's record on the page by themselves, so let a command write its picture. `scripts/grid.py` is an optional browser ruler over an enlarged region.
