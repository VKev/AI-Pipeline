# beam: tia, dòng năng lượng giữ

Một đường nối **đang có dòng chảy** giữa hai điểm. Motion chính: `stab` lúc mở, `scroll` lúc giữ, thắt bề ngang (`shrink`) lúc tắt.
Mẫu: `beam-realistic`, `beam-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Laser giữ | `scroll` hai lớp hai tốc độ | gốc và đầu chạm `jitter` liên tục | `beam`, `beam-body` |
| Laser một phát, bắn tỉa | `stab` 1–2 khung rồi `shrink` ngang, `erode` | không cần `scroll`; xoắn khói mảnh `drift` ở lại 0,3–0,6 s | – |
| Tia sét, xích điện | **`jitter`**: đổi dáng mỗi 0,05–0,09 s | stylized: tự vẽ `boltpaint`, `hotpaint` theo mục "Tia điện và tia năng lượng" của [stylized-painting.md](../stylized-painting.md); realistic: `real-bolt`, `flip-misc-04`; nhánh phụ mờ hơn; lóe hai lần rồi tắt | – |
| Phun lửa, phun băng | `billow` hạt dọc dòng, cỡ to dần | nón 8–15°, hạt bay thật thay cho quad kéo dài | – |
| Dòng nước | `scroll` + `ballistic` giọt ở đầu | võng theo trọng lực | – |
| Hút máu, nối buff | `scroll` **ngược** về người nhận, `breathe` | mảnh, mờ, đường cong; không có đầu đốt | – |

## Nhịp
Mở 2–3 khung, bề ngang vọt 125% rồi về 100%. Giữ: không khung nào giống khung trước, nhờ `scroll` và `jitter`. Tắt: phồng 125% một nhịp rồi thắt về 0 trong 0,1 s; tia và khói ở đầu chạm tắt sau cùng.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống |
|---|---|---|---|---|
| Vỏ, mang màu | `stab` `scroll` | quad `radial` hoặc `line-wave` · erosion | `real-beam` + `real-flow` / `mask-02` + `noise-04` | cả lúc giữ |
| Lõi, gần trắng, rộng 25–30% vỏ | `stab` `scroll` | quad `radial` · erosion | `real-beam` / `mask-02` | cả lúc giữ |
| Gốc và đầu chạm | `jitter` | quad billboard, 20 hạt mỗi giây | `real-flare` / `flash-10` | .06–.1 s mỗi hạt |
| Tia bắn ngược ở đầu chạm | `burst` `cool` | quad `velocity`, sinh liên tục | `real-spark` / `spark-01` | .18–.36 s |
| Khói chỗ bị đốt | `billow` `rise` | quad billboard · gradient | `real-smoke` / `smoke-05` | .5–.8 s |

## Tia sét, dựng từ mẫu `beam-realistic`

Bỏ vỏ và lõi cuộn, thay bằng hai lớp `real-bolt`, họ `simple`, `radial`, pivot chân, `frame:{grid:[4,1],frames:4,pick:true}`:

- **Tia chính**: 6 dáng nối nhau ở 0 / .05 / .11 / .17 / .24 / .31 s, mỗi dáng sống .07 s và một ô khác, rộng 1 m cho 4 m dài, nhỏ dần về cuối; HDR (22, 32, 55).
- **Nhánh phụ**: cùng mốc giờ, lệch một ô, rộng gấp 1,9 lần, HDR (1.5, 4, 14), alpha .7, vẽ dưới tia chính.
- Quầng sáng lóe hai nhịp (1 → .4 → .95 → 0). Hai đầu, tia bắn và khói giữ như mẫu nhưng tắt sau 0,4 s.

Sét dày hơn mong muốn thường do bloom ăn vào lõi: hạ HDR trước, thu bề rộng sau.

## Đổi theo phong cách
Realistic: lõi mảnh, vỏ mờ add, tia và khói ở đầu chạm nói lên sức nóng. Stylized: vỏ alpha mép cứng gợn sóng, gốc là ngôi sao.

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

## Trong 3D
Thân là hai ba dải `path` họ `energy` cùng trục (vỏ, thân, lõi), thêm 3–5 dải `helix` xoắn quanh. Vòng quanh tia vuông góc với trục tia. Nòng, tia, điểm trúng là ba component riêng, mỗi cái một tâm. Nhìn dọc trục thì tia thu lại còn một đốm sáng có vòng: đó là đúng, khai `long: true`.

Stylized cần nhìn được mọi góc thì thân là `tube` hai lớp vách (`cull` trước và sau), ruột cuộn trên mặt ống; dải lụa quấn dùng `wave.helix` cùng `fold`, thêm `params.half` cho đoạn khuất sau thân.

## Beam giữ lâu rồi đóng băng đích
- Beam giữ 5 giây thì nhịp nằm ở hai đầu: mở 0,17 s, cú dồn phồng 1,5 lần ở một giây cuối, thắt ngang 0,1 s. Ở giữa phải thở, mạnh yếu không đều.
- Băng lan suốt lúc giữ và **khép kín đúng khung beam tắt**. Màng mỏng đi trước, chóp và đai dày theo sau, cú dồn cuối mới bật nhũ băng, trụ băng, vết nứt.
- Vỏ, chóp, đai, răng chân là mesh ôm thân lệch nhau vài cm, có mặt vát. Chỗ trống giữa các gân để lộ màu thân thì mới đọc ra là nhốt bên trong.
- Nhũ băng mọc theo **cụm**, thường hai tới năm cụm trên cả mép, giữa các cụm để trống. Trong một cụm dài ngắn chênh 3–6 lần, gốc liền một dải với mép băng. Rải đều quanh vòng thành răng lược. Tấm rộng thì ở hai bên hông nó thò khỏi thân.
- Vỏ chia ô: ô tròn góc, lòng ô trong để thấy thân, sương ăn vào từ một phía, viền ô có khe tối mảnh nằm giữa hai đường sáng. Đo phần thân còn lộ ở ba đoạn trên, giữa, dưới của ref và giữ đúng.
- Sàn là **một tấm băng liền** với gân nổi từ chân tỏa ra, dày ở chân, nối với vành chân. Vết nứt rời từng nét trên nền tối đọc ra sét đánh sàn. Cỡ tấm lấy theo phép chiếu ngược xuống sàn, phần về phía camera thường dài hơn mắt tưởng.
- Khói lạnh có gốc trên mặt băng, mỗi luồng một dáng, rò ra rồi chìm và bò sát sàn. Vài luồng to, không phải hàng trăm cụm tròn.
- Vòng phép nằm vuông góc trục bắn bằng `lay`, giật lùi ở khung bắn và khung dồn.

## Lỗi hay gặp
- Thân thắt lại thành mũi nhọn ở điểm trúng vì chép đường chụm của ảnh phối cảnh.
- Chỉ có vỏ, thân, lõi: ba dải loang đều, không có mảng, khe tối, lưỡi điện nên nhìn phẳng dù đúng màu.
- Texture đứng yên: thành cái que phát sáng.
- UV giãn theo chiều dài: beam 20 m thì vân bị kéo dẹt. Thân dùng `uv:"even"`: số lần lặp = chiều dài ÷ (bề rộng × tỉ lệ ảnh), tự đúng ở mọi độ dài. Lụa quấn quanh dùng `uv:"stroke"`, tia dài hơn thì thêm nét.
- Quầng vẽ sẵn vào thân: phóng to thành ống neon. Thân vẽ sạch, quầng để `params.halo` và một dải `white` với `fall`.
- `fade` cả beam khi tắt: yếu. Thắt bề ngang nhanh hơn và gọn hơn.
