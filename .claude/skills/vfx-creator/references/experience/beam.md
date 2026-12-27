# Kinh nghiệm: beam vẽ tay, beam băng

**Loại:** Kinh nghiệm. **Nguồn:** hai effect stylized dựng theo ảnh ref tĩnh: một beam năng lượng hồng lam, và một beam băng đóng băng mục tiêu.

**Đọc khi** effect là beam vẽ tay nhiều chi tiết, beam giữ vài giây, hoặc đòn đóng băng, hóa đá. Beam nói chung ở [situations/beam.md](../situations/beam.md), lực và phản lực ở `../vfx-motion/references/physics.md`.

Mục: [Nhịp khi ref chỉ có ảnh tĩnh](#nhịp-khi-ref-chỉ-có-ảnh-tĩnh) · [Beam vẽ tay nhiều chi tiết](#beam-vẽ-tay-nhiều-chi-tiết) · [Beam giữ lâu rồi đóng băng đích](#beam-giữ-lâu-rồi-đóng-băng-đích) · [Lỗi đã gặp](#lỗi-đã-gặp)

## Nhịp khi ref chỉ có ảnh tĩnh

Vài ảnh ref chỉ là vài khoảnh khắc, không cho biết thời lượng. Người dùng nói giây nào thì theo giây đó. Chưa nói thì bắt đầu từ nhịp đã được chọn trước đây, và báo là giả định:

- **Beam thường**: tụ lực, giữ khoảng 3 giây, tắt. Lúc tụ thì lực thu về đầu gậy; lúc bắn thì lực giật ngược về sau; không có gì xoay quanh nhân vật; gần cuối thì impact cuối nổ và để ở đó, rồi beam mới tắt.
- **Beam băng**: giữ 5 giây, băng lan suốt lúc bắn và khép kín đúng lúc beam tắt.

## Beam vẽ tay nhiều chi tiết

Khối là **hình trụ**: bán kính giữ nguyên từ sát nòng tới mặt bị bắn. Trên ảnh nó nhỏ dần chỉ vì phối cảnh; kiểm bằng `look.py straight`. Đầu nòng giấu sau lóe và vân xoáy, đầu kia tỏe ra trên mặt trúng, không thắt thành mũi nhọn.

| Lớp | Làm bằng | Ghi chú |
|---|---|---|
| Quầng dọc thân | shader | rộng gấp 3 thân, rất nhạt |
| Lòng ống: mảng màu, khe tối, hai mép sáng | `beampaint`, một dải đúng bề ngang ống | alpha, `paint` ~0,45 |
| Bản cọ trên mặt ống, hai sắc | `bandpaint`, 3–4 dải mỗi sắc, quấn nhẹ quanh trục | nằm trong bán kính ống |
| Dải lụa bắt chéo lõi | `silkpaint`, xoắn hai chiều, sinh gối nhau | tạo nút chữ X |
| Lõi | `corepaint`, bề ngang chừng 45% ống | trục trắng to nhỏ, hồng hoặc lam ở ngoài |
| Nút sáng | `nodepaint`, 2 cái, sống suốt beam | không sinh lại |
| Lưỡi điện | `clawpaint`, đặt lệch khỏi trục | đặt trên trục thì chìm vào lõi trắng |
| Mạch điện mềm | `webpaint` | nhấp nháy nhẹ |
| Vân xoáy ở hai đầu | `silkpaint` nhiều sợi trên đường xoắn ngắn | che chỗ nối với nòng |
| Vụn nét | `fleckpaint`, bay nhanh dọc trục | cho cỡ và tốc độ |
| Vòng: bản dày, sợi rời, cung gãy đầu móc | `silkpaint`, cung 3D quanh trục | hai, ba vòng cùng lúc là đủ |

Mười một tới mười sáu lớp cho thân là bình thường ở lối vẽ này. Tách phần quanh thân (vòng, sét, lưới) thành component riêng cho dễ duyệt.

## Beam giữ lâu rồi đóng băng đích

- Beam giữ 5 giây thì nhịp nằm ở hai đầu: mở 0,17 s, cú dồn phồng 1,5 lần ở một giây cuối, thắt ngang 0,1 s. Ở giữa phải thở, mạnh yếu không đều.
- Băng lan suốt lúc giữ và **khép kín đúng khung beam tắt**. Màng mỏng đi trước, chóp và đai dày theo sau, cú dồn cuối mới bật nhũ băng, trụ băng, vết nứt.
- Vỏ, chóp, đai, răng chân là mesh ôm thân lệch nhau vài cm, có mặt vát. Chỗ trống giữa các gân để lộ màu thân thì mới đọc ra là nhốt bên trong.
- Nhũ băng mọc theo **cụm**, thường hai tới năm cụm trên cả mép, giữa các cụm để trống. Trong một cụm dài ngắn chênh 3–6 lần, gốc liền một dải với mép băng. Rải đều quanh vòng thành răng lược. Tấm rộng thì ở hai bên hông nó thò khỏi thân.
- Vỏ chia ô: ô tròn góc, lòng ô trong để thấy thân, sương ăn vào từ một phía, viền ô có khe tối mảnh nằm giữa hai đường sáng. Đo phần thân còn lộ ở ba đoạn trên, giữa, dưới của ref và giữ đúng.
- Sàn là **một tấm băng liền** với gân nổi từ chân tỏa ra, dày ở chân, nối với vành chân. Vết nứt rời từng nét trên nền tối đọc ra sét đánh sàn. Cỡ tấm lấy theo phép chiếu ngược xuống sàn, phần về phía camera thường dài hơn mắt tưởng.
- Khói lạnh có gốc trên mặt băng, mỗi luồng một dáng, rò ra rồi chìm và bò sát sàn. Vài luồng to, không phải hàng trăm cụm tròn.
- Vòng phép nằm vuông góc trục bắn bằng `lay`, giật lùi ở khung bắn và khung dồn.

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| khối băng nhẵn như ống nhựa | vẽ trên mesh tròn của kho | mesh riêng có mặt đẽo, vẽ cạnh trùng cạnh mesh: `../vfx-3d/references/meshes.md` |
