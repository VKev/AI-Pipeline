# appear: xuất hiện, biến mất, dịch chuyển, vật bị phá

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Che đi **khung model bật lên hoặc tắt** và nói cách nó tới. Vào: `stab` cột hoặc `swirl` rồi `pop`. Ra: `implode` hoặc `erode`, chạy ngược thứ tự.
Mẫu: `appear-realistic`, `appear-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Triệu hồi, vào trận | cột `stab`, dải `swirl`, `rise` đốm | – | `appear` |
| Dịch chuyển đi | `converge` + `implode` 0,1–0,2 s | thân thắt dọc thành vệt rồi mất | `blink` |
| Dịch chuyển đến | `pop` + `burst` + `expand` | bắt đầu đúng khung model hiện | `blink` |
| Cổng | mở `expand` xoáy, giữ `swirl` + `scroll`, đóng `implode` | vòng bằng `flat-ring` dựng đứng | – |
| Chết, tan biến | `erode` trên model từ chân lên, đốm `rise` | mép tan phát sáng, hạt sinh dọc mép | – |
| Vật bị phá | `shatter` + `ballistic` + bụi `billow` | mảnh lấy vật liệu của vật; bắt đầu to rồi vỡ nhỏ | `destroy` |
| Nhặt vật phẩm | `converge` về người nhặt + `pop` nhỏ | dưới 0,4 s | – |
| Vật phẩm nằm chờ | `breathe` + cột mờ + `rise` thưa | lặp; màu theo độ hiếm | – |

## Nhịp
Báo chỗ 0,1–0,3 s (vòng, ánh sáng đất) → che (lóe đủ phủ thân) → **model bật ở khung lóe sáng nhất** → lộ dần, dư âm 0,5–1 s. Người chơi điều khiển được nhân vật từ khung nào thì hiệu ứng phải thoáng từ khung đó.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Vòng mở chỗ | `expand` `erode` | `flat-ring-narrow` | `real-shock` / `mask-22` | .45 |
| Ánh sáng đất | `pop` `fade` | `plane` ground, add | `real-glow` / `glow-01` | .8 |
| Cột | `stab` `scroll` `shrink` | quad `upright`, pivot chân | `mask-02` + `real-fbm` / + `noise-06` | .75 |
| Dải xoáy ×2 | `swirl` `erode` | `helix` | `real-fbm` / `strip-05` | .8 |
| Lóe che model | `pop` `shrink` | quad billboard | `real-flare` / `flash-02` | .12 |
| Đốm | `rise` `drift` | quad billboard | `real-ember` / `flash-06` | .6–1.1 |

## Đổi theo phong cách
Realistic: tan bằng shader trên model, hơi, bụi, ánh sáng. Stylized: cột đặc, dải xoáy rõ nét, sao lóe.

## Lỗi hay gặp
- Model bật khi lóe chưa tới đỉnh: lộ khung nhảy.
- Vào và ra dùng cùng một effect: ra phải ngược chiều (hút vào, sập), nếu không đọc thành xuất hiện lần nữa.
