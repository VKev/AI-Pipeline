---
name: vfx-3d
description: Chọn mỗi part của một VFX tồn tại trong không gian bằng gì, khối 3D đặc (đá, băng, vật có dáng riêng), mesh (vòng, tấm nằm sàn, ống, vỏ cầu, cung, dải xoắn) hay tấm quay về camera (sprite, tấm theo hướng bay, tấm có chân, dải dọc đường cong), kèm cỡ theo mét, điểm gắn, trục, chiều UV. Dùng khi hỏi chỗ nào cần model 3D, mesh, billboard hay point to camera, chọn mesh cho VFX; khi effect bị phẳng, sai hoặc lộ tấm lúc xoay camera, hoặc texture vẽ cong sẵn mà quay về camera; hoặc là bước của quy trình VFX sau vfx-parts, trước vfx-texture. Chỉ phân tích, không dựng effect. Hình vẽ trong ô là việc của vfx-texture, hướng bay là vfx-motion.
compatibility: Python 3.10+, turn.py cần thêm Pillow và numpy. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX 3D

Trả lời một câu cho mỗi part: **nó tồn tại trong không gian bằng gì?** Chọn sai ở đây thì texture đẹp mấy cũng lộ ra là tấm dán khi xoay camera.

| | |
|---|---|
| Đọc | bước Part và Motion của `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Thiếu bước Part thì chạy `vfx-parts` trước |
| Ghi | bước 3D của chính trang đó. Không tạo HTML nào khác |
| Tệp làm việc | `TAM/3d.json`, trong thư mục tạm, ngoài `.output` |
| Bước kế | `vfx-texture` |

Đường dẫn script tính từ thư mục skill này.

| Loại | Nghĩa | Trong thư viện |
|---|---|---|
| **Khối 3D** | vật rắn có bề dày, che được thứ phía sau, có mặt sáng mặt tối | 2% số lớp, 10% số effect |
| **Mesh** | tấm lưới có dáng, đứng yên trong không gian, texture chạy trên mặt lưới | khoảng 44% số lớp |
| **Mesh quay về camera** | tấm phẳng hoặc dải mà mặt luôn xoay về người xem | khoảng 52% số lớp |
| **Không có hình riêng** | vẽ chung vào part khác, hoặc là ánh sáng, rung, nháy màn hình | |

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm, hoặc đếm trên thư viện của một game. Trong file chung thì ghi *(KN: nguồn)* | điểm xuất phát khi effect đang làm **cùng chất, cùng loại**; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. Không có cái nào cùng chất thì dùng kiến thức và cách làm, đừng mượn số của chất khác. Ở skill này kinh nghiệm chỉ là các dòng *(KN)* và mục "Số đo từ thư viện" trong [references/choose-form.md](references/choose-form.md).

## Quy trình

Chép danh sách này ra và đánh dấu dần:

- [ ] 1. Có nháp `3d.json`, mới hoặc lấy lại từ trang
- [ ] 2. Mỗi part có dạng, `bake`, `why`, `turn`; part `hero` có đủ năm câu `views`
- [ ] 3. Có ảnh nháp thì đã xoay thử bằng `turn.py`
- [ ] 4. `check` không còn dòng chặn, mỗi dòng XEM LẠI đã nhìn lại trên ảnh
- [ ] 5. Đã ghi vào trang và tự xoay đủ góc
- [ ] 6. Đã báo lại

### 1. Nháp

```sh
python scripts/shape.py init INPUT_DIR TAM/3d.json    # nháp mới
python scripts/shape.py plan INPUT_DIR TAM/3d.json    # sửa tiếp bản đang có trong trang
```

`init` đoán dạng từ chữ của bước Part, tính cỡ ra mét bằng camera của bước Motion. Nháp chưa có lý do nên chưa ghi vào trang được.

### 2. Chọn dạng cho từng part

Mở ảnh ref ở cỡ gốc. **Ref có góc khác thì mở luôn các góc đó**: ảnh thật thay cho tưởng tượng, và một góc phụ thường loại ngay được dạng đoán sai (vòng phẳng hay vách thấp, dải nằm trong mặt vành hay quay về camera). Mặt sàn và mặt vành trải từ mọi góc bằng `python ../vfx-motion/scripts/views.py flat`. Đọc [references/choose-form.md](references/choose-form.md) rồi làm theo thứ tự:

1. **Xoay thử** (mục đầu của tệp): hình nào được quay về camera, hình nào không.
2. **Quay về camera hay nằm yên**: quyết cho từng part, bằng mọi góc ref có. Ghi bằng chứng vào `why`: góc nào phân xử, ở góc đó bề ngang còn hay mất.
3. **Sáu câu hỏi**: đi từ trên xuống, dừng ở câu đầu tiên trả lời "có".
4. Tra **Chỗ hay chọn nhầm** trước khi chốt.

Hai mươi mốt dạng nằm trong `assets/forms.json`, mỗi dạng có tên mesh, hướng quay và cách đọc `size`. Khi dạng là mesh, đọc [references/meshes.md](references/meshes.md) để chọn mesh cụ thể và chiều UV.

Mỗi part ghi:

```json
{"id": "PT12", "form": "ring", "anchor": "MUZ", "offset": [0, 0, 0], "axis": [0.77, 0.12, -0.63],
 "size": [2.1, 0.3], "place": "fixed", "count": 1, "mesh": "flat-ring", "uv": "u quanh vòng, v từ trong ra",
 "why": "Vòng phép ôm quanh trục bắn, elip trong ảnh dẹt đúng theo góc của tia.",
 "turn": "Nhìn ngang tia thì vòng dẹt lại thành một vạch, đúng như vòng thật.", "confidence": "high"}
```

**Mọi part:**

- `why`: bằng chứng trên ảnh, không lặp lại tên dạng.
- `turn`: xoay camera 90° và nhìn từ trên thì thấy gì. Không viết được câu này là chưa chọn xong. Đây cũng là câu lộ ra lỗi nhanh nhất.
- `size` theo mét, nghĩa của hai số ở cột `size` trong `forms.json`. `place: "particles"` khi chỗ đứng lấy theo từng hạt của bước Motion.

**Theo trường hợp:**

| Trường hợp | Ghi thêm |
|---|---|
| Dạng quay về camera | `bake`, **bắt buộc**. Những gì vẽ sẵn trong ô: `round`, `axis` thì xoay được; `bend`, `tail`, `view`, `wrap`, `contact` thì xoay là sai, phải đổi dạng hoặc tách hình. Trả lời bằng cách tưởng tượng đi vòng ra sau lưng nó |
| Part `hero` | `views`, **bắt buộc**, năm câu mỗi góc một câu: `{"0": "...", "45": "...", "90": "...", "180": "...", "top": "..."}`. Viết hình mắt thấy ở góc đó: đếm được mấy cánh, chỗ nào dày, chỗ nào hở, cái gì che cái gì. Góc nào ref có ảnh thì tả đúng ảnh đó và ghi tên góc. Năm câu giống nhau là chưa hình dung. Góc nào đọc ra "rối", "tấm mỏng" hay "răng lược" thì đổi dạng ngay ở bước này |
| `vortex` | `arms`: số cánh, bằng đúng số đếm ở BBox. Một họ chia ra vài part (cánh trong, cánh ngoài) thì tổng các part đó phải bằng số đếm |
| Tấm nằm sàn | `foot`: `[rộng, về phía camera, ra sau]` |
| Đặt nhiều hơn 2,5 lần số thấy trong ref | `rhythm`, bắt buộc: thêm ở đâu, giữ nhịp thế nào |
| Cung chém | `"from": [x, y, z]` là hướng từ tâm tới chỗ bắt đầu chém, `"sweep"` là góc quét quanh `axis` (độ, có dấu), lấy từ `python ../vfx-motion/scripts/arc.py fit`. `offset` là tâm cung, `size` là đường kính và bề rộng. Thiếu hai số này trang chỉ vẽ một cung minh họa |
| `band` | `lean` (0 nằm sàn, 90 dựng đứng), `curl` (độ khum), mỗi cái một số hoặc `[nhỏ nhất, lớn nhất]` |
| `strip` ôm quanh trục | `around`, bán kính vòng ôm theo mét |
| Dải, ống nối hai điểm gắn | `to` |
| Vòng, đĩa, cung, ống | `axis` |
| Dải cong | `bend` |
| `form` là `painted` | `into`, ID part chứa nó |
| Part nằm trong `reuse` của bước Part ở mức `component`, `part`, `mesh` | cùng `form`, cùng `mesh`, `size` nhân `scale`, chỉ đổi chỗ đứng và trục. Hai bản của một cung hay nằm trên **hai mặt phẳng khác nhau**: đọc trục của từng bản trên ảnh, đừng chép trục của nguồn. Mức `drawing` thì mỗi chỗ một dạng cũng được, một nét cọ có thể vừa nằm trên vòng vừa là vết trúng đòn |

Part `hero` mà bước Part đã ghi `stages` thì ở đây cũng ghi `stages`: `{"birth", "peak", "fade"}`, mỗi lúc một câu về cỡ và đường bao của **khối**. Lúc đỉnh là quả cầu nhưng lúc sinh là vòm, lúc tan là mảnh thì một mesh không gánh nổi: tách, hoặc đổi dáng bằng ảnh thứ tự, `morph`, flipbook. Đường bao của ref méo, lõm mà chọn `sphere` tròn thì mọi khung đều sai, vẽ mesh riêng.

### 3. Có ảnh nháp thì đo, đừng đoán

```sh
python scripts/turn.py TAM/bui.png --grid 4,8 --out TAM/xoay.png    # sprite: xếp quanh vòng sàn, xoay năm góc
python scripts/turn.py TAM/gio.png --grid 1,2 --form strip          # dải: chỉ được thẳng
```

### 4. Soát

```sh
python scripts/shape.py check INPUT_DIR TAM/3d.json
```

`check` **chặn** khi:

- tấm quay về camera mang sẵn chỗ cong, đuôi lệch, phối cảnh hoặc ôm quanh trục;
- dải bản rộng quấn trục mà vẫn quay theo camera;
- hình chính thiếu `views`;
- xoáy sai số cánh;
- tấm sàn lệch chân đế quá 30%;
- thêm vật mà không giữ nhịp.

Ngoài ra nó chiếu hình lên ảnh ref và **hỏi lại** chỗ đứng lệch, cỡ lệch, vòng để sprite, cả nhóm cùng một độ sâu, quá nhiều khối đặc. Mỗi dòng XEM LẠI phải nhìn lại trên ảnh: sửa, hoặc giữ và nói vì sao trong `note`. Đừng đổi dạng chỉ để hết dòng báo. Sửa xong chạy lại tới khi không còn dòng chặn.

### 5. Ghi vào trang rồi tự xoay

```sh
python scripts/shape.py render INPUT_DIR TAM/3d.json
```

Báo người dùng tải lại trang, rồi tự mở bước **3D** và xem:

- Góc ref: khung lưới nằm trùng nét của ảnh.
- Góc thấp 8°, vừa 16°, cao 45°, mỗi độ cao xoay đủ vòng: không nhóm nào dẹt thành một dải, vòng vẫn ôm trục, vết sàn vẫn nằm sàn.
- Ref có góc khác: xoay tới đúng góc đó và so với ảnh, nhất là trục của vòng, độ nghiêng của dải, độ cao của thứ tưởng là nằm sàn.
- Chọn từng part chính, đọc `turn` cạnh hình đang xoay: hai thứ phải nói cùng một điều.

### 6. Báo lại

Bao nhiêu khối 3D, mesh, mesh quay về camera; part nào phân vân và lựa chọn kia là gì; part nào cần dựng mesh riêng.

## Bẫy hay gặp

- Chỉ nghĩ tới góc ref. Mỗi part phải nói nó trông thế nào ở hông, lưng, từ trên, sát sàn, theo bảng ở [angles.md](../vfx-creator/references/angles.md#ref-chỉ-có-một-góc-dựng-đủ-360-ngay-từ-đầu).
- "3D" không có nghĩa là khối đặc. Trên 30% số part là khối đặc thì gần như chắc chọn nhầm.
- Đừng xin qua lỗi `bake` bằng `note`: người chơi xoay camera là thấy.
- Kiểu quay chọn theo một góc là đoán: ở góc đó kiểu nào cũng ra cùng một hình. Khi `vfx-creator` thử trên mọi góc mà ra kiểu khác thì sửa `form`, `why`, `turn` ở đây, đừng chỉ sửa ở bản dựng.
- Bụi, mây, khí chạy theo vòng gần như luôn là hai part: cuộn dài `band` mang hướng gió, múi tròn `sprite` mang độ xốp.
- Dạng nào làm mất số cánh, số luồng, khoảng trống đếm được trong ref là chọn sai, dù góc nào cũng "đủ dày".
- Chỉ xem 45° và 90° ở độ cao của ref thì lọt lỗi: góc thấp lộ vật nổi bị làm bằng tấm nằm sàn và vật nằm sàn bị dựng đứng, góc cao lộ tấm dựng đứng.
- **Thứ dính sàn thì nằm sát sàn, chấm hết.** Vòng, vũng, vết nứt nhìn thấp dẹt thành một vệt là đúng. Đừng thêm tấm đứng hay ụ sáng để bù.

## Script

| Script | Việc |
|---|---|
| `scripts/shape.py` | `init`, `plan`, `check`, `render`: bản phân tích và bước 3D |
| `scripts/turn.py` | đo và xoay thử một texture: hình nào chịu được việc quay về camera |

Lệnh nào cũng có `--help`.
