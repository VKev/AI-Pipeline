# telegraph: cảnh báo

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Trả lời **ở đâu và còn bao lâu**. Đây là giao diện nằm trên sàn: đúng giờ, đúng biên quan trọng hơn đẹp. Motion chính: `fill` tuyến tính tới đúng khung chạm.
Mẫu: `telegraph-realistic`, `telegraph-stylized`.

## Biến thể

| Biến thể | Motion | Hình | Recipe |
|---|---|---|---|
| Vùng tròn | `fill` từ tâm ra | `plane` + `flat-ring-thin` | `telegraph-circle` |
| Đường thẳng, lao tới | `fill` dọc từ người ra tới cuối đường | quad pivot ở chân, có mũi tên | `telegraph-pulse` |
| Quạt | `fill` theo bán kính | mask góc trong shader | – |
| Vòng rỗng, an toàn ở giữa | `fill` từ viền ngoài vào | hai viền | – |
| Khóa mục tiêu, ngắm | `spin` chậm rồi `implode` khi khóa | vòng quay về camera, đứng hẳn lúc bắn | `telegraph-aim` |
| Nhịp thở chờ kích hoạt, mìn | `breathe` nhanh dần | viền mảnh | – |
| Báo từ quái, không phải vùng | `pop` + `shrink` một lần trên vũ khí hoặc mắt | sao lóe 0,2 s trước đòn 0,3–0,5 s | – |

## Nhịp
Hiện dần trong 2–3 khung. `fill` chạy **tuyến tính**, chạm viền đúng khung gây sát thương. 15% thời gian cuối viền sáng lên một bậc. Khung nổ: lóe viền rồi tắt trong 0,1–0,2 s, nhường chỗ cho hiệu ứng thật. Bị hủy giữa chừng: `fade` 0,15 s, không lóe.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống |
|---|---|---|---|---|
| Nền, alpha .2–.35 | `breathe` `fade` | `plane` ground · simple | `glow-02` / `glow-12` | cả lúc báo |
| Phần đã lấp | `fill` | `plane` ground | `glow-02` / `glow-12` | tới khung nổ |
| Viền | `pop` `breathe` | `flat-ring-thin` | `real-shock` / `mask-29` | cả lúc báo |
| Nhịp nổ | `pop` `expand` `fade` | `flat-ring-narrow` | `real-shock` / `mask-22` | .2 s |

Đĩa trong texture nhỏ hơn quad: `glow-02` chiếm 70%, `glow-12` chiếm 87% bề ngang. Chia cỡ cho số này để mép đĩa trùng bán kính gameplay.

## Đổi theo phong cách
Chỉ đổi viền và nét. Màu theo quy ước của game (địch đỏ, ta xanh), giữ nguyên ở mọi phong cách. Khi style là realistic, vẫn giữ viền đủ rõ để chơi được.

## Lỗi hay gặp
- `fill` có easing: người chơi canh sai giờ.
- Nền đặc hơn 40%: che mặt sàn, che nhân vật nằm trong vùng.
- Hạt bay, khói trên vùng báo: nhiễu, tranh với hiệu ứng thật.
