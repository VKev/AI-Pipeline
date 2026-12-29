# Chọn hiệu ứng màn hình

**Loại:** Kiến thức, trừ chỗ ghi khác.

Đọc khi đã có số đo và phải quyết định: dùng loại nào, lúc nào, mạnh cỡ nào.

Mục: [Trong cảnh hay trên khung](#trong-cảnh-hay-trên-khung) · [Năm câu hỏi](#năm-câu-hỏi) · [Loại nào cho nhịp nào](#loại-nào-cho-nhịp-nào) · [Hình của curve](#hình-của-curve) · [Dễ nhầm](#dễ-nhầm) · [Thứ tự chồng](#thứ-tự-chồng)

## Trong cảnh hay trên khung

Một thứ là hiệu ứng màn hình khi nó tính trên **ảnh đã dựng xong**: không có chỗ đứng trong không gian, phủ lên cả nền lẫn nhân vật, camera xoay thì nó vẫn ở nguyên trên khung.

| Dấu hiệu | Là |
|---|---|
| Bốn góc khung cùng đổi một lúc | trên khung |
| Nền tĩnh cũng dời, cong, lệch màu | trên khung |
| Nền và người chỉ cong **quanh một cú**, xa thì yên | méo cục bộ (`warp`), vẫn là hiệu ứng màn hình |
| Chỉ sáng quanh nguồn, xa thì hết | ánh hắt, trong cảnh |
| Bị vật khác che | trong cảnh |
| Có vân phối cảnh theo sàn | trong cảnh |

## Năm câu hỏi

Trả lời cho từng hiệu ứng, không trả lời được câu nào thì bỏ hiệu ứng đó:

1. **Lực nào gây ra?** Chạm, nổ, khóa mục tiêu, gồng. Một effect thường có một lực được phép dùng hiệu ứng mạnh, các lực khác nhẹ hơn hẳn.
2. **Người xem phải nhìn vào đâu lúc đó?** Hiệu ứng rìa giữ giữa khung sạch, hiệu ứng phủ thì che luôn chỗ đang nhìn nên phải ngắn.
3. **Tắt nó thì mất gì?** Mất cảm giác nặng, mất hướng nhìn, mất báo hiệu. "Mất cho đẹp" là chưa đủ.
4. **Đã có gì trong cảnh nói cùng ý chưa?** Vòm trắng choán nửa khung đã là chớp. Cả hai cùng lúc thì mất hình của vòm.
5. **Bao nhiêu lần trong một trận?** Chiêu cuối được dùng mạnh. Đòn thường lặp mỗi nửa giây thì chỉ còn rung rất nhẹ.

## Loại nào cho nhịp nào

| Nhịp | Hợp | Không hợp |
|---|---|---|
| Báo trước, khóa mục tiêu | nhiễu rìa, tối góc, tách màu nhẹ lên dần | chớp, rung mạnh |
| Gồng | ép khung từ từ, tối góc, bạc màu nhẹ | rung giật |
| Phát bắn, trúng đòn | nhòe một hướng 1–4 khung cùng cú rung (KN: mũi tên điện: khung nhả dây và ba khung sau, mỗi khung một góc, vạch 11–18 px trên khung cao 714); méo cục bộ vài khung quanh tâm (KN: fire arrow: 4 khung ở cú trúng, 7 ở dây cung bật) | méo cả khung |
| Đúng khung chạm | âm bản hoặc hai tông, chớp, khựng nhịp, rung bật đỉnh | hiệu ứng lên từ từ |
| Ngay sau chạm | tách màu, nhòe tỏa tâm, sóng méo | tối góc |
| Tàn | tách màu và nhiễu rìa rút về 0 | hiệu ứng mới |

## Hình của curve

- **Do va chạm:** mạnh nhất ngay khung đầu, rút theo kiểu nhanh rồi chậm. Bật 0 → 1 trong một khung.
- **Do tích lực:** lên chậm rồi nhanh, tắt ngay lúc nhả.
- **Nhảy bậc** (`hold`) cho thứ sống một tới ba khung. Làm mượt một khung âm bản thì ra một màn xám.
- Mỗi hiệu ứng **về đúng 0** trước khi effect hết. Rìa còn lệch màu lúc sân đã trống là lỗi.
- Đuôi của hiệu ứng ngắn hơn đuôi của khói: khung hình sạch trước, hình trong cảnh tan sau.

## Dễ nhầm

| Thấy | Có thể là | Phân biệt |
|---|---|---|
| Viền đỏ và lam quanh hình | tách màu | độ lệch **tăng theo khoảng cách tới tâm**, hai bên tâm ngược chiều |
| | hai lớp vẽ lệch nhau | độ lệch bằng nhau ở mọi chỗ, chỉ ở một vật |
| Cả khung sáng một khung | chớp phủ | hình bên dưới còn nguyên, chỉ nhạt đi |
| | âm bản | nền tối nhất thành sáng nhất, vệt sáng thành tối |
| | khối sáng choán khung | góc xa vẫn tối |
| Rìa có vân màu | nhiễu rìa | vân không dính vật nào, tắt là nền y như cũ |
| | nhiễu rìa có hình riêng | vân lặp đúng chỗ ở mọi lần xem: ghi vào `why` là cần phim, bước dựng cho `edge` thêm `tex`, `grid`, `t0`, `fps` |
| | nén video | ô vuông tám điểm ảnh, đứng yên theo lưới |
| Khung bị dời | rung | mọi mảng nền dời cùng một véc tơ |
| | méo cục bộ | chỉ quanh một cú, mỗi mảng dời một hướng, xa thì đứng yên |
| | effect chuyển động | chỉ phần giữa dời |
| Hạt sáng bị kéo thành vạch | nhòe một hướng (`smear`): camera giật lúc phơi khung | vạch **song song nhau** ở mọi hạt dù chúng bay khác hướng, khung sau đổi góc. `../vfx-texture/scripts/detail.py smear` đo giúp |
| | hạt bay nhanh | mỗi vạch chỉ theo hướng bay của chính nó, tỏa từ tâm |
| | nhòe tỏa tâm | vạch dài dần khi xa tâm, tâm vẫn nét |
| Góc tối | tối góc do hiệu ứng | đậm lên và tan đi theo nhịp |
| | ánh sáng của cảnh | tối suốt cả video |

## Méo thì bẻ cái gì

Méo cục bộ bẻ **nền và người**, còn lửa vẽ sau nên giữ nguyên nét. Bẻ luôn cả lửa thì gai, mép sắc của nó nhòe thành sóng, và bước Texture đo nhầm. Runtime làm sẵn thứ tự này: nền, người, lớp có `under: true` bị bẻ trước, các lớp khác vẽ đè lên. Vệt sáng mờ sau lưng nhân vật, đĩa kính thì đánh `under`.

## Thứ tự chồng

Runtime vẽ theo thứ tự cố định: sóng méo → tách màu và vặn rìa → nhòe → vân màu ở rìa → tông cảnh → hai tông → âm bản → chớp → tối góc → vạch → hạt nhiễu. Hai hiệu ứng **cùng loại** chồng giờ thì chỉ cái mạnh hơn chạy, nên hai đợt nhiễu rìa phải tách giờ.

Bloom nằm trước tất cả: chỗ trắng nóng loang ra trước, rồi mới bị tách màu.
