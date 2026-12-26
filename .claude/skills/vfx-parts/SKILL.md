---
name: vfx-parts
description: Split a VFX reference into big components (gathering, muzzle, beam, impact, ground) and then into the parts an artist would build, from the BBox and Motion steps of the shared pipeline page. Merge tracked marks that share one emitter, separate those that need their own look, geometry, clock, motion, colour or attachment, redraw one bounding box per part on every image, and explain each split with rules measured on a library of finished effects. Use for tách part VFX, nhóm part, chia component, gộp component thành part, bo bbox theo part, breakdown VFX, phân tích layer/emitter from reference images; or as the step of the VFX pipeline after vfx-motion and before vfx-3d. Writes the Part step of the one shared HTML. Analysis only, it builds nothing. Run vfx-bbox and vfx-motion first if their steps are missing.
---

# VFX Parts

All VFX skills share one page, `INPUT_DIR/.output/vfx-pipeline-visualization.html`. This skill reads its BBox and Motion steps and writes the Part step. It creates no other HTML and never changes the images or the earlier steps. Keep every bbox ID. Write names, reasons and notes in the user's language. The UI is Vietnamese.

Two levels come out of it:

- **Component** (`groups`): what a player can name and what hangs on one place.
- **Part**: one emitter or one mesh with one material. Everything in it shares texture, geometry, blend, clock, motion law, attachment and draw layer.

The result is an expected build, not a recovered project file, so say what was seen, what was measured and what is assumed. Whether a part becomes a solid, a mesh or a camera facing sheet is decided by `vfx-3d`, how its texture is drawn by `vfx-texture`, how the shader animates it by `vfx-animation`. Here only note what the picture shows.

Read `references/components.md` first, then `references/split-rules.md`: the merge test, the nine split reasons with their codes, the thresholds and typical recipes per kind of effect.

## Draft

Needs Python 3.10+ and Pillow. Paths are relative to this skill. Keep plans outside the output folder. For a revision recover the plan of the page first and edit that.

```sh
python scripts/parts.py init INPUT_DIR SCRATCH/parts.json
python scripts/parts.py plan INPUT_DIR SCRATCH/parts.json
```

init writes a mechanical first grouping and parts.tsv, a table with images seen, size, elongation, step per image, tone and colour of each ID. The draft has no reasons and will not render. The big components of the 3D motion become the groups. Keep those IDs, the later steps build and review the effect one component at a time under the same names.

## Compare with finished effects

If a library folder is available (this project uses `D:/Brainstorm/AsuraJang/.output/arena-modules-unity/Docs/visualization/vfx/library`), look at three to six effects of the same kind before deciding. Read only. Note which visual layers they separate, how long each lives and how many copies one part emits.

```sh
python scripts/library.py find LIB exp
python scripts/library.py sheet LIB SCRATCH/sheet.png PS_Yeoul_RAtk_Bullet_Exp_01_SG PS_Kaisachi_Ultimate_02_SG
```

Without the library, rely on the rules file and leave `like` empty.

## Decide on the real pixels

1. **Components first**, with `references/components.md`. Two attachment points, or two jobs at one place, are two components. Finish one component before the next, the one that carries the main idea first.
2. **Inventory of the component.** View every image at native size, then enlarge each dense region four times and go down the list in the same file. Judge look, not the bbox type or ID prefix. Spark, streak and debris types are only hints.
3. Inside a component, sweep in this order: flash and core, glow and light, main body, dark shell or smoke, attached spikes, rings, detached particles, solid debris, ground marks, residue. Skip what is not there.
4. Merge by default when **silhouette**, motion law and clock agree. Same material is not the same look: wisps, panes and arms that a viewer can tell apart are listed one by one in `shapes`, or split. Many particles are not a reason to split. Split when at least one reason in the rules file holds, and name the part it is being separated from.
5. Compare the same place across images. One ID may change nature, for example a hot spike that cools into a grey wisp. Assign image ranges to different parts with `T01@1-3` and `T01@4`.
6. Look for layers that have no bbox: glow, light on the ground, distortion, screen flash. Measure them against an image without the effect when the camera is static. Add an inferred part only with that evidence. Give it explicit boxes and a note.
7. **Lose nothing between the box and the build.** Whatever has no part here will be missing in the effect, and an effect built only from containers looks flat. Every track that bbox marks with `in`, plus everything visible that bbox forgot, gets one of three homes: its own part, `painted` on the part that carries it (with the IDs and how they are drawn), or `exclude` with the reason. If more than a few details are missing from the BBox step, fix that first with `vfx-bbox` (`sweep.py`) and render the motion again.
8. **Describe the stroke.** `style`: silhouette, thick to thin ratio, number of tones from dark to light with their hues, which edge is crisp and which is lost. The texture itself will be grey and coloured by the shader, so hues here are a reading of the picture, not an instruction to paint in colour. `form` (cylinder, cone, sphere shell, ring, ribbon) and `surface` are optional first guesses that `vfx-3d` and `vfx-texture` will test. Write them only when the outline shows it.
9. **One stroke family, one part.** Electric lines and energy rays are the easiest thing to lump together and the first thing a viewer misses. Take the families of the BBox step. A part never mixes two of them, even when both are called lightning, sit in the same place and share a colour. The same family in two places may be two parts, one per attachment. For each part write `pieces`: how `root`, `body`, `kink`, `branch`, `tip` and `halo` are made, for every piece the family has. A bolt is one painted stroke placed from point to point, not a bent strip: a strip has flat corners and an even width.
10. **Name the heroes, the joins and the stack** (section 4 of `references/components.md`). `hero` marks what a viewer remembers, `joins` says where separated parts must meet, `stack` on a group says what covers what.
11. Put containers, duplicates, background and unresolved marks in `exclude` with the reason. Every observation must have exactly one owner.

## Plan format

```json
{
  "title": "Explosion", "notes": "Điều người đọc cần biết.",
  "groups": [{"id": "HIT", "name": "Nổ chính", "why": "Gắn vào điểm trúng, kể sức phá."}],
  "parts": [{
    "id": "V05", "group": "HIT", "name": "Thân lửa", "members": ["L01@1-3"],
    "shape": "Cụm quay về camera, đổi ô", "texture": "Cụm lửa cuộn nhiều múi", "blend": "alpha-hdr",
    "motion": "Nở nhanh rồi chững", "clock": [1, 2.3, 3.9], "order": 6,
    "split": [["colour", "Tự phát sáng, còn V04 che nền."], ["clock", "Tắt trước V04."]],
    "merge": "", "style": "Múi to nhỏ lẫn lộn, năm tông đỏ tối tới vàng, mép ngoài sắc, mép trong mất dần",
    "painted": [{"ids": ["L01"], "how": "Khe tối hình hạnh nhân giữa các múi"}],
    "form": "Khối cầu dẹt, nhiều cụm lệch tâm", "confidence": "high", "note": "", "like": ["PS_Kaisachi_Ultimate_02_SG#16"]
  }, {
    "id": "V09", "…": "a stroke part also has",
    "pieces": {"root": "Neo vào điểm đầu", "body": "Vẽ sẵn, thắt giữa mỗi khúc", "kink": "Vẽ sẵn: màng tam giác", "branch": "Vẽ sẵn, mảnh bằng nửa thân", "tip": "Vẽ sẵn: nhọn hoặc chẻ ba", "halo": "Shader, 4 px ôm nét"}
  }],
  "exclude": [{"ids": ["X01@3-4"], "why": "Trùng hộp với K01."}]
}
```

- members: `ID`, `ID@2`, `ID@1-3` or `ID@1,4`, with image numbers from 1. boxes: optional, one `[left, top, width, height]` or null per image, for inferred layers.
- shape, texture: what the layer looks like in a few words. blend: `additive`, `alpha`, or `alpha-hdr` for bright art drawn with alpha. order: 0 is furthest back.
- clock: start, peak, end in image numbers, decimals allowed. It is an estimate, not seconds. It must cover every image where the part is seen.
- split: `[code, reason]`, at least one. Give the visible or measured difference and the ID of the neighbour. merge: required when a part has several IDs.
- confidence: high when the images settle it, medium when another split is reasonable, low when the evidence is thin. Mention the alternative in note.
- hero, shapes, joins: `true`; one line per distinct silhouette; `[{"to": "P57", "how": "…"}]`. A mass family of the BBox step needs all three wherever they apply.
- style: required for a new plan. painted: details drawn into this part, every ID in it must also be a member. The word means "drawn into the texture", never "coloured". pieces: keys `root`, `body`, `kink`, `branch`, `tip`, `halo`.
- form, surface: optional hints. surface is `[painted|ramp|noise|shader|mesh, reason]`.
- When the drawing itself is flat, wrong or ugly, say so in note and name what must stay (shape, colour, stroke) and what the build may change (direction, depth, facing). A part describes a layer to build, not a copy of the picture.
- like: `EFFECT_NAME#part_index` from a sheet you have looked at. It is an analogue in role and look, not proof.
- Part IDs must differ from every bbox ID. The later steps use the same part ID.

## Check, render, verify

```sh
python scripts/parts.py check  INPUT_DIR SCRATCH/parts.json --sheet SCRATCH/members.png
python scripts/parts.py render INPUT_DIR SCRATCH/parts.json --library LIB
```

- check stops on unknown, unassigned or doubly assigned observations, then lists doubts: size spread above what one emitter holds, hot and dark mixed, late births, several motion roles, interrupted parts, and near-identical neighbours. Look at each on the image. Fix the plan or keep it and explain in merge or note. Do not regroup only to silence a line.
- BAD lines stop `render`: a large shape that nobody described, a mass family without a part or without a hero, different wisps under one drawing, a join that nobody carries. They were passed over once and the smoke of a whole effect came out as cotton. There is no note that silences them: go back to `vfx-bbox` and describe the shape.
- The `family` lines show where every stroke family went. Several unlike families ending in one part, or `NO PART`, means the small strokes were lost.
- The line before them counts details: own part, painted, left out. `details inside containers: 0` or a REVIEW line about a large box without detail means the inventory is not finished, whatever the part count says.
- Challenge the result three times. Put the enlarged picture next to the part list and point at every visible stroke: if no part or painted note answers for it, add one. Open the member sheet and ask for every part which two members look least alike, then move the odd one or correct the reason. For every pair of neighbours ask whether one emitter with random ranges could draw both.
- Compare the part count with the recipes. Far outside the usual range means a second look, not a quota.
- render writes the Part step into the shared page and marks the later steps as older than this one when they exist. Tell the user to reload the page. Open it at the **Part** step: check every image, select each part, use Tách riêng to see only its pixels, and read the whole-to-parts table row by row for members that do not belong.
- Report the components, the parts by component, the main reasons, inferred layers, uncertain splits and what was left out. The next step is `vfx-3d`.
