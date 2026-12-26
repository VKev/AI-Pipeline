---
name: vfx-pipeline-visualization
description: Quản lý trang HTML duy nhất chứa cả quy trình dựng một VFX (.output/vfx-pipeline-visualization.html) mà mọi skill VFX cùng ghi vào, từ ảnh ref, bbox, motion 3D, part, 3D, texture, animation tới shader, nhịp, ghép lớp. Xem trang đã có bước nào, bước nào cũ hoặc lệch, chạy skill nào tiếp; gom các báo cáo HTML rời của bản cũ vào một trang; viết lời giải thích từng part; kiểm và chụp trang. Dùng khi cần chạy cả quy trình phân tích VFX từ đầu tới cuối, hỏi "tới bước nào rồi", "part này làm thế nào", "quy trình dựng effect này ra sao", breakdown, tutorial, build sheet, xem motion 3D của effect, gom báo cáo vào một trang, hoặc trang hiển thị lỗi. Không tự phân tích hay dựng effect, việc đó là của skill từng bước.
---

# VFX Pipeline Visualization

Cả quy trình chỉ có **một tệp HTML**: `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Mỗi skill làm xong bước của mình thì tự ghi vào đó, người dùng tải lại trang trong trình duyệt là thấy. Không skill nào ra HTML riêng, và không cần chạy skill này để trang cập nhật.

| Thứ tự chạy | Skill | Bước trên trang | Trả lời |
|---|---|---|---|
| 1 | `vfx-bbox` | 1 Ảnh ref, 2 BBox | trong ảnh có những gì, vật nào là vật cũ |
| 2 | `vfx-motion` | 3 Motion | lực chính, vật cứng, phản lực, đường bay 3D |
| 3 | `vfx-parts` | 4 Part | chia component lớn, gộp và tách part |
| 4 | `vfx-3d` | 5 3D | khối 3D, mesh, hay mesh quay về camera |
| 5 | `vfx-texture` | 6 Texture | cần texture không, nét gì, hình gì, việc nào của shader |
| 6 | `vfx-animation` | 7 Animation | part nào động nhờ shader đổi texture, kỹ thuật nào |
| 7 | `vfx-creator` | 8 Shader, 9 Nhịp, 10 Ghép lớp | effect chạy được |
| 8 | skill này | lời giải thích ở mọi bước, màn Toàn quy trình | vì sao chọn cách đó |

Bước chưa có dữ liệu thì trang ghi phải chạy skill nào. Bước 5, 6, 7 cho đổi qua lại giữa **bản phân tích** và **bản dựng** khi vfx-creator đã ghi. Bước 8–10 do runtime của vfx-creator vẽ trực tiếp từ thông số thật.

## Xem đang ở đâu

```sh
python scripts/pipeline.py status INPUT_DIR
```

In bước nào xong, bước nào chưa, bước nào cũ, và skill chạy tiếp.

- **`cũ hơn`**: bước trước nó vừa được sửa sau khi bước này làm. Vẫn xem được. Mở `plan` của skill đó, soát phần bị ảnh hưởng, ghi lại.
- **`KHÓA`**: bộ ảnh, bộ hộp hoặc danh sách part đã đổi nên dữ liệu không còn khớp. Phải chạy lại skill đó.

Người dùng muốn cả quy trình thì chạy lần lượt theo bảng trên, mỗi skill đọc hướng dẫn riêng của nó. **Xong một bước thì báo một dòng để họ tải lại trang**, rồi làm bước kế, đừng đợi đủ hết mới báo. Người dùng chỉ hỏi một bước thì chỉ chạy bước đó và những bước nó cần.

### Hình mất ở bước nào

```sh
python scripts/pipeline.py trace INPUT_DIR            # hoặc thêm ID họ, ID part
```

Mỗi họ khối trong ref (khói, vỏ, sàn, nhũ, xoáy, đầu gậy, bàn tay) một đoạn: đếm được mấy, part nào nhận, dạng gì, texture riêng hay mượn, đổi hình bằng gì, bao nhiêu hạt lúc dựng, đã giống ref chưa. Người dùng nói "chỗ này không giống ref" thì chạy lệnh này trước, sửa ở **bước đầu tiên bị đứt**, rồi chạy lại các bước sau. Sửa thẳng ở bước dựng thì lần sau vẫn sai.

Giữa hai bước, cầm ảnh ref hỏi lại một câu: *hình này còn nguyên số lượng, dáng ngoài, chỗ nối không?* Chưa thì chưa sang bước kế, dù `check` không báo gì.

### Thư mục có báo cáo rời của bản cũ

```sh
python scripts/pipeline.py import INPUT_DIR
```

Gom `vfx-bbox.html`, `vfx-motion.html`, `vfx-parts.html`, `vfx-creator.html` và lời của trang quy trình bản cũ vào trang chung. Bước nào trang đã có thì giữ bản trong trang. Không xóa tệp rời nào; trang quy trình bản cũ được đổi tên thành `.v1.html`. Người dùng muốn bỏ các tệp rời thì để họ tự xóa.

## Viết lời giải thích

Mỗi skill đã ghi "vì sao" của bước mình. Lời ở đây nối các bước lại cho một part, và nói phần chỉ biết được sau khi dựng. Làm khi `vfx-creator` đã ghi bước của nó.

```sh
python scripts/pipeline.py init  INPUT_DIR TAM/story.json          # in số thật của từng part, từng lớp, ghi khung
python scripts/pipeline.py story INPUT_DIR TAM/story.json          # đưa lời vào trang, in mục còn thiếu
python scripts/pipeline.py story INPUT_DIR TAM/story.json --take   # lấy lời đang có trong trang ra để sửa
```

Để `TAM` ngoài `.output`. Trang đã tự hiện số hạt, curve, texture, blend, mã shader: viết lại các số đó là thừa. Mỗi part cần bốn mục, mỗi mục một tới ba câu:

| Mục | Trả lời |
|---|---|
| `mesh` | vì sao khối, mesh hay tấm quay về camera, đặt chân ở đâu |
| `texture` | hình đến từ đâu, vì sao cần từng đó ô, ô nào để trống và vì sao |
| `shader` | màu đi thế nào theo độ xám và theo tuổi, vì sao alpha hay add |
| `timing` | khung nào mạnh nhất, vào bằng gì, ra bằng gì, nối với lớp nào |

Thêm `anim`, `motion`, `part`, `stack` khi có điều đáng nói: kỹ thuật động đổi so với bản phân tích, ref vẽ sai nên phải bỏ, tắt lớp này thì mất gì.

- Nên: "Khoét từ rìa vào bằng nhiễu to, mép mềm dần, nên tan từ từ chứ không vỡ lốm đốm."
- Không nên: "Dùng curve dp.x từ 1 về 0 với life 3,9." Người xem đã thấy curve đó ngay bên dưới.

Giữ cho lời đúng:

- Mọi con số trong lời phải có trong kết quả của `init` hoặc trong trang. Mốc của curve là phần của đời hạt, nhân với `life` mới ra giây.
- Phân biệt đo được với tự đặt. Ảnh tĩnh không cho biết chiều sâu, giây, blend, đường bay giữa hai ảnh. Chỗ nào bản dựng tự chọn thì nói là bản dựng chọn.
- Viết cho người dựng VFX đọc lần đầu: câu ngắn, từ thường. Thuật ngữ giữ tiếng Anh khi đó là tên trong công cụ (alpha, HDR, UV).

```json
{
  "title": "Quy trình dựng …",
  "lead": "một câu: từ gì tới gì",
  "hero": 2,
  "stand": { "HIT": [0.2, 1.8, -1.6] },
  "adopt": { "PT10": "PT05" },
  "textures": { "hit-spike": "Vẽ mới theo ảnh 3" },
  "steps": { "all": "…", "ref": "…", "bbox": "…", "motion": "…", "part": "…", "mesh": "…", "texture": "…", "anim": "…", "shader": "…", "timing": "…", "stack": "…" },
  "parts": { "PT06": { "mesh": "…", "texture": ["đoạn 1", "đoạn 2"], "shader": "…", "timing": "…", "stack": "…" } },
  "limits": ["giả định hoặc chỗ còn lệch chưa có trong ghi chú của vfx-creator"]
}
```

- `hero`: số thứ tự ảnh ref cho dải đầu trang. Bỏ trống thì lấy ảnh nhiều thành phần nhất.
- `stand`: điểm gắn của bước Motion đứng ở đâu trong bản dựng (mét), khi bản dựng đặt nó xa hoặc gần hơn. Đường bay và vector dời theo. `init` in vị trí hai bên để đối chiếu. Không sửa bước Motion vì chuyện này.
- `adopt`: `{"ID lớp": "PART"}`, giao một lớp cho part khác khi tên không khớp. Part `PT07` tự nhận `PT07`, `PT07b`, `PT07c`, và phần vẽ chung đọc từ bảng `details` của bản dựng, nên hiếm khi cần.
- `textures`: nguồn của từng texture, một câu.
- `steps`: điều riêng của effect này ở bước đó. Cách làm chung đã có trong `assets/steps.json`.
- `focus`, `close`: `[x0,y0,x1,y1]` theo phần của ảnh, khi khung nhìn tự chọn bị lệch.
- Part không có lớp riêng: ghi lý do vào `stack` của part đó.

## Kiểm và nhìn

```sh
python scripts/pipeline.py check INPUT_DIR
python scripts/pipeline.py shot  INPUT_DIR TAM/anh.png --step mesh --part PT06 --t 0.112
python scripts/pipeline.py shot  INPUT_DIR TAM/anh.png --step motion --t 4.6 --yaw 90 --pitch -20 --src built
python scripts/pipeline.py shot  INPUT_DIR TAM/anh.png --step texture --view plan
```

Tên bước: `all, ref, bbox, motion, part, mesh, texture, anim, shader, timing, stack`. `check` phải ĐẠT hết. Mục hỏng về dữ liệu thì sửa ở skill của bước đó. `check` không biết đẹp xấu, nên chụp thêm màn Toàn quy trình, mỗi bước một ảnh không chọn part, và ba part khác kiểu nhau ở bước `all`. Soát:

- `all` khi chọn part: mọi ô cùng chỉ một vật. Ô Ảnh ref và ô Ghép lớp lệch chỗ nghĩa là ID nối sai hoặc bản dựng đặt sai chỗ.
- Motion ở góc ref, 90°, 180° và từ trên: mũi tên lực chính nối đúng hai điểm gắn, vật cứng đứng đúng chỗ, phản lực đi ra từ mặt vật cứng, hạt không trôi khỏi nhân vật khi xoay.
- 3D: khối, mesh, tấm quay về camera tách nhau rõ khi xoay.
- Texture: che màu mà vẫn nhận ra effect, không texture nào có màu.
- Animation: bấm một kỹ thuật thì các part dùng nó sáng lên, part đứng yên thật sự đứng yên.
- Lời của part khớp với hình bên cạnh.

`build INPUT_DIR` vẽ lại trang bằng khung mới nhất và giữ nguyên dữ liệu: dùng khi khung trang (`assets/viewer.html`) vừa được sửa.

## Báo lại

Nêu đường dẫn trang, bước nào còn thiếu hoặc cũ và chạy skill nào, giả định lớn nhất. Trang nhúng ảnh ref và texture, nên nhắc nguồn texture nếu có cái trích từ game khác hoặc nhấc từ ảnh ref.

## Cho người sửa bộ skill

- Mọi skill ghi trang qua `scripts/book.py` (`Book(INPUT_DIR)`, `get`, `need`, `put`, `save`). Mỗi bước một thẻ dữ liệu, ảnh ref lưu một lần. Hai skill ghi hai bước khác nhau cùng lúc thì cả hai được giữ. Vì vậy tám thư mục skill phải nằm cạnh nhau.
- Thêm một bước: thêm khóa vào `SKILL`, `READS` trong `book.py`, `ORDER` trong `pipeline.py`, một mục trong `assets/steps.json`, một khung vẽ trong `assets/viewer.html`.
- Runtime của vfx-creator đổi cấu trúc thì script dừng và chỉ ra chỗ không khớp (`ANCHOR` trong `book.py`), không ra trang hỏng. Mã GLSL trên trang cắt từ chính runtime đó, không chép tay.
- Màu trên trang chỉ mang nghĩa pha (lóe, thân, tàn dư). Đổi ba màu này thì kiểm lại khả năng phân biệt cho người mù màu.
