# slash: vung vũ khí

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Mắt phải đọc được **lưỡi đi từ đâu tới đâu**. Motion chính là `sweep`: mesh cung đứng yên, texture chạy dọc cung.
Mẫu: `slash-realistic`, `slash-stylized`. Mở và chạy được ngay trong `assets/templates/`.

Mục: [Ba điều phải đúng trước khi thêm chi tiết](#ba-điều-phải-đúng-trước-khi-thêm-chi-tiết) · [Biến thể](#biến-thể) · [Nhịp](#nhịp) · [Lớp](#lớp) · [Đổi theo phong cách](#đổi-theo-phong-cách) · [Cảm giác chém](#cảm-giác-chém) · [Lỗi hay gặp](#lỗi-hay-gặp)

## Ba điều phải đúng trước khi thêm chi tiết

Người xem chê nhát chém vì ba lỗi này trước mọi thứ khác. `page.py build` tự chấm cả ba, in dòng `HỎNG chém`.

### 1. Đường kiếm phẳng và cong đều

Tay và kiếm quay quanh vai, nên mũi kiếm vẽ **một cung tròn trên một mặt phẳng**. Cả nhát chém, kể cả bổ xuống rồi quét về, thường vẫn là một vòng tròn duy nhất đi tiếp. Đo trong thư viện: các mesh `SM_Trail_*` dùng nhiều nhất vênh khỏi mặt phẳng 0–0,1%, bán kính ngoài không đổi, cung 288°.

- Không đoán độ sâu cho từng điểm trên đường kiếm rồi nối lại. Ở camera ref nhìn khớp, xoay đi thì gãy khúc. Lần làm sai: vênh 6–7%, bán kính lệch 16–33% (KN: chém stylized).
- Tìm vòng tròn bằng `../vfx-3d/scripts/arc.py fit`, rồi `arc.py mesh` cắt ra từng đoạn vành phẳng. Mọi lớp dải, mực, sương tan dùng chung vòng đó. Lưỡi kiếm lúc dừng nằm đúng trên bán kính.
- Mỗi nhát trong combo có thể nghiêng một kiểu, nhưng **trong một nhát** không vặn, không lượn sóng. Muốn nhìn ngang vẫn thấy mặt thì nghiêng cả mặt phẳng, hoặc thêm nhát thứ hai lệch 10–20°.
- Nhìn dọc theo mặt chém thì dải mảnh lại, đúng như kiếm thật. Ghi `"flat": true` cho component dải, đừng vặn dải để chữa góc này.

### 2. Nét chạy dọc đường kiếm, lên tới lưỡi

Dải hiện xong mà nét đứng im thì đọc thành tấm dán. Trong thư viện, 69% lớp chém có cuộn hoặc xoay, chỉ 10% đứng yên.

| Pha | `dpz` (vòng u, âm là nét chạy về phía u lớn) | `dpx` |
|---|---|---|
| kiếm đang quét | nét đi cùng đầu kiếm | hiện dần theo ảnh thứ tự |
| kiếm vừa dừng | còn chạy tiếp, chậm dần theo hàm mũ: 0,6–0,9 m trong 0,1 s đầu, thêm nửa mét trong 0,1 s kế | 1 |
| đang tan | vẫn trôi chậm, không về 0 | hạ dần, lỗ tan trôi cùng nét |

- Trục u chạy từ chỗ bắt đầu chém tới lưỡi kiếm. Bản hiện dùng `params.scroll: [1,0,0,0]` để ảnh thứ tự đứng yên, bản tan dùng `[1,0,1,0]` để lỗ thủng trôi cùng nét.
- Texture kéo dài quá lưỡi kiếm 0,9–1,3 m, để khi chạy vẫn có nét mới đi lên lưỡi. Đuôi thon là nét vẽ, không phải mép ảnh.
- Mỗi lớp một quãng: thân chậm nhất, mép trắng nhanh hơn 1,3 lần, sợi rời 1,4 lần. Thêm một hai lớp **nét chạy** riêng, nhanh hơn thân 2–3 lần: thoi mảnh đầu tù đuôi kim, `wrap` lặp theo u, đậm nhất ngay sau lưỡi, tắt trước thân.
- Canh `dpz` sao cho ở giây của ảnh ref nét nằm đúng chỗ ref vẽ.
- Bụi và mảnh rời khỏi dải cũng trôi theo tiếp tuyến về phía kiếm, không bay ngang.

### 3. Vệt trúng đòn phải đổi dáng

Móc, vuốt, lưỡi lửa, vành gai, sao: phóng to, xoay rồi mờ đi vẫn là một con dấu. Vệt nào sống từ 0,4 s thì có chuỗi dáng riêng (`frame.run` 8–16, `blend`), dáng của ref nằm ở khoảng một phần tư tới một phần ba chuỗi.

| Vệt | Các dáng |
|---|---|
| móc, vuốt | mũi giáo khép kín → bung hai chân → đúng dáng ref → lòng rỗng ăn dần, thân thành vành mỏng → gãy bằng nhát cắt xiên → vài mảnh nhọn |
| lưỡi lửa dài | phình ở gốc một khung → vọt hết chiều dài → thân uốn nhẹ → rời gốc → xé thành sợi trôi theo hướng tia |
| sao, tia lóe, vành gai | từng cánh dài ngắn lệch nhịp → mảnh dần → rút về lõi, mỗi cánh một lúc |

- Lỗ thủng tròn lấm tấm làm vệt thép thành bọt biển. Vật sắc thì mòn từ lòng ra mép và gãy bằng nhát cắt thẳng.
- Nhịp dồn về đầu: hết chỗ bung trong 15% đời, rồi chậm lại. Mỗi vệt sinh lệch nhau 0,01–0,04 s, đời dài ngắn khác nhau.
- Khung bung chia dày hơn khung tan. Hai dáng liền nhau cách xa quá thì trộn khung ra bóng mờ.
- Trong lúc đổi dáng vệt vẫn bay tiếp ra ngoài, hãm dần, xoay ít.

### 4. Lòng dải phải giàu và phải chảy

Đúng cung, đúng nhịp mà lòng dải là vài thoi vẽ sẵn thì vẫn như giấy dán. Lỗi này không lộ ở ảnh toàn cảnh, chỉ lộ khi phóng to.

- Ảnh hình giữ dáng, hai lớp sợi trượt bên trong và **ăn vào mép**. Công thức: [techniques.md](../techniques.md#mask-chồng-texture-này-cắt-theo-hình-của-texture-kia).
- Có video ref thì đọc từ nó cỡ, giờ tới, giờ rút, chỗ khe và lỗ (`closeup.py strip`), rồi dựng bằng **một** dáng cộng `head`, `tail`, `dissolve` và sợi chảy. Lấy khuôn khe, lỗ từ khung rõ nhất bằng `trace.py take` khi vẽ tay không ra.
- Chất lỏng, lửa: dải là **nhiều dòng tách nhau**. Mask cắt mở lỗ dần theo tuổi, hai ba dòng rõ nhất làm lớp riêng lệch cao độ. [mask cắt](../liquid.md#mask-cắt-từ-một-tấm-thành-nhiều-dòng) và [dòng riêng lệch cao độ](../liquid.md#dòng-riêng-lệch-cao-độ).
- Đỉnh dải thường dạt ra ngoài thêm 5–20 cm sau khi kiếm qua (KN: chém nước). Nắn bằng `closeup.py fit`, soát bằng `closeup.py ride`.
- Đầu dải tới và đuôi dải rút theo từng quãng. Cả dải cùng hiện hoặc cùng mờ là hỏng.
- Chém nước, gió, lửa thì thêm mảnh văng rời khỏi mép ngoài, theo tiếp tuyến, sinh đúng lúc đầu dải đi qua chỗ đó.

## Biến thể

| Biến thể | Motion thân | Hình | Khác gì với chém thường | Recipe |
|---|---|---|---|---|
| Chém một nhát | `sweep` + `erode` | `arc-flat`, `arc-twist` | – | `slash-light` |
| Chém nặng, hai tay | `sweep` + `erode` | 2 cung chồng, lệch 10–20° | thêm vệt tối dài gấp đôi đời, bụi hất theo | `slash-heavy` |
| Vuốt, móng | `sweep` + `erode`, mọi vệt | `arc-claw` ×3, lệch góc | ba vệt trễ nhau 0,02 s | `slash-claw` |
| Chém nước | `sweep` + sợi trượt trong mask | hai vành phẳng `path` có `band` lệch nghiêng nhau | họ `water`, đuôi rút theo giờ, nước văng họ `splash` | – |
| Chém lửa, chém nguyên tố | `sweep` thân, `billow` phần cháy | cung + vòng phẳng | chất bám theo cung sống lâu hơn cung | `slash-fire` |
| Chém xoay | **`spin`**, chỉ 13% lớp dùng `sweep` | `flat-ring`, `wall-ring-*` | mesh quay thật, thêm gió cuộn | `spin`, `spin-wind` |
| Đâm | **`stab`** + `shrink` | quad `radial`, vòng đứng dọc trục | không có cung; vòng nén `expand` xuyên dọc đường đâm | `thrust` |
| Vệt lưỡi bám vũ khí | `trail` | `ribbon` hai điểm gốc và mũi lưỡi | dùng khi animation dài, đường vung tự do | – |

## Nhịp
Lưỡi quét xong trong 0,1–0,15 s (3–4 khung). Lõi trễ hơn thân 0,03 s và chết trước. Vệt tối ở lại 0,4–0,8 s. Tia sinh ở cuối đường chém, lúc 0,05 s. Khung chạm nằm ở giữa cú quét, không phải lúc bắt đầu.

Từng lớp cung trong thư viện sống 0,2 / 0,3 / 0,66 s (tứ phân vị). Khi muốn dải ở lại lâu hơn thì càng phải có nét chạy và có tan.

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

## Cảm giác chém

- Cú đấm đến từ ba thứ cùng rơi vào một khung: máy quay lao vào, quầng sáng đạt đỉnh, lưỡi quét xong cung. Lệch nhau hai khung là hết lực.
- Quầng rộng 10–25 cm quanh dải, nguội còn một phần ba sau khoảng 0,05 s, mạnh nhất ở chỗ hai lưỡi giao nhau (KN: chém nước).
- Lưỡi quét nhanh, còn nước, lửa bị bỏ lại thì hãm ngay: vân trong lòng dải chỉ trôi 0,4–1 m/s (KN: chém nước).
- Bọt sinh khi lưỡi đi qua đúng chỗ nó.

## Lỗi hay gặp
- Cung phồng từ tâm (`expand`): mất hướng vung, đọc thành sóng xung kích.
- Dải vặn, bán kính đổi giữa chừng: nhìn từ góc khác thấy dải ruy băng gãy khúc.
- Kiếm dừng thì nét cũng dừng: dải thành hình dán. Lực phải còn trượt lên lưỡi.
- Lúc tan các nét song song đều nhau: ra vân đĩa than. Để sương tụ về một mép ở đuôi, xòe rộng ở lưỡi kiếm, đậm nhạt từng cụm.
- Sương tan hiện sớm khi thân còn sáng: lộ mảng xám trong lòng cung. Cho nó vào khi thân đã thủng.
- Xoay cả mesh cho chém một nhát: đầu và đuôi vệt trượt khỏi đường lưỡi.
- Tia bắn đều mọi phía: đọc thành trúng đòn. Tia chém bay theo tiếp tuyến ở cuối cung.
