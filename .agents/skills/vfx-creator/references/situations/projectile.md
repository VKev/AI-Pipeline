# projectile: vật bay

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Mắt đọc **đường bay**, không đọc thân: ở 30 m/s thân nhảy 1 m mỗi khung 30 fps. Motion chính: `trail`.
Mẫu: `projectile-realistic`, `projectile-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Đạn súng, tracer | `trail` ngắn, thẳng | 1–2 lớp; vệt dài 2–3 khung bay, không đốm rơi | `projectile` |
| Cầu năng lượng | `trail`, thân `jitter` hoặc `spin` | quầng sáng rọi cảnh, vỏ `scroll` | `projectile-energy` |
| Rocket, tên lửa | `trail` lửa ngắn + khói `billow` thả lại | khói đứng yên trong không gian thế giới, sống 1–2 s | `projectile-rocket` |
| Mũi tên, phi dao | `trail` mảnh, mờ | mesh thật là chính, vệt chỉ gợi gió | – |
| Ném cung, lựu đạn, cầu lửa lob | `ballistic` thân + `trail` | thân lăn; đuôi lửa `rise` ngược hướng rơi | – |
| Truy đuổi, bay lượn | `trail` dài 0,3–0,5 s | đuôi dài cho thấy đường cong | – |
| Lưỡi gió, sóng kiếm | thân `scroll` + `erode` hai đầu | mesh cung bay theo trục, bụi `billow` sát đất | – |

## Nhịp
Rời nòng đủ sáng ngay khung đầu, không `fade` vào. Tới khung chạm thì **thân cắt ngang**, hiệu ứng hit tiếp quản cùng khung; riêng đuôi tự thu hết trong 0,1–0,2 s, không biến mất cùng thân. Tốc độ hay dùng: 20–50 m/s.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống |
|---|---|---|---|---|
| Đuôi ngoài | `trail` | `ribbon` · trail | `real-fbm` + `mask-10` / `noise-03` + `mask-13` | dải .17 s |
| Đuôi lõi, ngắn hẹp hơn | `trail` | `ribbon` · trail | trắng + `mask-10` / `mask-08` | dải .1 s |
| Thân | `trail` | quad `velocity` hoặc mesh | `real-spark` / `spark-06` | tới khi chạm |
| Quầng | bay cùng thân | quad billboard, add | `real-glow` / `glow-01` | tới khi chạm |
| Đốm rơi lại | `drift` `shrink` | quad billboard, sinh theo quãng đường | `real-ember` / `flash-06` | .2–.32 s |

Đốm và khói sinh **theo mét** (Rate over Distance), không theo giây: đạn nhanh mà sinh theo giây sẽ ra chuỗi hạt đứt quãng.

## Đổi theo phong cách
Realistic: vệt sáng mảnh, quầng nhỏ, khói vật lý. Stylized: thân giọt nước to, hai dải đuôi khác màu, đốm hình thoi hoặc sao.

## Lỗi hay gặp
- `billow` hoặc `expand` trên thân: đạn phồng lên khi bay, mất cảm giác tốc độ.
- Đuôi gắn không gian local: đạn rẽ thì cả đuôi quay theo như cái gậy.
