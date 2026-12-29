---
name: vfx-creator
description: Dựng, chỉnh và review VFX kiểu game chạy trên web (trang HTML 3D, WebGL) theo từng tình huống (chém, trúng đòn, nổ, lửa đầu nòng, đạn, beam, dậm đất, bụi, lướt, cảnh báo, gồng, vùng chiêu, aura, khiên, xuất hiện, lửa khói môi trường). Lấy quyết định của vfx-motion, vfx-parts, vfx-3d, vfx-texture, vfx-animation trong trang HTML chung rồi làm đẹp từng component, vẽ texture xám, chỉnh nhịp, tô màu, soát khi xoay 3D, và ghi bản chạy được vào các bước Shader, Nhịp, Ghép lớp của chính trang đó. Dùng khi dựng effect bằng particle, mesh, shader; khi cần vẽ texture cho VFX; khi hỏi timing, shader cho một tình huống; khi effect chưa đẹp, chưa giống ref, bật nháy hoặc sai lúc xoay camera; khi đổi phong cách hay đổi hệ màu của effect; khi nhân vật chỉ là capsule hoặc khối đơn giản. Có sẵn kho mẫu, motion, texture, mesh, shader GLSL, 55 recipe. Phân tích ref (tách nét, tìm lực, chia part, chọn dạng 3D, kiểu texture, kỹ thuật động, hiệu ứng màn hình) là việc của sáu skill vfx-* đứng trước.
compatibility: Python 3.10+ với Pillow, numpy, scipy, opencv-python; dựng và chụp trang cần thêm playwright và Chrome. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX Creator

Skill này **dựng**: biến quyết định của các bước phân tích thành effect chạy được trên web. Đừng phân tích lại ở đây.

| | |
|---|---|
| Đọc | các bước BBox tới Màn hình trong `INPUT_DIR/.output/vfx-pipeline-visualization.html`; không có ref thì đọc mẫu cùng tình huống |
| Ghi | bước Shader, Nhịp, Ghép lớp của chính trang đó. Không để HTML nào khác trong `.output` |
| Tệp làm việc | `TAM/effect.json`, `TAM/RA.html`, `TAM/tex/`; `TAM` là thư mục tạm **ngoài** `.output` |
| Bước kế | `vfx-pipeline-visualization` khi muốn trang có lời giải thích từng part |

Đường dẫn script và tài liệu tính từ thư mục skill này. Quyết định sai thì sửa ở skill đã ra quyết định đó (bước trên trang mang cùng tên):

| Hỏi | Skill |
|---|---|
| có những nét nào | `vfx-bbox` |
| trên ảnh lực nào đẩy cái gì, part này bay hay chỉ trượt vân | `vfx-motion` |
| chia component và part; ánh hắt, phản chiếu, bề mặt gì; vùng méo tàng hình | `vfx-parts` |
| đường bay 3D, vật cứng, độ sâu; quad billboard, mesh phẳng, Crossed Planes, mesh kéo dài hay khối đặc; UV | `vfx-3d` |
| cái gì xảy ra với cả khung hình: tách màu, chớp, rung, nhiễu rìa; ảnh ref nào bị méo | `vfx-parts`, `screen.py` |
| cần texture không, nét gì, hình gì, lấy từ đâu trên ref, việc nào của shader | `vfx-texture` |
| texture tự đổi bằng kỹ thuật nào | `vfx-animation` |

## Luật giữ suốt lúc dựng

- **Dựng từng lớp rồi ghép.** Mỗi lớp một hình vẽ đứng yên cộng một luật đổi theo tuổi (cỡ, nhiễu, vân trôi, tan, màu nguội). Từng lớp phải đẹp khi đứng một mình rồi mới ghép. Hình đổi từng khung là lựa chọn cuối, cho đúng lớp cần nó: [references/layers.md](references/layers.md).
- **Làm xong hẳn từng component rồi mới sang cái kế.** Xong cái nào `publish` cái đó để người dùng tải lại trang là thấy.
- **Texture thuần xám, màu và mọi độ mờ do shader.** Đổi hệ màu là đổi `ramp`.
- **Ref cho hình và màu, không quyết định motion.** Chỗ nào khác ref thì ghi vào `changes`.
- **Giống ref là cùng lớp, cùng dáng, cùng nhịp, cùng màu**, nhìn cạnh nhau mà thấy. Từng ngọn lửa, từng đốm nằm chỗ khác là bình thường. Ref cho số đo, không cho điểm ảnh. `note` và `turnNote` để ghi ngoại lệ thật, không để qua luật.
- **Đúng ở một góc chưa phải là đúng.** Lớp đặt sai độ sâu vẫn trùng khít ở góc của ref chính. Ref có góc khác thì so từng góc với ref; không có thì vẫn xoay đủ vòng mà soi: [references/angles.md](references/angles.md).
- **Làm liền tới khi thấy đạt.** Soi cạnh ref, sửa, soi lại; hết nhóm này sang nhóm kế, không dừng hỏi từng bước. Biết còn thiếu gì thì làm luôn, đừng đưa danh sách phần còn thiếu rồi hỏi. Chỉ hỏi khi cần một quyết định mà ref và đề bài không trả lời được.
- **Không theo quyết định mù quáng.** Dựng lên thấy sai thì sửa ở skill của bước đó rồi ghi lại vào trang, đừng để trang nói một đằng, effect chạy một nẻo.

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm, hoặc đếm trên thư viện của một game. Trong file chung thì ghi *(KN: nguồn)* | điểm xuất phát khi effect đang làm **cùng chất, cùng loại**; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. **Effect đã dựng sẵn trong dự án là bản cũ, có thể sai:** phân tích từ chính ảnh ref của effect đang làm, không chép part, dạng, lực hay số từ trang của effect khác, không lấy nó làm bằng chứng. Không có cái nào cùng chất thì dùng kiến thức và cách làm, đừng mượn số của chất khác. Effect đang làm có:

| Chất, loại | Đọc |
|---|---|
| dải nước, bọt, nước văng | [references/experience/water.md](references/experience/water.md) |
| beam vẽ tay, beam giữ vài giây, đóng băng, hóa đá | [references/experience/beam.md](references/experience/beam.md) |
| lốc, vòi rồng, cột gió | [references/experience/tornado.md](references/experience/tornado.md) |
| lửa vẽ tay viền gọn, lõi kem: tên lửa, cầu lửa, chém lửa, nổ lửa | [references/experience/fire.md](references/experience/fire.md) |
| nổ năng lượng, laser khóa mục tiêu, phép thuật trên nền tối | [references/experience/energy.md](references/experience/energy.md) |
| lõi bọc điện, vỏ nổ rách, sét rẽ, mũi tên hoặc đạn điện | [references/experience/electric.md](references/experience/electric.md) |

## Quy trình

Chép danh sách này ra và đánh dấu dần. Mục 3 lặp lại cho **từng** component:

- [ ] 1. Có tình huống, phong cách, sáu mục `brief`
- [ ] 2. Có nháp `TAM/effect.json`
- [ ] 3. Từng component, cái mang ý chính trước:
  - [ ] 3.1 đã tách tới lớp nhỏ nhất, đủ lớp, lớp nào cũng có `job`
  - [ ] 3.2 hình: texture xám của bước Texture (cắt từ ref, hoặc nhiễu trong mask), mesh, dạng đúng
  - [ ] 3.3 shader và màu
  - [ ] 3.4 nhịp đúng năm luật
  - [ ] 3.5 từng lớp đẹp khi đứng một mình, rồi ghép, soát, sửa tối thiểu hai vòng, `publish`
- [ ] 4. Ghép: `check` toàn ĐẠT, mọi góc trong `angles` đã so và đã chấm, đã soát bằng mắt, `publish` lần cuối
- [ ] 5. Đã báo lại

### 1. Đề bài

**Có ảnh ref**: các bước BBox tới Màn hình phải có trong trang chung (`python ../vfx-pipeline-visualization/scripts/pipeline.py status INPUT_DIR`). Thiếu bước nào thì chạy skill đó trước, trừ khi người dùng bảo làm luôn; khi ấy nói rõ phần nào là đoán.

**Không có ref**: bắt đầu từ mẫu của tình huống. Chia component, chọn dạng 3D, texture, kỹ thuật động vẫn theo tài liệu của `vfx-parts`, `vfx-3d`, `vfx-texture`, `vfx-animation`, chỉ là không có trang phân tích.

**Tình huống.** Chọn một id rồi đọc đúng `references/situations/<id>.md`. Effect ghép nhiều pha thì mỗi component ứng với một tình huống (tụ lực: charge, tia: beam, trúng đòn: hit), đọc file của từng cái khi làm tới nó. `situation` của trang ghi pha chính.

| Người dùng nói | id |
|---|---|
| chém, vuốt, đâm, xoay vũ khí | `slash` |
| trúng đòn, va chạm, chí mạng, đỡ đòn | `hit` |
| nổ, lựu đạn, bùng, vỡ tung | `explosion` |
| bắn súng, lửa đầu nòng, phụt | `muzzle` |
| đạn, cầu năng lượng, tên lửa, vật ném | `projectile` |
| laser, tia sét, phun lửa, xích nối | `beam` |
| dậm đất, giáng, gai trồi, sóng đất | `slam` |
| bụi, bước chân, đáp đất, bắn nước | `dust` |
| lướt, né, tăng tốc, nhảy trên không | `dash` |
| vùng báo trước, đường ngắm | `telegraph` |
| gồng, niệm, tích lực | `charge` |
| vùng chiêu, bão, vòng lửa, đầm độc | `zone` |
| buff, debuff, hồi máu, vũ khí phát sáng | `aura` |
| khiên, bất tử, vỡ khiên | `shield` |
| triệu hồi, dịch chuyển, chết, vỡ vật, nhặt đồ | `appear` |
| lửa trại, khói, mưa, tuyết, sương | `ambient` |

**Phong cách.** Lời người dùng, ảnh ref, rồi VFX đang có trong project. Viền rõ, mảng phẳng, vẽ tay: [stylized](references/styles/stylized.md). Mép mềm, khói nhiều tầng xám: [realistic](references/styles/realistic.md). Pixel, hologram, sci-fi sạch, casual: [khác](references/styles/other.md). Không có dấu hiệu nào thì dùng mẫu `realistic` và nói rõ là giả định. Đổi phong cách thì thay hình, giữ nguyên motion và nhịp.

**Xong khi** có tình huống, phong cách, và sáu mục `brief`: vai trò, giây chạm, thời gian nhìn thấy, bán kính, hướng, họ màu.

### 2. Nháp

```sh
python scripts/page.py start INPUT_DIR TAM/effect.json   # nháp mới từ trang chung
python scripts/page.py spec  INPUT_DIR TAM/effect.json   # đã dựng trước đó: lấy lại bản đang có, đừng nháp đè
```

Mỗi part thành một lớp cùng ID, kèm component, camera, khối nhân vật, ảnh ref, kiểm kê chi tiết. Lớp nháp có `todo` ghi còn thiếu gì; `build` và `publish` bỏ qua lớp còn `todo`. Lớp còn nháp không nằm trong trang, nên giữ `effect.json` tới khi xong; lỡ mất thì `start` ra tệp khác rồi chép các lớp còn thiếu sang.

Không có ref thì chép mẫu cùng tình huống và phong cách trong `assets/templates/` rồi đổi dần. Tra khóa của tệp: [references/effect-json.md](references/effect-json.md). Lệnh của trang, và cách dựng từ ảnh ref khi thiếu trang phân tích: [references/web.md](references/web.md).

### 3. Dựng từng component

Bắt đầu từ component mang ý chính, đi hết 3.1 tới 3.5 rồi mới sang cái kế. **Đọc [references/layers.md](references/layers.md) và [references/components.md](references/components.md) trước component đầu tiên**: tệp đầu là cách tách, dựng từng lớp, ghép; tệp sau là vòng làm việc, bốn câu và sáu mục soát đẹp, bảng sửa lỗi khi xoay.

#### 3.1 Đủ lớp

`page.py brief INPUT_DIR HIT` in lại quyết định của nhóm. Mở mẫu cùng tình huống (`.jpg` để nhìn, `.json` để lấy số), so xem thiếu lóe, thân, chi tiết bay hay tàn dư. Lớp thêm đặt tên theo part gốc: `HIT-03b`. Lớp nào cũng phải trả lời được "tắt nó đi thì mất thông tin gì", ghi vào `job`.

Part nào nằm trong `reuse` của bước Part thì không vẽ lại: dựng nguồn cho xong rồi đặt ra các chỗ khác, xem mục **Một component dùng nhiều nơi** trong [references/components.md](references/components.md#một-component-dùng-nhiều-nơi).

#### 3.2 Hình

| Đang làm | Đọc |
|---|---|
| Lấy texture đã cắt từ ref, ô nhiễu, bản đồ cháy vào lớp; chỗ và cỡ từng mảnh | [from-video.md](../vfx-texture/references/from-video.md#giao-cho-bước-dựng) |
| Vẽ texture các part `draw` không lấy được từ ref (`source: paint`) | [references/painting.md](references/painting.md) |
| Phong cách stylized, **trước nét đầu tiên** | [references/stylized-painting.md](references/stylized-painting.md) |
| Nét ref cầu kỳ và là ảnh của người dùng | [references/lifting.md](references/lifting.md) |
| Một lớp mà ref đổi dáng liên tục | [references/layers.md](references/layers.md#đổi-dáng-mà-không-vẽ-từng-khung): tái tạo bằng nhiễu, thời gian, nhiều hạt lệch giờ |
| Đúng **một** lớp đã thử mọi cách trên mà vẫn thiếu, ref là video của người dùng | [references/film-from-video.md](references/film-from-video.md), lựa chọn cuối |
| Có ref: chấm từng nét cạnh ref | [references/match-ref.md](references/match-ref.md) |
| Có ref rõ và hình bám một đường cong; cần dáng thật của vài mảng bọt, mảnh vỡ | [references/from-ref.md](references/from-ref.md) |
| Kho nhiễu, mask, quầng; ô nào là ảnh dữ liệu | [references/textures.md](references/textures.md) |
| Sinh ô nhiễu, chọn nhiễu theo chất, soát ô tan | [references/noise.md](references/noise.md) |
| Mesh riêng, `mesh` · `orient`, nhân vật là khối | [references/build-3d.md](references/build-3d.md) |

Có ref thì hai cách sau là mặc định:

- **Hình bám đường cong: kéo thẳng ref rồi suy ra texture** (`scripts/trace.py`). Khe, lỗ, chỗ trắng lấy đúng từ ref thay vì đoán; sợi mảnh vẫn để shader sinh.
- **Bọt, nước văng, mảnh vỡ: rải có chủ ý.** Lấy từ ref số mảng lớn, hướng xếp, khoảng trống giữa các mảng; mỗi mảng dùng một trong 4–6 hình vẽ sẵn lỗ và cổ hẹp, mòn bằng `dissolve`. Mảng nào mắt nhìn thẳng vào mà vẫn ra giấy vụn thì mới theo dõi riêng nó trên video (`scripts/foam.py`).

#### 3.3 Shader và màu

Kỹ thuật động của bước Animation đã vào `params` và curve: chỉnh số cho đẹp chứ không đổi kỹ thuật thầm. Hình chính không bao giờ chỉ dùng một texture.

| Đang làm | Đọc |
|---|---|
| Chọn họ shader, dải màu, quầng, nhòe, loang | [references/shaders.md](references/shaders.md) |
| Lửa, băng, sét, nước và nguyên tố khác trông thế nào | [references/elements.md](references/elements.md) |
| Hình đúng dáng mà vẫn phẳng, đứng hoặc như tấm dán: tách ảnh hình khỏi ảnh vân, vân trượt trong mask, vân ăn vào mép, trôi theo xoáy, đèn, vỡ mảnh | [references/techniques.md](references/techniques.md) |
| Dải nước, dải lửa, nước văng: giờ tới và giờ rút, hình theo khung, khúc xạ, mask cắt khoét lỗ, bóng nổi, dòng riêng lệch cao độ, họ `water`, `splash` | [references/liquid.md](references/liquid.md) |
| Lốc, vòi rồng, cột gió, thân nhiều tầng lọn lệch tốc | [references/wind.md](references/wind.md) |
| Công thức GLSL nhỏ, hình tính bằng khoảng cách, phá lặp, màu, bóng, lỗi hiện hình | [references/shader-math.md](references/shader-math.md) |
| Muốn mượn từ nguồn ngoài: được gì, không được gì | [references/licenses.md](references/licenses.md) |

**Chiều sâu của lửa đến từ chỗ tối, không phải từ thêm sáng.** Cú nổ, nhát chém phẳng thì soát đủ năm thứ, xếp từ sau ra trước:

1. Quầng đỏ mềm phía sau, loang tới đỏ sẫm mới hết. Quầng ngả vàng cam là lõi quá nóng: hạ `hdr` của lõi.
2. Khói đỏ mép nhòe lấp khe giữa các lưỡi, `softEdge` bật.
3. Lưỡi và mảnh lửa, dải màu đi hết tới đỏ thẫm rồi đen, không tắt lúc còn cam.
4. Lõi kem là đĩa `alpha`, không phải nhiều quầng `add` chồng nhau: cộng sáng thì cháy trắng và mất múi.
5. **Gai và mảnh cháy đen nằm trước lửa**, nghiêng ra khỏi mặt phẳng ảnh. Khói tối trên sàn.

`softEdge` chỉ bật cho khói và lớp tối. Bật cho lõi nóng thì lõi thành màu be đục.

#### 3.4 Nhịp

Dải số và lỗi hay gặp: [references/timing-motion.md](references/timing-motion.md). Thiếu motion cho một lớp thì chọn trong [references/motions.md](references/motions.md). Năm luật đúng với mọi phong cách:

1. **Khung chạm mạnh nhất.** Trễ một khung là yếu đi một nửa. Không có cú chạm (aura, ambient, telegraph, zone lúc giữ) thì ngược lại: hiện dần.
2. **Tuổi thọ so le.** Lóe chết trước, thân chết sau, tàn dư chết cuối.
3. **Ra khác vào.** Vào bằng cỡ hoặc độ dài; ra bằng tan, co, nguội, vỡ, hoặc mờ kèm một trong các cách đó.
4. **Có khối lượng.** Vật nhẹ bắn ra rồi hãm, vật nặng rơi theo trọng lực, khí nóng bốc lên. Vật cứng thì dội lại đúng như bước 3D ghi.
5. **Ba bậc sáng tách nhau**: nền tối, thân, lõi. Bậc nào cũng sáng thì không có gì sáng.

Chỉ cú chạm được bật tức thì. Mọi thứ khác lớn dần hoặc đậm dần, đổi hình thì biến hình: bảng "Không bật, không nháy" trong `timing-motion.md`.

#### 3.5 Duyệt rồi đưa lên trang

1. Dựng và chụp:

   ```sh
   python scripts/form3d.py check TAM/effect.json              # phẳng, và tấm quay về camera mà vẽ cong sẵn
   python scripts/page.py build TAM/effect.json TAM/RA.html
   python scripts/page.py comp TAM/RA.html HIT TAM/hit.png    # 8 nhịp, 7 góc xoay, nền sáng, ảnh ref cùng vùng
   python scripts/page.py orbit TAM/RA.html TAM/xoay.png --t 2.5,4.4,5.3    # cả effect ở sáu góc: lúc giữ, lúc nổ, lúc tan
   python scripts/angles.py take    TAM/effect.json [views.json]              # một lần: chọn góc và giây sẽ soi. views.json khi ref có nhiều góc
   python scripts/angles.py measure TAM/effect.json TAM/RA.html TAM/goc.png  # từng góc: part nào sai, sai ở đâu, sửa ở skill nào; rồi đi một vòng tìm chỗ thủng, hở
   python scripts/likeness.py plan  TAM/effect.json INPUT_DIR                 # số luồng, biên độ, nhịp sinh có đúng bản phân tích không
   python scripts/likeness.py sizes TAM/effect.json TAM/RA.html INPUT_DIR      # từng part một mình: cỡ, chỗ, giờ sinh, giờ tắt so với hộp của bước Part. Chạy TRƯỚC khi chỉnh màu, nét
   python scripts/likeness.py sheet TAM/effect.json TAM/RA.html INPUT_DIR TAM/so.png    # ref cạnh bản dựng từng vùng, ba lúc, máy phán đạt hay trượt
   python scripts/likeness.py frames TAM/effect.json TAM/RA.html INPUT_DIR TAM/khung.png # cả khung hình ở mọi ảnh ref
   python scripts/bands.py  measure TAM/effect.json TAM/RA.html INPUT_DIR       # năm bậc nhiệt từng khung, từng component: nguội muộn, tắt sớm, quá to; mảng thẫm bị thiếu, quầng bị cụt. Chạy ngay sau sizes
   python scripts/unseen.py measure TAM/effect.json TAM/RA.html INPUT_DIR       # khối 3D ở góc mà video không có: lệch dọc tia nhìn, bẹp thành một tấm, gai không chĩa tới lui
   python scripts/halo.py TAM/effect.json TAM/RA.html INPUT_DIR                 # quầng theo khoảng cách tới mép hình: thiếu do bloom chung hay do một lớp
   python scripts/feel.py power TAM/effect.json TAM/RA.html INPUT_DIR          # tổng sáng, quầng, độ gắt theo thời gian
   python scripts/grade.py TAM/effect.json TAM/RA.html INPUT_DIR TAM/cham       # thay cho sizes, sheet, frames, power, angles measure: chạy cùng lúc, khoảng một phút
   python scripts/orbit.py sheet TAM/effect.json TAM/RA.html TAM/goc.jpg --at 2.5,4.4 --views 0,45/8,210/5,0/84 --zoom 1.6   # đúng góc, đúng giây cần xem
   ```

2. **Có ref thì đo theo [references/measure.md](references/measure.md) trước khi nói giống.** Tờ toàn cảnh nhỏ luôn trông đạt.
   - Ref là video: chạy nhóm đo theo thời gian (`steady.py`, `feel.py`) **trước** khi chỉnh vân và bọt, vì máy quay và đường đỉnh đổi thì texture kéo từ ref phải làm lại.
   - Hình chính là dải, vệt, thân dài: `closeup.py zoom`, `strip`, `rich` ở ít nhất ba ảnh ref; chất lỏng, lửa, khói dải thêm `trace.py split`.
   - Có mảnh rời: `foam.py like`, rồi phóng to quanh chân, quanh tay cầm, chỗ mảng lớn nhất.
3. **Soi mọi góc theo [references/angles.md](references/angles.md).** Ref có nhiều góc: so từng góc, tìm part sai, sửa ở bước đầu tiên sai, rồi đo lại **tất cả** góc, vì sửa góc này rất dễ hỏng góc kia. Ref một góc hoặc không có ref: xoay đủ vòng và đi hết danh sách nhìn bằng mắt.
   - **Xem từng lớp đứng một mình** ở tờ `*-lop.jpg` ([cách xem](references/angles.md#từng-lớp-đứng-một-mình)): tấm đứng nào mang hình của sàn, của vật khác là hỏng dù góc ref trùng khít. Ghi `solo.ok`, `solo.off`.
   - Thứ dính sàn nằm sát sàn ở mọi góc, nhìn thấp thì dẹt. Không dựng tấm đứng để bù.
4. Nhìn tờ duyệt, nêu ba điểm yếu nhất, sửa, quay lại 1. Tối thiểu hai vòng, rồi làm tiếp tới khi không còn điểm yếu nào thấy rõ. Khói, hơi, bụi thì xem thêm tám khung liền nhau cách 0,25 s: đường bao phải đổi, các luồng phải lệch nhịp.
5. Chấm từng góc (`same`, `off`, `ok`), rồi `python scripts/page.py publish TAM/effect.json INPUT_DIR`. Lệnh này **chặn** khi còn góc hoặc vùng chưa chấm, bản dựng đã đổi sau lần đo cuối, chưa xem từng lớp một mình (`solo`), component mất hẳn hoặc thủng ở góc khác, vùng ghi `ok` mà màu, sáng, độ mềm còn lệch. Nó chỉ **nhắc** khi hình không trùng vị trí với ref (nhiễu, hạt thì không bao giờ trùng), khi góc xoay chưa đạt, khi có lỗi xoay nhẹ. Bản chưa giống vẫn đưa lên được khi ghi thật là `ok: false`; đừng sửa điểm, sửa hình.

**Xong khi** component đẹp mà không cần cái khác đỡ, góc nào ref có thì giống ref ở góc đó, góc 90° và từ trên cũng đọc được, đặt cạnh ref nhận ra cùng khối, cùng kiểu nét, độ dày chi tiết và màu, mọi dòng `details` chỉ ra được trên bản dựng.

### 4. Ghép và duyệt cả effect

Chỉnh chỗ giao nhau: cái sau bắt đầu khi cái trước chưa tắt hẳn, mỗi lúc chỉ một cái sáng nhất. Rồi:

```sh
python scripts/page.py check TAM/RA.html                      # ĐẠT/HỎNG; ý nghĩa từng mục ở cuối references/web.md
python scripts/page.py film  TAM/RA.html TAM/phim.png
python scripts/page.py jumps TAM/RA.html --cam game,near      # từng nhịp 1/60 giây: chỗ bật ra, chỗ tắt phụt
```

Mục HỎNG thì sửa rồi `build`, `check` lại. Sau đó soát bằng mắt:

- Che chữ, chỉ nhìn bóng: người lạ gọi đúng tên tình huống và chỉ đúng hướng lực.
- Từng dòng "Lỗi hay gặp" của file tình huống và mục soát của file phong cách.
- Nền sáng và nền tối đều đọc được; ở camera game không thấy cạnh quad hay mesh bị cắt.
- Mặt, ngực nhân vật và đòn sau không bị che quá 0,2 s. Nhân vật là khối thì `blocks.py check` không báo lớp chìm.
- **Không góc nào lòi mép vuông hay vết cắt.** Soát lưới góc cách nhau 30–60°, vài độ cao, vài mốc giây, và nhìn cả nền, sàn, nhân vật chứ không chỉ hạt.
- Mọi góc trong `angles` đo lại lần cuối trên cả effect (`angles.py measure`), so với ref từng góc nếu ref có. Rồi xoay 45°, 90°, 135°, 180° và từ trên, ở lúc giữ, lúc nổ và lúc tan (`page.py orbit`): không ra tấm mỏng, vòng và quầng không trượt khỏi tâm, khói bụi không cùng ngả đuôi về một phía, dải rộng không xoắn khi quành.
- **Góc mà video không có cũng phải đúng khối.** Khớp ref ở góc máy quay không chứng minh được chiều sâu. `unseen.py measure` không còn lỗi, rồi nhìn hình chính ở 45, 90, 180 độ và từ trên theo câu `views` của bước 3D. Cách sửa mà góc ref không đổi: [gates.md](../vfx-pipeline-visualization/references/gates.md#góc-khuất).
- `gate.py creator INPUT_DIR --save` QUA: bậc nhiệt, góc khuất, bản đồ cháy, số màu.
- Đẹp chứ không chỉ đúng: đi hết sáu câu chiều sâu, nhịp, to nhỏ, dòng chảy, lúc tan, màu trong [references/components.md](references/components.md). Thân xoáy, beam, vòm phải có các tầng lọn trượt qua nhau.
- Từng nhịp 1/60 giây: không gì bật ra hay biến mất trừ cú chạm.
- Tắt nút **Hậu kỳ** rồi soát lại từ đầu: hình trong cảnh phải tự đứng được. `check` và `jumps` đo khi hậu kỳ đã tắt, `likeness.py` đo khi đang bật vì ref cũng có.
- Tắt từng lớp: không thấy khác thì bỏ.

**Xong khi** `check` in toàn ĐẠT, cổng `creator` QUA (chưa qua thì báo thẳng component nào còn lệch, lệch gì), **đẹp ở mọi góc**: các góc trong `angles` đã chấm thật, phần đi một vòng của `angles.py measure` không còn lỗi nặng, `solo.ok` đã ghi sau khi xem tờ từng lớp, hai tờ `*-vong*.jpg` đã xem từng cột, mục nhìn bằng mắt nằm trong `review`, giả định trong `notes`, chỗ khác ref trong `changes`, và `publish` lần cuối không còn lớp nháp nào.

### 5. Báo lại

Nói người dùng tải lại trang và xem bước nào, đã đổi gì so với ref, từng góc giống tới đâu và góc nào không có ref để so, texture nào nhấc từ ref hoặc mượn trong kho (trích từ game thương mại thì chỉ dùng nội bộ). Muốn trang có lời giải thích từng part thì bước kế là `vfx-pipeline-visualization`. Chuyển sang engine chỉ khi được yêu cầu: [references/engine-export.md](references/engine-export.md).

## Bẫy hay gặp

- **Nói "giống ref" bằng cảm giác hoặc bằng một con số chưa thử.** Đã có bản dựng khác hẳn ref được báo giống 83–100%: số đo vô nghĩa, điểm do người dựng tự ghi, và ba lệnh đo theo thời gian chưa ai chạy. Đặt số cạnh hai mốc: cục mờ vô nghĩa, và khung ref kế bên.
- **Chép video thành phim từng khung.** Khớp ở góc ref, nhưng dính người và vật khác vào hình, chỉ đẹp ở một góc, không đổi được nhịp. Tách lớp, vẽ mỗi lớp một hình, cho nhiễu và thời gian làm phần còn lại.
- Dựng cả chục lớp một lượt rồi mới so. Dựng một component, đo vùng của nó, đạt rồi mới dựng cái kế.
- **Tin con số 0 lỗi.** Máy đo cả component, nên một lớp mang nhầm hình của vật khác vẫn lọt. Người dùng thấy ngay khi xoay. Tờ từng lớp và hàng góc sát sàn 5–8° phải do mắt chấm.
- `check` ĐẠT không có nghĩa là giống hay đẹp. Nó không đo dáng bóng, cạnh quad, cảm giác nặng nhẹ.
- Chỉ so ở góc của ref chính. Bọt, bụi, quầng sai độ sâu chỉ lộ ở góc khác, và lúc tan sai nhiều hơn lúc nổ.
- Chiếu hình của một góc ref lên mặt 3D rồi coi là xong. Đẹp ở góc ref mà xoay ra thì thủng, dãn, lộ tấm là **chưa đạt**: dựng đủ 360° theo [references/angles.md](references/angles.md#ref-chỉ-có-một-góc-dựng-đủ-360-ngay-từ-đầu).
- Đổi kiểu quay hoặc dời lớp cho vừa một góc. Một lớp có một chỗ đứng, một kiểu quay cho mọi góc: dò độ sâu trước, thử kiểu quay sau, và chỉ nhận khi trung bình mọi góc tăng mà không góc nào tụt ([references/angles.md](references/angles.md#sửa-trong-không-gian-3d-không-sửa-theo-góc)).
- **Đặt lớp mới, ô mới trùng tên cái đã có**: cái cũ bị đè mà không báo. Sau mỗi lượt sửa, so danh sách ID lớp với bản trước.
- **Bản dựng lỗi mà trang cũ còn đó**: nhìn ảnh tưởng đã sửa. Lệnh `build` không in dòng số lớp thì dừng, đừng chụp.
- **Một ô đứng yên, đối xứng ở giữa vụ nổ** dễ nhìn ra mặt người. Dùng vài cụm xoay khác nhau.
- `build` không ghi vào `.output`; trang chung chỉ đổi qua `publish`.
- Thêm lớp lúc dựng (`PT07b`) mà không ghi ngược về bước Part, 3D, Texture, Animation thì lần sửa sau sẽ mất.
- Lớp của part vừa tách còn mang ID cũ thì `pipeline.py trace` báo đứt và lỗi của part cũ bị che.
- Màu đo trên ảnh là màu sau tonemap. Ghi dạng hex vào `ramp` thì `page.py` tự đổi; số trong `hdr` và trong `ramp` dạng `{pos, hot, cool}` là HDR tuyến tính, đừng chép thẳng số đo vào.
- Texture `real-*` và `puff-*` vẽ riêng cho skill. Phần còn lại trích từ game thương mại: để học và làm placeholder, vẽ lại trước khi phát hành.

## Kho và script

Chạy script kèm `INPUT_DIR`: chữ nó in ra và ảnh nó xuất tự vào hồ sơ của các bước Shader, Nhịp, Ghép lớp trên trang ([cách giữ](../vfx-pipeline-visualization/SKILL.md#hồ-sơ-của-từng-bước)). Lệnh nào xuất được ảnh thì cứ xuất, để người dùng thấy đúng thứ bạn đã nhìn.

Trước khi tự vẽ, tự viết mã hay viết script mới, tra [references/toolbox.md](references/toolbox.md): mẫu chạy được cho từng tình huống, 23 motion, 55 recipe, texture, mesh, và script theo nhóm việc (trang, đặt hình, vẽ texture, lấy hình từ ref, đo). Lệnh nào cũng có `--help`, trừ bộ cọ `brush.py`.
