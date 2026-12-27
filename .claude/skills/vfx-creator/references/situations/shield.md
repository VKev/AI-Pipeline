# shield: khiên, bất tử, chặn

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Một **lớp ngăn** giữa người và đòn: thấy nó có mặt, thấy nó đỡ, thấy nó vỡ. Bốn nhịp riêng: bật `expand` quá cỡ, giữ `scroll`, đỡ `expand` từ điểm trúng, vỡ `shatter`.
Mẫu: `shield-realistic`, `shield-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Hình | Recipe |
|---|---|---|---|
| Cầu năng lượng | `scroll` vân, `breathe` viền | `sphere`, `dome` | `shield-bubble` |
| Tường chắn một phía | `stab` dựng lên, `scroll` | `wall-ring-*` cắt góc hoặc `plane` | – |
| Bật tức thì, bất tử | `pop` + `expand` + `fade` một lần | vỏ sáng 0,3–0,6 s | `shield-flash` |
| Giáp băng, đá | `stab` từng mảnh ghép vào, vỡ `shatter` + `ballistic` | `ice`, `rock` | – |
| Đỡ đúng nhịp, parry | `pop` sao + vòng dựng `expand` + tia ngược | chỉ ở điểm chạm, 0,3 s | – |
| Hết giờ, không vỡ | `erode` từ trên xuống hoặc `fade` | khác hẳn cảnh vỡ để người chơi phân biệt | – |

## Nhịp
Bật: 55% → 106% → 100% trong 4 khung. Trúng: sóng loang 0,25–0,3 s từ điểm trúng, cả vỏ sáng thêm một nhịp. Vỡ: vỏ **biến mất đúng khung mảnh hiện ra**, mảnh xoay, rơi 0,4–0,65 s, kèm một lóe.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống |
|---|---|---|---|---|
| Vỏ, alpha .2–.3 | `expand` `scroll` | `sphere`, ẩn mặt trước · erosion | `mask-09` + `real-fbm` / trắng | tới khi vỡ |
| Vân | `scroll` | `sphere` | `real-caustic` / `noise-01` | tới khi vỡ |
| Viền | `expand` `breathe` | quad billboard, hoặc rim trong shader | `glow-15` / `glow-07` | tới khi vỡ |
| Sóng đỡ đòn, lóe, tia | `expand` `fade`; `pop`; `burst` | quad tại điểm trúng | `glow-15`, `real-glow` / `glow-14`, `glow-01` | .12–.28 s |
| Mảnh vỡ, 25–40 | `shatter` `ballistic` | quad hoặc `diamond` | `real-shard` | .4–.65 s |

## Đổi theo phong cách
Realistic: gần như trong suốt, chỉ thấy ở rìa và khi trúng đòn, có khúc xạ. Stylized: mặt màu đặc hơn, viền nét, vân mảng lớn.

## Lỗi hay gặp
- Vỏ đặc đều: người bên trong thành bóng mờ. Đậm ở rìa, trong ở giữa.
- Sóng đỡ luôn ở giữa khiên: không biết bị đánh từ đâu.
- Vỡ bằng `fade`: người chơi không biết khiên đã mất.
