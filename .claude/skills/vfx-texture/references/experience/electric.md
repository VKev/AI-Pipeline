# Kinh nghiệm: vẽ điện, sét, vụn chớp

**Loại:** Kinh nghiệm. **Nguồn:** một mũi tên năng lượng, stylized pha phát sáng, video 1280 × 714, 30 khung mỗi giây, một góc máy.

**Đọc khi** part là sét, lưới điện, vỏ điện rách, tia lửa điện. Cách đo chỗ dày nét, chỗ phẳng: `python scripts/detail.py read`. Dạng 3D: `../vfx-3d/references/experience/electric.md`.

Người dùng chê bản đầu là texture đơn giản, sét không đủ chi tiết. Số đo trên khung rõ nhất của từng part (phần trăm diện tích hộp):

| Part | Dày nét | Phẳng | Loang | Bề ngang nét |
|---|---|---|---|---|
| Vỏ điện rách | 48 | 15 | 36 | 3 px |
| Sét rẽ | 56 | 16 | 28 | 3 px |
| Lưới điện quanh lõi | 32 | 27 | 42 | 2 px |
| Tia phụt ngược | 65 | 15 | 20 | 4 px |
| Cánh hoa lửa | 62 | 17 | 21 | 4 px |
| Lõi, tính cả gai và điện bám quanh | 60 | 15 | 25 | 3 px |
| Khói quanh lõi | 9 | 79 | 12 | 2 px |

- **Stylized nằm ở chỗ tương phản:** nét 2–4 px rất dày đặt cạnh mảng trắng bệt không vân. Rải chi tiết đều khắp là mất chất, làm trơn đều khắp cũng vậy.
- **"Nghèo nét" thường là nét sai chỗ, không phải thiếu nét.** Đo bản bị chê và bản sửa bằng cùng thước (`detail.py compare`), ba đoạn vỏ nổ, gồng, bắn: lượng nét 1,12, 0,97, 0,93 lần ref so với 0,98, 0,99, 0,95, tức gần như nhau. Nét đúng chỗ thì 33%, 27%, 43% so với 92%, 93%, 96%. Nhiễu và sợi rải đều cho đủ lượng nhưng mắt vẫn thấy nghèo, vì khuỷu, nhánh, lỗ rách không nằm ở đâu có nghĩa.
- **Đừng kéo sét vào ô dài hẹp.** Ô 176 × 24 chỉ còn một sợi đều. Vẽ trọn cả tia trong ô vuông, gốc ở tâm, một điểm ảnh ô bằng một điểm ảnh màn hình.
- **Mỗi hình chia ba ô xám**: phần trắng, phần lam sáng, phần lam đậm. Shader tô ba màu riêng nên lõi trắng không kéo quầng trắng theo, và quầng lam không làm lõi ngả xanh.
- **Nhiễu không thay được điện.** Ô nhiễu `ridge` trên vành cho ra sợi đều, thiếu chỗ đứt, thiếu hạt sáng ở khuỷu.
- **Hạt tia lửa không tròn trơn.** Cụm méo, có đuôi, có hạt chập đôi. Dùng chấm mềm thì cả đám nhìn như bong bóng.
- **Gộp ít hình lại thì lấy phần thấp, không lấy trung bình.** Trung bình sáu khung của lõi làm các tia thoáng qua chồng thành một vòng gạch quanh lõi, và gai nhòe đi. Lấy mức sáng mà đa số khung đều có làm lõi êm, phần còn dư của từng khung trả về lớp điện.
- Vệt lóe ống kính lên xuống 3 px: chọn khung thật giữ lâu, đừng trung bình.

Bản dựng đó dùng hình nhấc theo khung: 54 dáng cho lưới điện, 31 dáng cho sét. Sát ref nhưng chỉ hợp một nhịp. Làm bộ dùng lại thì 6–8 dáng mỗi thứ, xoay, lật ngẫu nhiên.
