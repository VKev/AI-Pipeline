# Chọn kỹ thuật động cho texture

## Bốn câu hỏi

Hỏi từng part, theo thứ tự.

1. **Tắt shader đi, chỉ để hạt bay, phóng, mờ thì có thiếu gì không?** Không thiếu thì `none`, dừng. Hầu hết đốm, tia lửa, lóe, mảnh vỡ dừng ở đây.
2. **Cái gì đổi?**

   | Đổi | Kỹ thuật |
   |---|---|
   | vị trí của vân trên hình, chảy mãi | `pan` |
   | một vệt đi qua đúng một lần | `sweep` |
   | hình bị thủng, vỡ ra | `dissolve` |
   | hình hiện dần theo một thứ tự có chủ ý | `wipe` |
   | mép uốn, rung như hơi nóng | `warp` |
   | ruột cuộn mà viền đứng | `flow` |
   | dáng đổi hẳn qua từng khung, có thứ tự | `flipbook` |
   | dáng đổi hẳn, không thứ tự | `flicker` |
   | dáng A thành dáng B một lần | `morph` |
   | chỉ màu đổi | `ramp` |

3. **Bao lâu?** Đời dưới 0,3 s thì mắt không kịp thấy cuộn đều: dùng `sweep`, hoặc bỏ. Trên 1,2 s mà vẫn nhìn thấy thì phải có thứ gì đó tiếp tục động (`pan`, `flow`), không được đứng hình.
4. **Kết thúc thế nào?** Chất rã ra thì `dissolve`. Hết năng lượng thì co hoặc `ramp` nguội. Quét ra khỏi mép thì `sweep` tự hết. Rút lui êm thì mờ dần là đủ.

## Theo dạng 3D

Đếm trên 1846 lớp dùng shader chung của 342 effect.

| Dạng | Quét UV | Tan | Đứng yên | Nghĩa là |
|---|---|---|---|---|
| mesh thật (vòng, cung, ống, vỏ) | 42% | 47% | 25% | mesh đứng chỗ, texture chạy trên mặt nó |
| tấm quay về camera | 2% | 22% | 67% | đổi cỡ, độ đặc; cần động hơn thì sheet hoặc `flow` |

| Part | Thường dùng | Kèm trên hạt |
|---|---|---|
| cung chém | `sweep` u −0,7 → 0,7 trong cả đời, `dissolve` từ 60% đời | giữ cỡ |
| vòng sóng, vết sàn | `sweep` v, rồi `dissolve` | nở nhanh rồi chững |
| vết nứt, băng lan, chữ phép | `wipe` theo ảnh thứ tự, xong trong 0,2–0,6 s đầu | đứng yên |
| thân beam, dòng năng lượng | hai lớp `pan` khác tốc độ, `warp` nhẹ | co bề ngang lúc tắt |
| khiên, vỏ cầu | `pan` chậm, `dissolve` lúc hết | nở quá cỡ rồi về |
| luồng khói, hơi có dáng | `flipbook` 8–16 khung (hoặc `morph` 3 dáng) + `dissolve` cuối đời | gốc bám nguồn, ngọn chạy trước, chậm dần |
| mù nền không dáng | `flow` 0,15–0,3 và `dissolve` | trôi rất chậm, mỗi mảng một hướng |
| lửa | `flipbook`, hoặc `pan` nhiễu lên trên cộng `dissolve` | |
| sét, tia điện | `flicker` | hiện nguyên, tắt trong 2–3 khung |
| lõi nổ thành khói | `ramp` nguội, `morph` dáng lửa sang dáng khói | |
| gai, lóe, tia lửa, mảnh | `none` | dài ra rồi co, bay rồi hãm |

## Khói: đổi dáng, không chỉ trôi

`flow`, `warp`, `dissolve` khuấy bên trong và khoét mép. **Đường bao vẫn là một.** Một dáng sống hai giây mà chỉ trôi đi thì mắt đọc ra con dấu, dù bên trong có cuộn. Khói cần ba thứ cùng lúc:

1. **Đổi đường bao theo tuổi**, ghi vào `stages`, ít nhất ba mốc: `[[0, "gốc dày, ngọn tù"], [0.35, "ngọn cuộn chữ S, màng hai trượt ra"], [0.7, "thủng hai lỗ, ngọn xé ba ngón"], [1, "đứt khỏi gốc, còn vài sợi"]]`. Dựng bằng `flipbook` có trộn khung, hoặc `morph`.
2. **Mỗi bản một đời riêng**, ghi vào `vary`: `{"life": [1.4, 3.2], "speed": [0.5, 1.5], "size": [0.6, 1.5], "shape": "4 luồng gốc, lật ngẫu nhiên, vào ở khung 0–3, cuộn trái phải xen nhau"}`. `speed` và `size` là hệ số. Dưới 1,7 lần là cả đám đi như một.
3. **Sinh theo cơn**: hai ba cơn to nhỏ khác nhau, giữa các cơn gần như trống. Sinh đều tăm tắp là băng chuyền.

| Mốc | Tốc độ | Dáng | Độ đặc |
|---|---|---|---|
| 0–15% | nhanh nhất | gốc dày, một mép sắc | lên nhanh, chưa đầy |
| 15–45% | hãm còn một nửa | ngọn cuộn, thân thắt lại, màng hai trượt lệch | đầy nhất |
| 45–75% | trôi | thủng lỗ, ngọn xé | bắt đầu loãng từ ngọn |
| 75–100% | gần đứng | rời gốc, vài sợi | tan từ mép vào, không tắt đều |

Đứng cạnh nhau thì hai lớp khói không dùng chung curve, chung nhiễu, chung tốc độ. `check` so từng cặp trong một nhóm.

**Biên độ phải thấy được.** Méo hoặc cuộn dưới 5% bề rộng ô thì tắt đi cũng không ai biết. `flow` từ 0,12, `warp` từ 0,05. Bước dựng lấy đúng số này, muốn giảm thì sửa lại ở đây.

## Số đo để đặt

**Họ Erosion** (1397 lớp, 74%). Bốn kênh theo từng hạt:

| Kênh | Việc | Có dùng | Giá trị thường gặp |
|---|---|---|---|
| dp.x | tan | 33% | 1 → 0 |
| dp.z | quét ô main | 20% | 0 → 1, hoặc −0,7 → 0,7 |
| dp.w | lực méo | 5% | quanh 0,24 |
| dp.y | dời dải sáng theo v | 4% | |

Trôi theo thời gian: nhiễu 29% số lớp, ô erode 16%, ô main 5%, mask 3%. Tốc độ quen dùng 0,2 / 0,5 / 1,0 UV mỗi giây, chạy theo v nhiều hơn theo u một chút (60/40).

**Flipbook** (165 lớp, 9%): 6–20 khung, 10–23 hình mỗi giây, giữa là 15. Lưới 2×4, 3×2, 4×4 chiếm hai phần ba. 16% còn méo thêm bằng nhiễu trong từng ô, nhờ vậy bớt thấy giật khung. Sheet chạy dưới 15 hình mỗi giây thì trộn hai khung liền nhau.

**Gradient** (124 lớp, 7%): một texture xám ra ba màu, 34% có méo, 23% đổi màu theo tuổi. **Simple** (5%): texture nhân HDR, luôn cộng sáng. **Trail** (2%): hai mask trôi nhân nhau, tắt dần về đuôi.

Ngoài shader: 69% số lớp đổi cỡ, 57% đổi độ đặc, 35% đổi màu. Một nửa số lớp sống dưới nửa giây.

## Tổ hợp hay gặp

- **Ba tốc độ.** Thân chảy một tốc độ, vân chảy gấp đôi, nhiễu méo chạy chéo. Hai lớp cùng tốc độ thì nhìn ra một tấm ảnh trượt.
- **Quét rồi tan.** `sweep` lo khung đầu, `dissolve` lo phần sau. Bắt đầu tan khi quét đã qua 80%.
- **Hình tự làm nhiễu.** Lấy chính texture hai tông làm ô erode: vùng xám tan trước, nên nét tự mảnh lại từ ngoài vào.
- **Quầng ngược làm erode**: tan từ tâm ra, thành vòng rỗng.
- **Dải chuyển tông làm erode**: tan từ mép này sang mép kia, đọc như bị cuốn đi.
- **Lệch nhịp.** Hạt cứng (tia, vụn) lệch nhau tốc độ 10–20% và pha ngẫu nhiên. Khói, hơi, bụi lệch từ 1,7 lần trở lên ở cả đời, tốc độ và cỡ. Không thì cả đám tan cùng một khung.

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

- Nhiễu thô (1–2 lần lặp trên hình) cho mảng to, nhiễu mịn cho vụn. Tan bằng nhiễu mịn thì lốm đốm như nhiễu sóng.
- Nhiễu của vệt kéo dài theo chiều chạy, không ngang.
- Mép tan: 0 là cắt cứng (toon, stylized), 1 là mềm (khói, realistic).

## Giữ cho mượt

- Không gì bật ra hay biến mất giữa hai nhịp 1/60 s, trừ khung chạm và `flicker`.
- `pan` trên ô ghép liền phải khớp mối nối, trên ô `clamp` thì hình chạy mất.
- `flicker`: mỗi dáng sống 1–3 khung ở 30 fps, nhiều hạt lệch nhịp để không lúc nào tắt hẳn.
- `sweep` có hai đầu ô để trống, nếu không thì khung đầu và khung cuối thấy một vạch cắt.
- `morph` cần hai dáng cùng tâm, cùng khối lượng. Khác nhiều thì cho gối nhau 0,15–0,2 s.
- `warp` trên 0,3 làm nát nét vẽ. Nét càng sắc càng ít méo.
- Curve kéo dài quá 2,5 s thì mắt không thấy nó chạy. Dồn vào đầu hoặc cuối đời.

## Xem kỹ thuật chạy thật

Thư viện mẫu, chỉ đọc: `D:/Brainstorm/AsuraJang/.output/arena-modules-unity/Docs/visualization/vfx/library`. Mở `index.html` để xem từng effect và từng lớp chạy. Tìm effect cùng loại bằng `python ../vfx-parts/scripts/library.py find LIB <từ khóa>`, rồi ghi tên lớp giống nhất vào `like`.
