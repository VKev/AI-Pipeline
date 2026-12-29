# Manifest format

**Kind:** Method (file format).

Read this in step 2, before writing the manifest. The renderer validates and displays what you wrote, it detects nothing. The example has three pictures, one stroke family and one mass family. It is cut short, so the renderer still prints LOOK for the shapes left undescribed here.

```json
{
  "title": "Burst",
  "notes": "Camera stands still. Faint specks carry a question mark.",
  "files": ["1.png","2.png","3.png"],
  "tracks": [
    {"id":"S01","type":"Spark","name":"Main streak","boxes":[[81,74,4,9],[80,60,4,8],null]},
    {"id":"B01","type":"Beam","name":"Beam body","boxes":[null,[20,40,90,30],null]},
    {"id":"B02","type":"Lightning","name":"Electric tongue in the body","in":"B01","look":"White-blue stroke, swollen belly, hooked tip, outer edge crisp","boxes":[null,[44,48,14,11],null]},
    {"id":"D01","type":"Rock","name":"Left chip","boxes":[null,[43,95,7,6],[31,92,6,5,"?May be another stone."]]},
    {"id":"V01","type":"Smoke","name":"Long wisp on the right","look":"One S bend, tip split in two","boxes":[null,[100,30,30,44],[104,22,34,52]]},
    {"id":"V02","type":"Smoke","name":"Short wisp over the shoulder","look":"Bends one way, one long hole near the tip","boxes":[null,[70,20,18,24],[72,14,20,28]]},
    {"id":"V03","type":"Ice shell","name":"Shell round the body","solid":true,"boxes":[null,[62,70,50,60],[62,70,50,60]]}
  ],
  "families": [
    {"id":"bolt-blue","name":"Thick blue lightning","kind":"bolt","ids":["B02"],"width":[3,10],"colours":["#58a6ff","#ffffff"],"moves":["slides","Beam outline stands still on pictures 2 and 3, the tongue runs to the right"],
     "anatomy":{"root":"Grows out of the beam shell, narrow root","body":"White, 1:3 thin to thick, pieces slightly curved","kink":"Swollen, triangular web, a spur","branch":"One or two, half as thick as the body","tip":"Pointed, split in three once","halo":"Deep blue, 4 px close to the stroke"}},
    {"id":"wisp","name":"Vapour round the target","kind":"plume","ids":["V01","V02"],"count":2,"rhythm":"One wisp twice as long as the other, nothing on the left",
     "anatomy":{"root":"Thick, melts into the ice shell","body":"Widest at one third","twist":"One S bend","holes":"Two long holes in the outer half","tip":"Split in two, torn","films":"Two films, the front one with a crisp edge","grain":"Fine snow dust and a few large flakes"},
     "joins":[{"to":"V03","how":"Root blurs into the rim of the shell, no gap"}]}
  ],
  "skip": [{"image":2,"box":[96,40,14,12],"why":"Armour of the character, not the effect."}]
}
```

| Key | Rule |
|---|---|
| `files` | names relative to `INPUT_DIR`, in time order |
| `tracks[].id` | short and unique: 1 to 12 letters, digits, `-` or `_` |
| `tracks[].type` | `Spark` for detached sparks, otherwise what the effect shows |
| `tracks[].boxes` | one entry per file: `null` or `[left, top, width, height, optional note]`. Positive whole pixels from the upper left, after EXIF orientation, inside the picture. Two tracks of one type may not have the same box in one picture |
| note | starts with `?` only for an uncertain observation or identity |
| `tracks[].in`, `look` | the container of a detail, and one line on how it is drawn |
| `tracks[].solid` | `true` on a large box that really is one plain shape |
| `tracks[].count` | how many specks one box stands for when they cannot be followed one by one |
| `families` | strokes and masses in one list. Kinds and pieces: [families.md](families.md) |
| `families[].moves` | `[whole \| slides \| own \| unsure, what was seen in which pictures]`, for every family of five marks or more |
| `families[].edge` | width of the edge in file pixels, from `sweep.py count`. 1 to 2 is crisp, 3.5 and more is soft |
| `skip` | a spot that is not part of the effect, with the reason |

The states on the page (first picture, new, continuing, returning after a gap, in every picture, just missing, absent, uncertain) come out of the boxes. They are not written.
