# Số để đặt, ô nhiễu, và giữ cho mượt

**Loại:** Mục "Số đo để đặt" là Kinh nghiệm từ thư viện của một game đấu trường anime; "Chọn nhiễu" là Cách làm; "Giữ cho mượt" là Kiến thức.

Đọc khi điền tốc độ UV, `curve`, `noise`, lưới flipbook, hoặc khi mẫu chạy bị giật, tan ào một phát, tan lốm đốm.

## Số đo để đặt

**Kinh nghiệm.** Đếm trên thư viện của một game đấu trường anime: dùng để bắt đầu, rồi chỉnh theo ref.

**Họ Erosion** (1397 lớp, 74%). Bốn kênh theo từng hạt:

| Kênh | Việc | Có dùng | Giá trị thường gặp |
|---|---|---|---|
| dp.x | tan | 33% | 1 → 0 |
| dp.z | quét ô main | 20% | 0 → 1, hoặc −0,7 → 0,7 |
| dp.w | lực méo | 5% | quanh 0,24 |
| dp.y | dời dải sáng theo v | 4% | |

Trôi theo thời gian: nhiễu 29% số lớp, ô erode 16%, ô main 5%, mask 3%. Tốc độ quen dùng 0,2 / 0,5 / 1,0 UV mỗi giây, chạy theo v nhiều hơn theo u một chút (60/40).

**Flipbook** (165 lớp, 9%: chín phần mười số lớp của game thật không cần nó): 6–20 khung, 10–23 hình mỗi giây, giữa là 15. Lưới 2×4, 3×2, 4×4 chiếm hai phần ba. 16% còn méo thêm bằng nhiễu trong từng ô, nhờ vậy bớt thấy giật khung. Sheet chạy dưới 15 hình mỗi giây thì trộn hai khung liền nhau.

**Gradient** (124 lớp, 7%): một texture xám ra ba màu, 34% có méo, 23% đổi màu theo tuổi. **Simple** (5%): texture nhân HDR, luôn cộng sáng. **Trail** (2%): hai mask trôi nhân nhau, tắt dần về đuôi.

Ngoài shader: 69% số lớp đổi cỡ, 57% đổi độ đặc, 35% đổi màu. Một nửa số lớp sống dưới nửa giây.

## Chọn nhiễu

| `noise` | Hình | Hợp với |
|---|---|---|
| `cloud` | mây mềm | khói, tan vạn năng |
| `cell` | ô tế bào | băng, đá, khiên |
| `vein` | vân mảnh viền ô | nứt, năng lượng trong thân, dung nham |
| `streak` | vệt dài một hướng | beam, cột, luồng gió, vệt chém |
| `bubble` | bong bóng | độc, nước, bọt |
| `blob` | mảng loang cứng | khói toon, tan kiểu cắt giấy |
| `pixel` | ô vuông | số hóa, dịch chuyển |
| `zigzag` | tia gấp khúc | điện chạy trên mặt |
| `ink` | vân gấp nhiều lần | mực loang, phép tối, khói cuộn |
| `fire` | múi tròn, khe tối sắc | lửa, hơi nóng |
| `ridge` | gân sáng nối nhau | sống sóng, dung nham, điện trong thân. Không làm ô tan |
| `bands` | vân đồng mức | năng lượng xếp lớp, khiên |
| `shard` | mỗi mảnh một độ xám | khiên, kính, băng vỡ từng mảnh. `hard: true` |
| `crack` | vách ô, vạch đều bề dày | nứt đá, băng |
| `wisp` | sợi uốn theo xoáy | gió xoáy, khói lụa |

Bảy hình cuối do `../vfx-creator/scripts/noise.py` vẽ; `page.py start` tự vẽ ô vào `tex/` khi có part dùng. Vì sao một ô nhiễu tan xấu: [noise.md](../../vfx-creator/references/noise.md) của `vfx-creator`.

- Nhiễu thô (1–2 lần lặp trên hình) cho mảng to, nhiễu mịn cho vụn. Tan bằng nhiễu mịn thì lốm đốm như nhiễu sóng.
- Nhiễu của vệt kéo dài theo chiều chạy, không ngang.
- **Đứng lâu rồi mất ào**: độ xám của ô dồn ở giữa, không phải lỗi của curve. `noise.py check` chỉ ra, `noise.py even` chữa.
- `flow` có hai kiểu. Mặc định méo ruột, viền đứng: thân cầu, sương dày. Thêm `"swirl": true` thì cả viền cuộn theo xoáy: khói, bụi, hơi. Nét mép cứng không dùng `swirl`.
- Mép tan: 0 là cắt cứng (toon, stylized), 1 là mềm (khói, realistic).

## Giữ cho mượt

- Không gì bật ra hay biến mất giữa hai nhịp 1/60 s, trừ khung chạm và `flicker`.
- `pan` trên ô ghép liền phải khớp mối nối, trên ô `clamp` thì hình chạy mất.
- `flicker`: mỗi dáng sống 1–3 khung ở 30 fps, nhiều hạt lệch nhịp để không lúc nào tắt hẳn.
- `sweep` có hai đầu ô để trống, nếu không thì khung đầu và khung cuối thấy một vạch cắt.
- `morph` cần hai dáng cùng tâm, cùng khối lượng. Khác nhiều thì cho gối nhau 0,15–0,2 s.
- `warp` trên 0,3 làm nát nét vẽ. Nét càng sắc càng ít méo.
- Curve kéo dài quá 2,5 s thì mắt không thấy nó chạy. Dồn vào đầu hoặc cuối đời.
