# beam: tia, dòng năng lượng giữ

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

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

Dòng "Gốc và đầu chạm" là cách của mẫu, hợp với beam ngắn. **Beam giữ lâu** thì thay bằng vài lớp sống suốt lúc giữ, tự đổi cỡ và vân: sinh lại 20 hạt mỗi giây ở một chỗ nhìn ra vết đốt nhấp nháy, xem [timing-motion.md](../timing-motion.md#không-bật-không-nháy).

Beam vẽ tay nhiều chi tiết, beam giữ vài giây rồi đóng băng mục tiêu, nhịp khi ref chỉ có ảnh tĩnh: [experience/beam.md](../experience/beam.md).

## Tia sét, dựng từ mẫu `beam-realistic`

Bỏ vỏ và lõi cuộn, thay bằng hai lớp `real-bolt`, họ `simple`, `radial`, pivot chân, `frame:{grid:[4,1],frames:4,pick:true}`:

- **Tia chính**: 6 dáng nối nhau ở 0 / .05 / .11 / .17 / .24 / .31 s, mỗi dáng sống .07 s và một ô khác, rộng 1 m cho 4 m dài, nhỏ dần về cuối; HDR (22, 32, 55).
- **Nhánh phụ**: cùng mốc giờ, lệch một ô, rộng gấp 1,9 lần, HDR (1.5, 4, 14), alpha .7, vẽ dưới tia chính.
- Quầng sáng lóe hai nhịp (1 → .4 → .95 → 0). Hai đầu, tia bắn và khói giữ như mẫu nhưng tắt sau 0,4 s.

Sét dày hơn mong muốn thường do bloom ăn vào lõi: hạ HDR trước, thu bề rộng sau.

## Đổi theo phong cách
Realistic: lõi mảnh, vỏ mờ add, tia và khói ở đầu chạm nói lên sức nóng. Stylized: vỏ alpha mép cứng gợn sóng, gốc là ngôi sao.

## Trong 3D
Thân là hai ba dải `path` họ `energy` cùng trục (vỏ, thân, lõi), thêm 3–5 dải `helix` xoắn quanh. Vòng quanh tia vuông góc với trục tia. Nòng, tia, điểm trúng là ba component riêng, mỗi cái một tâm. Nhìn dọc trục thì tia thu lại còn một đốm sáng có vòng: đó là đúng, khai `long: true`.

Stylized cần nhìn được mọi góc thì thân là `tube` hai lớp vách (`cull` trước và sau), ruột cuộn trên mặt ống; dải lụa quấn dùng `wave.helix` cùng `fold`, thêm `params.half` cho đoạn khuất sau thân.

## Lỗi hay gặp
- Thân thắt lại thành mũi nhọn ở điểm trúng vì chép đường chụm của ảnh phối cảnh.
- Chỉ có vỏ, thân, lõi: ba dải loang đều, không có mảng, khe tối, lưỡi điện nên nhìn phẳng dù đúng màu.
- Texture đứng yên: thành cái que phát sáng.
- UV giãn theo chiều dài: beam 20 m thì vân bị kéo dẹt. Thân dùng `uv:"even"`: số lần lặp = chiều dài ÷ (bề rộng × tỉ lệ ảnh), tự đúng ở mọi độ dài. Lụa quấn quanh dùng `uv:"stroke"`, tia dài hơn thì thêm nét.
- Quầng vẽ sẵn vào thân: phóng to thành ống neon. Thân vẽ sạch, quầng để `params.halo` và một dải `white` với `fall`.
- `fade` cả beam khi tắt: yếu. Thắt bề ngang nhanh hơn và gọn hơn.
