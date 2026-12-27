---
name: vfx-parts
description: Splits a VFX into big components (gathering, muzzle, beam, impact, ground) and then into the parts an artist would build, one emitter or mesh with one material each, with a reason for every split, one box per part on every picture, and a list of what the reference uses again in several places. Use for tách part VFX, nhóm part, chia hoặc gộp component, bo bbox theo part, breakdown VFX thành layer hay emitter, component nào được dùng lại và dùng ở đâu, or as the pipeline step after vfx-motion and before vfx-3d. Analysis only, it builds nothing. Whether a part becomes a solid, a mesh or a billboard is vfx-3d, how it is drawn is vfx-texture.
compatibility: Python 3.10+ with Pillow. The sibling vfx-* skill folders must sit next to this one. An optional library of finished effects on disk improves the comparison.
---

# VFX Parts

Answers one question: **which layers would an artist build, and why is each one separate?**

| | |
|---|---|
| Reads | steps BBox and Motion of `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Missing: run `vfx-bbox`, then `vfx-motion` first |
| Writes | step Part of the same page. Make no other HTML, never change the images or the earlier steps |
| Plan file | `SCRATCH/parts.json`, outside `.output` |
| Next | `vfx-3d` |

Keep every bbox ID. Write names, reasons and notes in the user's language. The UI is Vietnamese. Script paths are relative to this skill.

Two levels come out of it:

- **Component** (`groups`): what a player can name and what hangs on one place.
- **Part**: one emitter or one mesh with one material. Everything in it shares texture, geometry, blend, clock, motion law, attachment and draw layer.

The result is an expected build, not a recovered project file, so say what was seen, what was measured and what is assumed. Here only note what the picture shows: solid, mesh or camera facing sheet is decided by `vfx-3d`, how the texture is drawn by `vfx-texture`, how the shader animates it by `vfx-animation`.

## Knowledge, method, experience

The line **Kind** at the top of every reference says which one it is:

| Kind | What it is | How to use it |
|---|---|---|
| **Knowledge** | true for VFX in general | always follow it |
| **Method** | a procedure, technique, tool or file format that works for many effects | follow it when its "read this when" fits |
| **Experience** | learnt from one finished effect, or counted in the library of one game. Inside a general file it is marked *(EXP: source)* | a starting point when the effect at hand has the **same material or type**. Measure again on the reference before settling |

Where experience disagrees with the user or with a measurement on the reference, drop the experience. If none fits the material, work from knowledge and method, do not borrow numbers from another material. Water band, foam or thrown liquid: [references/experience/water.md](references/experience/water.md).

## Workflow

Copy this checklist and tick it off:

- [ ] 1. Plan drafted or recovered, IDs of the Motion components kept
- [ ] 2. Three to six finished effects of the same kind looked at, when a library is there
- [ ] 3. Components settled, the main one first
- [ ] 4. Per component: inventory on enlarged pictures, then merge and split
- [ ] 5. Every detail has a home: own part, `painted`, or `exclude`
- [ ] 6. Strokes, heroes, joins and stack written
- [ ] 7. Pairs compared for reuse
- [ ] 8. `parts.py check` without BAD, every doubt looked at on the picture
- [ ] 9. Rendered, verified on the page, reported

### 1. Draft

```sh
python scripts/parts.py init INPUT_DIR SCRATCH/parts.json    # new analysis
python scripts/parts.py plan INPUT_DIR SCRATCH/parts.json    # revision: recover the plan of the page and edit that
```

`init` writes a mechanical first grouping and `parts.tsv`, a table with images seen, size, elongation, step per image, tone and colour of each ID. The draft has no reasons and will not render. The big components of the 3D motion become the groups. Keep those IDs, the later steps build and review the effect one component at a time under the same names.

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

1. Inside a component, sweep in this order: flash and core, glow and light, main body, dark shell or smoke, attached spikes, rings, detached particles, solid debris, ground marks, residue. Skip what is not there.
2. Read [references/split-rules.md](references/split-rules.md): the merge test, the nine split reasons with their codes, the thresholds and typical recipes per kind of effect.
3. **Merge by default** when **silhouette**, motion law and clock agree. Many particles are not a reason to split. Same material is not the same look: wisps, panes and arms that a viewer can tell apart are listed one by one in `shapes`, or split.
4. **Split** when at least one reason in the rules file holds, and name the part it is being separated from.
5. **One particle is one piece**: a patch of foam, one wisp, one flame. The members of the part are its pieces, so 34 patches are 34 members and later 34 particles, each with its own outline and its own clock. One particle that carries five patches moves and dies as one stamp.
6. Compare the same place across images. One ID may change nature, for example a hot spike that cools into a grey wisp. Assign image ranges to different parts with `T01@1-3` and `T01@4`.
7. Look for layers that have no bbox: glow, light on the ground, distortion, screen flash. Measure them against an image without the effect when the camera is static. Add an inferred part only with that evidence. Give it explicit `boxes` and a note.

### 5. Lose nothing between the box and the build

Whatever has no part here will be missing in the effect, and an effect built only from containers looks flat. Every track that bbox marks with `in`, plus everything visible that bbox forgot, gets one of three homes:

| Home | When |
|---|---|
| its own part | it has its own clock, outline, light or repeats elsewhere |
| `painted` on the part that carries it | it only slides along with the carrier. Give the IDs and how they are drawn |
| `exclude` with the reason | containers, duplicates, background and unresolved marks |

Every observation must have exactly one owner. If more than a few details are missing from the BBox step, fix that first with `vfx-bbox` (`sweep.py`) and render the motion again.

### 6. Describe strokes, heroes, joins, stack

1. **`style`**: silhouette, thick to thin ratio, number of tones from dark to light with their hues, which edge is crisp and which is lost. The texture itself will be grey and coloured by the shader, so hues here are a reading of the picture, not an instruction to paint in colour. `form` (cylinder, cone, sphere shell, ring, ribbon) and `surface` are optional first guesses that `vfx-3d` and `vfx-texture` will test. Write them only when the outline shows it.
2. **One stroke family, one part.** Electric lines and energy rays are the easiest thing to lump together and the first thing a viewer misses. Take the families of the BBox step. A part never mixes two of them, even when both are called lightning, sit in the same place and share a colour. The same family in two places may be two parts, one per attachment.
3. **`pieces`** for each part: how `root`, `body`, `kink`, `branch`, `tip` and `halo` are made, for every piece the family has. A bolt is one painted stroke placed from point to point, not a bent strip: a strip has flat corners and an even width.
4. **Heroes, joins, stack** (section 4 of [references/components.md](references/components.md)). `hero` marks what a viewer remembers, `joins` says where separated parts must meet, `stack` on a group says what covers what.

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
| `BAD` | a large shape that nobody described, a mass family without a part or without a hero, different wisps under one drawing, a join that nobody carries. Stops `render` too | go back to `vfx-bbox` and describe the shape. There is no note that silences it: these were passed over once and the smoke of a whole effect came out as cotton |
| a doubt | size spread above what one emitter holds, hot and dark mixed, late births, several motion roles, interrupted parts, near-identical neighbours | look at each on the image. Fix the plan, or keep it and explain in `merge` or `note`. Do not regroup only to silence a line |
| `family` | where every stroke family went | several unlike families ending in one part, or `NO PART`, means the small strokes were lost |
| `reuse` | each source and the places it goes to | a `copy` REVIEW line names parts of one family that were never compared |
| details count | own part, painted, left out | `details inside containers: 0` or a REVIEW line about a large box without detail means the inventory is not finished, whatever the part count says |

Then challenge the result three times:

1. Put the enlarged picture next to the part list and point at every visible stroke: if no part or painted note answers for it, add one.
2. Open the member sheet and ask for every part which two members look least alike, then move the odd one or correct the reason.
3. For every pair of neighbours ask whether one emitter with random ranges could draw both.

Compare the part count with the recipes. Far outside the usual range means a second look, not a quota.

### 9. Render, verify, report

```sh
python scripts/parts.py render INPUT_DIR SCRATCH/parts.json --library LIB
```

`render` writes the Part step into the shared page and marks the later steps as older than this one when they exist. Tell the user to reload the page. Open it at the **Part** step: check every image, select each part, use Tách riêng to see only its pixels, and read the whole-to-parts table row by row for members that do not belong.

Report the components, the parts by component, what is used again and where, the main reasons, inferred layers, uncertain splits and what was left out.

## Gotchas

- Bright does not mean additive. Fire, flashes and sparks are normally `alpha-hdr`.
- Water and foam pieces are not sparks: a part of `spindle` strokes asks about tails, nobody then asks where the holes open.
- The same object under two IDs in neighbouring pictures is not reuse. Repair the track in `vfx-bbox`.
- Under 8 inventory lines for the main component means only the containers were counted.
- Part IDs must differ from every bbox ID.

## Scripts

| Script | Use |
|---|---|
| `scripts/parts.py` | `init`, `plan`, `check`, `render`: the plan and the Part step |
| `scripts/library.py` | `find`, `sheet`: look at finished effects of the library |

Every command has `--help`.
