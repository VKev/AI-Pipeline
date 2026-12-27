# muzzle: lửa đầu nòng, tia phụt

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Lực **đi thẳng theo nòng** và tắt trước phát sau. Motion chính: `stab` (dài đủ ngay khung 0, thắt bề ngang) với pivot ở miệng nòng.
Mẫu: `muzzle-realistic`, `muzzle-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Súng trường, liên thanh | `stab`, `pop` | 1–2 khung; mỗi phát một ô hình khác, không lặp hai phát liền | `muzzle` |
| Súng nặng, đại bác | thêm `expand` vòng dựng, `billow` khói hai bên | bụi đất dưới nòng, giật camera, khói 1–2 s | `muzzle-heavy` |
| Shotgun | `stab` nhiều nhánh, `burst` nón rộng 25–40° | tia nhiều gấp đôi, thân ngắn hơn | – |
| Phép, năng lượng | `pop` + `expand` vòng dựng vuông góc nòng | đốm `converge` 0,05–0,1 s trước phát | – |
| Phun lửa, phụt phản lực | `stab` giữ + `scroll`, `billow` ở cuối | là dòng liên tục; xem [beam.md](beam.md) và nguyên tố lửa | – |
| Vỏ đạn | `ballistic` | mesh, nảy một lần, bay sang phải và ra sau | – |

## Nhịp
Lóe 0,05–0,08 s; tổng nhìn thấy dưới 0,45 s. Tính theo nhịp bắn: khói của một phát phải mờ hẳn trong hai khoảng bắn, nếu không 10 phát liền sẽ che hết tâm ngắm. Bắn liên tục thì giảm khói xuống một phần ba và để khói gom ở phát cuối.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Lưỡi lửa | `stab` `shrink` | quad `radial`, pivot chân | `real-muzzle` / `flip-hit-05` | .075 / .15 |
| Lóe miệng nòng | `pop` `shrink` | quad billboard | `real-flare` / `flash-10` | .06 |
| Hắt sáng | `pop` `fade` | quad billboard, add | `real-glow` / `glow-01` | .1 |
| Tia thuốc cháy | `burst` `cool` | quad `velocity`, nón 16° | `real-spark` / `spark-01` | .16–.26 |
| Khói mỏng | `billow` `fade` | quad billboard · gradient | `real-smoke` alpha .2 / `smoke-05` | .3–.44 |

## Đổi theo phong cách
Realistic: hai khung là hết, add, khói mỏng. Stylized: gai hai tông vỡ mảnh trong flipbook 5–7 ô, alpha blend.

## Lỗi hay gặp
- Phình tròn từ tâm: mất hướng bắn. Pivot phải ở chân ảnh, tại miệng nòng.
- Bắn giữ mà lóe nòng sinh lại từng cái: đốm cháy nhấp nháy. Vài lớp sống suốt lúc giữ, biến đổi cỡ và vân, xem [timing-motion.md](../timing-motion.md#không-bật-không-nháy). Súng bắn từng phát thì mỗi phát một lóe là đúng.
- Lóe che tâm ngắm ở góc nhìn sau lưng: đẩy phần sáng ra trước nòng, thu cỡ theo khoảng cách camera.
