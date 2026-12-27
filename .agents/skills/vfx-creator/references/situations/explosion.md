# explosion: nổ

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Một lượng lớn năng lượng thoát ra **từ một điểm**. Motion chính: khối `billow` bung 90% trong 3 khung rồi cuộn và bốc; `expand` cho sóng; `ballistic` cho mảnh.
Mẫu: `explosion-realistic` (sheet lửa và khói mô phỏng), `assets/web/example.json` (stylized, 23 lớp vẽ tay).

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Nổ mặt đất, lựu đạn | `billow` nửa cầu trên, `ballistic` đất đá | vết cháy, vòng bụi sát đất | `explosion` |
| Nổ trên không | `billow` đủ mọi phía | bỏ vết cháy, vòng sóng dựng về camera, khói rơi chậm | – |
| Nổ nhiên liệu, thùng dầu | `billow` + `rise` mạnh | lửa sống gấp đôi, khói đen, cột bốc cao | `explosion-fire`, `explosion-smoke` |
| Nổ năng lượng, phép | `pop`, `expand` vỏ, `erode` | gần như không khói; vỏ dome rách; ra bằng `erode` hoặc `implode` | `explosion-energy` |
| Nổ khí, độc | `billow` chậm, `drift` | không lóe trắng; mây sống 2–4 s | `explosion-gas` |
| Nổ lớn nhiều pha | `converge` → `implode` → `pop` → `billow` | hút 0,2–0,5 s trước khi nổ, nổ phụ lệch 0,1–0,3 s | xem [charge.md](charge.md) |
| Nổ băng, đá, kính | `shatter` + `ballistic` | mảnh thay cho lửa, sương `drift` sát đất | – |

## Nhịp
Năm pha chạm, bung, cuộn, thành khói, tan: mục "Nhịp một vụ nổ" trong [../timing-motion.md](../timing-motion.md). Bán kính tăng gấp đôi thì mọi thời gian sau pha bung nhân khoảng 1,4 (căn hai): vụ nổ to mà nhanh như vụ nổ nhỏ thì đọc ra đồ chơi.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Lóe | `pop` `shrink` | quad billboard | `real-flare` / `flash-*` | .1 |
| Quầng nóng, ánh hắt đất | `pop` `fade` | quad + `plane` ground, add | `real-glow` / `glow-01` | .3–.5 |
| Cầu lửa, 5–9 cụm | `billow` `cool` `rise` | quad billboard · gradient ramp | `real-fireball` / `puff-fire` | .8–1.2 |
| Khói, 6–12 cụm | `billow` `rise` `fade` | quad billboard · gradient ramp | `real-smoke` / `puff-smoke` | 1.5–2.4 |
| Vòng sóng | `expand` `erode` `fade` | `flat-ring-narrow` | `real-shock` / `mask-22` | .5 |
| Tia nóng | `ballistic` `cool` | quad `velocity` | `real-spark` / `puff-needle` | .5–.95 |
| Mảnh vỡ | `ballistic` | `rock` · solid | – | 1.5 |
| Vết cháy | `expand` `fade` | `plane` ground | `real-scorch` / `flip-hit-04`, `strip-01` | hết effect |
| Than hồng | `rise` `drift` | quad billboard | `real-ember` / `glow-02` | .9–1.7 |
| Gai lửa, chỉ stylized | `stab` `shrink` | quad `radial` | – / `puff-spike` | .3 |

## Đổi theo phong cách
Realistic: lửa nguội liền mạch thành khói trên cùng một cụm, khói nhiều và lâu, vòng sóng gần như chỉ là bụi hoặc méo hình. Stylized: khối viền rõ, hai ba tông, gai nhọn, khói tan để lại mảng khuyết.

## Lỗi hay gặp
- Phồng đều rồi đứng yên: đọc ra bong bóng. Khối phải còn lăn (`billow`) tới lúc tan.
- Dùng `spin` cho cả khối: lửa quay như chong chóng. Từng cụm xoay ±7–26°, ngược chiều nhau hai bên trục.
- Khói sinh cùng khung với lửa và cùng cỡ: lửa bị che. Khói trễ 0,05–0,1 s, đứng sau lửa.
