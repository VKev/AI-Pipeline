# Chỗ nào cần texture, chỗ nào để shader

**Loại:** Kiến thức.

Đọc khi chọn `need` cho từng part và khi phân việc giữa texture với shader.

**Texture chỉ giữ hình và bậc xám. Màu và mọi thứ mờ do shader tính.**

## Ba câu hỏi

Phóng ref 4–8 lần rồi hỏi từng part, dừng ở câu đầu tiên quyết được.

1. **Che màu đi, mắt có còn nhớ hình của nó không?** Có mép, có nét trong, có bậc tông thì `draw`. Cùng họ nét **và cùng đường bao** với part khác thì `shared`, kèm `same` nói giống ở chỗ nào. Cùng chất liệu (đều là khói, đều là băng) chưa đủ. Bản dùng lại của một hình thì hay bị xoay, lật, đổi cỡ, đổi màu, sinh trễ: xoay về cùng trục, bỏ màu, lật thử rồi mới kết luận là hình khác.
2. **Nó chỉ cần chảy, tan, gợn?** Mù nền, bụi lót không có dáng: `stock`. Luồng khói có gốc, có chỗ vặn, có ngọn xé thì **không** thuộc loại này: đó là hình mắt nhớ đầu tiên, phải `draw`, mỗi luồng một dáng. Nhầm chỗ này là khói ra cục bông.
3. **Bỏ texture, thay bằng công thức có mất gì không?** Loang tròn, quầng, cột sáng mềm, viền dày theo góc nhìn: không mất gì, `shader`. Vật rắn có mặt sáng mặt tối nhờ đèn: `none`.

Thứ người chơi nhìn vào thì vẽ, thứ đỡ phía sau thì shader hoặc nhiễu. Vẽ hết mọi lớp thì rối, không vẽ lớp nào thì phẳng. Một effect 4–5 component thường có 6–14 hình phải vẽ, mỗi component 2–4.

## Ai làm việc gì

| Trên ref thấy | Ai làm | Ghi trong `shader` |
|---|---|---|
| dáng nét, dày mỏng, mép sắc mép mất, bậc tông, khe tối, chữ khắc, mặt đẽo | **texture** | |
| màu, đổi sắc theo độ sáng | shader, tra độ xám trên dải màu | `colour` |
| nóng rồi nguội | shader, dải màu thứ hai theo tuổi | `cool` |
| lõi chói | shader nhân HDR | `glow` |
| quầng ôm viền nét | shader | `halo` |
| nhòe, vệt nhòe theo chiều chạy | shader | `blur` |
| loang tròn, ánh hắt, cột sáng mềm | shader, không texture | `fall` |
| đầu, đuôi, hai mép tan dần | shader | `edge` |
| viền khối trong dày lên, mặt khuất tối đi | shader theo góc nhìn. Vẽ vào là sai ngay khi xoay | `fresnel` |
| vỡ ra, lan ra | shader, cần thêm một ô nhiễu | `dissolve` |
| ruột cuộn, chảy dọc | shader | `flow` |
| sợi, vân trượt bên trong một dáng đứng yên | **hai ảnh**: dáng (khoảng cách tới mép) và vân lặp được; shader cắt vân theo dáng | `flow` |
| một mảng bọt, khói vẫn là hình cũ nhưng uốn và rách dần | texture nhiều bước, thêm **hướng trôi** ở kênh G B | `flow` |
| màng thủng lỗ, một dải tách thành nhiều dòng | thêm **ảnh mask cắt**: ô dài theo dòng chảy, ghi khoảng cách tới vách và giờ mở riêng | `flow` |
| nhìn xuyên qua, nền phía sau cong đi | shader lấy ảnh nền. Texture chỉ cho độ đặc | `fresnel` hoặc ghi chữ |
| gợn, uốn | shader, cần nhiễu mềm | `warp` |
| nhân vật, sàn được chiếu sáng | đèn của cảnh | `light` |

`dissolve`, `flow`, `warp` chỉ ghi là có cần. Tốc độ, chiều, curve là việc của `vfx-animation`.

Texture có quầng nướng sẵn thì phóng to là bệt, đổi màu không được, hai lớp chồng nhau thành sương. Cùng một nét vẽ sạch, shader cho ra bản nét, bản mờ, bản có quầng mà không vẽ lại.

## Vì sao thuần xám

| Kênh | Nghĩa |
|---|---|
| R (= G = B) | vị trí trên dải màu: 0 là màu tối nhất của part, 255 là màu sáng nhất |
| A | chỗ có hình, độ phủ |

- Import tuyến tính, không sRGB.
- Mép mờ nằm ở alpha, không ở độ xám. Điểm trong suốt vẫn mang độ xám của nét bên cạnh, không để đen, vì lọc và mip kéo đen vào mép.
- Dải xám dùng đủ từ gần 0 tới 255. Cả hình chỉ nằm trong 180–255 thì tô màu gì cũng phẳng.
- Dải màu pha từ hai ba màu gốc: `python scripts/ramp.py mix` (không xỉn ở giữa), `heat` cho lửa theo nhiệt độ, `check effect.json` để soát dải đã có.
- Đổi sắc theo độ sáng (lam đậm → lam nhạt → trắng) nằm trong `ramp`. Xoay sắc 15–25° mỗi bậc thì ra tranh, cùng một sắc chỉ khác độ sáng thì ra nhựa.
- **Hai sắc ở cùng độ sáng** thì một dải không tả được. Tách hai lớp xám, hoặc cho hai sắc nằm ở hai khoảng xám khác nhau, hoặc bỏ sắc phụ. `check` báo khi lệch sắc quá 50°.

Trong thư viện có 8% texture mang màu: normal map, dải màu, da vũ khí, một hai sheet trúng đòn. Không cái nào là hình của nét vẽ thông thường.

## Lấy từ đâu

| `source` | Khi nào |
|---|---|
| `paint` | hình chính của effect. Mặc định |
| `lift` | nét ref cầu kỳ không theo luật nào (mặt đẽo, thớ băng, rễ nứt) **và ref là ảnh của người dùng**: tách nền, nắn thẳng, đổi sang xám. Hai lần vẽ lại vẫn "na ná" thì chuyển sang cách này |
| `kho` | nhiễu, mask, quầng, khói mô phỏng. Ghi tên vào `stock` |
| `code` | lưới lục giác, vòng chữ, vạch đều |

Không dán ảnh ref lên tấm: nền, quầng, phối cảnh và nhiễu nén sẽ đi theo. Ref là tranh của người khác thì chỉ đo màu, đọc dáng, rồi vẽ mới.
Lụa, thân tia thì vẽ mới, không nhấc: trên ref luôn có hạt và mảnh đè lên. Luồng khói đứng riêng trên nền trơn thì nhấc được khi có ảnh không effect cùng góc máy: trừ nền là ra đúng độ phủ, rồi đẩy tiếp thành các dáng trước và sau.
