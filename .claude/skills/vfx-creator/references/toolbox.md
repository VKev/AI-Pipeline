# Kho và script của vfx-creator

**Loại:** Cách làm (danh sách công cụ).

Tra khi không biết việc này đã có công cụ chưa. **Có rồi thì dùng, đừng viết lại.** Đường dẫn tính từ thư mục skill.

Lệnh nào cũng có `--help`, trừ mô đun ghi "gọi từ".

Mục: [Kho](#kho) · [Script theo nhóm việc](#script-theo-nhóm-việc) · [Từng script](#từng-script)

## Kho

| Cần | Ở đâu |
|---|---|
| Mẫu chạy được, một tình huống hai phong cách | `assets/templates/<tình huống>-<phong cách>.json` + `.jpg`; bảng `index.csv`. Riêng nổ stylized là `assets/web/example.json` |
| 23 motion: ảnh từng khung, số, đoạn mã | `assets/motion/motions.jpg`, `motions.json`, `curves.json` |
| 55 recipe từng lớp, trích từ một game anime | `assets/recipes/`, lọc `index.csv` theo `situation`, `motions`; [recipes.md](recipes.md) |
| Texture, mesh có sẵn | `assets/textures/index.csv`, `assets/meshes/index.csv` |

## Script theo nhóm việc

| Nhóm | Script trong `scripts/` |
|---|---|
| Trang: nháp, dựng, soát, chụp, `publish` | `page.py` |
| Đặt hình vào không gian | `form3d.py`, `blocks.py` (nhân vật là khối), `camera.py` (giải camera ref) |
| Vẽ texture xám | `paint.py`, `trace_puff.py`, `brush.py`, `lift.py`, `noise.py`, `water.py` |
| Tách ref thành lớp, đo giờ, cỡ, màu từng lớp | `../vfx-parts/scripts/peel.py` |
| Lấy hình từ video ref, tìm ô nhiễu | `../vfx-texture/scripts/warp.py`, `noisefit.py`; ảnh ref có hiệu ứng màn hình thì `../vfx-parts/scripts/clean.py` |
| Part nào đè part nào, khung nào đứng một mình | `../vfx-parts/scripts/cover.py` |
| Lấy hình từ ref | `trace.py`, `foam.py`; `film.py` (cả chuỗi khung, lựa chọn cuối) |
| Đo | `grade.py` (mọi phép cùng lúc), `angles.py`, `orbit.py`, `likeness.py`, `alike.py`, `closeup.py`, `feel.py`, `style.py`, `look.py` |
| Dải màu, curve | `../vfx-texture/scripts/ramp.py`, `../vfx-3d/scripts/curve.py` |
| Sang engine | `game.py` |

## Từng script

| Script | Việc |
|---|---|
| `scripts/page.py` | nháp, dựng, soát, chụp, đưa vào trang chung (gọi `start.py`, `pack.py`) |
| `scripts/bands.py` | `measure`: diện tích năm bậc nhiệt từng khung so với ref, gọi tên lỗi theo component. `test` |
| `scripts/unseen.py` | `measure`: khối 3D ở góc không có ref. `seed`: gieo lỗi mà góc ref không thấy để thử phép kiểm. `test` |
| `scripts/form3d.py` | đặt dải, hạt, sét vào không gian; đo độ phẳng; `check` báo `DÁN CONG` khi ảnh của một góc máy bị trải lên mesh cong |
| `scripts/blocks.py` | nhân vật là khối: điểm gắn, vết nứt và sét ôm thân, lớp chìm |
| `scripts/camera.py` | đưa số đo điểm ảnh trên ref về mét, giải camera ref: `solve` từ vòng nằm sàn và người, `fall` từ đá văng rồi rơi khi video không có thước đo nào |
| `scripts/paint.py`, `trace_puff.py` | vẽ texture xám, đo màu ref |
| `scripts/brush.py`, `brush_kinds.py`, `lift_kinds.py` | bộ cọ stylized, gọi từ mã vẽ của effect |
| `scripts/lift.py` | nhấc nét vẽ từ ảnh ref ra texture |
| `../vfx-texture/scripts/warp.py` | `make` cắt đúng một part khỏi khung ref bằng mask, bóc lớp đè lên, nắn thẳng, đổi xám, đo bản đồ cháy và chỗ đứng từng mảnh; `match` chấm bản dựng cạnh ref |
| `../vfx-texture/scripts/noisefit.py` | `read` phân loại hình vẽ, mòn, trôi, nhiễu; `fit` ra ô nhiễu, mask, tốc độ cho `params.noise`; `test` tự thử trên năm loại dựng sẵn |
| `../vfx-texture/scripts/detail.py` | `read` part dày nét ở đâu, giản lược ở đâu; `smear` khung nào nhòe một hướng, góc mấy độ; `compare` bản dựng giàu nét bằng mấy phần ref, và bao nhiêu phần nét nằm đúng chỗ |
| `../vfx-texture/scripts/straighten.py` | `read` nhiều lần hiện của một hình là một ô bị nhiễu bẻ hay nhiều ô, trả ô đã duỗi; `test` tự kiểm |
| `../vfx-parts/scripts/bend.py` | `scan` tìm chỗ nền bị bẻ cong, `read` nền quanh từng cú dời bao nhiêu, nhiễu bẻ hay sóng nở, ref cạnh bản dựng; `test` tự kiểm |
| `../vfx-parts/scripts/cover.py` | `table`, `sheet`: mỗi part đứng một mình ở khung nào, cái gì đè lên, mảng nào chưa ai nhận |
| `../vfx-parts/scripts/clean.py` | `list`, `out`: ảnh ref nào sạch, ảnh nào phải gỡ méo, gỡ lệch màu trước khi lấy hình |
| `scripts/noise.py` | ô nhiễu xám theo chất (khói, lửa, mực, nứt, vỡ mảnh, sợi xoáy…), soát ô tan có đều không |
| `scripts/water.py` | hình nước theo khung, sợi chảy, mảnh nước văng |
| `scripts/trace.py` | kéo thẳng hình cong trên ref ra khuôn texture, lấy mảnh văng từ ref, đếm số dòng tách rời |
| `scripts/foam.py` | bọt, nước văng, mảnh vỡ: lấy từng mảng thật của video ref thành chuỗi hình, hướng trôi và đường bay |
| `../vfx-parts/scripts/peel.py` | `sheet` tách một ảnh ref ra lõi, thân, nét mảnh, khe tối, quầng, phần ở lại; `curve` ra giờ sinh, đỉnh, tắt, cỡ và độ mạnh từng lớp thành curve dán được |
| `scripts/film.py` | **lựa chọn cuối, cho một lớp**: tách video của người dùng thành phim theo mặt 3D (sàn, tấm đứng): kiểm camera, tìm tâm hay độ cao, xem từng phim một mình, ra tờ xám và lớp dán vào `effect.json` ([film-from-video.md](film-from-video.md)) |
| `scripts/closeup.py` | phóng to, trải phẳng dải, đo độ giàu trong lòng dải, đọc giờ tới và rút, nắn đường 3D theo ảnh |
| `scripts/feel.py` | đo cảm giác theo thời gian: năng lượng từng khung, quầng, dải lệch chỗ, đoạn giữa hai khung, nhân quả |
| `scripts/angles.py` | soi mọi góc: so từng góc với ref hoặc xoay mà soát, chỉ ra part sai và bước phải sửa, trải mặt vành và mặt sàn từ mọi góc, thử lớp nào nên quay về camera và lớp nào nằm yên ([angles.md](angles.md)) |
| `scripts/orbit.py` | phần đi một vòng mà `angles.py measure` gọi. Chạy riêng được: `solo` từng lớp một mình ở ba góc, nhắc tấm đứng mang hình của sàn; `sheet` góc × giây tùy chọn; `pair` bản dựng trên, video dưới |
| `scripts/grade.py` | chạy cùng lúc bốn phép đo (vùng, khung, nhịp sáng, mọi góc) rồi gộp vào `effect.json` |
| `scripts/likeness.py` | `sizes` từng part một mình so với hộp của bước Part; so từng vùng và mọi khung với ref, so bản dựng với bản phân tích, giữ cổng của `publish` |
| `scripts/halo.py` | quầng theo khoảng cách tới mép hình, ref cạnh bản dựng, thiếu do bloom chung hay do một lớp; `--test` tự kiểm |
| `scripts/alike.py` | thước đo giống ref mà `likeness.py` dùng: khớp hình, mép, nét, màu, quầng, đốm; `test` để thử chính cái thước |
| `scripts/style.py`, `look.py` | so nét với ref |
| `scripts/game.py` | bảng renderer và độ nặng từng lớp khi chuyển sang engine |
| `../vfx-texture/scripts/ramp.py`, `../vfx-3d/scripts/curve.py` | pha dải màu, dải lửa theo nhiệt, soát dải; đường qua điểm, ném trúng đích, curve ra mốc |
