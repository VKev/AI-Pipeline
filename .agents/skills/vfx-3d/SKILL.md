---
name: vfx-3d
description: Dựng lại một VFX trong không gian 3D từ bước BBox, Part và Motion. Tính camera, điểm gắn, vector lực và mô phỏng đường bay bằng mét, rồi chọn cho từng part một kiểu hình học (quad billboard quay về camera, quad khóa một trục, mesh phẳng không quay về camera, Crossed Planes, mesh 3D kéo dài như nón, trụ, vòm, dải, hoặc khối đặc) kèm UV (u, v chạy theo đâu, lặp hay kẹp, trượt về phía nào), sao cho góc nào nhìn vào cũng tự nhiên. Dùng khi hỏi chỗ nào cần billboard, mesh, cone, cylinder, crossed planes, model 3D, trải UV thế nào; khi cần đường bay 3D, vị trí theo mét, camera của ref; khi effect bị phẳng, lộ tấm, hở miệng ống, mất hình lúc xoay camera; hoặc là bước của quy trình VFX sau vfx-motion, trước vfx-post. Chỉ phân tích và mô phỏng, không dựng effect. Lực trên ảnh 2D là việc của vfx-motion, hình vẽ trong ô là vfx-texture.
compatibility: Python 3.10+ và Pillow. turn.py cần thêm numpy. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX 3D

Trả lời ba câu, theo đúng thứ tự: **mọi thứ đứng ở đâu và bay thế nào trong không gian? Mỗi part tồn tại bằng hình học gì? UV của nó chạy ra sao?** Câu nào cũng phải đúng khi camera đi vòng, không chỉ ở góc ref.

| | |
|---|---|
| Đọc | bước BBox, Part, Motion của `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Thiếu bước nào thì chạy skill của bước đó trước |
| Ghi | bước 3D của chính trang đó. Không tạo HTML nào khác |
| Tệp làm việc | `TAM/3d.json`, trong thư mục tạm, ngoài `.output` |
| Cổng | `python ../vfx-pipeline-visualization/scripts/gate.py d3 INPUT_DIR --save`. Bước sau chỉ ghi được khi cổng này QUA ([gates.md](../vfx-pipeline-visualization/references/gates.md)) |
| Bước kế | `vfx-post` |

Đường dẫn script tính từ thư mục skill này.

**Số part là việc của `vfx-parts`, không phải ở đây.** Bốn mươi tia lửa mà bước Part ghi là một part thì ở đây là **một** dòng: một quad vẽ sẵn cả chùm, một mesh có vân trượt, hoặc một emitter. Mục `carrier`, `copies` của part nói là cái nào. Thấy sai thì quay lại sửa bước Part, đừng tự tách.

## Bảy kiểu

Hỏi: *camera đi vòng thì cái gì đứng yên?*

| `face` | Kiểu | Chọn khi | Dạng (`form`) | UV thường là | Góc nó hỏng |
|---|---|---|---|---|---|
| `cam` | **Quad billboard quay hẳn về camera** | hình tròn đều hoặc cụm không có hướng: quầng, lóe, múi khói, vỏ nổ rách | `sprite` `card` `bulge` | một ô phủ trọn, clamp | không góc nào, nhưng to và đứng một mình thì lộ ra là một tấm |
| `axis` | **Quad khóa một trục**, bề ngang quay về mắt | có hướng thật: tia lửa, gai, lưỡi lửa, beam mảnh, đuôi | `streak` `spike` `upright` `plume` `strip` `trail` | v dọc trục từ gốc tới ngọn; dải thì u dọc đường | nhìn dọc trục co thành chấm |
| `flat` | **Mesh phẳng, không quay về camera** | nằm trong một mặt thật: vết sàn, vòng phép, sóng, vết chém | `ring` `disc` `ground` `arc` | tỏa tròn: u quanh tâm, v từ trong ra | nhìn đúng mép còn một vạch |
| `cross` | **Crossed Planes**, đứng yên | dài, có đường bao, nhìn được quanh trục: gai lửa, lửa đầu nòng | `cross` `flower` | mỗi tấm một ô, gốc v = 0 | `cross` nhìn dọc trục lộ chữ X; `flower` có tấm trước nên không |
| `stretch` | **Mesh 3D kéo theo trục, vỏ, dải uốn** | ôm quanh trục hoặc vật, thấy mặt trong hay nửa sau: nón lửa, trụ, khiên, lốc | `tube` `cone` `wall` `dome` `shell` `helix` `band` `vortex` | quấn: u quanh trục (repeat, số nguyên), v dọc trục | miệng hở lộ vành cắt cụt |
| `solid` | **Khối đặc** | che được thứ phía sau, có mặt sáng mặt tối: đá, băng | `solid` `prop` | trải riêng | |
| `none` | Không có hình riêng | vẽ chung vào part khác, hoặc là ánh sáng | `painted` `screen` | | |

Tra tiếp: từng kỹ thuật, cách đỡ góc hỏng, mẫu ghép cho beam, nổ, chém, khiên, lốc, và tên trong Unity, Niagara, Bevy ở [references/geometry.md](references/geometry.md). UV ở [references/uv.md](references/uv.md).

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** (Kind) ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm, hoặc đếm trên thư viện của một game. Trong file chung thì ghi *(KN: nguồn)* | chỉ là gợi ý chỗ phải nhìn; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. **Effect đã dựng sẵn trong dự án là bản cũ, có thể sai:** phân tích từ chính ảnh ref của effect đang làm, không chép part, dạng, lực hay số từ trang của effect khác, không lấy nó làm bằng chứng cho `why`. Lõi bọc điện, vỏ nổ rách, sét rẽ: [experience/electric.md](references/experience/electric.md). Nước, bọt: [experience/water.md](references/experience/water.md).

## Quy trình

Chép danh sách này ra và đánh dấu dần:

- [ ] 1. Có nháp `3d.json`, mới hoặc lấy lại từ trang
- [ ] 2. `space` đã soát: camera, điểm gắn, vector, vật cứng, emitter. Không còn chữ CHƯA SOÁT
- [ ] 3. Mỗi part có kiểu, `why`, `turn`; tấm quay về mắt có `bake`; part `hero` có đủ sáu câu `views`
- [ ] 4. Mỗi part có `uv`, chiều trượt khớp bước Motion
- [ ] 5. Góc nào mỏng cũng đã có `fill` hoặc `thin`
- [ ] 6. `check` không còn dòng chặn, mỗi dòng XEM LẠI đã nhìn lại trên ảnh
- [ ] 7. Đã ghi vào trang, tự xoay và bật Lưới UV
- [ ] 8. Đã báo lại

### 1. Nháp

```sh
python scripts/shape.py init INPUT_DIR TAM/3d.json            # nháp mới
python scripts/shape.py init INPUT_DIR TAM/3d.json --fresh    # bỏ mô phỏng đang có trong trang, nháp lại từ bước Motion
python scripts/shape.py plan INPUT_DIR TAM/3d.json            # sửa tiếp bản đang có trong trang
```

`init` làm sẵn phần máy móc: điểm trên ảnh thành điểm gắn ở một độ sâu tạm, mũi tên thành vector, số ảnh thành giây, part bay thành emitter, part đứng yên thành mesh có đường đổi cỡ, chữ của bước Part thành dạng và UV nháp. Nháp chưa có lý do nên chưa ghi vào trang được.

### 2. Dựng không gian và mô phỏng chuyển động

Sửa mục `space` trước khi đụng tới dạng: chỗ đứng sai thì dạng nào cũng sai. Khóa của từng mục: [references/space.md](references/space.md). Lực nào ra curve nào: [references/physics.md](references/physics.md).

1. **Camera.** Giải từ sàn và một vật biết cỡ (người 1,75 m). Ref có nhiều góc thì đọc [several-views.md](references/several-views.md), chạy `scripts/views.py`.
2. **Điểm gắn.** Nháp để mọi điểm cùng một độ sâu. Đặt lại từng điểm: dính sàn thì chiếu xuống sàn, dính người thì lấy độ sâu của người, nằm trên đường đi của lực thì đặt đúng lên đường đó. Đích của một cú đánh nằm ở **mặt** vật cứng, không ở tâm.
3. **Vector.** Bước Motion cho hướng trên ảnh, ở đây thêm độ sâu: lực đi ngang màn hình, chĩa vào mắt hay ra xa? Bằng chứng là phối cảnh: to dần, dẹt dần, bị che. `check` chiếu vector xuống ảnh, lệch quá 25° so với mũi tên 2D là sai.
4. **Vật cứng.** Sàn, tường, người thành mặt phẳng, hộp, trụ, cầu. Lực chạm vào thì khai cái gì dội ra.
5. **Emitter.** Mỗi part mà bước Motion ghi `fly` có một emitter, bay theo vector của nó, phủ nón hoặc cầu chứ không nằm trên một tờ giấy. `like` là ID các hộp nó phải trùng.
6. **Part không bay** (`grow`, `turn`, `scroll`, `sweep`, `erode`, `still`): không cần emitter. Script lấy đường đổi cỡ, dời chỗ, xoay, độ đặc từ hộp của nó và chạy lại trên trang.

Chém: tìm cung bằng `scripts/arc.py`, xem [weapon-swing.md](references/weapon-swing.md). Lốc, vòi nước: [whirl.md](references/whirl.md). Nét nhỏ: [small-strokes.md](references/small-strokes.md). Ném trúng đích, đi qua điểm cho trước: [curves.md](references/curves.md). Ref vẽ sai không gian: [judge-picture.md](references/judge-picture.md).

### 3. Chọn kiểu cho từng part

Mở ảnh ref ở cỡ gốc. **Ref có góc khác thì mở luôn các góc đó**: ảnh thật thay cho tưởng tượng. Đọc [references/choose-form.md](references/choose-form.md) rồi làm theo thứ tự:

1. **Xoay thử**: hình nào chịu được việc quay về camera, hình nào không. Có ảnh nháp thì đo bằng `turn.py`, đừng đoán.
2. **Bảy kiểu** ở trên, dừng ở kiểu đầu tiên đúng khi đi từ khối đặc xuống quad billboard.
3. Thấy "tròn quanh lõi" thì đọc **Bốn bậc của tròn**. Một góc ref không chứng minh được cầu thật.
4. Tra **Chỗ hay chọn nhầm** trước khi chốt.
5. Dạng là mesh thì đọc [references/meshes.md](references/meshes.md) để chọn mesh cụ thể.

```json
{"id": "PT12", "form": "ring", "anchor": "MUZ", "offset": [0, 0, 0], "axis": [0.77, 0.12, -0.63],
 "size": [2.1, 0.3], "place": "fixed", "count": 1, "mesh": "flat-ring",
 "uv": {"map": "polar", "u": "0 ở phía phải trục, chạy một vòng", "v": "0 mép trong, 1 mép ngoài", "wrap": ["repeat", "clamp"], "tile": [4, 1],
        "scroll": {"axis": "v", "way": 1, "once": true}},
 "why": "Vòng ôm quanh trục bắn, elip trong ảnh dẹt đúng theo góc của tia.",
 "turn": "Nhìn ngang tia thì vòng dẹt lại thành một vạch, đúng như vòng thật.", "fill": ["PT09", "PT14"], "confidence": "high"}
```

**Mọi part:**

- `why`: bằng chứng trên ảnh, không lặp lại tên dạng.
- `turn`: xoay camera 90° và nhìn từ trên thì thấy gì. Không viết được câu này là chưa chọn xong.
- `size` theo mét, nghĩa của hai số ở cột `size` trong `assets/forms.json`. `place: "particles"` khi chỗ đứng lấy theo từng hạt của mô phỏng.

**Theo trường hợp:**

| Trường hợp | Ghi thêm |
|---|---|
| Kiểu `cam`, `axis` | `bake`, **bắt buộc**. Những gì vẽ sẵn trong ô: `round`, `axis` thì xoay được; `bend`, `tail`, `view`, `wrap`, `contact` thì xoay là sai, phải đổi dạng hoặc tách hình |
| Part `hero` | `views`, **bắt buộc**, sáu câu: `{"0", "45", "90", "180", "top", "low"}`. `low` là mắt sát sàn. Viết hình mắt thấy ở góc đó: đếm được mấy cánh, chỗ nào dày, cái gì che cái gì. Các câu giống nhau là chưa hình dung. Góc nào đọc ra "tấm mỏng" hay "răng lược" thì đổi dạng ngay |
| Part `hero` có `stages` ở bước Part | `stages`: `{"birth", "peak", "fade"}`, mỗi lúc một câu về cỡ và đường bao của **khối**. Lúc đỉnh là cầu mà lúc tan là mảnh thì một mesh không gánh nổi: tách, hoặc đổi dáng |
| `dome` | `proof`, **bắt buộc**: `{"khóa": "ảnh nào, thấy gì"}`, từ hai khóa trong `closed`, `far`, `flow`, `inside`, hoặc một mình `angle`. Không đủ thì đổi sang `card`, `bulge` |
| `card` | `count` 2–3, cùng tâm |
| Lớp phải vẽ trước hoặc sau lớp khác cùng chỗ | `bias`: mét kéo về phía mắt đang nhìn, thường 0,05–0,3; âm là lùi lại. **Không** dùng `offset` |
| Part thật sự không nằm ở điểm gắn hay trên trục của lực | `offset` và `aside`: ảnh nào cho thấy, độ sâu lấy từ đâu |
| `vortex` | `arms`: bằng đúng số đếm ở BBox. Một họ chia ra vài part thì cộng lại phải bằng |
| Xoáy vẽ sẵn trên một tấm (`carrier` là `sheet`, `card`) | giữ dạng tấm, ghi `arms` để giữ số cánh |
| `ground` | `foot`: `[rộng, về phía camera, ra sau]`. `check` tính sẵn số |
| `arc` | `from` là hướng từ tâm tới chỗ bắt đầu chém, `sweep` là góc quét quanh `axis` (độ, có dấu), lấy từ `scripts/arc.py fit` |
| `band` | `lean` (0 nằm sàn, 90 dựng đứng), `curl` (độ khum) |
| `strip` ôm quanh trục | `around`, bán kính vòng ôm theo mét |
| Nối hai điểm gắn | `to` |
| `ring` `disc` `arc` `tube` `cone` `cross` `flower` | `axis`, trừ khi đã có `to` |
| Đặt nhiều hơn 2,5 lần số thấy trong ref, hoặc ít hơn nửa số mảng văng | `rhythm`: thêm hay bớt ở đâu, giữ nhịp thế nào |
| `painted` | `into`, ID part chứa nó |
| Part nằm trong `reuse` ở mức `component`, `part`, `mesh` | cùng `form`, cùng `mesh`, `size` nhân `scale`. Hai bản của một cung hay nằm trên **hai mặt phẳng khác nhau**: đọc trục của từng bản trên ảnh |
| Số đo của bước Motion sai | `against`: vì sao |

### 4. UV

Đọc [references/uv.md](references/uv.md). Ba điều quyết định:

- **Cái gì chạy thì chọn kiểu trải theo nó.** Lan ra: `polar`, trượt v. Chạy quanh: `polar`, trượt u. Xoáy vào: `spiral`. Dọc tia: `along`. Leo quanh thân: `wrap`.
- **Bước Motion ghi `scroll` hoặc `sweep`** thì đó là chuyển động duy nhất của part: mesh đứng yên, chỉ vân trượt. `uv.scroll` là bắt buộc.
- **Chiều khép vòng** thì `repeat` và số lần lặp nguyên. **Trượt một lượt** thì `clamp`. **Đầu hở** thì ghi `ends`.

### 5. Đi vòng quanh 60 góc

`check` tính mỗi part còn thấy bao nhiêu ở 12 hướng × 5 độ cao mắt, từ sát sàn tới từ trên. Part mỏng đi ở góc nào thì phải trả lời, theo thứ tự nên thử:

1. `fill`: ID các part vẫn đầy ở đúng góc đó. Script kiểm lại.
2. Đổi kiểu: `cross` thành `flower`, `ring` thêm vành `wall`, `strip` thành `band`, thêm `disc` ở đầu tia.
3. `thin`: vật thật cũng mỏng, từ năm chữ trở lên. **Thứ dính sàn nhìn sát đất dẹt thành một vệt là đúng**, đừng thêm tấm đứng để bù.

Cả component mà thủng ở một góc thì bị chặn, dù từng part đều đã giải thích.

### 6. Soát

```sh
python scripts/shape.py check INPUT_DIR TAM/3d.json
```

Nó chạy mô phỏng, in OK hoặc BAD cho từng component, vector, vật cứng, rồi **chặn** khi: dạng, `uv`, `bake`, `views`, `proof` thiếu hoặc sai luật; xoáy sai số cánh; tấm sàn lệch chân đế quá 30%; part đứng lệch trục, bị đẩy theo hướng nhìn của ref, điểm gắn lùi dọc tia ảnh, hạt tóe ra từ chỗ không có gì; part hoặc component mất hình mà không ai đỡ. Ngoài ra nó chiếu hình lên ảnh ref và **hỏi lại** chỗ đứng lệch, cỡ lệch, vòng để sprite, cả nhóm cùng một độ sâu, quá nhiều khối đặc.

Mỗi dòng XEM LẠI phải nhìn lại trên ảnh: sửa, hoặc giữ và nói vì sao trong `note`. Đừng đổi dạng chỉ để hết dòng báo.

### 7. Ghi vào trang rồi tự xoay

```sh
python scripts/shape.py render INPUT_DIR TAM/3d.json
python ../vfx-pipeline-visualization/scripts/pipeline.py shot INPUT_DIR TAM/p.png --step mesh --part PT12
```

Mở bước **3D** của trang và xem:

- Góc ref: khung lưới nằm trùng nét của ảnh, hạt bay trùng hướng, đúng lúc.
- Xoay đủ vòng ở ba độ cao: không nhóm nào dẹt thành một dải, vòng vẫn ôm trục, vết sàn vẫn nằm sàn.
- Chọn từng part chính: đọc `turn` cạnh hình đang xoay, hai thứ phải nói cùng một điều. Bản đồ góc nhìn viền đỏ ở đâu thì xoay tới đúng đó.
- Bật **Lưới UV**: ô vuông có vuông không, đỏ có tăng về phía ngọn không, chạy đúng chiều vân trong ref không.

### 8. Báo lại

Mỗi kiểu bao nhiêu part; part nào phân vân và lựa chọn kia là gì; góc nào mỏng và ai đỡ; part nào cần dựng mesh riêng; chỗ nào độ sâu chỉ là phỏng đoán.

## Bẫy hay gặp

- **Góc ref trùng khít nên tin là đúng chỗ.** Tấm bị đẩy 30 cm theo hướng nhìn của ref vẫn trùng khít, xoay ra thì nằm cạnh tia chứ không trên tia. Bật bản nhìn từ trên và góc 90°: tâm mọi quầng, vòng, lóe phải nằm trên trục. `check` và cổng `d3` chặn ba kiểu lệch này ([Chỗ đứng](references/choose-form.md#chỗ-đứng)).
- **Góc ref trùng khít nên tin là đúng dạng.** Vỏ cầu, vòm nông, tấm phẳng ra cùng một hình ở góc đó. Phải xoay 60°, 120°, 180° quanh chính part đó, lại gần rồi nhìn.
- "3D" không có nghĩa là khối đặc. Trên 30% số part là khối đặc thì gần như chắc chọn nhầm.
- Cả component toàn quad billboard thì đi vòng quanh vẫn đúng một bức tranh. Cần ít nhất một thứ đứng yên trong không gian: vòng, vết sàn, nón, dải, mảnh văng.
- Ngược lại, mọi thứ đều là mesh thì khói lửa ra nhựa. Thứ có thể tích mà không có mặt thì để quay về mắt.
- Dựng mười emitter cho mười tia vẽ sẵn trên một tấm. Đọc `carrier` của bước Part.
- Đừng xin qua lỗi `bake` bằng `note`: người chơi xoay camera là thấy.
- Bụi, mây, khí chạy theo vòng gần như luôn là hai part: cuộn dài `band` mang hướng gió, múi tròn `sprite` mang độ xốp.
- Dạng nào làm mất số cánh, số luồng, khoảng trống đếm được trong ref là chọn sai, dù góc nào cũng "đủ dày".
- Khi `vfx-creator` thử trên mọi góc mà ra kiểu khác thì sửa ở đây, đừng chỉ sửa ở bản dựng.

## Script

Chạy script kèm `INPUT_DIR`: chữ nó in ra và ảnh nó xuất tự vào hồ sơ của bước này trên trang ([cách giữ](../vfx-pipeline-visualization/SKILL.md#hồ-sơ-của-từng-bước)). Lệnh nào trong bảng cũng có `--help`.

| Script | Việc |
|---|---|
| `scripts/shape.py` | `init`, `plan`, `check`, `render`: không gian, mô phỏng, dạng, UV, 60 góc. `space` xuất riêng mô phỏng |
| `scripts/views.py` | camera từ nhiều góc ref, trải mặt sàn, dò độ sâu |
| `scripts/arc.py` | cung chém: tìm mặt phẳng, tâm, bán kính; cắt mesh |
| `scripts/curve.py` | đường qua điểm cho trước, ném trúng đích, curve thành số |
| `scripts/turn.py` | đo và xoay thử một texture: hình nào chịu được việc quay về camera |

`room`, `seat` (chỗ đứng), `uvmap`, `around`, `space`, `forces`, `solids`, `vectors`, `cyclone`, `small`, `pin` là mô-đun do `shape.py` gọi, không chạy riêng.
