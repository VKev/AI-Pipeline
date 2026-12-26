---
name: vfx-3d
description: Phân tích từng part của một VFX nên dựng bằng gì trong không gian, khối 3D đặc (đá, băng, vật có dáng riêng), mesh (vòng, tấm nằm sàn, ống, vỏ cầu, cung, dải xoắn), hay mesh quay về camera (sprite, tấm kéo theo hướng bay, tấm có chân, dải dọc đường cong). Ghi cỡ theo mét, điểm gắn, trục, hướng UV và xoay camera thì thấy gì. Dùng khi hỏi chỗ nào cần model 3D, chỗ nào cần mesh, chỗ nào billboard hay point to camera, effect bị phẳng hoặc lộ tấm khi xoay, chọn mesh cho VFX; hoặc là bước của quy trình VFX nằm sau vfx-parts và trước vfx-texture. Kết quả ghi vào bước 3D của trang HTML chung. Chỉ phân tích, không dựng effect.
---

# VFX 3D

Mỗi part trả lời một câu: **nó tồn tại trong không gian bằng gì**. Chọn sai ở đây thì texture đẹp mấy cũng lộ ra là tấm dán khi xoay camera.

| Loại | Nghĩa | Trong thư viện |
|---|---|---|
| **Khối 3D** | vật rắn có bề dày, che được thứ phía sau, có mặt sáng mặt tối | 2% số lớp, 10% số effect |
| **Mesh** | tấm lưới có dáng, đứng yên trong không gian, texture chạy trên mặt lưới | khoảng 44% số lớp |
| **Mesh quay về camera** | tấm phẳng hoặc dải mà mặt luôn xoay về người xem | khoảng 52% số lớp |
| **Không có hình riêng** | vẽ chung vào part khác, hoặc là ánh sáng, rung, nháy màn hình | |

Mọi skill VFX dùng chung một trang `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Skill này đọc bước Part và Motion, ghi bước 3D. Không tạo HTML nào khác. Thiếu bước Part thì chạy `vfx-parts` trước.

## 1. Nháp

```sh
python scripts/shape.py init INPUT_DIR TAM/3d.json
python scripts/shape.py plan INPUT_DIR TAM/3d.json    # sửa tiếp bản đang có trong trang
```

Để tệp trong thư mục tạm, ngoài `.output`. `init` đoán dạng từ chữ của bước Part, tính cỡ ra mét bằng camera của bước Motion. Nháp chưa có lý do nên chưa ghi vào trang được.

## 2. Chọn dạng cho từng part

Mở ảnh ref ở cỡ gốc. Trả lời **sáu câu hỏi trong [references/choose-form.md](references/choose-form.md)** theo thứ tự, dừng ở câu đầu tiên trả lời "có". Hai mươi dạng nằm trong `assets/forms.json`, mỗi dạng có tên mesh, hướng quay và cách đọc `size`.

Mỗi part ghi:

```json
{"id": "PT12", "form": "ring", "anchor": "MUZ", "offset": [0, 0, 0], "axis": [0.77, 0.12, -0.63],
 "size": [2.1, 0.3], "place": "fixed", "count": 1, "mesh": "flat-ring", "uv": "u quanh vòng, v từ trong ra",
 "why": "Vòng phép ôm quanh trục bắn, elip trong ảnh dẹt đúng theo góc của tia.",
 "turn": "Nhìn ngang tia thì vòng dẹt lại thành một vạch, đúng như vòng thật.", "confidence": "high"}
```

- `why`: bằng chứng trên ảnh, không lặp lại tên dạng.
- `turn`: xoay camera 90° và nhìn từ trên thì thấy gì. Không viết được câu này là chưa chọn xong. Đây cũng là câu lộ ra lỗi nhanh nhất.
- `views`: bắt buộc với part `hero`. Năm câu, mỗi góc một câu: `{"0": "...", "45": "...", "90": "...", "180": "...", "top": "..."}`. Viết hình mắt thấy ở góc đó: đếm được mấy cánh, chỗ nào dày, chỗ nào hở, cái gì che cái gì. Năm câu giống nhau là chưa hình dung. Góc nào đọc ra "rối", "tấm mỏng" hay "răng lược" thì đổi dạng ngay ở bước này.
- `arms`: số cánh của `vortex`, bằng đúng số đếm ở BBox. `foot`: `[rộng, về phía camera, ra sau]` của tấm nằm sàn. `rhythm`: bắt buộc khi đặt nhiều hơn 2,5 lần số thấy trong ref.
- `size` theo mét, nghĩa của hai số ở cột `size` trong `forms.json`. `place: "particles"` khi chỗ đứng lấy theo từng hạt của bước Motion.
- `to` cho dải, ống nối hai điểm gắn. `axis` cho vòng, đĩa, cung, ống. `bend` cho dải cong. `into` là ID part chứa nó khi `form` là `painted`.
- Mesh cụ thể và chiều UV: [references/meshes.md](references/meshes.md).

## 3. Soát rồi ghi

```sh
python scripts/shape.py check  INPUT_DIR TAM/3d.json
python scripts/shape.py render INPUT_DIR TAM/3d.json
```

`check` chặn khi hình chính thiếu `views`, xoáy sai số cánh, tấm sàn lệch chân đế quá 30%, thêm vật mà không giữ nhịp. Ngoài ra nó chiếu hình lên ảnh ref và hỏi lại chỗ đứng lệch, cỡ lệch, vòng để sprite, cả nhóm cùng một độ sâu, quá nhiều khối đặc. Mỗi dòng XEM LẠI phải nhìn lại trên ảnh: sửa, hoặc giữ và nói vì sao trong `note`. Đừng đổi dạng chỉ để hết dòng báo.

Báo người dùng tải lại trang, rồi tự mở bước **3D** và xem:

- Góc ref: khung lưới nằm trùng nét của ảnh.
- 45°, 90°, 180°, từ trên: không nhóm nào dẹt thành một dải, vòng vẫn ôm trục, vết sàn vẫn nằm sàn.
- Chọn từng part chính, đọc `turn` cạnh hình đang xoay: hai thứ phải nói cùng một điều.

## 4. Báo lại

Bao nhiêu khối 3D, mesh, mesh quay về camera; part nào phân vân và lựa chọn kia là gì; part nào cần dựng mesh riêng. Bước kế là `vfx-texture`.
