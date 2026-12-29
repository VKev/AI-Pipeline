---
name: vfx-pipeline-visualization
description: Quản lý trang HTML duy nhất chứa cả quy trình dựng một VFX (.output/vfx-pipeline-visualization.html) mà mọi skill VFX cùng ghi vào, từ ảnh ref, bbox, part, motion 3D, 3D, hiệu ứng màn hình, texture, animation tới shader, nhịp, ghép lớp. Mỗi bước trên trang có hồ sơ đủ, gồm quy trình, lệnh đã chạy, kết quả và ảnh script xuất ra, cổng đo, mọi dữ liệu phân tích. Dùng khi cần xem trang đã có gì, bước nào cũ hoặc lệch; kiểm, chụp, vẽ lại trang; trang hiển thị lỗi, trống, thiếu thông tin hoặc thiếu kết quả script; gom các báo cáo HTML rời của bản cũ vào một trang; viết lời giải thích từng part, breakdown, tutorial, build sheet, hỏi "part này làm thế nào"; đo cổng của một bước; thêm bước hoặc sửa khung trang. Không tự phân tích hay dựng effect, việc đó là của skill từng bước. Chạy cả quy trình, hỏi chạy skill nào tiếp, sai thì quay về bước nào là việc của vfx-pipeline.
compatibility: Python 3.10+ với Pillow; check và shot cần thêm playwright và Chrome. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX Pipeline Visualization

Trả lời: **mỗi bước đã làm gì, ra kết quả gì, và vì sao mỗi part được dựng như vậy?** Cả quy trình chỉ có **một tệp HTML**. Mỗi skill làm xong bước của mình thì tự ghi vào đó, người dùng tải lại trang trong trình duyệt là thấy. Không skill nào ra HTML riêng, và không cần chạy skill này để trang cập nhật.

| | |
|---|---|
| Đọc, ghi | `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Skill này chỉ ghi phần lời giải thích, và dữ liệu của bản cũ khi chạy `import` |
| Tệp làm việc | `TAM/story.json`, trong thư mục tạm, ngoài `.output` |
| Bước kế | skill mà `status` in ra. Quy trình và vòng lặp: [vfx-pipeline](../vfx-pipeline/SKILL.md) |

Đường dẫn script tính từ thư mục skill này.

## Bước nào trên trang do skill nào ghi

| Bước trên trang | Skill ghi | Trên trang thấy gì |
|---|---|---|
| 1 Ảnh ref, 2 BBox | `vfx-bbox` | bộ ảnh, mọi hộp, vật nào mới, cũ, vừa mất |
| 3 Part | `vfx-parts` | component, part, lý do gộp và tách, đồng hồ từng part, ánh sáng trên từng bề mặt |
| 4 Màn hình | `vfx-parts`, `screen.py` | mẫu hiệu ứng chạy ngay trên ảnh ref |
| 5 Motion | `vfx-motion` | mũi tên lực và vật cứng vẽ ngay trên ảnh, việc của từng part |
| 6 3D | `vfx-3d` | mô phỏng đường bay, vector lực, đèn, bảy kiểu hình học, Lưới UV, bản đồ 60 góc nhìn |
| 7 Texture | `vfx-texture` | ô xám, dải màu, việc của shader |
| 8 Animation | `vfx-animation` | kỹ thuật động, băng hình ref cạnh mẫu chạy |
| 9 Shader, 10 Nhịp, 11 Ghép lớp | `vfx-creator` | effect chạy thật, vẽ từ thông số thật |
| lời ở mọi bước, màn Toàn quy trình | skill này | vì sao chọn cách đó |

Bước chưa có dữ liệu thì trang ghi phải chạy skill nào. Bước 6, 7, 8 cho đổi qua lại giữa **bản phân tích** và **bản dựng** khi vfx-creator đã ghi. Thứ tự chạy, vì sao đứng trước đứng sau, sai thì quay về đâu: skill [vfx-pipeline](../vfx-pipeline/SKILL.md).

## Hồ sơ của từng bước

Bấm một bước, kéo xuống dưới khung hình (hoặc bấm **Xem đủ quy trình, kết quả script, cổng đo**) là hồ sơ của bước đó:

| Phần | Lấy từ đâu |
|---|---|
| Sơ đồ các mục, mỗi mục làm gì, script tính thế nào, xong khi nào | `assets/flow.json` |
| Lệnh đã chạy với tham số nào, in ra gì, ảnh nào, tệp nào, mất bao lâu | nhật ký, script tự ghi |
| Cổng kiểm: đo gì, ngưỡng, không bắt được gì, mọi chỗ bị báo, lý do nhận | `gate.py --save`, `gate.py eye`, `gate.py why` |
| Dữ liệu phân tích, đúng mục đã sinh ra nó | dữ liệu skill của bước đó đã ghi |
| Dữ liệu khác, lệnh khác | mọi thứ còn lại, không giấu |

Chọn một part thì bảng nào lọc được chỉ còn dòng của part đó. Màn Toàn quy trình có bảng so mọi bước.

**Nhật ký tự chạy.** Script nào của bộ skill được chạy với `INPUT_DIR` thì chữ nó in ra và ảnh nó xuất được giữ trong `INPUT_DIR/.output/nhat-ky/`, rồi vào trang ở lần ghi kế tiếp, hoặc ngay khi chạy `build`. Script chỉ ghi vào `TAM` thì vẫn vào đúng effect, vì `TAM` nhớ nó thuộc effect nào từ lệnh trước. Mỗi lệnh giữ bốn bộ tham số gần nhất. Không muốn giữ thì đặt biến môi trường `VFX_JOURNAL=0`.

Mục ghi "Chưa giữ được kết quả lệnh nào" nghĩa là lệnh chưa chạy, hoặc đã chạy trước khi có nhật ký. Chạy lại lệnh đó là có. Đừng chép tay kết quả vào trang.

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm, hoặc đếm trên thư viện của một game. Trong file chung thì ghi *(KN: nguồn)* | điểm xuất phát khi effect đang làm **cùng chất, cùng loại**; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. **Effect đã dựng sẵn trong dự án là bản cũ, có thể sai:** phân tích từ chính ảnh ref của effect đang làm, không chép part, dạng, lực hay số từ trang của effect khác, không lấy nó làm bằng chứng. Không có cái nào cùng chất thì dùng kiến thức và cách làm, đừng mượn số của chất khác. Mỗi skill giữ kinh nghiệm của bước mình trong `references/experience/`, cùng tên tệp theo chất: làm nước thì ở skill nào cũng mở `experience/water.md` nếu có. Xếp một điều mới vào loại nào: [references/maintain.md](references/maintain.md).

## Chọn việc

| Người dùng muốn | Làm |
|---|---|
| Chạy cả quy trình, làm tiếp, hỏi chạy skill nào, "chỗ này không giống ref" | skill [vfx-pipeline](../vfx-pipeline/SKILL.md) |
| Xem trang có gì, bước nào cũ hoặc khóa | `python scripts/pipeline.py status INPUT_DIR` |
| Trang cũ chưa có hồ sơ từng bước, hoặc khung vừa sửa | `python scripts/pipeline.py build INPUT_DIR` |
| Gom báo cáo HTML rời của bản cũ | [Gom báo cáo cũ](#gom-báo-cáo-cũ) |
| Biết vì sao từng part dựng như vậy, breakdown, tutorial | [Viết lời giải thích](#viết-lời-giải-thích) |
| Trang hiển thị lỗi, hoặc trước khi giao trang | [Kiểm và nhìn trang](#kiểm-và-nhìn-trang) |
| Đo cổng, hiểu vì sao cổng báo hỏng | [references/gates.md](references/gates.md) |
| Sửa khung trang, thêm một bước, thêm kiến thức hay kinh nghiệm cho bộ skill | [references/maintain.md](references/maintain.md) |

**Mỗi effect một thư mục** chứa ảnh ref và `.output` của nó, đó là `INPUT_DIR`. Ảnh ref của effect mới có thể nằm ngay ở gốc project; người dùng dời đi đâu thì `INPUT_DIR` theo đó.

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
- BBox: lọc Mới, Cũ, Vừa mất, Còn ở ảnh sau rồi bấm thử vài hộp. Ba ô Ảnh trước, Ảnh đang xem, Ảnh sau phải cùng là một vật, không phải thì ID nối nhầm.
- Motion ở góc ref, 90°, 180° và từ trên: mũi tên lực chính nối đúng hai điểm gắn, vật cứng đứng đúng chỗ, phản lực đi ra từ mặt vật cứng, hạt không trôi khỏi nhân vật khi xoay.
- 3D: khối, mesh, tấm quay về camera tách nhau rõ khi xoay.
- Texture: che màu mà vẫn nhận ra effect, không texture nào có màu.
- Animation: part có băng hình ref thì so từng khung với mẫu chạy trong shader ngay bên dưới: cùng chỗ thủng, cùng chỗ đứt.
- Animation: bấm một kỹ thuật thì các part dùng nó sáng lên, part đứng yên thật sự đứng yên.
- Màn hình: kéo qua từng mốc, che giữa khung lại thì rìa của mẫu và của ref giống nhau. Tắt từng hiệu ứng, cú đánh phải nhẹ đi.
- Ghép lớp, mục **Mọi góc nhìn**: bấm từng góc, ảnh ref và bản dựng cạnh nhau phải cùng khối, cùng chỗ, cùng nhịp. Góc xoay không có ref thì không lòi tấm, không mất hình. Mục này trống là bản dựng chưa soi góc.
- Bấm Chạy ở bước Ghép lớp và xem hết một vòng: ảnh chụp là khung dừng, còn rung máy quay chỉ có lúc đang chạy.
- Lời của part khớp với hình bên cạnh.
- Hồ sơ bước nào cũng có: sơ đồ, từng mục, bảng dữ liệu, cổng. Dòng "Kết quả script đã giữ" của `check` cho biết mục nào còn thiếu kết quả lệnh.

`python scripts/pipeline.py build INPUT_DIR` vẽ lại trang bằng khung mới nhất và giữ nguyên dữ liệu: dùng khi khung trang (`assets/viewer.html`) vừa được sửa.

## Báo lại

Nêu đường dẫn trang, bước nào còn thiếu hoặc cũ và chạy skill nào, giả định lớn nhất. Trang nhúng ảnh ref và texture, nên nhắc nguồn texture nếu có cái trích từ game khác hoặc nhấc từ ảnh ref.

## Bẫy hay gặp

- Cổng QUA chưa phải là giống ref: cổng `parts` chỉ bắt được khoảng một phần ba số lần gộp nhầm, phần còn lại là mắt.
- `cũ hơn` vẫn xem được, `KHÓA` thì phải chạy lại skill của bước đó.
- `check` ĐẠT không có nghĩa là đẹp hay đúng hình. Phải chụp và nhìn.
- So ở một góc rồi kết luận giống ref. Độ sâu sai không lộ ra ở đúng góc đó.
- Hai skill ghi hai bước khác nhau cùng lúc thì cả hai được giữ.
- Đừng sửa tay tệp HTML: dữ liệu mỗi bước chỉ đi qua script của skill bước đó.
- Lệnh chạy ngoài script của bộ skill thì không vào nhật ký, nên người dùng không thấy và không kiểm được.

## Script

| Lệnh của `scripts/pipeline.py` | Việc |
|---|---|
| `status` | bước nào xong, thiếu, cũ, khóa; skill chạy tiếp |
| `trace` | mỗi họ khối của ref đi qua các bước ra sao, đứt ở đâu |
| `import` | gom báo cáo HTML rời của bản cũ |
| `init`, `story` | số thật và khung lời giải thích; đưa lời vào trang hoặc lấy ra |
| `check`, `shot` | kiểm trang; chụp một bước ở một giây, một góc |
| `build` | vẽ lại trang bằng khung mới, giữ dữ liệu |

`scripts/gate.py` đo cổng từng bước: `bbox`, `parts`, `motion`, `d3`, `texture`, `animation`, `creator`, `all`, và `see`, `eye`, `why`, `test` ([gates.md](references/gates.md)). `shot` nhận `--t` bằng giây, `--pitch` âm là nhìn từ trên. `scripts/book.py` là mô đun đọc ghi trang, `scripts/journal.py` là nhật ký lệnh; mọi skill dùng chung, không chạy trực tiếp. `scripts/mirror.py` chép bộ skill sang các bản khác sau khi sửa ([maintain.md](references/maintain.md#sửa-xong-thì-chép-đủ-nơi)).
