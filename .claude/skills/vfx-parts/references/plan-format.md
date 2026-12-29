# Format of `parts.json` and `screen.json`

**Kind:** Method (file format).

Read this before editing the draft of `parts.py init` or `screen.py init`.

```json
{
  "title": "Explosion", "notes": "What the reader has to know.",
  "groups": [{"id": "HIT", "name": "Main blast", "why": "Hangs on the hit point, tells the destruction."}],
  "parts": [{
    "id": "V05", "group": "HIT", "name": "Fire body", "members": ["L01@1-3"],
    "shape": "Cluster facing the camera", "texture": "Rolling fire with many lobes", "blend": "alpha-hdr",
    "carrier": "card", "copies": 1, "holds": "the whole cluster: 9 lobes of fire, dark gaps between them, 12 short rays round the rim (family thorn)",
    "motion": "Opens fast, then slows", "clock": [1, 2.3, 3.9], "order": 6,
    "split": [["colour", "Emits light, V04 covers the background."], ["clock", "Dies before V04."]],
    "merge": "", "style": "Lobes of mixed size, five tones from dark red to yellow, outer edge crisp, inner edge lost",
    "painted": [{"ids": ["L01"], "how": "Almond shaped dark gaps between the lobes"}],
    "confidence": "high", "note": "", "like": []
  }, {
    "id": "V09", "…": "a stroke part also has",
    "pieces": {"root": "Anchored on the first point", "body": "Painted, narrows in the middle of each piece", "kink": "Painted: triangular web", "branch": "Painted, half as thick as the body", "tip": "Painted: pointed or split in three", "halo": "Shader, 4 px around the stroke"}
  }],
  "materials": [{"id": "FLOOR", "name": "Stone floor", "what": "floor", "finish": "satin", "why": "Soft streak below the fire in picture 3"}],
  "reuse": [], "reuseNote": "All pairs of one family compared, no shared drawing.",
  "exclude": [{"ids": ["X01@3-4"], "why": "Same box as K01."}]
}
```

## Keys of a part

| Key | Rule |
|---|---|
| `id` | differs from every bbox ID. The later steps use the same part ID |
| `group` | ID of its component |
| `members` | `ID`, `ID@2`, `ID@1-3` or `ID@1,4`, with picture numbers from 1 |
| `boxes` | optional, one `[left, top, width, height]` or null per picture, for inferred layers |
| `carrier` | required: `card`, `sheet`, `cluster`, `grains`, `trail`, `solid`, `light`, `warp`, `screen`. Meaning: [one-part.md](one-part.md#nine-carriers) |
| `light` | required for carrier `light`: `{"kind": "glow\|cast\|mirror", "from": [part IDs], "on": material ID, "why"}`. [light-and-surfaces.md](light-and-surfaces.md#write-it-down) |
| `warp` | required for carrier `warp`: `{"as": "object\|spot", "does": ["bend", "blur", "split", "invert", "tint"], "why"}`. [screen-and-warp.md](screen-and-warp.md#an-invisible-part-object-or-spot) |
| `copies` | required, except for `warp` and `screen`: quads or meshes alive together, a number or `[least, most]`. Not the number of IDs |
| `holds` | required for `card`, `sheet`, `cluster`: what is painted inside **one** of them, with counts and stroke family codes |
| `split` | `[code, reason]`, at least one, naming the neighbour. Codes: [one-part.md](one-part.md#what-forces-a-second-part) |
| `apart` | why one texture cannot hold this part and its neighbour, whose ID it names. Needed when they share place, time and blend and the split has only weak reasons |
| `against` | only when `check` measures something else than `carrier` says: what the measurement got wrong, seen on `one.py sheet` |
| `merge` | required when a part has several IDs: why they are one |
| `shape`, `texture`, `motion` | what the layer looks like and how it changes, in a few words |
| `style` | required for everything that is drawn: silhouette, thick to thin ratio, tones, which edge is crisp. The texture will be grey, so hues are a reading, not an instruction |
| `blend` | `additive`, `alpha`, or `alpha-hdr` for bright art drawn with alpha |
| `order` | 0 is furthest back |
| `clock` | start, peak, end in picture numbers, decimals allowed. Covers every picture where the part is seen |
| `painted` | details drawn into this part. Every ID in it is also a member |
| `pieces` | for stroke families: how `root`, `body`, `kink`, `branch`, `tip`, `halo` are made. A bolt is one painted stroke placed from point to point, not a bent strip |
| `hero`, `shapes`, `joins`, `stages` | [components.md](components.md#heroes-joins-and-stacks). `shapes` is one line per distinct silhouette. A mass family of the BBox step needs them wherever they apply |
| `confidence` | high when the pictures settle it, medium when another split is reasonable, low when the evidence is thin. Name the alternative in `note` |
| `unseen` | for a phase that was asked for but no picture shows: who asked for it. The part then has no members, its box says where it will happen, its clock may lie outside the pictures |
| `form`, `surface` | optional first guesses for `vfx-3d` and `vfx-texture`. `surface` is `[painted\|ramp\|noise\|shader\|mesh, reason]` |
| `like` | optional: `EFFECT_NAME#part_index` from a library sheet you have looked at. An analogue, not proof |
| `note` | when the drawing itself is flat, wrong or ugly, say so, and what must stay (shape, stroke) and what the build may change (direction, depth, facing) |

## Keys next to `parts`

| Key | Rule |
|---|---|
| `groups` | the components: `id`, `name`, `why`, optional `stack` |
| `materials`, `materialsNote` | the surfaces near the effect and their finish: [light-and-surfaces.md](light-and-surfaces.md#write-it-down) |
| `reuse`, `reuseNote` | [reuse.md](reuse.md#write-it-down) |
| `exclude` | containers, duplicates, background and unresolved marks, each with `why` |

## `screen.json`

```json
{"note": "Two waves: lock on and explosion. The middle stays clean.", "fps": 30,
 "effects": [
  {"id": "FX3", "kind": "invert", "name": "Negative frame at contact", "when": [[161, 1], [162, 0]], "hold": true,
   "params": {"gain": 1.35, "mono": 1, "keep": 1, "colorIn": "#ffe890", "colorOut": "#ff1478"}, "center": [0.52, 0.61],
   "seen": [161], "clean": 163, "parts": [], "reads": "Black turns yellow and pink for one frame, the core stays white", "why": "The hardest contact of the effect, only once",
   "proof": "Frame 161 is 0.65 bright, its neighbours 0.19 and 0.22", "confidence": "high"}],
 "skip": {"shake": "The camera stands still, the rim does not move"},
 "look": {"soft": "Soft textures, no streaks", "glow": "Bloom up to 40 px, the wide veil is part GL1"},
 "leave": {}}
```

| Key | Write |
|---|---|
| `kind`, `params` | from `screen.py kinds`. Weaker or stronger is set here, not in `when` |
| `when` | `[[picture number, strength 0–1], …]`, peak at 1, decimals allowed, 0 outside both ends |
| `hold` | `true` when it jumps and stays until the next point: negative, flash, two tones |
| `center` | `[across, down]`, 0–1 from the top left. Left out: the middle of its `parts` |
| `seen`, `clean` | the pictures that show it best, and the nearest one **without** it. The page runs the sample on that one |
| `parts` | the `warp` and `screen` parts that this effect runs |
| `at`, `force` | anchor and force of the 3D step. `screen.py settle` fills them in after `vfx-3d`, or write them yourself then |
| `with` | effects that always run together, so that `compare` puts them on one sample |
| `reads`, `why`, `proof` | what the viewer sees, why the effect needs it, the number or the thing seen |
| `added` | `true` when the reference does not have it and you add it on purpose |
| `fps` | when the pictures are consecutive video frames: durations and flashes can be checked before the 3D step |
| `skip` | every common kind that is not used, with the reason. `check` lists what is open |
| `look` | the two questions about the whole frame: [measure-screen.md](measure-screen.md#the-two-questions-of-look) |
| `leave` | a part that the 3D step calls `screen` and that is no screen effect, with the reason |
