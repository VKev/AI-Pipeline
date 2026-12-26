---
name: vfx-bbox
description: Analyze ordered VFX frames, sprite sequences or game screenshots. Label each visible component and each distinguishable spark with a tight bounding box and stable ID, compare new, continuing, persistent, missing and uncertain components, and write them as the BBox step of the one shared pipeline page in .output. First step of every VFX breakdown. Use for bbox, phân tích thành phần VFX, theo dõi từng spark mới hoặc cũ, bước 1 của quy trình VFX. Scope is annotation and tracking only.
---

# VFX BBox

Analyze the supplied images in chronological order. Default to natural filename order, use a user-specified order when provided. Exclude generated output, unrelated images and UI. Keep sources intact. Use the user's language for annotations. The UI is Vietnamese.

All VFX skills share one page, `INPUT_DIR/.output/vfx-pipeline-visualization.html`. This skill creates it, or replaces only its image and BBox steps. The user reloads the page to see each step appear. Make no other HTML.

## Inspect before matching

1. Inspect every source at full size. Check camera, scale, background and visible effect boundaries. Record native pixel coordinates after EXIF orientation. Compare static landmarks before treating displacement as motion.
2. First inventory each frame independently. Separate detached sparks, attached streaks, individual pieces of debris, flame, smoke, shockwaves, ground effects and other visible elements. Adapt types to the actual VFX. Include faint peripheral or near-ground particles. Never replace several distinguishable particles with a group box, but do the large shapes first: a hundred boxed dots do not make up for a wisp nobody described. Box visible bodies, not soft halos. For an aggregate and its parts clearly name both levels, and never stop at the aggregate. Keep doubtful background points in a separate type.
3. **Sweep the inside of every big shape.** This is where details get lost: a box around a beam, a ring or a flash says nothing about the lightning, curls and brush strokes painted inside it, and whatever has no box here never becomes a part and never gets built. A box that holds other visible shapes is a container. Everything a person can point at inside it needs its own ID as well.

   ```sh
   python scripts/sweep.py tiles INPUT_DIR MANIFEST.json SCRATCH/tiles --image 2 --rect 690 330 540 270
   ```

   This writes overlapping tiles enlarged four times, plain on the left and with the current boxes on the right. Look at every tile and walk through this list. Not finding a class is a fine answer, not looking is not.

   | Look for | Examples |
   |---|---|
   | outer edge | bands along the rim, a second lighter edge line, tongues that leave the rim |
   | interior masses | colour patches with their own border, films, dark gaps with a shape |
   | core | white axis, its thick and thin places, strands that leave it |
   | crossings | bright knots, webs where two strokes meet |
   | electricity | main bolt, branches, loops, soft networks, hooked tips |
   | curls and filigree | swirls, wrapped threads, engraved lines, glyphs |
   | rings | each strand, loose ends, broken arcs, hooks, the thick side |
   | small marks | dashes, ticks, flecks, dots, short parallel strokes |
   | both ends | how the shape starts and how it stops, what covers the joint |
   | around it | haze, coloured light on the surroundings, wisps, dust, patches of pattern |
   | smoke, mist | each wisp on its own: where it is rooted, where it twists, holes, torn end, overlapping films, dust inside |
   | ice, stone, armour on a body | silhouette, panes and their size, rim, where three rims meet, frosted and clear panes, shelves, bare patches |
   | things that hang or grow | groups, longest and shortest, empty stretches between groups, what joins them at the root |
   | the ground | outer edge and how far it reaches **towards the camera**, ridges thick to thin, texture between them, how it climbs onto what stands there |
   | props that hold the effect | staff head, claw, hand, weapon tip: their silhouette frames the light. Box them, do not skip them |

   Give each detail `in`, the ID of its container, and `look`, one line on how it is drawn: shape, thick and thin, which edge is crisp, colours from dark to light. Many like marks may share one ID when their box and `look` describe the group. Large separate strokes may not.

4. **Let the script look for what is left.**

   ```sh
   python scripts/sweep.py gaps INPUT_DIR MANIFEST.json --sheet SCRATCH/gaps.png
   ```

   It lists bright, busy spots that only a container covers, and draws them on one sheet. Go through all of them. Either box the detail, or put the spot in `skip` with the reason, for example the character, the scenery, or a plain gradient. Set `"solid": true` on a large box that really is one plain shape. Continue until it reports 0 spots. The script measures contrast, not meaning, so a clean run does not replace the tiles. `scripts/grid.py` is an optional browser based ruler.

5. **Sort every stroke into a family.** "Lightning" is not one thing. In one picture there may be a thick blue bolt, a hairline behind the ring, a soft pink arc and a hot fork with a coral rim. Each is drawn, moved and built differently, and one shared name turns all of them into the same flat zigzag. Enlarge each electric line, energy ray, thorn, ribbon and needle six times and sort by what you see, not by what it is called.

   | kind | Tell it by |
   |---|---|
   | `bolt` | sharp bends, long and short pieces mixed, filled webs at bends, spurs that overshoot, thin side branches |
   | `bend` | long curves with a few sharp bends, hooked branches |
   | `thread` | one or two pixels wide, straight pieces, no glow |
   | `fork` | two or three thin roots that join, swollen tip, coloured rim |
   | `thorn` | one spike, wide root, needle tip |
   | `ray` | a film that opens out, no crisp edge, a few bright strands inside |
   | `silk` | long curve, thick and thin, one crisp edge, loose strands |
   | `spindle` | detached, bright core, one blunt end, one long tail |
   | `mark` | glyphs, gems, ticks, engraved lines |

   Two strokes belong together only when kind, width, colours, root and tip all agree. For every family write the six pieces: `root` (what it hangs on, how it starts), `body` (thick and thin ratio, straight or curved), `kink`, `branch`, `tip`, `halo`. Write `none` when a piece is not there. An empty piece is one that nobody looked at, and the renderer refuses it.

   ```sh
   python scripts/sweep.py lines INPUT_DIR MANIFEST.json --sheet SCRATCH/lines.png
   ```

   It measures width and colours, reports families that mix two kinds, and lists strokes without a family. Look at the sheet row by row: the member that does not fit its row goes elsewhere.

6. **Describe every mass as carefully as a stroke.** What a viewer remembers is the smoke, the ice, the plate on the floor, not dot number 212. "Pale smoke, dissolving edge" builds a cotton ball. Give every large soft or solid shape a family with one of these kinds, enlarge it four times, and answer each piece from the picture. `none` is an answer, an empty piece is not.

   | kind | Pieces |
   |---|---|
   | `plume` a wisp with its own silhouette | root, body, twist, holes, tip, films, grain |
   | `haze` a formless veil | extent, density, edge, grain |
   | `swirl` a turning shape with countable arms | arms, pitch, body, centre, tip, gaps |
   | `shell` a coat on a body | outline, cells, rim, joint, window, thick, bare |
   | `crystal` a block with faces | outline, facets, edge, root, tip |
   | `hang` icicles, drips | clusters, lengths, root, body, tip, gaps |
   | `plate` a layer on the ground | outline, ridges, branch, grain, rim, join |
   | `dust` specks that belong together | grain, density, layers, carrier |
   | `prop` an object the effect hangs on | outline, hold, glow |

   A mass family also needs:
   - `count`: separate shapes in the picture. Later steps are compared with this number, so count, do not guess.
   - `rhythm`: how sizes, lengths and gaps are spread, and where there is **nothing**. "3 groups, 40 to 130 px, bare on the left" is a rhythm. "Many icicles" is not.
   - `joins`: `[{"to": "shell-ice", "how": "root melts into the rim, no gap"}]`. Parts that are separated later must still meet here. `[]` when it floats free.

   Wisps, panes, arms and plates are told apart by silhouette, so every box in such a family has its own `look`. Five wisps with five shapes are five boxes and five looks. Copying one line to nineteen cracks describes none of them.

   ```sh
   python scripts/sweep.py soft INPUT_DIR MANIFEST.json --base 1 --sheet SCRATCH/soft.png
   ```

   `gaps` looks for contrast and never sees smoke or frost. `soft` compares with the picture that has no effect (`--base`, camera standing still) or with the wide surroundings, lists soft regions that nobody described, and prints LOOK for masses without anatomy, copied looks and wisps that share a line. Continue until both report nothing, or put a region in `skip` with the reason.

7. Compare adjacent images in both directions. Pair conservatively using projected trajectory, angle, local shape, intensity, size and neighborhood. Keep the same ID through clear motion or a real position reversal. One box per ID per frame. Do not reuse an ID just for proximity. Flag doubtful links and newly visible but ambiguous specks with a note beginning with ?. For uncertain identity without a plausible match allocate a distinct ID with a ? note. Do not hallucinate boxes under occlusion. Keep a gap when absent. Reuse a returning ID only if supported. Record split/merge relations in notes and give distinct fragments separate IDs. Review the entire lifespan for inconsistent assignments.
8. First frame is the baseline. New means first visible after baseline, not necessarily emitted then. Continuing means visible in consecutive frames. Returning requires a gap. Persistent means visible in every frame. The viewer keeps uncertainty independent of visibility. A ? mark can overlap any observed state. Report missing since previous and the full inventory including absent IDs. Distinguish observed coordinates from any hypotheses. Do not generate in-betweens or change the art.

## Write the manifest

Create a temporary UTF-8 JSON manifest outside the input and output folders. The assistant supplies the inspected annotations. The renderer validates and displays them, it does not detect objects. Example with three source files and two IDs follows.

```json
{
  "title": "Burst",
  "notes": "Hạt mờ có dấu hỏi.",
  "files": ["1.png","2.png","3.png"],
  "tracks": [
    {"id":"S01","type":"Spark","name":"Tia chính","boxes":[[81,74,4,9],[80,60,4,8],null]},
    {"id":"B01","type":"Beam","name":"Thân beam","boxes":[null,[20,40,90,30],null]},
    {"id":"B02","type":"Sét","name":"Lưỡi điện trong thân","in":"B01","look":"Nét trắng lam, bụng phình, đầu móc, mép ngoài sắc","boxes":[null,[44,48,14,11],null]},
    {"id":"D01","type":"Đá","name":"Mảnh trái","boxes":[null,[43,95,7,6],[31,92,6,5,"?Có thể là viên khác."]]}
  ],
  "families": [
    {"id":"bolt-blue","name":"Sét lam dày","kind":"bolt","ids":["B02"],"width":[3,10],"colours":["#58a6ff","#ffffff"],
     "anatomy":{"root":"Mọc từ vỏ beam, gốc thắt","body":"Trắng, dày mỏng 1:3, khúc hơi cong","kink":"Phình, có màng tam giác, mấu thừa","branch":"Một hai nhánh mảnh bằng nửa thân","tip":"Nhọn, có chỗ chẻ ba","halo":"Lam đậm, ôm sát 4 px"}}
  ],
  "families (a mass)": [{"id":"wisp","name":"Luồng hơi quanh đích","kind":"plume","ids":["V01","V02"],"count":4,"rhythm":"Một luồng dài gấp đôi ba luồng kia, bên trái trống",
     "anatomy":{"root":"Dày, tan vào vỏ băng","body":"Rộng nhất ở 1/3","twist":"Vặn chữ S một lần","holes":"Hai lỗ dài ở nửa ngoài","tip":"Chẻ hai, rách","films":"Hai màng, màng trước mép sắc","grain":"Bụi tuyết mịn và vài bông lớn"},
     "joins":[{"to":"shell","how":"Gốc nhòe vào mép vỏ, không có khe"}]}],
  "skip": [{"image":2,"box":[96,40,14,12],"why":"Áo giáp nhân vật, không phải hiệu ứng."}]
}
```

Use short unique alphanumeric IDs. Each boxes array has one entry per file, null or [left, top, width, height, optional note]. Use positive dimensions in pixels measured from the upper left. Names in files are relative to the input directory. Use type Spark for detached sparks. `in`, `look`, `solid`, `families` and `skip` are optional for the renderer, but an effect with containers or strokes is not finished without them. Prefix a note with ? only for an uncertain observation or identity. The viewer can export the manifest for further revisions.

Run with Python 3 and Pillow, using the script path relative to this skill.

```sh
python scripts/render.py INPUT_DIR MANIFEST.json          # write the BBox step
python scripts/render.py INPUT_DIR MANIFEST.json --plan   # take the current manifest out of the page
```

For a revision start from `--plan`, so that IDs stay stable: every later step refers to them. When the boxes change, later steps stay in the page and are marked as older than this one. The page embeds the original images and needs no server.

## Verify

Open the page, step BBox, then "Bảng BBox" for the full table. Check source count/order and every frame. Test filtering by type and state, the full inventory, a tracked ID across images, and a missing or uncertain case if present. Zoom into dense areas to review every small box and its neighbors, compare with overlays off, and fix shifted labels, double counts and missed sparks. Run `sweep.py gaps`, `sweep.py soft` and `sweep.py lines` once more on the final manifest and report its count per image next to the number of details found inside containers. Report the output path, counts by frame and material ambiguity. Keep scratch data out of .output.
