---
name: vfx-parts
description: Finds the parts of a VFX from pictures or video. One part is one emitter or one mesh with one material, however many marks its texture holds, so a burst of forty sparks can be one billboard, one mesh or one emitter and is still ONE part. Measures between pictures whether marks move as one painted card, slide as a texture on a mesh that stays put, or fly as separate particles, then groups parts into components (gathering, muzzle, beam, impact, ground) with a reason for every split, a count of quads or meshes per part, one box per part on every picture, and what the reference uses again. Use for tách part VFX, nhóm part, chia hoặc gộp component, bao nhiêu part, cái này là 1 part hay nhiều part, nhiều hạt nhưng thật ra là 1 billboard hay 1 mesh, breakdown VFX thành layer hay emitter, component nào được dùng lại, or as the pipeline step after vfx-bbox and before vfx-motion. Analysis only, it builds nothing. Which way a card faces, which mesh and which UV is vfx-3d, how it is drawn is vfx-texture.
compatibility: Python 3.10+ with Pillow, numpy and opencv-python. The sibling vfx-* skill folders must sit next to this one. An optional library of finished effects on disk improves the comparison.
---

# VFX Parts

Answers one question: **what is the smallest number of emitters and meshes that draws this effect, and what does each one carry in its texture?**

This step is the heart of the pipeline. Every part gets its own forces, its own shape in 3D, its own drawing, shader, clock and review in the steps that follow, so one wrong split is paid for seven times.

| | |
|---|---|
| Reads | step BBox of `INPUT_DIR/.output/vfx-pipeline-visualization.html`, with its gate passed. Missing: run `vfx-bbox` first. Part comes before Motion: parts are settled on the picture alone |
| Writes | step Part of the same page. Make no other HTML, never change the images or the earlier steps |
| Plan file | `SCRATCH/parts.json`, outside `.output` |
| Gate | `python ../vfx-pipeline-visualization/scripts/gate.py parts INPUT_DIR --save`. `vfx-motion` cannot write before it passes |
| Next | `vfx-motion`, which uses the component IDs written here |

Keep every bbox ID. Write names, reasons and notes in the user's language. The UI is Vietnamese. Script paths are relative to this skill.

Two levels come out of it:

- **Component** (`groups`): what a player can name and what hangs on one place.
- **Part**: one emitter or one mesh with one material. Everything that its texture, its mask and its shader can draw belongs to it.

And two numbers per part, which are never the number of bbox IDs:

| Key | Says | Example: 40 sparks burst from one point |
|---|---|---|
| `carrier` | what one quad or mesh already carries | `card`, `sheet`, `cluster`, `grains`, `trail`, `solid` or `light` |
| `copies` | how many quads or meshes are alive together | 1 card with 40 sparks painted on it · 5 cards with a bunch of 8 each · 40 particles. **One part in all three cases** |

The result is an expected build, not a recovered project file, so say what was seen, what was measured and what is assumed. Here only note what the picture shows: solid, mesh or camera facing sheet is decided by `vfx-3d`, how the texture is drawn by `vfx-texture`, how the shader animates it by `vfx-animation`.

## Knowledge, method, experience

The line **Kind** at the top of every reference says which one it is:

| Kind | What it is | How to use it |
|---|---|---|
| **Knowledge** | true for VFX in general | always follow it |
| **Method** | a procedure, technique, tool or file format that works for many effects | follow it when its "read this when" fits |
| **Experience** | learnt from one finished effect, or counted in the library of one game. Inside a general file it is marked *(EXP: source)* | a starting point when the effect at hand has the **same material or type**. Measure again on the reference before settling |

Where experience disagrees with the user or with a measurement on the reference, drop the experience. **The effects already built in this project are old versions and may be wrong.** Analyse from the reference pictures of the effect at hand. Never copy parts, forms, forces or numbers from another effect's page, and never cite one as evidence. If none fits the material, work from knowledge and method, do not borrow numbers from another material. Water band, foam or thrown liquid: [references/experience/water.md](references/experience/water.md).

## Workflow

Copy this checklist and tick it off:

- [ ] 1. Plan drafted or recovered, component IDs kept
- [ ] 2. Three to six finished effects of the same kind looked at, when a library is there
- [ ] 3. Components settled, the main one first
- [ ] 4. Per component: inventory on enlarged pictures, **`one.py` run, everything one texture can hold merged into one part**, and only then split where a texture cannot do it
- [ ] 5. `carrier`, `copies`, `holds` on every part, every detail has a home: own part, `painted`, or `exclude`
- [ ] 6. Strokes, heroes, joins and stack written
- [ ] 7. Pairs compared for reuse
- [ ] 8. `parts.py check` without BAD, every doubt looked at on the picture
- [ ] 9. Rendered, verified on the page
- [ ] 10. Every big part looked at row by row (`gate.py eye`), note written, gate passed, reported

### 1. Draft

```sh
python scripts/parts.py init INPUT_DIR SCRATCH/parts.json    # new analysis
python scripts/parts.py plan INPUT_DIR SCRATCH/parts.json    # revision: recover the plan of the page and edit that
```

`init` writes a mechanical first grouping and `parts.tsv`, a table with images seen, size, elongation, step per image, tone and colour of each ID. The draft has no reasons and will not render. It also runs the measurement of [references/one-part.md](references/one-part.md): lines `one card? 33 IDs move as one drawing` and the note `ĐO:` on every drafted part are the first thing to read, because the draft groups by type and size and therefore **splits too much**. The component IDs you settle here are used by every later step: they build and review the effect one component at a time under the same names.

Read [references/plan-format.md](references/plan-format.md) before editing the file.

### 2. Compare with finished effects

If a library folder is available (this project uses `D:/Brainstorm/AsuraJang/.output/arena-modules-unity/Docs/visualization/vfx/library`), look at three to six effects of the same kind before deciding. Read only. Note which visual layers they separate, how long each lives and how many copies one part emits.

```sh
python scripts/library.py find LIB exp
python scripts/library.py sheet LIB SCRATCH/sheet.png PS_Yeoul_RAtk_Bullet_Exp_01_SG PS_Kaisachi_Ultimate_02_SG
```

Without the library, rely on [references/split-rules.md](references/split-rules.md) and leave `like` empty.

### 3. Components first

Read [references/components.md](references/components.md). Two attachment points, or two jobs at one place, are two components. Finish one component before the next, the one that carries the main idea first.

Before a component gets its own inventory, ask whether it is an earlier one at another place: [references/reuse.md](references/reuse.md) says how to see that one component, part or drawing is used in several places.

### 4. Inventory, then merge and split

Decide on the real pixels. View every image at native size, then enlarge each dense region four times and go down the inventory list in [references/components.md](references/components.md). Judge look, not the bbox type or ID prefix. Spark, streak and debris types are only hints.

1. **Read [references/one-part.md](references/one-part.md) before the first split, every time.** It holds the rule, what a texture can hold, the seven carriers, and sixteen published effects with what they were really built from.
2. Inventory: inside a component, sweep in this order: flash and core, glow and light, main body, dark shell or smoke, attached spikes, rings, detached particles, solid debris, ground marks, residue. Skip what is not there. This is a list of **what is visible**, not of parts.
3. **Measure who travels together.**

   ```sh
   python scripts/one.py find  INPUT_DIR                                        # IDs that move as one drawing
   python scripts/one.py test  INPUT_DIR SCRATCH/parts.json                     # verdict per part
   python scripts/one.py sheet INPUT_DIR SCRATCH/one.jpg V05,V09 SCRATCH/parts.json   # look at it
   python scripts/one.py scroll INPUT_DIR 437,421 826,247 --from 24 --to 96 --out SCRATCH/k.png   # texture sliding in a beam: speed, repeat
   ```

   Then look at two neighbouring pictures yourself and answer in this order: does the outline stay while marks run inside it (`sheet`)? do the marks keep their arrangement and grow with it (`card`)? does the same small bunch come back at other angles (`cluster`)? does each mark go its own way (`grains`)?
4. **Merge everything into one part, then make every further part earn its place.** Ask for each pair: could one texture with a mask, a colour ramp, erosion and a scroll draw both? Yes means one part. Many marks, several colours, several sizes, gaps, several stroke families: none of these is a reason to split.
5. **Split** when a texture on the same quad or mesh cannot do it: another clock that erosion cannot mask, another motion law, another surface, another anchor, covering dark against adding light, in front of **and** behind something, a deliberate copy. Codes and thresholds: [references/split-rules.md](references/split-rules.md). Name the part it is separated from. When all you have is `look`, `size` or a different hue, write `apart`: what one texture could not do.
6. **When a picture changes completely on every frame**, first find out whether it is one card that is redrawn (flipbook) or several layers on different clocks: [references/peel-layers.md](references/peel-layers.md) with `scripts/peel.py sheet` on birth, peak and fade. Layers that lie over each other: [references/overlap.md](references/overlap.md) with `scripts/cover.py table`. It says for every part in which picture it stands alone, what lies over it elsewhere, and warns when nobody owns a patch. Compare the same place across images. One ID may change nature, for example a hot spike that cools into a grey wisp: assign image ranges with `T01@1-3` and `T01@4`.
7. Look for layers that have no bbox: glow, light on the ground, distortion, screen flash. Measure them against an image without the effect when the camera is static. Add an inferred part only with that evidence. Give it explicit `boxes` and a note.
8. **One part is the set of pixels that cool along one curve.** Read the same spot over the pictures, cream, orange, red, char. A rim that goes the same way earlier is the same part, and so is a halo that is a fixed fraction of its core. A needle that is still yellow when the lump under it is red is another part only when it also outlives the lump or leaves it: a ramp with a second threshold cools two regions of one drawing at different times.
9. **What looks like two things may be one thing at two ages.** A fire tongue that narrows into a wavy brown streak is one part with a width curve, not a tongue and a streak.

### 5. Lose nothing between the box and the build

Whatever has no part here will be missing in the effect, and an effect built only from containers looks flat. Every track that bbox marks with `in`, plus everything visible that bbox forgot, gets one of three homes:

| Home | When |
|---|---|
| `painted` on the part that carries it, and named in its `holds` | **the default**: it moves, grows and fades with the carrier, or slides inside its outline. Give the IDs and how they are drawn |
| its own part | a texture on the carrier cannot do what it does |
| `exclude` with the reason | containers, duplicates, background and unresolved marks |

Every observation must have exactly one owner. If more than a few details are missing from the BBox step, fix that first with `vfx-bbox` (`sweep.py`).

### 6. Describe strokes, heroes, joins, stack

1. **`style`**: silhouette, thick to thin ratio, number of tones from dark to light with their hues, which edge is crisp and which is lost. The texture itself will be grey and coloured by the shader, so hues here are a reading of the picture, not an instruction to paint in colour. `form` (cylinder, cone, sphere shell, ring, ribbon) and `surface` are optional first guesses that `vfx-3d` and `vfx-texture` will test. Write them only when the outline shows it.
2. **Every stroke family is named somewhere.** Electric lines and energy rays are the easiest thing to lump together and the first thing a viewer misses. Take the families of the BBox step. On a `card`, `sheet` or `cluster` several families may be painted into one texture: then `holds` names each family by its code and says how many strokes of it, so that the drawing step forgets none. As `grains`, one emitter places one kind of stroke: two families that fly separately are two parts, or one part with an atlas when they share clock and motion.
3. **`pieces`** for each part: how `root`, `body`, `kink`, `branch`, `tip` and `halo` are made, for every piece the family has. A bolt is one painted stroke placed from point to point, not a bent strip: a strip has flat corners and an even width.
4. **Heroes, joins, stack** (section 4 of [references/components.md](references/components.md)). `hero` marks what a viewer remembers, `joins` says where separated parts must meet, `stack` on a group says what covers what. **Every part also gets its `order`** (small is behind). The texture step cuts the part that is on top away before it reads the one below, so a wrong order puts two parts into one texture. Pieces that ride on a body (embers on an arrow, foam on a band) are in **front** of it: check on a picture where both are visible, not from habit.

5. **`stages`** for every hero that lives through three pictures or more: `{"birth": ..., "peak": ..., "fade": ...}`, the silhouette at each moment, what is in front of it and what shows through it. A ball that is a white dome at birth and a torn shell four frames later is two drawings. Decided from one bright frame, it comes out right in that frame only.

### 7. Find what is used more than once

A reference is often a few sources placed many times: the same burst on three targets, one foam drawing turned and mirrored at four spots, one strip on two arcs. Read [references/reuse.md](references/reuse.md) and compare the parts in pairs: without colour, on the same long axis, mirrored, and at the same **age** instead of in the same picture. Decide by odd marks (a notch, a hole, a hook), not by the outline.

Write every find in `reuse` with its level, its source, every place it appears and what changes there. Parts keep their own clock and place, they only share the source. When nothing is shared, say in `reuseNote` which pairs were compared.

### 8. Check, fix, repeat

```sh
python scripts/parts.py check INPUT_DIR SCRATCH/parts.json --sheet SCRATCH/members.png
```

| Output | Means | Do |
|---|---|---|
| it stops | unknown, unassigned or doubly assigned observations | fix the plan |
| `BAD … carrier`, `copies`, `holds` | a part does not say what one quad carries, how many quads there are, or what is painted on one | write it. The number of IDs is not the answer |
| `BAD … Ghi là … mà đo ra …` | the plan says particles and the pictures show one card, or the other way round | open `one.py sheet`, change `carrier`, or write `against`: what the machine got wrong |
| `Cùng chỗ, cùng lúc, cùng blend với …` | two parts that one texture could probably hold | merge them, or write `apart` with the ID of the other one and what one texture could not do |
| `card` lines | `14 ID → 1 × một tấm`: how the crowd of IDs shrank | read them all. A line whose copies equal its number of IDs is a suspect |
| `BAD` (others) | a large shape that nobody described, a mass family without a part or without a hero, different wisps under one drawing, a join that nobody carries. Stops `render` too | go back to `vfx-bbox` and describe the shape. There is no note that silences it: these were passed over once and the smoke of a whole effect came out as cotton |
| a doubt | size spread above what one emitter holds, hot and dark mixed, late births, several motion roles, interrupted parts, near-identical neighbours | look at each on the image. Fix the plan, or keep it and explain in `merge` or `note`. Do not regroup only to silence a line |
| `family` | where every stroke family went | several unlike families ending in one part, or `NO PART`, means the small strokes were lost |
| `reuse` | each source and the places it goes to | a `copy` REVIEW line names parts of one family that were never compared |
| details count | own part, painted, left out | `details inside containers: 0` or a REVIEW line about a large box without detail means the inventory is not finished, whatever the part count says |

Then challenge the result four times:

1. Put the enlarged picture next to the part list and point at every visible stroke: if no part or painted note answers for it, add one.
2. Open the member sheet and ask for every part which two members look least alike, then move the odd one or correct the reason.
3. For every pair of neighbours ask whether one texture, or one emitter with random ranges, could draw both. If you cannot say what would go wrong, merge them.
4. Run `scripts/cover.py sheet INPUT_DIR SCRATCH/cover.jpg ID,ID` for every hero and look: the part alone, and the same part with what lies over it. A shape that belongs to two IDs, or to none, is a split that is still missing.

Compare the part count with the recipes and with the sixteen effects in [one-part.md](references/one-part.md#sixteen-effects-taken-apart-by-their-makers): a slash is two to five parts, a hit four to nine, a rich explosion about a dozen. Above that, go through the `split` reasons again before anything else.

### 9. Render, verify, report

```sh
python scripts/parts.py render INPUT_DIR SCRATCH/parts.json --library LIB
```

`render` writes the Part step into the shared page and marks the later steps as older than this one when they exist. Tell the user to reload the page. Open it at the **Part** step: check every image, select each part, use Tách riêng to see only its pixels, and read the whole-to-parts table row by row for members that do not belong.

Then pass the gate. It finds the clear mistakes, two clocks inside one part, but on eight effects it caught only about a third of wrong merges. The rest is your eye:

```sh
G=../vfx-pipeline-visualization/scripts/gate.py
python $G parts INPUT_DIR                     # which part holds two clocks
python $G see   INPUT_DIR SCRATCH/two.png     # where the two clocks sit
python $G eye   INPUT_DIR SCRATCH/eye.png     # every big part, one row, by age
python $G eye   INPUT_DIR SCRATCH/eye.json    # {"CUT3": "petals of one cut; f235 cream, f239 orange, f241 red, lower petals later"}
python $G parts INPUT_DIR --save
```

A note names what is seen in which frame of that part: one thing or two, how it cools, what lies over it. How to read the gate: [gates.md](../vfx-pipeline-visualization/references/gates.md).

Report the components, the parts by component, what is used again and where, the main reasons, inferred layers, uncertain splits and what was left out.

## Gotchas

- "There are so many of them" is the most common wrong reason to split. Count bunches that repeat and surfaces they lie on, not marks.
- Strokes that seem to fly along an arc, a ring, a beam or a whirl are usually a texture sliding on a mesh that does not move at all. Lay the first and the last picture over each other: if the outline matches, it is one `sheet`.
- "It changes every frame" has two answers: one card that plays a flipbook, or several layers on different clocks. `peel.py` tells them apart, the part count does not.
- One box can hold two parts. Thick orange claws and thin yellow spikes burst from one point at one time, but the spikes were gone while the claws still curled in front of the smoke: another life and another depth, so two parts. With the same life they would have been one drawing.
- Embers that ride on a moving body look like boiling noise. The body slides on, the embers stay in the world. Follow the body from picture to picture: what keeps its outline and falls behind is a part of its own, in front of the body.
- A cluster with one dark half is usually two clusters of a different age. Lay out the ages first ([overlap.md](references/overlap.md#two-clusters-of-a-different-age-in-one-box)).
- A trail that cools to dark red **in front of** the fire is easily read as a gap in the fire.
- The same drawing placed at three spots has three clocks. Read each spot alone, a box around all three mixes them.
- Bright does not mean additive. Fire, flashes and sparks are normally `alpha-hdr`.
- Water and foam pieces are not sparks: a part of `spindle` strokes asks about tails, nobody then asks where the holes open.
- The same object under two IDs in neighbouring pictures is not reuse. Repair the track in `vfx-bbox`.
- Under 8 inventory lines for the main component means only the containers were counted.
- Part IDs must differ from every bbox ID.

## Scripts

Run scripts with `INPUT_DIR`: what they print and the pictures they write go into this step's record on the page by themselves ([how it is kept](../vfx-pipeline-visualization/SKILL.md#hồ-sơ-của-từng-bước)). When a command can write a picture, let it, so the user sees what you looked at.

| Script | Use |
|---|---|
| `scripts/parts.py` | `init`, `plan`, `check`, `render`: the plan and the Part step |
| `scripts/one.py` | `test`: per part one card, one mesh with a sliding texture, or separate pieces. `find`: IDs that travel as one drawing. `sheet`: the earlier picture laid over the later one with the move that was found |
| `scripts/peel.py` | `sheet`: a picture taken apart into core, body, line, dark, glow, stay. `curve`: birth, peak, death, size and strength of each layer as ready curves |
| `scripts/cover.py` | `table`: for every part the picture where it stands alone, what lies over it, patches nobody owns. `sheet`: the same as pictures |
| `scripts/library.py` | `find`, `sheet`: look at finished effects of the library |

Every command has `--help`.
