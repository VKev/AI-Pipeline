---
name: vfx-bbox
description: Labels every visible component and every distinguishable spark of a VFX in ordered frames, sprite sequences, video frames or game screenshots, with a tight bounding box, a stable ID, a stroke or mass family, and whether it is new, continuing, missing or uncertain in each picture. Use as the first step of any VFX breakdown, whenever the user gives reference pictures of an effect to analyse or rebuild, and for bbox, phân tích thành phần VFX, đếm hoặc theo dõi từng spark mới hay cũ, bước 1 của quy trình VFX, or when a later step finds a detail that nobody boxed. Annotation and tracking only. Grouping into parts is vfx-parts, movement is vfx-motion.
compatibility: Python 3.10+ with Pillow, numpy and scipy (opencv-python only for frames.py, playwright only for the optional grid.py). The sibling vfx-* skill folders must sit next to this one.
---

# VFX BBox

Answers one question: **what is in each picture, and which of it is the same thing as in the picture before?**

| | |
|---|---|
| Reads | the pictures in `INPUT_DIR`, in natural filename order unless the user gives another order |
| Writes | steps Ảnh ref and BBox of `INPUT_DIR/.output/vfx-pipeline-visualization.html`, the one page all VFX skills share. This skill creates it, or replaces only these two steps. Make no other HTML |
| Working file | `MANIFEST.json` (UTF-8) in a scratch folder, outside the input folder and outside `.output` |
| Next | `vfx-motion`. Every later step refers to the IDs written here, so keep them stable |

`INPUT_DIR` holds the pictures of **one** effect. Folders of other effects next to it are not part of the job: do not read or change them. Exclude generated output, unrelated images and UI. Keep sources intact. Use the user's language for annotations. The UI is Vietnamese. Script paths are relative to this skill.

**Why the care:** whatever has no box here never becomes a part and never gets built.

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

- [ ] 1. Sources inspected (video: every frame taken out): camera, enlargement, leftovers, scenery
- [ ] 2. Each picture inventoried on its own
- [ ] 3. Inside of every big shape swept with enlarged tiles
- [ ] 4. `sweep.py gaps` reports 0 spots
- [ ] 5. Every stroke in a family, `sweep.py lines` clean
- [ ] 6. Every mass described, `sweep.py soft` clean
- [ ] 7. IDs matched between neighbouring pictures, both directions
- [ ] 8. Manifest rendered into the page
- [ ] 9. Verified on the page, then reported

### 1. Inspect the sources

**The reference is a video:** take out **every** frame, never a sparse sample. The tip of a sweep, the moment a piece snaps and the fade are measured between neighbouring frames. Cut only what lies before and after the attack.

```sh
python scripts/frames.py CLIP.mp4 INPUT_DIR            # optional: --from 0.4 --to 1.6 (seconds)
```

Frame n is at n / fps seconds. Write the fps it prints into `notes`.

Look at every source at full size. Check camera, scale, background and visible effect boundaries. Record native pixel coordinates after EXIF orientation. Compare static landmarks before treating displacement as motion. Five answers go into `notes`, because every later step inherits a mistake made here:

1. **Does the camera move?** For a video or a frame sequence measure it before drawing any box.

   ```sh
   python scripts/steady.py INPUT_DIR
   ```

   It matches the scenery of every frame with the last one and says whether the camera moved, how far and when. If near and far scenery grow by different amounts, the camera travels, it is not a zoom. A moving camera that nobody noticed is read as "the ring grows" or "the spark drifts", and every later step repeats the mistake.
2. **Are there leftovers of an earlier attack?** Look at the first frame. A clip cut out of a fight often starts with foam or light that this attack did not cause. Give them their own type and a note, so that no later step launches them with this one.
3. **Was the picture enlarged?** `python ../vfx-animation/scripts/life.py scale INPUT_DIR` (`sweep.py` prints the same note). A 454 px video saved at 1362 px has three file pixels per source pixel. A strand thinner than one source pixel shows as a soft grey smear. It is a thin crisp strand, not a wide soft one: give strand widths in **source pixels** and say so.
4. **Does the reference show the same attack from more than one camera?** Several clips, a second screenshot, a camera that travels around. List every view in `notes` with its direction in words, and take the frames of each clip out into its own folder. Boxes and IDs belong to **one** main view, the one the game shows: a second set of IDs for the same things would break every later step. But go through the other views in step 2 as well, at the birth, the peak and the fade: a stroke, a thin film or a dust ring that only another view shows gets an ID too, with `?` where the main view hides it and the name of the view in its note. The other views are not spare material. `vfx-motion` measures depth with them (`../vfx-motion/references/several-views.md`) and `vfx-creator` compares the build with each of them.
5. **What stands still in every picture?** White dots on the grass that never move are flowers. Mark them as scenery, not as drops.

### 2. Inventory each picture on its own

- Separate detached sparks, attached streaks, individual pieces of debris, flame, smoke, shockwaves, ground effects and other visible elements. Adapt types to the actual VFX. Include faint peripheral or near-ground particles.
- Never replace several distinguishable particles with a group box, but do the large shapes first: a hundred boxed dots do not make up for a wisp nobody described.
- The box of a body ends where the body ends. A halo, mist or light around it is **not dropped**: it gets a track of its own and a `haze` family, with how far it reaches and how it ends. Whatever nobody writes down here is never built, and a missing haze is the first thing a viewer calls "different".
- Specks that cannot be followed one by one go into one track with `"count"`: how many there are. Never group silently: "a few sparks" is later built as five where the picture shows a hundred.
- For an aggregate and its parts clearly name both levels, and never stop at the aggregate.
- Keep doubtful background points in a separate type.
- Do not hallucinate boxes under occlusion.

### 3. Sweep the inside of every big shape

This is where details get lost: a box around a beam, a ring or a flash says nothing about the lightning, curls and brush strokes painted inside it. A box that holds other visible shapes is a container. Everything a person can point at inside it needs its own ID as well.

```sh
python scripts/sweep.py tiles INPUT_DIR MANIFEST.json SCRATCH/tiles --image 2 --rect 690 330 540 270
```

This writes overlapping tiles enlarged four times, plain on the left and with the current boxes on the right. Read [references/inside-big-shapes.md](references/inside-big-shapes.md), then look at every tile and walk through its list.

Give each detail `in`, the ID of its container, and `look`, one line on how it is drawn: shape, thick and thin, which edge is crisp, colours from dark to light. Many like marks may share one ID when their box and `look` describe the group. Large separate strokes may not.

The manifest keys are in [references/manifest.md](references/manifest.md). Read it before writing the first entry.

### 4. Let the script look for what is left

```sh
python scripts/sweep.py gaps INPUT_DIR MANIFEST.json --sheet SCRATCH/gaps.png
```

It lists bright, busy spots that only a container covers, and draws them on one sheet. Go through all of them. Either box the detail, or put the spot in `skip` with the reason, for example the character, the scenery, or a plain gradient. Set `"solid": true` on a large box that really is one plain shape. **Repeat until it reports 0 spots.** The script measures contrast, not meaning, so a clean run does not replace the tiles.

### 5. Sort every stroke into a family

Read [references/strokes.md](references/strokes.md): nine kinds, how to tell them apart, and the six pieces to describe (`root`, `body`, `kink`, `branch`, `tip`, `halo`).

```sh
python scripts/sweep.py lines INPUT_DIR MANIFEST.json --sheet SCRATCH/lines.png
```

It measures width and colours, reports families that mix two kinds, and lists strokes without a family. Look at the sheet row by row: the member that does not fit its row goes elsewhere.

### 6. Describe every mass as carefully as a stroke

Read [references/masses.md](references/masses.md): ten kinds, the pieces each one needs, and `count`, `rhythm`, `joins`. Thrown water and foam are `spray`, never `spindle`.

```sh
python scripts/sweep.py soft INPUT_DIR MANIFEST.json --base 1 --sheet SCRATCH/soft.png
```

`gaps` looks for contrast and never sees smoke or frost. `soft` compares with the picture that has no effect (`--base`, camera standing still) or with the wide surroundings, lists soft regions that nobody described, and prints LOOK for masses without anatomy, copied looks, wisps that share a line, foam filed as sparks, pieces nobody followed over two pictures, and marks that never move. **Continue until both report nothing**, or put a region in `skip` with the reason.

Then measure what the eye skips:

```sh
python scripts/sweep.py count INPUT_DIR MANIFEST.json --base 1
```

It compares the number of specks in every picture with what the boxes account for, and measures how wide the edge of every large shape is. Write that width in the family as `edge` (file pixels). It is not a video artefact as long as other lines in the same picture are crisp: then the soft shape was painted soft, and `vfx-texture` must not draw it with hard edges.

### 7. Match IDs between neighbouring pictures

Compare adjacent images in both directions.

- Pair conservatively using projected trajectory, angle, local shape, intensity, size and neighborhood. Keep the same ID through clear motion or a real position reversal. One box per ID per frame. Do not reuse an ID just for proximity.
- Flag doubtful links and newly visible but ambiguous specks with a note beginning with `?`. For uncertain identity without a plausible match allocate a distinct ID with a `?` note.
- Keep a gap when absent. Reuse a returning ID only if supported. Record split/merge relations in notes and give distinct fragments separate IDs. Review the entire lifespan for inconsistent assignments.
- **The same drawing elsewhere is not the same ID.** Games place one drawing in many spots: turned, mirrored, scaled, recoloured, started later. When a shape repeats odd marks of another one (a notch, a hole, a hook), give it its own ID and say so in `look`: "cùng hình với S03, xoay 90°, trễ 1 ảnh". One object that moved keeps its ID, a copy at another place never does. `vfx-parts` collects these remarks in `reuse`.

What each state means:

| State | On the page | Means |
|---|---|---|
| baseline | Mốc | in the first frame |
| new | Mới | first visible after baseline, not necessarily emitted then |
| continuing | Cũ | visible in consecutive frames |
| returning | Trở lại | requires a gap |
| persistent | Xuyên suốt | visible in every frame |
| missing | Vừa mất | in the previous picture, not in this one |
| absent | Vắng | not in this picture |
| `?` | Chưa rõ | uncertain. Independent of visibility, it can overlap any observed state |

### 8. Render

```sh
python scripts/render.py INPUT_DIR MANIFEST.json          # write the BBox step
python scripts/render.py INPUT_DIR MANIFEST.json --plan   # take the current manifest out of the page
```

For a revision start from `--plan`, so that IDs stay stable: every later step refers to them. When the boxes change, later steps stay in the page and are marked as older than this one. The page embeds the original images and needs no server.

### 9. Verify and report

Open the page, step BBox, then "Bảng BBox" for the full table.

- Check source count/order and every frame. Test filtering by type and state, the full inventory, a tracked ID across images, and a missing or uncertain case if present.
- Zoom into dense areas to review every small box and its neighbors, compare with overlays off, and fix shifted labels, double counts and missed sparks.
- Run `sweep.py gaps`, `sweep.py soft`, `sweep.py lines` and `sweep.py count` once more on the final manifest and keep its count per image for the report.

Tell the user to reload the page. Report the output path, counts by frame, the `sweep.py` count per image next to the number of details found inside containers, what is missing since the previous picture, the full inventory including absent IDs, and material ambiguity. Distinguish observed coordinates from any hypotheses.

## Gotchas

- Do not generate in-betweens or change the art. That is not this step.
- Things that only the back or the top view shows are the first to be lost. Nobody misses them until the build is turned.
- A detail that `gaps` cannot see (smoke, frost, a dark mark) is still a detail. Eyes on the tiles decide, the script only reminds.
- A soft edge explained away as compression. Compare it with the crispest line in the same picture before saying so.
- Foam filed as a spark is later built as a spark. A group box over twenty pieces cannot be animated later.
- Keep scratch data out of `.output`.

## Scripts

| Script | Use |
|---|---|
| `scripts/frames.py` | take every frame out of a video |
| `scripts/steady.py` | did the camera move. With `--effect` it solves the 3D camera path for `vfx-creator` |
| `scripts/sweep.py` | `tiles`, `gaps`, `lines`, `soft`, `count`: find what the boxes missed |
| `scripts/render.py` | validate the manifest and write the BBox step, or `--plan` to take it out |
| `scripts/grid.py` | optional browser based ruler over an enlarged region |

`families.py` is a module with the kinds and pieces, not a command. Every command has `--help`.
