# dash: lướt, né, tăng tốc

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Nối **điểm đi với điểm đến** khi thân người đi quá nhanh để nhìn. Motion chính: `trail` dọc đường, `billow` ở chỗ đạp.
Mẫu: `dash-realistic`, `dash-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Lướt, né | `trail` + bụi đạp | bụi nặng nhất ở điểm xuất phát | `dash-dust` |
| Lướt gió | `scroll` trên ống hoặc vòng bao người, `shrink` ngang | ít bụi | `dash-wind` |
| Phản lực, rocket | `stab` lửa ngược hướng đi, `burst` tia | xem [muzzle.md](muzzle.md) cho lửa | `dash-rocket` |
| Nhảy trên không | vòng `expand` dưới chân, `burst` xuống | vòng nằm ngang, không bụi đất | `air-jump` |
| Dịch chuyển tức thời | `implode` ở điểm đi, `pop` ở điểm đến | không có vệt, hoặc chỉ một vệt mảnh 2 khung; xem [appear.md](appear.md) | `blink` |
| Chạy nhanh giữ lâu | vệt sinh liên tục theo quãng đường | alpha thấp, tắt khi tốc độ tụt | – |
| Bóng mờ, afterimage | ảnh dáng nhân vật, `fade` + `cool` | 3–5 bóng, cách nhau 0,04–0,06 s | – |

## Nhịp
Vệt dài đủ ở khung 2–3, thu đuôi về đầu ngay khi nhân vật dừng. Tổng 0,35–0,65 s. Vệt đi đều rồi dừng cùng người; bụi thì bung rồi hãm.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Vệt gió, 4–6 dải khác cỡ | `trail` `fade` | `ribbon` · trail | `real-fbm` + `mask-10` / trắng + `mask-13` | .24 |
| Bụi đạp ở điểm đi | `billow` `burst` | quad billboard · gradient | `real-dust` / `smoke-05` | .4–.62 |
| Bụi dọc đường, nhạt dần | `billow` `fade` | quad billboard, trễ theo vị trí | `real-dust` / `smoke-05` | .3–.45 |
| Vụn cuốn theo | `burst` `shrink` | quad `velocity`, nón 14° | `real-spark` / `spark-01` | .14–.26 |
| Gai gió, chỉ stylized | `pop` `shatter` | quad billboard | – / `flip-smoke-12` | .18 |

## Đổi theo phong cách
Realistic: vệt mờ hoặc méo hình, bụi là chính. Stylized: vạch tốc độ đặc, gai gió, có thể thêm bóng dáng một màu.

## Lỗi hay gặp
- Vệt đặt ở phía trước mặt nhân vật: như bị kéo. Vệt luôn ở sau.
- `expand` tròn ở điểm đi cho cú né: đọc thành nổ.
