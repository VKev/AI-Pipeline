# slash: vung vũ khí

Mắt phải đọc được **lưỡi đi từ đâu tới đâu**. Motion chính là `sweep`: mesh cung đứng yên, texture chạy dọc cung.
Mẫu: `slash-realistic`, `slash-stylized`. Mở và chạy được ngay trong `assets/templates/`.

## Biến thể

| Biến thể | Motion thân | Hình | Khác gì với chém thường | Recipe |
|---|---|---|---|---|
| Chém một nhát | `sweep` + `erode` | `arc-flat`, `arc-twist` | – | `slash-light` |
| Chém nặng, hai tay | `sweep` + `erode` | 2 cung chồng, lệch 10–20° | thêm vệt tối dài gấp đôi đời, bụi hất theo | `slash-heavy` |
| Vuốt, móng | `sweep` + `erode`, mọi vệt | `arc-claw` ×3, lệch góc | ba vệt trễ nhau 0,02 s | `slash-claw` |
| Chém lửa, chém nguyên tố | `sweep` thân, `billow` phần cháy | cung + vòng phẳng | chất bám theo cung sống lâu hơn cung | `slash-fire` |
| Chém xoay | **`spin`**, chỉ 13% lớp dùng `sweep` | `flat-ring`, `wall-ring-*` | mesh quay thật, thêm gió cuộn | `spin`, `spin-wind` |
| Đâm | **`stab`** + `shrink` | quad `radial`, vòng đứng dọc trục | không có cung; vòng nén `expand` xuyên dọc đường đâm | `thrust` |
| Vệt lưỡi bám vũ khí | `trail` | `ribbon` hai điểm gốc và mũi lưỡi | dùng khi animation dài, đường vung tự do | – |

## Nhịp
Lưỡi quét xong trong 0,1–0,15 s (3–4 khung). Lõi trễ hơn thân 0,03 s và chết trước. Vệt tối ở lại 0,4–0,8 s. Tia sinh ở cuối đường chém, lúc 0,05 s. Khung chạm nằm ở giữa cú quét, không phải lúc bắt đầu.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống (s) |
|---|---|---|---|---|
| Vệt gió tối | `sweep` `erode` | `arc-flat` · erosion | `real-smear` / `slash-13` | .42 |
| Thân cung | `sweep` `erode` | `arc-flat` · erosion | `real-smear` / `slash-04` | .2 |
| Mép lưỡi, sáng nhất | `sweep` `erode` | `arc-flat` · erosion | `real-smear` / `slash-05` | .13 |
| Tia tiếp tuyến | `burst` `shrink` `cool` | quad `velocity` | `real-spark` / `spark-01` | .16–.34 |
| Bụi theo đòn | `billow` `burst` `fade` | quad billboard · gradient | `real-dust` / `smoke-05` | .4–.6 |
| Lóe mũi lưỡi, chỉ stylized | `pop` `shrink` | quad billboard | – / `flash-04` | .13 |

## Đổi theo phong cách
Realistic: cung là không khí bị xé, mảnh và mờ (alpha thân dưới .8), chỉ mép lưỡi sáng; đòn thường có thể chỉ cần vệt mép và bụi. Stylized: cung đặc, hai tông, mép rách, thêm sao lóe.

## Lỗi hay gặp
- Cung phồng từ tâm (`expand`): mất hướng vung, đọc thành sóng xung kích.
- Xoay cả mesh cho chém một nhát: đầu và đuôi vệt trượt khỏi đường lưỡi.
- Tia bắn đều mọi phía: đọc thành trúng đòn. Tia chém bay theo tiếp tuyến ở cuối cung.
