# Chọn kỹ thuật động cho texture

**Loại:** Cách làm. Tỉ lệ đếm trên thư viện là Kinh nghiệm.

Đọc khi chọn `tech` cho từng part. Số để đặt và ô nhiễu: [numbers.md](numbers.md). Cách làm riêng của thân xoáy, dải chảy, chém, nước, khói: [matters.md](matters.md).

## Bốn câu hỏi

Hỏi từng part, theo thứ tự.

1. **Tắt shader đi, chỉ để hạt bay, phóng, mờ thì có thiếu gì không?** Không thiếu thì `none`, dừng. Hầu hết đốm, tia lửa, lóe, mảnh vỡ dừng ở đây.
2. **Cái gì đổi?**

   | Đổi | Kỹ thuật |
   |---|---|
   | vị trí của vân trên hình, chảy mãi | `pan` |
   | vân của cả một thân xoay hoặc chảy, có trong có ngoài | `strata` |
   | lòng của một dải chảy mà dáng ngoài đứng đúng chỗ | `masked` |
   | một vệt đi qua đúng một lần | `sweep` |
   | hình bị thủng, vỡ ra | `dissolve` |
   | hình hiện dần theo một thứ tự có chủ ý | `wipe` |
   | đuôi rút dần dọc dải thay vì tắt cả tấm | `drain` |
   | mép uốn, rung như hơi nóng | `warp` |
   | ruột cuộn mà viền đứng | `flow` |
   | vẫn hình đó nhưng uốn, giãn, thủng dần khi bay | `vectors` |
   | dáng đổi hẳn qua từng khung, có thứ tự | `flipbook` |
   | dáng đổi hẳn, không thứ tự | `flicker` |
   | dáng A thành dáng B một lần | `morph` |
   | chỉ màu đổi | `ramp` |

3. **Bao lâu?** Đời dưới 0,3 s thì mắt không kịp thấy cuộn đều: dùng `sweep`, hoặc bỏ. Trên 1,2 s mà vẫn nhìn thấy thì phải có thứ gì đó tiếp tục động (`pan`, `flow`), không được đứng hình.
4. **Kết thúc thế nào?** Chất rã ra thì `dissolve`. Hết năng lượng thì co hoặc `ramp` nguội. Quét ra khỏi mép thì `sweep` tự hết. Rút lui êm thì mờ dần là đủ.

## Chỗ nào chạy texture thì đẹp

Chạy được chưa chắc nên chạy. Hỏi ba câu, đủ ba "có" thì cho chạy:

1. **Mép có giấu được không?** Vân trôi qua mép mà mép đứng yên thì ra tấm kính có tranh phía sau. Mặt ôm kín (thân lốc, miệng xoáy, ống, vòm) không có mép: vân khuất ra sau rồi trở lại.
2. **Mắt có theo được một nét không?** Nét phải đi một quãng thấy được trong 0,3–0,6 s rồi mới khuất. Nhanh quá là rung, chậm quá là đứng.
3. **Nét có nằm dọc chiều chạy không?** Nét dọc trượt dọc thì ra dòng chảy. Nét ngang trượt dọc thì ra băng chuyền.

| Chỗ | Chạy? | Bằng gì |
|---|---|---|
| **Thân xoáy, thân lốc, miệng xoáy, cổng dịch chuyển** | rất đẹp, là chỗ đáng làm nhất | `strata`: lọn trong thân cùng chiều, khác tốc độ |
| **Thân beam, cột sáng, khiên, quả cầu năng lượng** | đẹp | `strata` 2–3 tầng, tầng ngoài mảnh và nhanh |
| **Dải gió, dải lụa dài** | đẹp khi nét chạy dọc dải | `sweep` cho nét nhanh hơn thân 1,2–1,6 lần; hai đầu ô để trống |
| **Dải nước, dải năng lượng, vệt chém nguyên tố** | rất đẹp: hình giữ chỗ, sợi trượt bên trong | `masked`, đuôi `drain` |
| **Khe nứt, ký hiệu phát sáng** | chỉ ánh sáng chạy, hình đứng yên | `pan` ở ô `mask` |
| **Cung chém** | nét trượt, rồi dừng | `sweep` |
| Múi khói, cụm bụi, cụm mây | không trượt. Đổi dáng | `flipbook`, ruột `flow` nhẹ |
| Tấm quay về camera có hình rõ | xấu: mép đứng, ruột trôi | `none`, hoặc `flipbook` |
| Một nét cọ có đầu có đuôi (gai, lưỡi, liềm) | xấu: đầu nét trôi khỏi mép | để hạt bay, `none` |
| Đá, băng, kim loại, tấm sàn | xấu: vật rắn thành thạch | `none`, ánh quét ở `mask` |
| Hoa văn, chữ, mặt vật đọc được | xấu: mất chữ | `wipe` lúc hiện, rồi đứng yên |
| Hạt sống dưới 0,3 s | không ai thấy | `none` |

Cả effect chỉ nên có **một tới hai chỗ** chạy mạnh, là hình chính. Chỗ khác đứng yên hoặc chạy khẽ, vì mắt cần chỗ nghỉ để thấy chỗ kia đang chạy.

## Chạy nhanh thì nhòe

Quay phim và engine đều để lại vệt nhòe khi vật đi xa hơn nửa bề ngang của nó trong một khung. Dựng bằng dáng sắc nguyên thì đo ra độ gắt gấp rưỡi ref dù đúng hình đúng màu. `check` tính quãng đường mỗi khung từ hộp của bước BBox và **chặn** tới khi part có `smear`, hoặc có `crisp` nói vì sao trên ref nó vẫn sắc (nét lệch màu, tia laser).

`smear` gồm hai phần, tính từ quãng đường `d` mỗi khung: kéo dài theo hướng bay thêm khoảng `d` (`move.stretch`, `lenCurve`), và nhòe dọc nét (`params.blur`) giảm về 0 khi vật chậm lại (`blurCurve`). Nhòe đều mọi phía là mất nét, không phải nhòe chuyển động.

## Theo dạng 3D

Đếm trên 1846 lớp dùng shader chung của 342 effect.

| Dạng | Quét UV | Tan | Đứng yên | Nghĩa là |
|---|---|---|---|---|
| mesh thật (vòng, cung, ống, vỏ) | 42% | 47% | 25% | mesh đứng chỗ, texture chạy trên mặt nó |
| tấm quay về camera | 2% | 22% | 67% | đổi cỡ, độ đặc; cần động hơn thì sheet hoặc `flow` |

| Part | Thường dùng | Kèm trên hạt |
|---|---|---|
| cung chém | `sweep` u trong **cả đời**: nét đi cùng lưỡi kiếm rồi còn trượt lên lưỡi, chậm dần, không dừng hẳn. `dissolve` từ 60% đời, lỗ tan trôi cùng nét | mesh đứng yên, giữ cỡ |
| nét chạy trên dải chém | `pan` hoặc `sweep` nhanh hơn thân 2–3 lần, tắt trước thân | |
| dải nước, dải lửa, dải năng lượng có video ref | `masked` + `drain`; dáng từng khung lấy từ ref | mesh đứng, đỉnh dạt ra 5–20 cm |
| mảnh nước văng, chỉ có ảnh tĩnh | `flipbook` 6 bước lưu khoảng cách tới mép, trộn ô rồi mới cắt | bung nhanh rồi hãm, bay theo tiếp tuyến |
| bọt, nước văng, khói, mảnh vỡ **có video ref** | `vectors`, mỗi khung ref đúng một bước, mỗi mảng giờ riêng; dáng và hướng trôi lấy từ ref. `flipbook` chỉ khi đo thấy đổi hẳn | đường đi đo từ chính mảng đó, không rải ngẫu nhiên |
| móc, vuốt, lưỡi lửa, sao của cú trúng, sống từ 0,4 s | `flipbook` 8–16 dáng: bung, đúng dáng ref, mỏng dần, gãy | bay ra rồi hãm, xoay ít, mỗi vệt lệch nhịp |
| vòng sóng, vết sàn | `sweep` v, rồi `dissolve` | nở nhanh rồi chững |
| vết nứt, băng lan, chữ phép | `wipe` theo ảnh thứ tự, xong trong 0,2–0,6 s đầu | đứng yên |
| thân lốc, miệng xoáy, cổng | `strata` 3–4 tầng, `dissolve` lúc vỡ, sợi rách trước | mesh thắt lại rồi bung |
| thân beam, dòng năng lượng | `strata` 2–3 tầng, `warp` nhẹ ở tầng trong | co bề ngang lúc tắt |
| khiên, vỏ cầu | `pan` chậm, `dissolve` lúc hết | nở quá cỡ rồi về |
| luồng khói, hơi có dáng | `flipbook` 8–16 khung (hoặc `morph` 3 dáng) + `dissolve` cuối đời | gốc bám nguồn, ngọn chạy trước, chậm dần |
| mù nền không dáng | `flow` 0,15–0,3 và `dissolve` | trôi rất chậm, mỗi mảng một hướng |
| lửa | `flipbook`, hoặc `pan` nhiễu lên trên cộng `dissolve` | |
| sét, tia điện | `flicker` | hiện nguyên, tắt trong 2–3 khung |
| lõi nổ thành khói | `ramp` nguội, `morph` dáng lửa sang dáng khói | |
| gai, lóe dưới 0,4 s, tia lửa, mảnh | `none` | dài ra rồi co, bay rồi hãm |

## Tổ hợp hay gặp

- **Ba tốc độ.** Thân chảy một tốc độ, vân chảy gấp đôi, nhiễu méo chạy chéo. Hai lớp cùng tốc độ thì nhìn ra một tấm ảnh trượt.
- **Quét rồi tan.** `sweep` lo khung đầu, `dissolve` lo phần sau. Bắt đầu tan khi quét đã qua 80%.
- **Hình tự làm nhiễu.** Lấy chính texture hai tông làm ô erode: vùng xám tan trước, nên nét tự mảnh lại từ ngoài vào.
- **Quầng ngược làm erode**: tan từ tâm ra, thành vòng rỗng.
- **Dải chuyển tông làm erode**: tan từ mép này sang mép kia, đọc như bị cuốn đi.
- **Lệch nhịp.** Hạt cứng (tia, vụn) lệch nhau tốc độ 10–20% và pha ngẫu nhiên. Khói, hơi, bụi lệch từ 1,7 lần trở lên ở cả đời, tốc độ và cỡ. Không thì cả đám tan cùng một khung.

## Xem kỹ thuật chạy thật

Thư viện mẫu, chỉ đọc: `D:/Brainstorm/AsuraJang/.output/arena-modules-unity/Docs/visualization/vfx/library`. Mở `index.html` để xem từng effect và từng lớp chạy. Tìm effect cùng loại bằng `python ../vfx-parts/scripts/library.py find LIB <từ khóa>`, rồi ghi tên lớp giống nhất vào `like`.
