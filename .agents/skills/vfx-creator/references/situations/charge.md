# charge: gồng, niệm, tích lực

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Năng lượng **đi vào**, càng gần xong càng gấp. Motion chính: `converge` và `implode` lặp nhanh dần, lõi `fill`; kết bằng một cú `pop`.
Mẫu: `charge-realistic`, `charge-stylized`.

## Biến thể

| Biến thể | Motion đặc trưng | Khác gì | Recipe |
|---|---|---|---|
| Gồng tay, súng | `converge` + lõi `fill` | nhỏ, bám xương; giữ được thì lặp ở mức đầy với `jitter` | `charge` |
| Niệm phép, vòng phép | `spin` vòng + `rise` đốm | vòng dưới chân hoặc trước mặt, không hút | – |
| Tụ khí toàn thân | `rise` + `swirl` quanh người | xem [aura.md](aura.md) | – |
| Lóe ra chiêu | `pop` + `shrink` | 0,2–0,4 s, 3–5 lớp, dùng cho chiêu không gồng | `cast-flash` |
| Trước vụ nổ lớn | `converge` cả bụi đất, `implode` ánh sáng | tối đi một nhịp 2–3 khung ngay trước khi nổ | – |
| Hồi đầy, sẵn sàng | `pop` vòng nhỏ | 0,3 s, báo một lần | – |

## Nhịp
Nhịp ép rút ngắn dần: ví dụ gồng 1 s thì vòng ép ở 0,18 / 0,48 / 0,74 s. Sáng tăng theo hàm mũ, 40% thời gian đầu còn mờ. Hạt cuối tới tâm ở 0,95 s. Bung đúng giây 1,0: `pop`, `expand`, `burst` đổi chiều từ vào thành ra.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Hạt hút | `converge` `shrink` | quad `velocity`, 40–70 hạt | `real-spark` / `spark-01` | .3–.42 |
| Vòng ép ×3 | `implode` | quad billboard · erosion | `glow-15` / `glow-14` | .26 → .2 |
| Lõi | `fill` `jitter` | quad billboard | `real-ember` / `glow-13` | cả lúc gồng |
| Quầng | `fill` | quad billboard, add | `real-glow` / `glow-01` | cả lúc gồng |
| Bung: lóe, vòng, tia | `pop`, `expand`, `burst` | như [hit.md](hit.md), to hơn 1,5 lần | | .1–.3 |

## Đổi theo phong cách
Realistic: hạt mảnh, méo không khí, ánh sáng hắt lên tay. Stylized: vòng ép rõ nét, lõi hai tông, sao lóe khi đầy.

## Trong 3D
**Đếm trước.** Ref có xoáy thì nó có hai, ba, bốn cánh, mỗi cánh dày ở ngoài và vuốt nhọn vào tâm. Bản dựng giữ đúng số cánh, đúng chiều xoay, đúng khoảng trống giữa các cánh, rồi mới thêm chiều sâu: cánh nằm trên một phễu sâu 0,3–0,6 bán kính, mỗi cánh nghiêng lệch nhau 10–25°. Mỗi cánh là hai ba màng `path` rộng chồng lệch, cộng vài sợi mảnh bám theo cánh.

Chỉ hạt rời (đốm, kim, mảnh) mới hút từ cả mặt cầu (`form3d.py make converge`). Đem cả dải ra rải khắp cầu thì góc nào cũng là cuộn dây rối: không còn cánh nào để nhìn. Vòng phép vuông góc với hướng bắn (`face` + `axis`).

Bàn tay, đầu gậy là hình vẽ riêng (ngón, càng, viên đá), không phải một đốm sáng. Lóe chỉ đỡ phía sau.

## Lỗi hay gặp
- Mọi dải nằm trên một mặt phẳng: xoay 90° chỉ còn một nét.
- Ba chục cung mảnh nghiêng đủ kiểu: đủ dày ở mọi góc mà không ra xoáy. Quay lại đếm cánh.
- Hạt bay ra trong lúc gồng: đọc thành đang xả.
- Nhịp ép đều nhau: không thấy căng dần.
- Không có đường hủy: mỗi lớp phải tắt được trong 0,15 s ở bất kỳ lúc nào.
