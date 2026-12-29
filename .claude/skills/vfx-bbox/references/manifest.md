# Manifest format

**Kind:** Method (file format).

Read this before writing `MANIFEST.json`. The assistant supplies the inspected annotations. The renderer validates and displays them, it does not detect objects. Example with three source files, one stroke family and one mass family. It is cut short to show every key, so the renderer still prints LOOK for the shapes left undescribed here:

```json
{
  "title": "Burst",
  "notes": "Hạt mờ có dấu hỏi.",
  "files": ["1.png","2.png","3.png"],
  "tracks": [
    {"id":"S01","type":"Spark","name":"Tia chính","boxes":[[81,74,4,9],[80,60,4,8],null]},
    {"id":"B01","type":"Beam","name":"Thân beam","boxes":[null,[20,40,90,30],null]},
    {"id":"B02","type":"Sét","name":"Lưỡi điện trong thân","in":"B01","look":"Nét trắng lam, bụng phình, đầu móc, mép ngoài sắc","boxes":[null,[44,48,14,11],null]},
    {"id":"D01","type":"Đá","name":"Mảnh trái","boxes":[null,[43,95,7,6],[31,92,6,5,"?Có thể là viên khác."]]},
    {"id":"V01","type":"Khói","name":"Luồng dài bên phải","look":"Vặn chữ S một lần, ngọn chẻ hai","boxes":[null,[100,30,30,44],[104,22,34,52]]},
    {"id":"V02","type":"Khói","name":"Luồng ngắn trên vai","look":"Cong một chiều, một lỗ dài gần ngọn","boxes":[null,[70,20,18,24],[72,14,20,28]]},
    {"id":"V03","type":"Vỏ băng","name":"Vỏ quanh thân","solid":true,"boxes":[null,[62,70,50,60],[62,70,50,60]]}
  ],
  "families": [
    {"id":"bolt-blue","name":"Sét lam dày","kind":"bolt","ids":["B02"],"width":[3,10],"colours":["#58a6ff","#ffffff"],"moves":["slides","Vỏ beam đứng yên ở ảnh 2, 3; lưỡi điện chạy dần sang phải"],
     "anatomy":{"root":"Mọc từ vỏ beam, gốc thắt","body":"Trắng, dày mỏng 1:3, khúc hơi cong","kink":"Phình, có màng tam giác, mấu thừa","branch":"Một hai nhánh mảnh bằng nửa thân","tip":"Nhọn, có chỗ chẻ ba","halo":"Lam đậm, ôm sát 4 px"}},
    {"id":"wisp","name":"Luồng hơi quanh đích","kind":"plume","ids":["V01","V02"],"count":2,"rhythm":"Một luồng dài gấp đôi luồng kia, bên trái trống",
     "anatomy":{"root":"Dày, tan vào vỏ băng","body":"Rộng nhất ở 1/3","twist":"Vặn chữ S một lần","holes":"Hai lỗ dài ở nửa ngoài","tip":"Chẻ hai, rách","films":"Hai màng, màng trước mép sắc","grain":"Bụi tuyết mịn và vài bông lớn"},
     "joins":[{"to":"V03","how":"Gốc nhòe vào mép vỏ, không có khe"}]}
  ],
  "skip": [{"image":2,"box":[96,40,14,12],"why":"Áo giáp nhân vật, không phải hiệu ứng."}]
}
```

| Key | Rule |
|---|---|
| `files` | names relative to the input directory, in time order |
| `tracks[].id` | short, unique, alphanumeric: 1 to 12 letters, digits, `-` or `_` |
| `tracks[].type` | use `Spark` for detached sparks, otherwise what the effect shows |
| `tracks[].boxes` | one entry per file, `null` or `[left, top, width, height, optional note]`. Positive whole numbers in pixels measured from the upper left, inside the picture. Two tracks of one type may not have the same box in one picture |
| note | prefix with `?` only for an uncertain observation or identity |
| `tracks[].in`, `look` | the container of a detail, and one line on how it is drawn |
| `tracks[].solid` | `true` on a large box that really is one plain shape |
| `tracks[].count` | how many specks one box stands for, when they cannot be followed one by one |
| `families[].edge` | width of the edge in file pixels, from `sweep.py count`. 1 to 2 is crisp, 3.5 and more is soft |
| `families` | strokes: [strokes.md](strokes.md), masses: [masses.md](masses.md). Both forms go into this one list |
| `families[].moves` | `[whole \| slides \| own \| unsure, what was seen in which pictures]`: how the marks of a crowd move together. For every family of five marks or more, meaning in step 7 of the skill |
| `skip` | a spot that is not part of the effect, with the reason |

`in`, `look`, `solid`, `families` and `skip` are optional for the renderer, but an effect with containers or strokes is not finished without them. The viewer can export the manifest for further revisions.
