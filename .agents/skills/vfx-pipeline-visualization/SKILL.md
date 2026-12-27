---
name: vfx-pipeline-visualization
description: Quản lý trang HTML duy nhất chứa cả quy trình dựng một VFX (.output/vfx-pipeline-visualization.html) mà mọi skill VFX cùng ghi vào, từ ảnh ref, bbox, motion 3D, part, 3D, texture, animation, hiệu ứng màn hình tới shader, nhịp, ghép lớp. Xem trang đã có bước nào, bước nào cũ hoặc lệch, chạy skill nào tiếp; gom các báo cáo HTML rời của bản cũ vào một trang; viết lời giải thích từng part; kiểm và chụp trang. Dùng khi cần chạy cả quy trình phân tích VFX từ đầu tới cuối, hỏi "tới bước nào rồi", "part này làm thế nào", "quy trình dựng effect này ra sao", breakdown, tutorial, build sheet, xem motion 3D của effect, gom báo cáo vào một trang, hoặc trang hiển thị lỗi. Không tự phân tích hay dựng effect, việc đó là của skill từng bước.
compatibility: Python 3.10+ với Pillow; check và shot cần thêm playwright và Chrome. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX Pipeline Visualization

Trả lời: **quy trình đang ở đâu, chạy skill nào tiếp, và vì sao mỗi part được dựng như vậy?** Cả quy trình chỉ có **một tệp HTML**. Mỗi skill làm xong bước của mình thì tự ghi vào đó, người dùng tải lại trang trong trình duyệt là thấy. Không skill nào ra HTML riêng, và không cần chạy skill này để trang cập nhật.

| | |
|---|---|
| Đọc, ghi | `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Skill này chỉ ghi phần lời giải thích, và dữ liệu của bản cũ khi chạy `import` |
| Tệp làm việc | `TAM/story.json`, trong thư mục tạm, ngoài `.output` |
| Bước kế | skill mà `status` in ra |

Đường dẫn script tính từ thư mục skill này.

## Thứ tự của quy trình

| Thứ tự chạy | Skill | Bước trên trang | Trả lời |
|---|---|---|---|
| 1 | `vfx-bbox` | 1 Ảnh ref, 2 BBox | trong ảnh có những gì, vật nào là vật cũ |
| 2 | `vfx-motion` | 3 Motion | lực chính, vật cứng, phản lực, đường bay 3D |
| 3 | `vfx-parts` | 4 Part | chia component lớn, gộp và tách part |
| 4 | `vfx-3d` | 5 3D | khối 3D, mesh, hay mesh quay về camera |
| 5 | `vfx-texture` | 6 Texture | cần texture không, nét gì, hình gì, việc nào của shader |
| 6 | `vfx-animation` | 7 Animation | một hạt đổi hình thế nào từ lúc sinh tới lúc tan, part nào động nhờ shader, kỹ thuật nào |
| 7 | `vfx-post` | 8 Màn hình | cái gì xảy ra với cả khung hình: tách màu, chớp, âm bản, rung, nhiễu rìa; lúc nào, vì lực nào |
| 8 | `vfx-creator` | 9 Shader, 10 Nhịp, 11 Ghép lớp | effect chạy được |
| 9 | skill này | lời giải thích ở mọi bước, màn Toàn quy trình | vì sao chọn cách đó |

Bước chưa có dữ liệu thì trang ghi phải chạy skill nào. Bước 5, 6, 7 cho đổi qua lại giữa **bản phân tích** và **bản dựng** khi vfx-creator đã ghi. Bước 8 chạy mẫu ngay trên ảnh ref. Bước 9–11 do runtime của vfx-creator vẽ trực tiếp từ thông số thật.

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm, hoặc đếm trên thư viện của một game. Trong file chung thì ghi *(KN: nguồn)* | điểm xuất phát khi effect đang làm **cùng chất, cùng loại**; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. Không có cái nào cùng chất thì dùng kiến thức và cách làm, đừng mượn số của chất khác. Mỗi skill giữ kinh nghiệm của bước mình trong `references/experience/`, cùng tên tệp theo chất: làm nước thì ở skill nào cũng mở `experience/water.md` nếu có. Xếp một điều mới vào loại nào: [references/maintain.md](references/maintain.md).

## Chọn việc

| Người dùng muốn | Làm |
|---|---|
| Chạy cả quy trình, hoặc hỏi đang ở đâu | [Chạy quy trình](#chạy-quy-trình) |
| "Chỗ này không giống ref" | [Tìm hình mất ở bước nào](#tìm-hình-mất-ở-bước-nào) |
| Gom báo cáo HTML rời của bản cũ | [Gom báo cáo cũ](#gom-báo-cáo-cũ) |
| Biết vì sao từng part dựng như vậy, breakdown, tutorial | [Viết lời giải thích](#viết-lời-giải-thích) |
| Trang hiển thị lỗi, hoặc trước khi giao trang | [Kiểm và nhìn trang](#kiểm-và-nhìn-trang) |
| Sửa khung trang, thêm một bước, thêm kiến thức hay kinh nghiệm cho bộ skill | [references/maintain.md](references/maintain.md) |

**Làm đúng phạm vi người dùng nói:**

- "Chỉ phân tích", "liệt kê cho tôi": trả lời bằng danh sách, không sửa trang HTML, không sửa skill.
- "Không cần thử, tôi tự thử": làm xong, không chạy thử, và nói rõ phần nào chưa được chạy.
- Giao cả quy trình hoặc bảo làm cho giống ref: làm liền tới khi đạt, không dừng hỏi giữa chừng.

**Mỗi effect một thư mục** chứa ảnh ref và `.output` của nó, đó là `INPUT_DIR`. Đang làm effect nào thì bỏ qua thư mục của effect khác, trừ khi người dùng bảo xem. Ảnh ref của effect mới có thể nằm ngay ở gốc project; người dùng dời đi đâu thì `INPUT_DIR` theo đó.

## Chạy quy trình

```sh
python scripts/pipeline.py status INPUT_DIR
```

In bước nào xong, bước nào chưa, bước nào cũ, và skill chạy tiếp.

- **`cũ hơn`**: bước trước nó vừa được sửa sau khi bước này làm. Vẫn xem được. Mở `plan` của skill đó, soát phần bị ảnh hưởng, ghi lại.
- **`KHÓA`**: bộ ảnh, bộ hộp hoặc danh sách part đã đổi nên dữ liệu không còn khớp. Phải chạy lại skill đó.

Người dùng muốn cả quy trình thì chép danh sách này ra và đánh dấu dần:

- [ ] `status`: biết bước nào còn thiếu, cũ, khóa
- [ ] Với từng bước theo bảng trên: đọc `SKILL.md` của skill đó và làm hết quy trình của nó
- [ ] Giữa hai bước: hình còn nguyên số lượng, dáng ngoài, chỗ nối
- [ ] Xong mỗi bước: báo một dòng để người dùng tải lại trang, rồi làm bước kế
- [ ] Đủ bước: viết lời giải thích, `check`, chụp, báo lại

**Xong một bước thì báo một dòng để họ tải lại trang**, đừng đợi đủ hết mới báo. Người dùng chỉ hỏi một bước thì chỉ chạy bước đó và những bước nó cần.

**Ref có nhiều góc quay** thì các góc phụ đi cùng quy trình từ đầu: `vfx-bbox` ghi có những góc nào và kiểm kê thứ chỉ góc phụ mới thấy, `vfx-motion` giải camera từng góc (`views.json`), `vfx-3d` tả hình theo ảnh thật của góc đó, `vfx-creator` so bản dựng với ref ở từng góc. Ref một góc thì bước cuối vẫn xoay đủ vòng.

Giữa hai bước, cầm ảnh ref hỏi lại một câu: *hình này còn nguyên số lượng, dáng ngoài, chỗ nối không?* Chưa thì chưa sang bước kế, dù `check` không báo gì.

## Tìm hình mất ở bước nào

```sh
python scripts/pipeline.py trace INPUT_DIR            # hoặc thêm ID họ, ID part
```

Mỗi họ khối trong ref (khói, vỏ, sàn, nhũ, xoáy, đầu gậy, bàn tay) một đoạn: đếm được mấy, part nào nhận, dạng gì, texture riêng hay mượn, đổi hình bằng gì, bao nhiêu hạt lúc dựng, đã giống ref chưa. Người dùng nói "chỗ này không giống ref" thì chạy lệnh này trước, sửa ở **bước đầu tiên bị đứt**, rồi chạy lại các bước sau. Sửa thẳng ở bước dựng thì lần sau vẫn sai.

Cuối danh sách là các dòng **HỞ**: điều bước trước đã phân tích về hình chính (chỗ nối, dáng lúc sinh, đỉnh, tan, từng lớp của texture, độ mềm mép) mà bản dựng chưa trả lời. Part có lớp chưa có nghĩa là lớp đó làm đúng điều đã phân tích. Trả lời ở `carry` trong `effect.json`: `{"PT39": {"nối:PT45": "K12 vắt qua chân cầu", "lúc:fade": "bỏ: …"}}`.

Lời chê chỉ đúng ở một góc ("nhìn từ sau thì thiếu", "xoay thì lệch") thì chạy thêm `python ../vfx-creator/scripts/angles.py measure`: số góc cùng báo một lỗi cho biết bước nào sai, bảng ở [angles.md](../vfx-creator/references/angles.md#đọc-kết-quả-sai-ở-mấy-góc-thì-sửa-ở-bước-nào).

## Gom báo cáo cũ

```sh
python scripts/pipeline.py import INPUT_DIR
```

Gom `vfx-bbox.html`, `vfx-motion.html`, `vfx-parts.html`, `vfx-creator.html` và lời của trang quy trình bản cũ vào trang chung. Bước nào trang đã có thì giữ bản trong trang. Không xóa tệp rời nào; trang quy trình bản cũ được đổi tên thành `.v1.html`. Người dùng muốn bỏ các tệp rời thì để họ tự xóa.

## Viết lời giải thích

Mỗi skill đã ghi "vì sao" của bước mình. Lời ở đây nối các bước lại cho một part, và nói phần chỉ biết được sau khi dựng. Làm khi `vfx-creator` đã ghi bước của nó.

1. Lấy số thật và khung để điền:

   ```sh
   python scripts/pipeline.py init  INPUT_DIR TAM/story.json          # in số thật của từng part, từng lớp, ghi khung
   python scripts/pipeline.py story INPUT_DIR TAM/story.json --take   # đã có lời trong trang: lấy ra để sửa
   ```

2. **Đọc [references/story.md](references/story.md)** rồi viết: bốn mục `mesh`, `texture`, `shader`, `timing` cho mỗi part, mỗi mục một tới ba câu nói **vì sao**, không chép lại số trang đã hiện.
3. Đưa vào trang. Còn in mục thiếu thì viết tiếp rồi chạy lại:

   ```sh
   python scripts/pipeline.py story INPUT_DIR TAM/story.json          # đưa lời vào trang, in mục còn thiếu
   ```

## Kiểm và nhìn trang

```sh
python scripts/pipeline.py check INPUT_DIR
python scripts/pipeline.py shot  INPUT_DIR TAM/anh.png --step mesh --part PT06 --t 0.112
python scripts/pipeline.py shot  INPUT_DIR TAM/anh.png --step motion --t 4.6 --yaw 90 --pitch -20 --src built
python scripts/pipeline.py shot  INPUT_DIR TAM/anh.png --step texture --view plan
```

`--t` tính bằng giây khi trang có bản dựng, hoặc khi báo cáo motion ghi `"clock": "seconds"`. Báo cáo không có đồng hồ giây thì `--t` là số thứ tự ảnh, đếm từ 0.

Tên bước: `all, ref, bbox, motion, part, mesh, texture, anim, post, shader, timing, stack`. `check` phải ĐẠT hết. Mục hỏng về dữ liệu thì sửa ở skill của bước đó. `check` không biết đẹp xấu, nên chụp thêm màn Toàn quy trình, mỗi bước một ảnh không chọn part, và ba part khác kiểu nhau ở bước `all`. Soát:

- `all` khi chọn part: mọi ô cùng chỉ một vật. Ô Ảnh ref và ô Ghép lớp lệch chỗ nghĩa là ID nối sai hoặc bản dựng đặt sai chỗ.
- Motion ở góc ref, 90°, 180° và từ trên: mũi tên lực chính nối đúng hai điểm gắn, vật cứng đứng đúng chỗ, phản lực đi ra từ mặt vật cứng, hạt không trôi khỏi nhân vật khi xoay.
- 3D: khối, mesh, tấm quay về camera tách nhau rõ khi xoay.
- Texture: che màu mà vẫn nhận ra effect, không texture nào có màu.
- Animation: part có băng hình ref thì so từng khung với mẫu chạy trong shader ngay bên dưới: cùng chỗ thủng, cùng chỗ đứt.
- Animation: bấm một kỹ thuật thì các part dùng nó sáng lên, part đứng yên thật sự đứng yên.
- Màn hình: kéo qua từng mốc, che giữa khung lại thì rìa của mẫu và của ref giống nhau. Tắt từng hiệu ứng, cú đánh phải nhẹ đi.
- Ghép lớp, mục **Mọi góc nhìn**: bấm từng góc, ảnh ref và bản dựng cạnh nhau phải cùng khối, cùng chỗ, cùng nhịp. Góc xoay không có ref thì không lòi tấm, không mất hình. Mục này trống là bản dựng chưa soi góc.
- Lời của part khớp với hình bên cạnh.

`python scripts/pipeline.py build INPUT_DIR` vẽ lại trang bằng khung mới nhất và giữ nguyên dữ liệu: dùng khi khung trang (`assets/viewer.html`) vừa được sửa.

## Báo lại

Nêu đường dẫn trang, bước nào còn thiếu hoặc cũ và chạy skill nào, giả định lớn nhất. Trang nhúng ảnh ref và texture, nên nhắc nguồn texture nếu có cái trích từ game khác hoặc nhấc từ ảnh ref.

## Bẫy hay gặp

- Hình sai mà sửa thẳng ở bước dựng thì lần sau vẫn sai: chạy `trace`, sửa ở bước đầu tiên bị đứt.
- `cũ hơn` vẫn xem được, `KHÓA` thì phải chạy lại skill của bước đó.
- `check` ĐẠT không có nghĩa là đẹp hay đúng hình. Phải chụp và nhìn.
- So ở một góc rồi kết luận giống ref. Độ sâu sai không lộ ra ở đúng góc đó.
- Hai skill ghi hai bước khác nhau cùng lúc thì cả hai được giữ.
- Đừng sửa tay tệp HTML: dữ liệu mỗi bước chỉ đi qua script của skill bước đó.

## Script

| Lệnh của `scripts/pipeline.py` | Việc |
|---|---|
| `status` | bước nào xong, thiếu, cũ, khóa; skill chạy tiếp |
| `trace` | mỗi họ khối của ref đi qua các bước ra sao, đứt ở đâu |
| `import` | gom báo cáo HTML rời của bản cũ |
| `init`, `story` | số thật và khung lời giải thích; đưa lời vào trang hoặc lấy ra |
| `check`, `shot` | kiểm trang; chụp một bước ở một giây, một góc |
| `build` | vẽ lại trang bằng khung mới, giữ dữ liệu |

`scripts/book.py` là mô đun đọc ghi trang mà mọi skill dùng chung, không chạy trực tiếp. `scripts/mirror.py` chép bộ skill sang các bản khác sau khi sửa ([maintain.md](references/maintain.md#sửa-xong-thì-chép-đủ-nơi)).
