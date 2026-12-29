# Chọn kỹ thuật động cho texture

**Loại:** Cách làm. Tỉ lệ đếm trên thư viện là Kinh nghiệm.

Đọc khi chọn `tech` cho từng part. Số để đặt và ô nhiễu: [numbers.md](numbers.md). Cách làm riêng của thân xoáy, dải chảy, chém, nước, khói: [matters.md](matters.md).

## Thang kỹ thuật: thử từ trên xuống

Một part là **một hình vẽ đứng yên cộng một luật đổi**. Luôn chọn bậc cao nhất trong bảng mà vẫn ra được thứ ref có. Mỗi bậc xuống là đắt hơn, cứng hơn, khó chỉnh hơn.

| Bậc | Cách | Ra được |
|---|---|---|
| 1 | hạt: cỡ, dài, xoay, độ đặc theo `curve`; lực, đường bay, kéo dài theo tốc độ | bung, hãm, co, rơi, xoáy, tắt, rung |
| 2 | dải màu theo tuổi (`ramp`), nhiệt riêng từng hạt | nóng rồi nguội, lửa thành khói |
| 3 | đổi trên mặt hình. UV: `pan`, `sweep`, `strata`. Mask: `masked`. Ảnh thứ tự: `wipe`, `drain`. Nhiễu: `dissolve`, `warp`, `flow`. Dời đỉnh: dải lượn, mesh nở | chảy, quét, mọc, cháy lan, thủng, liếm, cuộn, uốn |
| 4 | nhiều hạt của 3–4 hình vẽ, lệch giờ, cỡ, góc | khối lửa, đám khói, hoa lửa: đường bao của **cả đám** đổi liên tục dù hình nào cũng đứng yên |
| 5 | tách thêm lớp rồi quay lại bậc 1 | mọi thứ còn thấy "đổi hẳn mỗi khung" |
| 6 | vẽ theo khung: `flipbook`, `morph`, `vectors` | dáng đổi có thứ tự mà năm bậc trên không ra |

Bậc 3 không chỉ là nhiễu. Hỏi thứ gì làm nó đổi rồi mới chọn: cháy lan từ gốc thì ảnh thứ tự, chảy dọc thì UV, bị xé thì nhiễu. Bảng đủ các món và khóa để đặt: [Bộ đồ nghề](../../vfx-creator/references/layers.md#bộ-đồ-nghề). `check` nhắc khi quá nửa số part cùng dựa vào một món nhiễu.

Có video ref **không** phải lý do để xuống bậc 6. Video dùng để đo cỡ, giờ, số lượng, màu, và để biết **nhiễu nào đang chạy**. "Mỗi khung một hình khác" nghĩa là một ô nhiễu trượt trong một mask, không phải một chồng tranh.

Bước Texture đã đo và ghi `made`. Lấy thẳng, đừng đoán lại:

| `made` | Kỹ thuật | Số lấy từ đâu |
|---|---|---|
| `drawn` | `none`, hoặc `ramp` | curve của hạt |
| `erode` | `dissolve` bằng bản đồ cháy của chính ô đó | curve ngưỡng do `warp.py` đo theo tuổi |
| `pan` | `masked` hoặc `pan` | `noise.pan`, đồng hồ `noise.clock` |
| `noise` | `flow`: nhiễu cắt trong mask, uốn bằng ô thứ hai | `noise.scale`, `noise.pan`, `noise.bend`, `noise.clock` |

**Hai đồng hồ.** Mọi bản giống nhau ở cùng **giây của video** thì nhiễu chạy theo giờ chung (`world`). Giống nhau ở cùng **tuổi** thì chạy theo tuổi hạt (`age`).

### Khi nào được vẽ theo khung

Đủ cả bốn điều mới dùng, và ghi vào `whyFrames` của part (thử gì rồi, thiếu gì):

1. Part đã tách tới lớp nhỏ nhất, đứng một mình vẫn thấy dáng đổi hẳn.
2. Đã dựng thử bằng bậc 1–4 và nhìn thấy cái còn thiếu, gọi tên được nó.
3. Nó sống từ 0,25 s, to, và là chỗ mắt nhìn vào. Hạt nhỏ, chớp ngắn thì không ai thấy khác.
4. Từ 4 tới 16 ô vẽ mới. Quá 16 ô là đang chép video chứ không phải vẽ hoạt hình.

Cả effect tối đa **một phần năm** số part ở bậc 6. `check` nhắc khi vượt.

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
   | vẫn hình đó nhưng uốn, giãn, thủng dần khi bay | `warp` hoặc `flow`, cộng `dissolve`, cộng kéo dài |
   | đường bao của cả đám đổi liên tục | `none` hoặc `dissolve` trên từng hạt, `vary` rộng: nhiều hạt của 3–4 hình lệch giờ |
   | dáng đổi hẳn, có thứ tự, đã thử các dòng trên | `flipbook` 4–16 ô, xem [điều kiện](#khi-nào-được-vẽ-theo-khung) |
   | dáng đổi hẳn, không thứ tự | `flicker` |
   | dáng A thành dáng B một lần | hai lớp nối nhau, lớp sau lộ ra khi lớp trước tan; không được mới `morph` |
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
| Múi khói, cụm bụi, cụm mây | không trượt. Cuộn viền, ăn dần | `flow` có `swirl`, `dissolve`; vài cụm chồng nhau lệch giờ |
| Tấm quay về camera có hình rõ | xấu: mép đứng, ruột trôi | `none`; cần sống thì `warp` nhẹ và `dissolve` |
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
| tấm quay về camera | 2% | 22% | 67% | đổi cỡ, độ đặc; cần động hơn thì `flow`, `dissolve`, hoặc thêm hạt lệch giờ |

| Part | Thường dùng | Kèm trên hạt |
|---|---|---|
| cung chém | `sweep` u trong **cả đời**: nét đi cùng lưỡi kiếm rồi còn trượt lên lưỡi, chậm dần, không dừng hẳn. `dissolve` từ 60% đời, lỗ tan trôi cùng nét | mesh đứng yên, giữ cỡ |
| nét chạy trên dải chém | `pan` hoặc `sweep` nhanh hơn thân 2–3 lần, tắt trước thân | |
| dải nước, dải lửa, dải năng lượng | `masked` + `drain`: một dáng, sợi chảy trong lòng, đầu tới đuôi rút | mesh đứng, đỉnh dạt ra 5–20 cm |
| mảnh nước văng, bọt, mảnh vỡ | `dissolve` nhiễu to + `warp`: mòn từ mép, đứt ở cổ. 4–6 hình vẽ sẵn lỗ và cổ hẹp | bung nhanh rồi hãm, kéo dài theo hướng bay; hướng xếp và khoảng trống theo ref |
| móc, vuốt, lưỡi lửa, sao của cú trúng | 3–5 hình, mỗi hạt một giờ: `dissolve` từ gốc, `ramp` nguội | `lenCurve` vọt rồi hãm, xoay ít, mỗi vệt lệch 0–3 khung |
| hoa lửa, cú trúng lớn | tách: lõi, khe tối, 5–12 lưỡi, vòng, quầng, kim. Không lớp nào mang cả bông | mỗi lưỡi một góc, một cỡ, một giờ |
| vòng sóng, vết sàn | `sweep` v, rồi `dissolve` | nở nhanh rồi chững |
| vết nứt, băng lan, chữ phép | `wipe` theo ảnh thứ tự, xong trong 0,2–0,6 s đầu | đứng yên |
| thân lốc, miệng xoáy, cổng | `strata` 3–4 tầng, `dissolve` lúc vỡ, sợi rách trước | mesh thắt lại rồi bung |
| thân beam, dòng năng lượng | `strata` 2–3 tầng, `warp` nhẹ ở tầng trong | co bề ngang lúc tắt |
| khiên, vỏ cầu | `pan` chậm, `dissolve` lúc hết | nở quá cỡ rồi về |
| luồng khói, hơi có dáng | `flow` có `swirl` + `dissolve`, nhiễu trôi từ gốc ra ngọn; 2–4 dáng luồng | gốc bám nguồn, ngọn chạy trước, chậm dần, dài thêm 1,3–2 lần |
| mù nền không dáng | `flow` 0,15–0,3 và `dissolve` | trôi rất chậm, mỗi mảng một hướng |
| lửa cháy | `pan` nhiễu lên trên ở ô erode cộng `dissolve` theo chiều cao, `warp` | nhiều lưỡi lệch nhịp |
| sét, tia điện | `flicker` | hiện nguyên, tắt trong 2–3 khung |
| lõi nổ thành khói | `ramp` nguội trên cùng cụm bông; khói là lớp riêng ở lại sau | 8–20 cụm nở lệch giờ |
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
