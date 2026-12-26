---
name: vfx-creator
description: Dựng, chỉnh và review VFX kiểu game chạy trên web (trang HTML 3D, WebGL) theo từng tình huống (chém, trúng đòn, nổ, lửa đầu nòng, đạn, beam, dậm đất, bụi, lướt, cảnh báo, gồng, vùng chiêu, aura, khiên, xuất hiện, lửa khói môi trường). Lấy quyết định của vfx-motion, vfx-parts, vfx-3d, vfx-texture, vfx-animation trong trang HTML chung rồi làm đẹp từng component, vẽ texture xám, chỉnh nhịp, tô màu, soát khi xoay 3D, và ghi bản chạy được vào các bước Shader, Nhịp, Ghép lớp của chính trang đó. Dùng khi dựng effect bằng particle, mesh, shader; khi cần vẽ texture cho VFX; khi hỏi timing, shader cho một tình huống; khi effect chưa đẹp, chưa giống ref, bật nháy hoặc sai lúc xoay camera; khi đổi phong cách hay đổi hệ màu của effect; khi nhân vật chỉ là capsule hoặc khối đơn giản. Có sẵn kho mẫu, motion, texture, mesh, shader GLSL, 55 recipe.
---

# VFX Creator

Skill này **dựng**. Phân tích nằm ở các skill bên cạnh, đừng làm lại ở đây:

| Hỏi | Skill | Bước trong trang chung |
|---|---|---|
| có những nét nào | `vfx-bbox` | BBox |
| lực, vật cứng, phản lực, đường bay | `vfx-motion` | Motion |
| chia component và part | `vfx-parts` | Part |
| khối 3D, mesh hay quay về camera | `vfx-3d` | 3D |
| cần texture không, nét gì, hình gì, việc nào của shader | `vfx-texture` | Texture |
| texture tự đổi bằng kỹ thuật nào | `vfx-animation` | Animation |
| **dựng thành effect chạy được** | **vfx-creator** | **Shader, Nhịp, Ghép lớp** |

Mọi skill ghi vào một trang duy nhất `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Không để HTML nào khác trong `.output`.

Bốn điều giữ khi dựng:

- **Làm xong hẳn từng component rồi mới sang cái kế.** Xong cái nào `publish` cái đó để người dùng tải lại trang là thấy.
- **Texture thuần xám, màu và mọi độ mờ do shader.** Đổi hệ màu là đổi `ramp`.
- **Ref cho hình và màu, không quyết định motion.** Chỗ nào khác ref thì ghi vào `changes`.
- **Giống ref là nhìn thấy, không phải ĐẠT.** Một vùng chỉ xong khi đặt cạnh ref thấy cùng số mảng, cùng dáng ngoài, cùng chỗ nối. `note` và `turnNote` để ghi ngoại lệ thật, không để qua luật.
- **Không theo quyết định mù quáng.** Dựng lên thấy sai thì sửa ở skill của bước đó rồi ghi lại vào trang, đừng để trang nói một đằng, effect chạy một nẻo.

Đường dẫn tính từ thư mục skill. Kho:

| Cần | Ở đâu |
|---|---|
| Mẫu chạy được, một tình huống hai phong cách | `assets/templates/<tình huống>-<phong cách>.json` + `.jpg`; bảng `index.csv`. Riêng nổ stylized là `assets/web/example.json` |
| 23 motion: ảnh từng khung, số, đoạn mã | `assets/motion/motions.jpg`, `motions.json`, `curves.json` |
| 55 recipe từng lớp, trích từ một game anime | `assets/recipes/`, lọc `index.csv` theo `situation`, `motions`; [references/recipes.md](references/recipes.md) |
| Texture, mesh có sẵn | `assets/textures/index.csv`, `assets/meshes/index.csv` |
| Nháp, dựng, soát, chụp, đưa vào trang chung | `scripts/page.py` |
| Vẽ texture xám, đo màu ref | `scripts/paint.py`, `trace_puff.py`; bộ cọ stylized `brush.py`, `brush_kinds.py`, `lift_kinds.py` |
| So từng vùng với ref, so bản dựng với bản phân tích | `scripts/likeness.py` |
| So nét với ref | `scripts/style.py`, `scripts/look.py` |
| Đặt dải, hạt, sét vào không gian; đo độ phẳng | `scripts/form3d.py` |
| Nhân vật là khối: điểm gắn, vết nứt và sét ôm thân, lớp chìm | `scripts/blocks.py` |

Texture `real-*` và `puff-*` vẽ riêng cho skill. Phần còn lại trích từ game thương mại: để học và làm placeholder, vẽ lại trước khi phát hành.

## 1. Đề bài

**Có ảnh ref**: các bước BBox tới Animation phải có trong trang chung (`python ../vfx-pipeline-visualization/scripts/pipeline.py status INPUT_DIR`). Thiếu bước nào thì chạy skill đó trước, trừ khi người dùng bảo làm luôn; khi ấy nói rõ phần nào là đoán.
**Không có ref**: bắt đầu từ mẫu của tình huống. Chia component, chọn dạng 3D, texture, kỹ thuật động vẫn theo tài liệu của bốn skill trên, chỉ là không có trang phân tích.

**Tình huống.** Chọn một id rồi đọc đúng file đó. Effect ghép nhiều pha thì mỗi component ứng với một tình huống (tụ lực: charge, tia: beam, trúng đòn: hit), đọc file của từng cái khi làm tới nó. `situation` của trang ghi pha chính.

| Người dùng nói | File |
|---|---|
| chém, vuốt, đâm, xoay vũ khí | [slash](references/situations/slash.md) |
| trúng đòn, va chạm, chí mạng, đỡ đòn | [hit](references/situations/hit.md) |
| nổ, lựu đạn, bùng, vỡ tung | [explosion](references/situations/explosion.md) |
| bắn súng, lửa đầu nòng, phụt | [muzzle](references/situations/muzzle.md) |
| đạn, cầu năng lượng, tên lửa, vật ném | [projectile](references/situations/projectile.md) |
| laser, tia sét, phun lửa, xích nối | [beam](references/situations/beam.md) |
| dậm đất, giáng, gai trồi, sóng đất | [slam](references/situations/slam.md) |
| bụi, bước chân, đáp đất, bắn nước | [dust](references/situations/dust.md) |
| lướt, né, tăng tốc, nhảy trên không | [dash](references/situations/dash.md) |
| vùng báo trước, đường ngắm | [telegraph](references/situations/telegraph.md) |
| gồng, niệm, tích lực | [charge](references/situations/charge.md) |
| vùng chiêu, bão, vòng lửa, đầm độc | [zone](references/situations/zone.md) |
| buff, debuff, hồi máu, vũ khí phát sáng | [aura](references/situations/aura.md) |
| khiên, bất tử, vỡ khiên | [shield](references/situations/shield.md) |
| triệu hồi, dịch chuyển, chết, vỡ vật, nhặt đồ | [appear](references/situations/appear.md) |
| lửa trại, khói, mưa, tuyết, sương | [ambient](references/situations/ambient.md) |

**Phong cách.** Lời người dùng, ảnh ref, rồi VFX đang có trong project. Viền rõ, mảng phẳng, vẽ tay: [stylized](references/styles/stylized.md). Mép mềm, khói nhiều tầng xám: [realistic](references/styles/realistic.md). Pixel, hologram, sci-fi sạch, casual: [khác](references/styles/other.md). Không có dấu hiệu nào thì dùng mẫu `realistic` và nói rõ là giả định. Đổi phong cách thì thay hình, giữ nguyên motion và nhịp.

**Xong khi** có tình huống, phong cách, và sáu mục `brief`: vai trò, giây chạm, thời gian nhìn thấy, bán kính, hướng, họ màu.

## 2. Nháp

```sh
python scripts/page.py start INPUT_DIR TAM/effect.json
```

Để `TAM` ngoài `.output`. Mỗi part thành một lớp cùng ID, kèm component, camera, khối nhân vật, ảnh ref, kiểm kê chi tiết. Lớp nháp có `todo` ghi còn thiếu gì, `build` và `publish` bỏ qua lớp còn `todo`. Bản đã dựng trước đó thì lấy lại bằng `page.py spec INPUT_DIR TAM/effect.json`, đừng nháp đè. Lớp còn nháp không nằm trong trang, nên giữ `effect.json` tới khi xong; lỡ mất thì `start` ra tệp khác rồi chép các lớp còn thiếu sang. Định dạng tệp: [references/web.md](references/web.md).

## 3. Dựng từng component

Bắt đầu từ component mang ý chính, đi hết 3.1 tới 3.5 rồi mới sang cái kế. Vòng làm việc và cách soát khi xoay: [references/components.md](references/components.md).

### 3.1 Đủ lớp
`page.py brief INPUT_DIR HIT` in lại quyết định của nhóm. Mở mẫu cùng tình huống (`.jpg` để nhìn, `.json` để lấy số), so xem thiếu lóe, thân, chi tiết bay hay tàn dư. Lớp thêm đặt tên theo part gốc: `HIT-03b`. Lớp nào cũng phải trả lời được "tắt nó đi thì mất thông tin gì", ghi vào `job`.

### 3.2 Hình
- Vẽ texture các part `draw`: [references/painting.md](references/painting.md). Stylized thì [references/stylized-painting.md](references/stylized-painting.md) trước nét đầu tiên. Nét ref cầu kỳ và là ảnh của người dùng thì [references/lifting.md](references/lifting.md). Kho nhiễu, mask, quầng: [references/textures.md](references/textures.md).
- Có ref thì chấm từng nét cạnh ref: [references/match-ref.md](references/match-ref.md).
- Mesh riêng, `mesh` · `orient`, nhân vật là khối: [references/build-3d.md](references/build-3d.md).

### 3.3 Shader và màu
[references/shaders.md](references/shaders.md): họ shader, dải màu, quầng, nhòe, loang. Kỹ thuật động của bước Animation đã vào `params` và curve, chỉnh số cho đẹp chứ không đổi kỹ thuật thầm. Nguyên tố (lửa, băng, sét, nước…): [references/elements.md](references/elements.md).

### 3.4 Nhịp
Dải số và lỗi hay gặp: [references/timing-motion.md](references/timing-motion.md). Thiếu motion cho một lớp thì chọn trong [references/motions.md](references/motions.md). Năm luật đúng với mọi phong cách:

1. **Khung chạm mạnh nhất.** Trễ một khung là yếu đi một nửa. Không có cú chạm (aura, ambient, telegraph, zone lúc giữ) thì ngược lại: hiện dần.
2. **Tuổi thọ so le.** Lóe chết trước, thân chết sau, tàn dư chết cuối.
3. **Ra khác vào.** Vào bằng cỡ hoặc độ dài; ra bằng tan, co, nguội, vỡ, hoặc mờ kèm một trong các cách đó.
4. **Có khối lượng.** Vật nhẹ bắn ra rồi hãm, vật nặng rơi theo trọng lực, khí nóng bốc lên. Vật cứng thì dội lại đúng như bước Motion ghi.
5. **Ba bậc sáng tách nhau**: nền tối, thân, lõi. Bậc nào cũng sáng thì không có gì sáng.

Chỉ cú chạm được bật tức thì. Mọi thứ khác lớn dần hoặc đậm dần, đổi hình thì biến hình: bảng "Không bật, không nháy" trong file trên.

### 3.5 Duyệt rồi đưa lên trang

```sh
python scripts/form3d.py check TAM/effect.json
python scripts/page.py build TAM/effect.json TAM/RA.html
python scripts/page.py comp TAM/RA.html HIT TAM/hit.png    # 8 nhịp, 7 góc xoay, nền sáng, ảnh ref cùng vùng
python scripts/likeness.py sheet TAM/effect.json TAM/RA.html INPUT_DIR TAM/so.png    # ref cạnh bản dựng từng vùng
python scripts/page.py publish TAM/effect.json INPUT_DIR
```

Nhìn tờ duyệt, chạy `likeness.py plan` và `likeness.py sheet`, nêu ba điểm yếu nhất, sửa, chụp lại, tối thiểu hai vòng. Khói, hơi, bụi thì xem thêm tám khung liền nhau cách 0,25 s: đường bao phải đổi, các luồng phải lệch nhịp.
**Xong khi** component đẹp mà không cần cái khác đỡ, góc 90° và từ trên cũng đọc được, đặt cạnh ref nhận ra cùng khối, cùng nét, cùng độ dày chi tiết và màu, mọi dòng `details` chỉ ra được trên bản dựng. Rồi `publish`.

## 4. Ghép và duyệt cả effect

Chỉnh chỗ giao nhau: cái sau bắt đầu khi cái trước chưa tắt hẳn, mỗi lúc chỉ một cái sáng nhất. Chạy `page.py check`, `film`, `jumps`, rồi soát bằng mắt:

- Che chữ, chỉ nhìn bóng: người lạ gọi đúng tên tình huống và chỉ đúng hướng lực.
- Từng dòng "Lỗi hay gặp" của file tình huống và mục soát của file phong cách.
- Nền sáng và nền tối đều đọc được; ở camera game không thấy cạnh quad hay mesh bị cắt.
- Mặt, ngực nhân vật và đòn sau không bị che quá 0,2 s. Nhân vật là khối thì `blocks.py check` không báo lớp chìm.
- Xoay 45°, 90°, 135°, 180° và từ trên: không ra tấm mỏng, vòng và quầng không trượt khỏi tâm.
- Từng nhịp 1/60 giây: không gì bật ra hay biến mất trừ cú chạm.
- Tắt từng lớp: không thấy khác thì bỏ.

**Xong khi** `check` in toàn ĐẠT, mục nhìn bằng mắt nằm trong `review`, giả định trong `notes`, chỗ khác ref trong `changes`, và `publish` lần cuối không còn lớp nháp nào.

## 5. Báo lại

Nói người dùng tải lại trang và xem bước nào, đã đổi gì so với ref, texture nào nhấc từ ref hoặc mượn trong kho (trích từ game thương mại thì chỉ dùng nội bộ). Muốn trang có lời giải thích từng part thì bước kế là `vfx-pipeline-visualization`. Chuyển sang engine chỉ khi được yêu cầu: [references/engine-export.md](references/engine-export.md).
