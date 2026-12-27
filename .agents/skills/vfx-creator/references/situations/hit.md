# hit: trúng đòn, đỡ đòn

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Báo **trúng ở đâu, mạnh cỡ nào, lực từ hướng nào** trong 0,1 s đầu. Motion chính: `pop` ở điểm chạm rồi `burst` lệch theo hướng đòn.
Mẫu: `hit-realistic`, `hit-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Thêm, bớt | Recipe |
|---|---|---|---|
| Đòn thường | `pop`, `burst` | 4–5 lớp, tắt trong 0,5 s vì đòn sau tới sau 0,1–0,2 s | `hit-light`, `hit-burst` |
| Đòn mạnh, chí mạng | thêm `stab` xuyên theo hướng đòn | vệt kim dài, vòng `expand`, giật camera, dừng hình 2–4 khung | `hit-heavy`, `hit-cut` |
| Vào kim loại, giáp | `burst` + `ballistic` tia | nhiều tia rơi cung, gần như không khói | – |
| Vào thịt, chất lỏng | `ballistic` giọt | `real-drop`, `flip-misc-12`; giọt to ít, giọt nhỏ nhiều | – |
| Vào đất, đá, gỗ | `billow` bụi + `ballistic` mảnh | dùng màu vật liệu bị trúng; xem [dust.md](dust.md) | – |
| Đỡ, chặn, phản | `pop` + `expand` vòng dựng đứng, vuông góc hướng đòn | tia bật ngược về phía người đánh | xem [shield.md](shield.md) |
| Năng lượng, điện | `jitter` tia điện, `expand` vỏ | bám trên người thêm 0,3–0,6 s | `hit-energy`, `hit-electric` |
| Bị hất văng | `trail`, `billow` dọc đường bay | bụi vòng mỗi lần chạm đất | `knockback` |
| Nhận sát thương theo thời gian | `rise` đốm nhỏ | không lóe; xem [aura.md](aura.md) | – |

## Nhịp
Khung 0–1 sáng nhất. Khung 2–4 tia chạy hết hai phần ba quãng đường. Từ khung 6 chỉ còn khói mỏng. Đo được: nhìn thấy .52 / .63 / 1 s, 4 / 7 / 9 lớp, lớp sống .15 / .3 / .42 s (p25/50/75, bộ stylized).

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Quầng hắt sáng | `pop` `fade` | quad billboard · simple, add | `real-glow` / `glow-01` | .16 |
| Lóe | `pop` `shrink` | quad billboard | `real-flare` / `flash-09` | .1 |
| Tia theo hướng đòn | `burst` `shrink` `cool` | quad `velocity`, nón 60° | `real-spark` / `spark-01` | .14–.34 |
| Hạt nóng rơi | `ballistic` `cool` | quad `velocity` | `real-spark` / `spark-01` | .35–.55 |
| Khói đánh dấu | `billow` `fade` | quad billboard · gradient | `real-smoke` / `smoke-05` | .38–.6 |
| Sao nổ, chỉ stylized | `pop` `shatter` | quad billboard, 4 ô ở 20 fps | – / `flip-hit-04` | .2 |
| Đĩa tối, chỉ stylized | `pop` `erode` | quad billboard, alpha | – / `flash-08` | .14 |

## Đổi theo phong cách
Realistic: vật liệu bị trúng quyết định hiệu ứng (kim loại ra tia, đất ra bụi); lóe nhỏ và ngắn hơn 0,1 s. Stylized: hình sao nói thay vật liệu, có đĩa tối tôn lõi, gai flipbook.

## Trong 3D
Tia, gai, mảnh phủ một nón 90–120° quanh hướng dội ngược, không chỉ tỏa trên mặt ảnh; vài mảnh bay về phía camera, vài mảnh ra sau lưng mục tiêu. Sét gãy theo mọi hướng: `form3d.py make bolt`.

## Lỗi hay gặp
- Vệt to (móc, vuốt, lưỡi lửa, sao) giữ nguyên một dáng, chỉ phóng, xoay, mờ: nhìn cứng như con dấu. Sống từ 0,4 s thì phải có chuỗi dáng, bảng ở [slash.md](slash.md#3-vệt-trúng-đòn-phải-đổi-dáng).
- Lõi trúng đòn, vết cháy kéo dài mà sinh lại liên tục: thành đốm chớp tắt. Dùng vài lớp sống suốt và biến đổi, xem [timing-motion.md](../timing-motion.md#không-bật-không-nháy).
- Khói `rise` lâu và dày: che nhân vật, đòn sau đè lên đòn trước.
- Mọi hạt tỏa đều: không biết bị đánh từ phía nào.
- Lóe to hơn thân người: mọi đòn đều thành đòn chí mạng.
