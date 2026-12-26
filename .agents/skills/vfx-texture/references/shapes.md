# Hình của ô

Một ô ảnh là **một hình trọn**, từ gốc tới ngọn, đúng tỉ lệ dài rộng của ref. Không vẽ nửa hình rồi trông vào shader kéo ra.

## Việc nào hình nào

| Part là | `shape` | Dáng phải có | `cell` | `flow` | `pivot` |
|---|---|---|---|---|---|
| lóe bắn, lóe chạm | `star` | một gai chính dài gấp đôi, các gai còn lại dài ngắn khác nhau, lõi lệch tâm | vuông | `none` | giữa |
| gai, tia mọc từ một điểm | `streak`, `petal` | gốc rộng tan vào nguồn, mút kim, bụng lệch | cao 3–5 lần rộng | `v+` | dưới |
| tia lửa, vụn bay | `streak` | một đầu tù sáng, một đuôi dài | dài 3–6 lần | `v+` | giữa |
| sét, tia điện | `bolt` | trọn một tia, có góc, màng, nhánh. Xem bảng dưới | dài 3–5 lần | `none` | gốc |
| thân beam, dải năng lượng | `strip`, `wave` | mảng lớn chảy dọc, khe tối, hai mép sáng | dài 2–8 lần | `u+` | trái |
| dải lụa, luồng hút | `wave` | một mảng rộng, một mép sắc, một hai sợi lơi, một chỗ vặn | dài 5–12 lần | `u+` | trái |
| vòng phép, vòng sóng | `ring` | một bản dày, hai tới bốn sợi rời hở, không đều quanh vòng | cuốn thẳng: u quanh vòng, v từ trong ra | `v+` | giữa |
| vệt chém | `arc` | dày ở đầu, vuốt nhọn về đuôi, nằm gọn trong ô | dài 2–4 lần | `u+` | giữa |
| lửa, khói nổ | `blob` | múi to nhỏ lẫn lộn, có mảng tối trong lòng | vuông | `none`, lửa `v+` | giữa, lửa ở dưới |
| luồng khói, hơi lạnh | `plume` | gốc dày dính nguồn, chỗ vặn chữ S, hai ba màng chồng, lỗ thủng, ngọn xé. Mỗi ô một dáng khác hẳn, và mỗi dáng có vài khung từ lúc bung tới lúc rách | dài 1,5–3 lần | `v+` | gốc |
| tấm băng, sương trên sàn | `plate` | một tấm liền: đặc ở chân, gân tỏa ra chẻ nhánh, vân hạt giữa gân, mép răng cưa | theo `foot` của bước 3D | `none` | giữa |
| băng, đá, kính vỡ | `shard` | mặt vát, mỗi mặt một bậc xám, một cạnh sáng | theo mảnh | `none` | giữa, mọc thì dưới |
| vết nứt, rễ băng | `crack` | gốc to, chẻ nhánh, nhánh vượt ra ngoài nền | vuông | `v+` | giữa |
| mạch điện mềm, mạng băng | `web` | ô to nhỏ không đều, có ô hở | vuông | `none` | giữa |
| chữ phép, ký hiệu | `glyph` | đọc được ở 64 px | vuông | `none` | giữa |
| xoáy quanh lõi | `swirl` | hai ba cánh dài ngắn khác nhau | vuông | `none` | giữa |
| nhiễu | `tile` | không có chỗ nào nổi bật | vuông | theo dòng | |
| quầng, mask tròn | `disc` | thường không cần, để shader | vuông | `none` | giữa |

## Tỉ lệ, lưới, lặp

- **`cell`** theo `size` của bước 3D. Lệch quá 1,7 lần là thấy kéo giãn. Dải dài hơn mọi nét thì cho nhiều nét nối nhau lệch nhịp, không kéo dài một nét.
- **`grid`**: hạt sinh nhiều thì 4–8 dáng khác hẳn nhau, có dáng dài, dáng ngắn, dáng gãy. Một thứ chỉ có một bản thì một ô.
- **`wrap`**: thứ chảy mãi thì ghép liền theo chiều chảy (`repeat-u`). Thứ quét một lần, gai, sao thì `clamp`, chừa trống hai đầu và ít nhất 2% viền mỗi ô.
- Chân gai, lửa, bụi hất chạm đáy ô để đặt pivot ở chân.
- 256 cho hạt nhỏ, 512 cho hình chính, 1024 cho sheet hoặc vật chiếm nửa màn hình. Thu về 64 px vẫn nhận ra hình là đạt.
- **Sheet chạy từng khung**: nổ 4 ô (nhỏ → to nhất ngay ô 2 → vỡ mảnh → gần trống), khói 8–16 ô (to nhất ở một phần ba đầu, ô cuối trống). Lưới hay gặp trong thư viện: 2×4, 3×2, 4×4, 4×3, 3×3.

## Tia điện và tia năng lượng

"Sét" không phải một thứ. Mỗi họ nét của bước BBox là một texture riêng.

| Họ | Dáng | Bề ngang so với dài, cỡ chừng |
|---|---|---|
| `bolt` sét dày | leo bậc thang về một hướng: khúc dài gần đúng trục, khúc ngắn bẻ ngang, 7–9 góc, lệch trục dưới 1/10; góc phình có màng tam giác, mấu đi quá góc, nhánh bằng nửa thân | 1/40–1/60 |
| `bend` sét uốn | lượn dài rồi gập gắt một hai chỗ, nhánh móc, gốc chìm trong quầng | 1/40 |
| `thread` sét mảnh | khúc thẳng, không quầng | 1/70 |
| `fork` sét chẻ gốc | hai chân mảnh chập lại, ngọn phình như mũi giáo, viền khác sắc | 1/15 |
| `thorn` gai | chân rộng tan vào nguồn, thon một mạch | 1/6 |
| `ray` tia mềm | màn loe dần, không mép, vài thớ sáng | 1/3 |
| `silk` tia lụa | cong dài, một mép sắc, sợi lơi | 1/8 |
| `spindle` thoi | lõi sáng, một đầu tù, một đuôi dài | 1/5 |

Bề ngang thật thì đo trên ref bằng `sweep.py lines` của `vfx-bbox`. Trả lời đủ sáu câu cho mỗi họ rồi viết vào `outline`, `stroke`: gốc bám vào đâu, thân dày mỏng mấy lần, chỗ gập có gì, nhánh rẽ từ đâu, đầu mút nhọn hay chẻ hay tan, quầng rộng bao nhiêu.

## Khối trong, vòng khép kín, mặt sàn

Rải nhiễu cho giống luôn ra sai. Đo ra mét trước, đặt chỗ, rồi mới vẽ.

- **Vẽ theo lớp, từ sau ra trước**, ghi vào `layers`. Một lượt vẽ gộp ra mảng bệt.

| Khối | Lớp, từ sau ra trước |
|---|---|
| luồng khói | thân mờ, đặc ở gốc → màng hai lệch hướng, trượt lên màng một → một mép sắc 2–3 px, mép kia mất → lỗ thủng dài theo dòng, ngọn xé 2–4 ngón → bụi mịn trong thân, vài bông tuyết lớn ngoài mép |
| vỏ băng chia ô | lòng ô trong, sương ăn vào từ **một** phía → viền ô phồng ở chỗ ba ô gặp nhau → đường sáng mảnh hai bên viền → khe tối 1–2 px nằm **giữa** viền → bụi tuyết đọng ở góc dưới ô |
| tấm băng sàn | sương đặc ở chân, loãng dần → 7–12 gân lớn, gốc to ngọn mảnh → mỗi gân chẻ 2–4 nhánh → vân hạt giữa gân → mép vỡ vụn, vài gân vượt ra ngoài |
| tinh thể | mặt tối → mặt sáng → cạnh sáng mảnh → vết trong lòng → chân chìm vào tấm băng |
| nhũ băng | dải gốc liền → thanh dài ngắn chênh 3–6 lần, có quãng trống → cạnh sáng một bên → mút kim |

- Khe tối, viền sáng và sương của cùng một vỏ nằm **chung một hệ ô**. Vẽ thành hai tấm rời thì phải dùng chung bộ tâm ô, nếu không đường nứt chạy lạc giữa lòng ô.
- **Đo ô trên ref trước**: đếm số ô nhìn thấy, đo cỡ ô lớn nhất và nhỏ nhất, phần thân còn lộ ở ba đoạn trên, giữa, dưới. Vẽ xong đo lại đúng các số đó.
- **Khối trong** (băng, kính): lòng ô gần như trong suốt, đặc chỉ ở viền ô, chỗ ba ô gặp nhau, đỉnh và chân. Viền khối dày lên là `fresnel` của shader.
- **Vòng khép kín**: đếm số sợi thật trong ref, thường hai tới năm sợi mảnh lệch tâm và lệch nghiêng nhau. Mỗi sợi là một dải khép vòng.
- **Mặt sàn**: nền bậc thềm sáng dày ở gốc và loãng dần, rễ to gãy khúc chẻ nhánh vượt ra ngoài nền, màng tối giữa các rễ để rễ nổi. Vẽ thêm vài rễ hướng thẳng về camera ref vì phối cảnh nén chúng lại còn rất ngắn. Cỡ lấy ở `foot` của bước 3D, đừng lấy theo tỉ lệ hộp trên ảnh. Vết nứt vẽ rời thành từng nét mảnh gãy khúc thì đọc ra tia sét: gân phải mọc ra từ tấm sương, cùng một hình.

## Hình của nhiễu và mask

| Muốn | Hình nhiễu | Trong thư viện |
|---|---|---|
| tan thành mảng to, vạn năng | mây mềm | `Noise_GE_000`, 008 |
| tan thành ô, vân băng, đá | ô tế bào, vân viền ô | `Noise_GE_005`, 006, 026 |
| rách theo chiều dọc: vỏ, cột, aura | vệt dọc | 001–003, 010 |
| kéo theo gió, theo cú quét | vệt xiên | 019, 024, 027 |
| lửa, dung nham, dòng xoáy | vân cuộn | 015 |
| bọt, dịch, độc | bong bóng | 007, 009 |
| tan cứng kiểu toon | mảng loang lổ cứng | 020, 023 |
| số hóa | ô vuông, thoi | 017, 018, 025 |
| điện chạy trên mặt | tia gấp khúc | 022 |

Mask hay dùng: tối dần một đầu (đầu dải), nhọn (đuôi), nón (luồng phụt), mép lửa (cột), viên nhộng (thân tia). Mask là dải xám trơn thì `gradient`, đừng vẽ tay.

Tên `Noise_GE_*` là của thư viện tham khảo. Texture dùng được ngay nằm trong kho của `vfx-creator`: `assets/textures/index.csv`.
