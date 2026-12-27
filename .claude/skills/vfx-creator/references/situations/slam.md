# slam: dậm đất, giáng xuống

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Lực **đi xuống rồi tỏa ngang**, đất phản lại bằng vật chất. Motion chính: `expand` sát đất, `ballistic` cho đá, `billow` cho bụi.
Mẫu: `slam-realistic`, `slam-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Nhảy đập, búa | vòng `expand`, đá `ballistic`, bụi `billow` | – | `ground-slam` |
| Gai đất, gai băng trồi | `stab` từ đất lên, từng cái trễ 0,03–0,06 s | lan theo hướng hoặc vòng; hạ xuống bằng `shrink` theo trục đứng | `slam-spikes` |
| Sóng đất chạy | chuỗi slam nhỏ dọc đường, mỗi nhịp 0,05–0,1 s | cả chuỗi là một effect lặp theo quãng đường | – |
| Giáng lửa, sét | thêm `stab` cột từ trên xuống ở khung 0 | vết nứt `cool` từ trắng về đỏ trong 1–2 s | `slam-fire` |
| Lấy đà bật lên | bụi `billow` vòng, không đá | xem [dust.md](dust.md) | `leap` |

## Nhịp
Khung 0 là nặng nhất: lóe sát đất, giật camera, nứt hiện 95% trong 2 khung. Vòng sóng đi 66% bán kính ở khung 1, chạm rìa ở khoảng khung 8. Đá lên tới đỉnh lúc 0,2–0,35 s, chạm đất lúc 0,5–0,8 s. Bụi nằm lại 1–1,7 s.

## Lớp, xếp theo cao độ

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Vết nứt | `expand` `fade` | `plane` ground, vẽ trước | `real-crack` / `shape-09` | 1.9 |
| Lóe sát đất | `pop` `fade` | `plane` ground, add | `real-glow` / `glow-01` | .16 |
| Vòng sóng | `expand` `erode` | `flat-ring-narrow` | `real-shock` / `mask-22` | .42 |
| Vòng bụi, 13–20 cụm rải đều | `billow` `burst` | quad billboard · gradient | `real-dust` / `smoke-05` | .8–1.45 |
| Cột bụi giữa | `billow` `rise` | quad billboard · gradient | `real-smoke` / `smoke-05` | 1–1.7 |
| Đá | `ballistic` | `rock` · solid | – | 1.7 |
| Vụn đất | `ballistic` | quad `velocity`, alpha, tối | `real-spark` / `spark-01` | .4–.7 |
| Vành gai bụi, chỉ stylized | `expand` `erode` | `wall-ring-bulge` | – / `strip-01` | .36 |

## Đổi theo phong cách
Realistic: vòng sóng gần như chỉ là bụi bị đẩy, màu theo mặt đất, ít ánh sáng. Stylized: sao lóe, vành gai sáng, vòng rõ nét.

## Lỗi hay gặp
- Bụi `rise` cao ngay từ đầu: đọc thành khói cháy. Bụi chạy ngang trước, dâng chậm sau.
- Đá `burst` có hãm: nhẹ như xốp. Vật nặng chỉ chịu trọng lực.
- Vòng sóng hoàn hảo, đều và sáng cho đòn vật lý: đọc thành phép.
