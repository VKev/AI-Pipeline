# Kinh nghiệm: đòn điện, gồng rồi bắn

**Loại:** Kinh nghiệm. **Nguồn:** một mũi tên năng lượng dựng theo video 1280 × 714, 30 khung mỗi giây, một góc máy: gồng 57 khung, bắn, tia lao đi, dư điện. Khoảng 120 lớp, phần lớn hình nhấc từ video nên chỉ để học.

**Đọc khi** effect có lõi sáng bọc điện, vỏ nổ rách, sét rẽ, mũi tên hay đạn điện. Dạng 3D, nét vẽ, màn hình: tệp cùng tên trong `vfx-3d`, `vfx-texture`, `vfx-parts`. Tia và ống: [beam.md](beam.md).

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| góc ref trùng khít, xoay ra thành quả bóng nhăn, cánh thành lưỡi liềm | bước 3D gọi vỏ nổ, lưới điện là vỏ cầu, hoa cánh là chén; hình của một góc bị trải lên mặt cong | tấm quay về camera lệch sâu, tấm khóa trục kèm đĩa. Mỗi part tròn phải có `proof` mới được là `dome` |
| nhìn nghèo, trơn hơn ref dù đủ part | sét nằm trong ô 176 × 24, tia lửa là chấm mềm, vỏ có hai hình | đo chỗ dày nét trước, vẽ trọn cả tia trong ô vuông, ba ô xám cho trắng, lam, lam đậm |
| vòng gạch vụn hiện quanh lõi sau khi bớt số hình | trung bình nhiều khung gom mọi tia thoáng qua vào một hình | lấy mức sáng đa số khung đều có, phần dư trả về lớp điện |
| ánh chớp lệch nặng hơn sau khi thêm lớp bù | lớp bù đo trên bản dựng **đã có** lớp bù cũ | bỏ lớp bù, dựng, chụp, đo, rồi mới thêm. Bù màu tối đứng dưới, bù sáng đứng trên |
| chớp sọc ngang khi nhìn từ hông | nhiều đốm mềm rời xếp hàng cho đủ vùng sáng | một tấm loang theo khung, chỉ hiện quanh góc ref; quầng tròn thay chỗ khi quay ra |
| mảng kẻ xanh nhỏ trôi cạnh cú bắn khi xoay | góc của tấm cánh giữ nhiễu nén của video, ở góc ref bị lớp khác che | mặt nạ tròn mềm quanh hình; **xem từng lớp một mình khi xoay**, đừng chỉ xem cả effect |
| răng lược trên vách ống | nén video của khung chuyển động nhanh | làm mịn riêng các khung đó, 1–2 px |
| khe tối cắt ngang mọi cánh, chỉ một khung | mặt nạ chừa chỗ mũi tên **cộng** hai điều kiện, một bên âm kéo bên kia về 0 | gộp mặt nạ bằng `max`, đừng cộng. In mặt nạ ra ảnh trước khi dùng |
| mép thẳng đứng giữa hoa cánh và ống tia | hai tấm chia nhau một vùng mà cửa sổ mờ của chúng không cộng lại bằng 1 | tấm sau dùng đúng `1 - cửa sổ` của tấm trước |
| tia lửa cạnh thân tia thành cục bệt | tấm thân tia nhặt luôn tia lửa đi ngang rồi bị làm mịn dọc trục | mở hình (opening) dọc trục khoảng 1 m, chỉ giữ nét dài; tia lửa trả về lớp của nó |
| thêm bao nhiêu sáng bù cũng không sáng lên | lớp bù nằm **dưới** một lớp alpha của phần khác | in các lớp alpha đang sống ở khung đó, đặt lớp bù sáng lên trên. Khung nào không có lớp che thì để dưới vật có nét, không thì nét chìm |
| ô chữ nhật nhạt ở góc hình | chỗ chữ in chìm của video bị loại khi đo, rồi lấp bằng trung bình cả khung | loại đúng ô chữ, lấp bằng hàng ngay trên nó |
| mũi tên bay tách khỏi quầng, viền lam lệch xuống dưới | quầng là hàng chấm đặt tay | một tấm khóa trục mang cả tên lẫn quầng |

## Số trung bình giấu lỗi

Ba lỗi khe tối, mép đứng, tia bệt chỉ sống một tới hai khung và nằm trong vùng 300 × 240 px, nên độ lệch màu trung bình cả khung gần như không nhúc nhích. Chúng lộ ra khi:

1. chạy `../../../vfx-texture/scripts/detail.py compare` với `--box` đúng vùng đang bận nhất, từng khung;
2. phóng to ba khung mạnh nhất gấp hai, đặt ref cạnh bản dựng;
3. thấy lạ thì chụp lại khung đó, mỗi lần tắt một lớp, rồi mỗi lần bật riêng một lớp. Nhìn hai hàng ảnh là biết lớp nào.

Số đo và mắt cãi nhau thì kiểm thước trước: vẽ phần nét nhỏ của hai bên ra hai ảnh xám đặt cạnh nhau.

## Thứ tự làm lớp bù

Khi một lớp chỉ chở "phần ref còn sáng hơn bản dựng": làm từ hình sắc tới hình loang (vật có nét, thớ, rồi quầng), lớp sau đo trên bản đã có lớp trước, và không lớp nào đo trên bản có chính nó. Đổi một lớp ở trên thì chạy lại mọi lớp dưới. Cuối cùng chỉnh một lượt các tấm có nét theo bản đã xong: cộng phần còn thiếu, trừ phần quá tay, nhân 0,7–0,8. Lượt này hạ độ lệch ba khung mạnh nhất từ khoảng 4 xuống 3; lượt thứ hai gần như không thêm gì.

## Nhịp đo được

| Lúc | Giây | Có gì |
|---|---|---|
| Mầm | 0,7 | chấm loang 0,6 m, năm khung |
| Vỏ điện bung | 0,8–1,5 | nở gần đủ cỡ trong bốn khung, rồi rách dần |
| Gồng | 0,9–2,67 | lõi lớn dần, điện đổi dáng mỗi khung, vệt lóe ngang |
| Bắn | 2,7 | chớp bật tức thì, tên đi 450 px mỗi khung |
| Hoa cánh | 2,73–3,0 | hai khung bật, trắng rơi thẳng sang lam |
| Dư điện | 2,9–3,8 | sợi dọc tia, khói, vết sàn tắt lệch giờ nhau |
