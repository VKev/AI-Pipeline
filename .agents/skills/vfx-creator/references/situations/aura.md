# aura: trạng thái trên người và vũ khí

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Báo **đang có hiệu ứng gì** suốt nhiều giây mà không che dáng nhân vật. Motion chính: lặp khít `rise` và `breathe`; hướng của hạt nói lên tốt hay xấu.
Mẫu: `aura-realistic`, `aura-stylized`.

## Biến thể

| Biến thể | Motion | Màu, hình | Recipe |
|---|---|---|---|
| Cường hóa, nổi giận | `rise` nhanh | ấm; lửa hoặc dải bốc từ chân | `aura-body` |
| Hồi máu | `rise` chậm 0,6–1,2 m/s + `fade` | xanh lục, đốm tròn hoặc dấu cộng, vòng chân `expand` mỗi nhịp hồi | – |
| Suy yếu, làm chậm | hạt **rơi xuống**, `drift` | lạnh, tím; bám nửa thân dưới | – |
| Trúng độc | `drift` bong bóng, `pop` nhỏ | lục vàng, thưa | – |
| Cháy | `billow` + `rise` lửa | bám xương, ngọn ngả ngược hướng chạy | – |
| Nhiễm điện | `jitter` tia ngắn trên thân | 3–6 lần mỗi giây, vị trí ngẫu nhiên | `aura-electric` |
| Choáng | `spin` sao hoặc vòng trên đầu | không đụng thân | – |
| Vũ khí phát sáng | `scroll` dọc lưỡi, đốm `drift` lại phía sau | sinh hạt từ mesh lưỡi | `aura-weapon` |
| Lên cấp, nhận thưởng | `stab` cột + `rise` + `expand` một lần | 1–2 s, không lặp; xem [appear.md](appear.md) | – |

## Nhịp
Vào 0,2–0,3 s có một nhịp nhấn, lặp ở mức thấp hơn 40–60% nhịp nhấn đó, ra 0,3 s. Chu kỳ `breathe` 1–2 s, đầu trùng cuối. Trong `effect.json` đặt `loop` cho lớp hạt để điểm nối khít.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống |
|---|---|---|---|---|
| Hào quang sau lưng | `breathe` | quad billboard, add, đẩy ra sau 0,3 m | `real-glow` / `glow-01` | chu kỳ |
| Vòng chân | `breathe` `scroll` | `flat-ring-narrow` | `real-shock` + `real-flow` / `mask-20` | chu kỳ |
| Dải bốc quanh thân | `rise` `billow` / `rise` `shatter` | quad billboard / quad `upright` pivot chân | `real-wisp` / `flip-smoke-01` | .8–1.2 / .3–.45 s |
| Đốm | `rise` `swirl` `shrink` | quad billboard | `real-ember` / `flash-06` | .8–1.3 s |

## Đổi theo phong cách
Realistic: rất tiết chế, dựa vào ánh sáng viền và hơi mờ. Stylized: lưỡi lửa đặc hai tông, viền sáng quanh thân (rim trong shader nhân vật).

## Lỗi hay gặp
- Hạt che mặt và ngực: chừa trống khoảng 0,3 m quanh trục, sinh trên vòng bán kính 0,35–0,6 m.
- Mỗi trạng thái một aura đủ lớp: ba trạng thái chồng nhau là không thấy người. Mỗi trạng thái giữ một vùng (chân, thân, đầu, vũ khí).
- Lặp có nhịp giật: hạt sinh theo burst mỗi chu kỳ thay vì đều.
