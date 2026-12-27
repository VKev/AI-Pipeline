# dust: bụi, đáp đất, bước chân

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Cho nhân vật **có trọng lượng**; người chơi cảm thấy chứ không nhìn vào. Motion chính: `billow` thấp, dẹt, tỏa ngang rồi `fade`.
Mẫu: `dust-realistic`, `dust-stylized`.

## Biến thể

| Biến thể | Motion | Cỡ và số | Recipe |
|---|---|---|---|
| Bước chân | `billow` nhỏ + 2–4 sạn `ballistic` | 1–2 cụm 0,2–0,35 m, alpha dưới .4, 0,3–0,5 s | `footstep` |
| Đáp đất nhẹ | `billow` + `burst` hai bên chân | 5–8 cụm, 0,5–0,75 s | `dust-land` |
| Đáp đất nặng | thêm vòng `expand` | 10–14 cụm; từ đây trở lên dùng [slam.md](slam.md) | – |
| Bật nhảy | `billow` + cột `rise` ngắn | cụm bị kéo theo người 0,2 m | `leap` |
| Trượt, phanh | `billow` sinh theo quãng đường, ngược hướng chạy | dải 1–2 m, nhỏ dần về cuối | – |
| Chạm nước | `ballistic` giọt + vòng `expand` mảnh | không `billow`; `real-drop`, `flip-misc-11` | – |
| Tuyết | `drift` | cụm nhẹ, rơi chậm, sáng hơn bụi | – |
| Cỏ, lá | `ballistic` chậm + `swirl` | mảnh có `spin`, sống 1–2 s | – |

## Nhịp
Bung 90% trong 4 khung rồi hãm gần như đứng; phần còn lại là tan. Bụi không có lóe và không có lớp lõi sáng.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Cụm bụi rải vòng | `billow` `burst` `fade` | quad billboard · gradient | `real-dust` / `smoke-05` | .5–.8 |
| Màn mỏng nối các cụm | `billow` `fade` | quad billboard · gradient, alpha .4 | `real-smoke` / `smoke-05` | .55–.75 |
| Vòng khí, nếu đáp mạnh | `expand` `fade` | `flat-ring-narrow`, alpha .35 | `real-shock` / `mask-22` | .26 |
| Sạn | `ballistic` | quad `velocity`, tối | `real-spark` / `spark-01` | .25–.45 |

## Đổi theo phong cách
Realistic: màu lấy từ mặt đất, nhân ánh sáng cảnh, mép mềm. Stylized: hai tông, mép cứng, ít cụm và to; tan để lại mảng khuyết.

## Lỗi hay gặp
- Bụi tự phát sáng (không nhân ánh sáng cảnh): sáng rực trong bóng tối.
- Chân sprite bị sàn cắt ngang: nâng tâm lên một phần ba cỡ và bật soft particle.
- Bước chân rõ bằng đòn đánh: tranh chú ý với hiệu ứng chiến đấu.
