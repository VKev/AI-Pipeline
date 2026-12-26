# Mesh

35 file OBJ trong `vfx-creator/assets/meshes/` (skill nằm cạnh), hình ở `sheet.png` (đỏ tăng theo u, xanh lá tăng theo v). `index.csv` ghi số đỉnh, kích thước mét, tâm so với pivot, trục UV và góc quét của cung. Trục Y hướng lên. OBJ đã đảo trục X để Unity nhập vào ra đúng chiều.

Cột `file` tính từ `vfx-creator/assets/`.

## Quad và pivot

Mesh dùng chung cho mọi phong cách: đổi phong cách là đổi texture trên nó. Sprite có hướng (gai, cột, tia, lửa bốc) dùng quad 1×1 đặt trong Render Mode Mesh; trong bộ đo được, 67% có **pivot lệch tâm**. Hay gặp nhất là pivot ở giữa cạnh dưới: chân ảnh đứng yên tại điểm chạm, scale lên thì hình mọc ra theo hướng xoay. Pivot ở giữa chỉ dành cho glow, sao, đĩa. Trong recipe, `pivot_uv` là điểm pivot trên ảnh, v = 0 là cạnh dưới.

## Chọn mesh

| Việc | Mesh | Đỉnh |
|---|---|---|
| Mặt đất, nứt, glow sàn, flipbook dựng đứng | `plane` | 4 |
| Vệt chém rộng | `arc-twist`, `arc-flat` (288°) | 370 |
| Vệt vuốt, viền mảnh | `arc-claw` (242°), `arc-thin` (307°) | 330–520 |
| Vệt nửa vòng | `arc-crescent` (184°) | 240 |
| Vệt có chiều cao | `arc-band` (157°) | 75 |
| Sóng mặt đất, khói theo vòng, vệt quét trọn vòng | `flat-ring`, `flat-ring-dense` | 195–264 |
| Vòng mảnh | `flat-ring-narrow`, `flat-ring-thin`, `torus` | 258–845 |
| Sóng đứng, gai quanh chân | `wall-ring-bulge`, `wall-ring-straight` | 195–231 |
| Bắn tung từ đất | `wall-ring-bowl`, `cone` | 114–1060 |
| Trụ, aura quanh người | `wall-ring-tall`, `cylinder-taper` | 74–130 |
| Gió cuộn | `wall-ring-roll`, `wall-ring-sweep`, `helix`, `helix-blades` | 72–360 |
| Vỏ nổ, khiên | `dome`, `dome-cup`, `sphere` | 296–560 |
| Khối khói toon | `blob` | 559 |
| Tia lửa bật mọi góc nhìn | `cross-planes`, `cross-planes-vertical` | 8 |
| Dây, sợi năng lượng | `line-wave` | 262 |
| Vỏ quanh tia, lưới lục giác, ống hở hai đầu | `tube` | 637 |
| Mảnh vỡ | `rock`, `ice`, `diamond` | 64–944 |

`plane`, `flat-ring`, `wall-ring-bulge`, `arc-twist`, `dome`, `sphere` gánh phần lớn số lần dùng; dựng bộ này trước.

## Quy ước UV

- **Cung và vòng**: u chạy quanh trục, v chạy từ trong ra ngoài. Cuộn u là vệt chạy; cuộn v là sóng lan ra.
- **Vòng đứng, dome, trụ**: u quanh trục, v từ dưới lên. `dome` chỉ dùng v .5–1 vì nó là nửa trên của quả cầu: texture dải ngang phải đặt trong nửa trên.
- UV trải 0–1, ô vuông đều để texture không bị bóp ở đầu cung.
- `cylinder-taper` và `torus` có v ngược chiều; `line-wave` có v dọc theo dây; `helix` có u dọc theo dây. Cột `u_axis`, `v_axis` cho từng file.

## Dựng mesh mới

1. Tâm quay trùng pivot, bán kính ngoài khoảng 1.7 m hoặc 0.5 m; scale bằng hạt.
2. Cung: 32–72 đoạn theo u, 4–8 đoạn theo v. Ít hơn thì mép ngoài gãy khúc khi phóng to.
3. Xoắn nhẹ theo chiều cao (`arc-twist`) để nhìn ngang vẫn thấy bề mặt.
4. Hở 50–120° ở cung để đầu và đuôi không chạm nhau; dùng `flat-ring` khi muốn quét trọn vòng.
5. Dome và vòng đứng có mặt trong: chọn ẩn mặt trước hoặc sau ở material, giữ mesh hai mặt.

## Mesh riêng của effect

Kho có ống, vòm, đĩa tròn đều. Vật vẽ tay mà bọc lên ống tròn thì đường bao vẫn là nhựa. Khi đường bao là thứ người xem nhận ra (vỏ băng, đá, giáp vỡ) thì sinh mesh riêng:

- Bỏ `mesh/<id>.obj` cạnh `effect.json`, lớp ghi `"mesh": "<id>"`. Trang tự nhúng, trùng id thì mesh riêng thắng.
- Trang đưa bề ngang lớn nhất của mesh về 1: muốn giữ mét thì đặt `scale3` bằng đúng bề ngang đó, cả ba trục.
- Mặt đẽo: mỗi hướng lấy mặt phẳng tiếp tuyến gần nhất quanh thân, cộng độ dày khác nhau 1–5 cm. Chặn dưới bằng bán kính thân cộng 2 cm, không thì mặt đẽo ăn vào thân và lộ ra một mảng da.
- Vẽ texture bằng **cùng hàm hình học đó**: cạnh sáng, mảng tông theo hướng mặt rơi đúng vào cạnh mesh.
- Viền sáng: cùng mesh nở thêm 2–3 cm, vẽ mặt trong (`cull` ngược với vỏ).
- Chân vật: cho mesh thót lại rồi loe ra sàn thành múi nhọn, liền với thân hơn là cắm sprite gai quanh chân.
- **Mặt sau.** Ref chỉ cho thấy mặt trước. Đừng lật gương nó ra sau: nhìn ngang, đường gương chạy giữa thân ghép hai nửa thành một khuôn mặt. Dùng thêm hai bản của mặt trước, xoay ±130° quanh trục, mỗi bản dịch cao và uốn khác nhau, cắt nối theo khe nứt bằng `lift.seam`.
- `tube` và `dome` trong kho ngược chiều mặt nhau: mặt ngoài của `dome` là `cull:"back"`, của `tube` là `cull:"front"`. Thấy vỏ trắng kín hết thân là đang vẽ nhầm mặt.
