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
| Lấy hình từ ref | `trace.py`, `foam.py`, `film.py` (cả chuỗi khung) |
| Đo | `grade.py` (mọi phép cùng lúc), `angles.py`, `orbit.py`, `likeness.py`, `alike.py`, `closeup.py`, `feel.py`, `style.py`, `look.py` |
| Dải màu, curve | `../vfx-texture/scripts/ramp.py`, `../vfx-motion/scripts/curve.py` |
| Sang engine | `game.py` |

## Từng script

| Script | Việc |
|---|---|
| `scripts/page.py` | nháp, dựng, soát, chụp, đưa vào trang chung (gọi `start.py`, `pack.py`) |
| `scripts/form3d.py` | đặt dải, hạt, sét vào không gian; đo độ phẳng |
| `scripts/blocks.py` | nhân vật là khối: điểm gắn, vết nứt và sét ôm thân, lớp chìm |
| `scripts/camera.py` | đưa số đo điểm ảnh trên ref về mét, giải camera ref: `solve` từ vòng nằm sàn và người, `fall` từ đá văng rồi rơi khi video không có thước đo nào |
| `scripts/paint.py`, `trace_puff.py` | vẽ texture xám, đo màu ref |
| `scripts/brush.py`, `brush_kinds.py`, `lift_kinds.py` | bộ cọ stylized, gọi từ mã vẽ của effect |
| `scripts/lift.py` | nhấc nét vẽ từ ảnh ref ra texture |
| `scripts/noise.py` | ô nhiễu xám theo chất (khói, lửa, mực, nứt, vỡ mảnh, sợi xoáy…), soát ô tan có đều không |
| `scripts/water.py` | hình nước theo khung, sợi chảy, mảnh nước văng |
| `scripts/trace.py` | kéo thẳng hình cong trên ref ra khuôn texture, lấy mảnh văng từ ref, đếm số dòng tách rời |
| `scripts/foam.py` | bọt, nước văng, mảnh vỡ: lấy từng mảng thật của video ref thành chuỗi hình, hướng trôi và đường bay |
| `scripts/film.py` | tách video của người dùng thành phim theo mặt 3D (sàn, tấm đứng): kiểm camera, tìm tâm hay độ cao, xem từng phim một mình, ra tờ xám và lớp dán vào `effect.json` ([film-from-video.md](film-from-video.md)) |
| `scripts/closeup.py` | phóng to, trải phẳng dải, đo độ giàu trong lòng dải, đọc giờ tới và rút, nắn đường 3D theo ảnh |
| `scripts/feel.py` | đo cảm giác theo thời gian: năng lượng từng khung, quầng, dải lệch chỗ, đoạn giữa hai khung, nhân quả |
| `scripts/angles.py` | soi mọi góc: so từng góc với ref hoặc xoay mà soát, chỉ ra part sai và bước phải sửa, trải mặt vành và mặt sàn từ mọi góc, thử lớp nào nên quay về camera và lớp nào nằm yên ([angles.md](angles.md)) |
| `scripts/orbit.py` | phần đi một vòng mà `angles.py measure` gọi. Chạy riêng được: `solo` từng lớp một mình ở ba góc, nhắc tấm đứng mang hình của sàn; `sheet` góc × giây tùy chọn; `pair` bản dựng trên, video dưới |
| `scripts/grade.py` | chạy cùng lúc bốn phép đo (vùng, khung, nhịp sáng, mọi góc) rồi gộp vào `effect.json` |
| `scripts/likeness.py` | so từng vùng và mọi khung với ref, so bản dựng với bản phân tích, giữ cổng của `publish` |
| `scripts/alike.py` | thước đo giống ref mà `likeness.py` dùng: khớp hình, mép, nét, màu, quầng, đốm; `test` để thử chính cái thước |
| `scripts/style.py`, `look.py` | so nét với ref |
| `scripts/game.py` | bảng renderer và độ nặng từng lớp khi chuyển sang engine |
| `../vfx-texture/scripts/ramp.py`, `../vfx-motion/scripts/curve.py` | pha dải màu, dải lửa theo nhiệt, soát dải; đường qua điểm, ném trúng đích, curve ra mốc |
