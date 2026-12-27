# ambient: nền, lửa, khói, thời tiết

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Cảnh **đang sống** mà không đòi được nhìn. Motion chính: lặp khít, chậm, mỗi hạt lệch pha. Không `pop`, không lóe.
Mẫu: `ambient-realistic`, `ambient-stylized` (lửa trại).

## Biến thể

| Biến thể | Motion | Số để bắt đầu |
|---|---|---|
| Lửa trại, đuốc | `billow` `rise` ngọn; ánh hắt `breathe` lệch nhịp | 8–12 hạt chồng nhau, sống 1–1,4 s, ngọn cao gấp 1,5–2 bề ngang |
| Khói ống khói, tàn cháy | `billow` `rise` `drift` | 12–20 cụm, sống 3–6 s, cỡ to gấp 3–4 khi chết, alpha .1–.25 |
| Than, tàn lửa bay | `rise` `swirl` `cool` | 10–20 đốm 1–4 cm |
| Bụi trong nắng | `drift` | 30–80 đốm, alpha dưới .2, dưới 0,2 m/s |
| Mưa | `stab` rơi + vòng `expand` nhỏ khi chạm | vệt dài 0,3–0,6 m, 8–12 m/s, bám quanh camera |
| Tuyết, tro | `drift` rơi 0,5–1,5 m/s + `swirl` | cỡ 1–3 cm, có `spin` |
| Lá rơi | `drift` + `spin` | 5–15 lá, đường rơi lắc hình sin |
| Sương, sương mù thấp | `drift` + `scroll` hai lớp nhiễu | quad to 4–8 m, alpha .05–.15, bật soft particle |
| Thác, suối | `scroll` mặt nước + `billow` hơi + `ballistic` giọt | hai lớp hai tốc độ |
| Đom đóm, đốm phép | `drift` + `breathe` sáng | mỗi đốm một pha |

## Nhịp
Mỗi lớp một chu kỳ khác nhau (2,4 s, 3,1 s, 4,7 s…) để mắt không bắt được lúc lặp. Hạt sinh đều, không theo burst. Có prewarm: vào cảnh là đã đang cháy.

## Lớp của lửa trại

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Ánh hắt đất | `breathe` | `plane` ground, add, hoặc `lights` của trang | `real-glow` / `glow-01` | chu kỳ |
| Ngọn lửa | `billow` `rise`, ra bằng `fade` / `erode` | quad `upright`, pivot chân · gradient ramp | `real-fire` 36 ô, lặp khít / `flip-misc-06` | 1–1.4 / .45–.62 |
| Than bay | `rise` `drift` `cool` | quad billboard | `real-ember` / `glow-12` | 1–1.7 |
| Khói mỏng | `billow` `rise`, ra bằng `fade` / `erode` | quad billboard · gradient | `real-smoke` / `smoke-05` | 1.2–1.8 |

## Đổi theo phong cách
Realistic: flipbook 24–36 ô có trộn ô, dải màu theo nhiệt. Stylized: ít ngọn, dáng rõ, hai ba tông, 12–15 fps không trộn nếu muốn chất vẽ tay.

## Lỗi hay gặp
- Mọi ngọn lửa cùng pha: phập phồng như thở.
- Khói đặc và có nhịp: hút mắt khỏi nhân vật.
- Overdraw: quad sương to phủ cả màn hình là thứ tốn nhất trên mobile; giảm số lớp trước, giảm cỡ sau.
