# Format of `parts.json`

**Kind:** Method (file format).

Read this before editing the draft of `parts.py init`.

```json
{
  "title": "Explosion", "notes": "Điều người đọc cần biết.",
  "groups": [{"id": "HIT", "name": "Nổ chính", "why": "Gắn vào điểm trúng, kể sức phá."}],
  "parts": [{
    "id": "V05", "group": "HIT", "name": "Thân lửa", "members": ["L01@1-3"],
    "shape": "Cụm quay về camera, đổi ô", "texture": "Cụm lửa cuộn nhiều múi", "blend": "alpha-hdr",
    "carrier": "card", "copies": 1, "holds": "cả cụm 9 múi lửa, khe tối giữa múi, 12 tia ngắn quanh mép (họ thorn)",
    "motion": "Nở nhanh rồi chững", "clock": [1, 2.3, 3.9], "order": 6,
    "split": [["colour", "Tự phát sáng, còn V04 che nền."], ["clock", "Tắt trước V04."]],
    "merge": "", "style": "Múi to nhỏ lẫn lộn, năm tông đỏ tối tới vàng, mép ngoài sắc, mép trong mất dần",
    "painted": [{"ids": ["L01"], "how": "Khe tối hình hạnh nhân giữa các múi"}],
    "form": "Khối cầu dẹt, nhiều cụm lệch tâm", "confidence": "high", "note": "", "like": ["PS_Kaisachi_Ultimate_02_SG#16"]
  }, {
    "id": "V09", "…": "a stroke part also has",
    "pieces": {"root": "Neo vào điểm đầu", "body": "Vẽ sẵn, thắt giữa mỗi khúc", "kink": "Vẽ sẵn: màng tam giác", "branch": "Vẽ sẵn, mảnh bằng nửa thân", "tip": "Vẽ sẵn: nhọn hoặc chẻ ba", "halo": "Shader, 4 px ôm nét"}
  }],
  "reuse": [{"id": "R1", "name": "Mảng bọt xé", "level": "drawing", "source": "V05", "confidence": "medium", "same": "Cùng cổ hẹp ở 1/3 và móc ở ngọn",
    "uses": [{"part": "V05", "where": "sau vai"}, {"part": "V07", "where": "dưới chân", "change": {"rotate": -90, "scale": 1.4, "mirror": true, "delay": 1}}]}],
  "reuseNote": "Đã so các cặp cùng họ, chỉ V05 và V07 chung hình.",
  "exclude": [{"ids": ["X01@3-4"], "why": "Trùng hộp với K01."}]
}
```

## Keys of a part

| Key | Rule |
|---|---|
| `id` | must differ from every bbox ID. The later steps use the same part ID |
| `group` | ID of the component it belongs to |
| `members` | `ID`, `ID@2`, `ID@1-3` or `ID@1,4`, with image numbers from 1 |
| `boxes` | optional, one `[left, top, width, height]` or null per image, for inferred layers |
| `carrier` | required. `card`, `sheet`, `cluster`, `grains`, `trail`, `solid` or `light`: what one quad or mesh of this part already carries. Meaning and how to tell them apart: [one-part.md](one-part.md#seven-carriers) |
| `copies` | required. How many quads or meshes are alive together, a number or `[least, most]`. Not the number of IDs |
| `holds` | required for `card`, `sheet` and `cluster`: what is painted inside **one** of them, with counts and the codes of the stroke families. The drawing step works from this line |
| `apart` | why one texture cannot hold this part and its neighbour together. Name the neighbour's ID. Needed when they share place, time and blend and the split has only weak reasons (`look`, `size`, `colour`, `layer`) |
| `against` | only when `check` measures something else than `carrier` says: what the measurement got wrong, seen on `one.py sheet` |
| `shape`, `texture` | what the layer looks like in a few words |
| `blend` | `additive`, `alpha`, or `alpha-hdr` for bright art drawn with alpha |
| `order` | 0 is furthest back |
| `clock` | start, peak, end in image numbers, decimals allowed. It is an estimate, not seconds. It must cover every image where the part is seen |
| `unseen` | for a phase that was asked for but that no picture shows (the blast after the last picture). The part has no members, its box says where it will happen, its clock may lie outside the pictures, and `unseen` says who asked for it |
| `split` | `[code, reason]`, at least one. Give the visible or measured difference and the ID of the neighbour. Codes: [split-rules.md](split-rules.md#split-reasons) |
| `merge` | required when a part has several IDs |
| `confidence` | high when the images settle it, medium when another split is reasonable, low when the evidence is thin. Mention the alternative in `note` |
| `hero` | `true`. What it marks: [components.md](components.md#4-hero-shapes-joins-and-stacking) |
| `shapes` | one line per distinct silhouette |
| `joins` | `[{"to": "P57", "how": "…"}]`. A mass family of the BBox step needs `hero`, `shapes` and `joins` wherever they apply |
| `style` | required for a new plan: silhouette, thick to thin ratio, tones, which edge is crisp |
| `painted` | details drawn into this part, every ID in it must also be a member. The word means "drawn into the texture", never "coloured" |
| `pieces` | keys `root`, `body`, `kink`, `branch`, `tip`, `halo`: how each is made |
| `form`, `surface` | optional hints. `surface` is `[painted\|ramp\|noise\|shader\|mesh, reason]` |
| `like` | `EFFECT_NAME#part_index` from a sheet you have looked at. It is an analogue in role and look, not proof |
| `note` | when the drawing itself is flat, wrong or ugly, say so here and name what must stay (shape, colour, stroke) and what the build may change (direction, depth, facing). A part describes a layer to build, not a copy of the picture |

## Keys next to `parts`

| Key | Rule |
|---|---|
| `groups` | the components: `id`, `name`, `why`, optional `stack` |
| `reuse` | `level` is `component`, `part`, `drawing`, `mesh` or `noise`. `source` is a part ID, or a group ID for `component`. All keys: [reuse.md](reuse.md#write-it-down) |
| `reuseNote` | which pairs were compared |
| `exclude` | containers, duplicates, background and unresolved marks, each with `why` |
