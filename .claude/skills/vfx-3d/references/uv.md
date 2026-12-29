# UV của từng part

**Loại:** Kiến thức (quy ước, luật nối vòng). Các mẫu JSON và cách trải UV tròn là Cách làm.

Đọc khi ghi mục `uv` trong `3d.json`, khi vân chạy ngược chiều, khi thấy đường nối, khi miệng ống lộ vết cắt.

Mục: [ghi thế nào](#ghi-thế-nào) · [tám kiểu trải](#tám-kiểu-trải) · [u, v của từng dạng](#u-v-của-từng-dạng) · [lặp hay kẹp](#lặp-hay-kẹp) · [vân trượt](#vân-trượt) · [đầu hở và mặt nạ](#đầu-hở-và-mặt-nạ) · [trải UV tròn](#trải-uv-tròn) · [lỗi hay gặp](#lỗi-hay-gặp)

Quy ước chung: v = 0 ở **dưới**, 1 ở trên, như Unity và OBJ. Unreal đặt v = 0 ở trên, khi mang sang phải lật v.

## Ghi thế nào

```json
"uv": {"map": "polar",
       "u": "0 ở phía phải trục, chạy một vòng ngược kim đồng hồ",
       "v": "0 ở mép trong, 1 ở mép ngoài",
       "wrap": ["repeat", "clamp"], "tile": [3, 1],
       "scroll": {"axis": "v", "way": 1, "once": true},
       "uv2": "0–1 phủ trọn vành, làm mặt nạ mờ hai mép"}
```

| Mục | Nghĩa |
|---|---|
| `map` | một trong tám kiểu dưới, và phải là kiểu dạng đó cho phép |
| `u`, `v` | 0 ở đâu, 1 ở đâu **trên vật thật**, không phải "trái sang phải" |
| `wrap` | của u rồi của v: `repeat`, `clamp`, `mirror` |
| `tile` | lặp mấy lần theo u, theo v |
| `scroll` | vân trượt. `axis` là `u` hoặc `v`; `way` là phía vân **chạy tới**: 1 về phía 1, −1 về phía 0; rồi `speed` (ô mỗi giây) hoặc `once: true` |
| `ends` | bắt buộc với dạng có đầu hở: làm sao không thấy vết cắt |
| `uv2` | bộ UV thứ hai, không trượt, dùng làm mặt nạ |
| `warp` | nhiễu bẻ UV, hoặc mặt nạ quét thay cho trượt |

Trên trang, mở bước **3D**, chọn part, bật **Lưới UV**: đỏ tăng theo u, xanh lá tăng theo v, ô vuông chạy đúng chiều `scroll`. Chiều đó phải trùng chiều vân chạy trong ref.

## Tám kiểu trải

| `map` | Trải thế nào | Ô vẽ gì |
|---|---|---|
| `card` | một ô phủ trọn tấm | cả hình, chừa biên trong suốt |
| `grid` | lưới ô, mỗi hạt lấy một ô | 4–16 biến thể, hoặc khung hình theo tuổi |
| `along` | u dọc đường, v ngang bản | dải **vẽ thẳng**, gốc bên trái, ngọn bên phải |
| `polar` | u quanh tâm, v từ trong ra | dải thẳng nối vòng hai đầu trái phải |
| `spiral` | như `polar`, u cộng thêm theo bán kính | như `polar`; vạch thẳng tự thành xoáy |
| `wrap` | u quanh thân, v dọc trục | dải nối vòng, đứng thẳng |
| `planar` | tọa độ sàn hoặc thế giới | vân lát kín cả hai chiều |
| `atlas` | mỗi mặt một chỗ | vẽ theo mesh |

Chọn theo **cái gì phải chạy**: chạy vòng quanh hoặc lan ra thì `polar`, xoáy vào thì `spiral`, chạy dọc thì `along`, leo quanh thân thì `wrap`. Không gì chạy thì `card`.

## u, v của từng dạng

| Dạng | `map` hay dùng | u | v |
|---|---|---|---|
| `sprite` `card` `bulge` | `card` | trái sang phải trên màn hình | dưới lên trên |
| `streak` | `card` | ngang tấm | đuôi 0, đầu bay 1 |
| `spike` `upright` `plume` | `card` | ngang tấm | gốc 0, ngọn 1 |
| `strip` `trail` | `along` | gốc 0, ngọn 1; với `trail` thì đuôi 0, vật bay 1 | ngang bản |
| `ring` `ground` `disc` | `polar` | quanh tâm | trong 0, ngoài 1 |
| `ground` `disc` có hoa văn không đối xứng | `card` | ngang | dọc |
| `arc` | `along` | chỗ bắt đầu chém 0, lưỡi kiếm 1 | mép trong 0, mép ngoài 1 |
| `tube` `cone` | `wrap` | quanh trục | gốc 0, miệng kia 1 |
| `wall` `dome` `shell` | `wrap` | quanh trục đứng | chân 0, đỉnh 1 |
| `helix` | `along` | dọc dải, từ gốc trục tới ngọn | ngang bản |
| `band` | `along` | đuôi 0, đầu 1 | ngang bản |
| `vortex` | `along` | vành ngoài 0, tâm 1 | ngang cánh |
| `cross` | `card` | ngang tấm | dọc trục, gốc 0 |
| `flower` | `card` | tấm bên: ngang. Tấm trước: hình riêng, ô riêng | tấm bên: gốc 0 |
| `solid` `prop` | `atlas` | theo mặt | theo mặt |

## Lặp hay kẹp

- u đi trọn vòng (`polar`, `spiral`, `wrap`) thì **`repeat` và `tile` nguyên**. `clamp` ra một đường nối, `tile` 2,5 thì gãy vân ở đúng chỗ nối. Ô phải nối được hai mép trái phải.
- Vân trượt mãi thì chiều đó `repeat`. `clamp` sẽ kéo điểm cuối thành sọc.
- Vân trượt một lượt rồi thôi thì chiều đó `clamp`, ô chừa biên trong suốt hai đầu. `repeat` thì đuôi hiện lại ở đầu kia.
- Tỉ lệ: chu vi vành chia bề dày vành ra số ô vuông. Vòng 2 m dày 0,3 m dài 6,3 m: khoảng 21 ô vuông. Ô dài gấp 4 lần cao thì `tile` u là 5. Bỏ qua bước này là vân bị kéo giãn.

## Vân trượt

Trong shader: `uv = uv0 * tile − way · speed · t` trên đúng một trục. Trừ, vì vân chạy tới phía 1 khi điểm lấy mẫu lùi về 0.

- **Một lượt** (`once`): độ dời đi từ −1 tới 1 theo tuổi hạt. Ở −1 và 1 ô nằm hẳn ngoài mesh, nên vệt chém tự hiện ra, quét qua, rồi đi hết mà không cần đổi độ đặc. Đây là cách làm của [mesh cong trải thẳng](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987).
- **Mãi mãi** (`speed`): beam, khiên, thác. Hai lớp trượt lệch tốc, nhân với nhau, thì mắt không thấy chỗ lặp. Tốc độ hai lớp không là bội số của nhau.
- **Số của `speed` thì đo, đừng đoán**: `python ../vfx-parts/scripts/one.py scroll INPUT_DIR X1,Y1 X2,Y2 --from 24 --to 96 --out TAM/k.png`, hai điểm là hai đầu thân tia trên ảnh. Nó in chiều chạy, chu kỳ lặp (`speed` = fps / chu kỳ) và độ dài ô. Mở ảnh xuất ra: sọc chéo đều là vân trượt, sọc dọc là đứng yên. Độ khớp dưới 0,5 thì nhìn ảnh rồi mới tin.
- **Ngược chiều nhau**: một lớp vân, một lớp nhiễu đi ngược cho ra lửa cuộn mà không thấy trôi.
- **Mỗi hạt một chỗ bắt đầu**: cộng số ngẫu nhiên của hạt vào u. Hai dải chéo dùng chung ô mà cùng u thì nhìn như soi gương.
- **Nhanh dần ở một đầu**: `v' = pow(v, k)`. k dưới 1 làm vân giãn dài về phía ngọn, hợp với thác, tia hút.

Bước Motion nói `scroll` hoặc `sweep` thì `scroll` ở đây là bắt buộc, vì đó là chuyển động duy nhất của part ấy: mesh đứng yên.

## Đầu hở và mặt nạ

Dạng có đầu hở: `strip`, `trail`, `tube`, `cone`, `band`, `arc`, `helix`, `wall`, `vortex`. Ghi `ends` là một trong bốn cách:

1. Ô chừa biên trong suốt. Chỉ dùng được khi chiều đó không `repeat`.
2. **Vertex color** alpha 0 ở hai vòng đỉnh đầu, 1 ở giữa. Rẻ, và vân trượt qua tự mờ.
3. `uv2` 0–1 không trượt, nhân với một mặt nạ `smoothstep` hai đầu.
4. Đậy bằng part khác: `disc`, `sprite` ở miệng. Ghi ID.

Vân `repeat` theo chiều dọc thì cách 1 không dùng được, phải 2 hoặc 3.

## Trải UV tròn

Dựng `ring` có UV thẳng trong phần mềm 3D, khỏi phải nắn tay từng đỉnh:

1. Dựng ống không nắp, 48–64 đoạn quanh trục, 3–5 đoạn dọc. UV của ống vốn đã là một hình chữ nhật thẳng.
2. Thu nhỏ vòng đỉnh trên lại bằng bán kính trong.
3. Hạ mọi đỉnh về một mặt phẳng. UV không đổi, nên u vẫn quanh vòng, v vẫn từ mép này sang mép kia.
4. Đưa UV về đúng 0–1. Muốn `spiral` thì kéo xiên cả khối UV theo u trước khi đưa về 0–1.

Tính trong shader thay vì trong mesh cũng được: `u = atan2(y, x) / 2π`, `v = (r − r_trong) / (r_ngoài − r_trong)`. Nhớ lấy đạo hàm trước khi `atan2` nhảy từ 1 về 0, không thì hiện một đường mờ một điểm ảnh ở chỗ nối.

## Lỗi hay gặp

| Thấy | Vì sao | Sửa |
|---|---|---|
| một đường thẳng cắt ngang vòng | `clamp` ở chiều đi trọn vòng, hoặc ô không nối mép | `repeat`, sửa ô |
| vân gãy ở một chỗ quanh vòng | `tile` lẻ | số nguyên |
| vân kéo thành sọc dài | trượt mãi trên `clamp` | `repeat`, hoặc `once` |
| đầu vệt chém lóe lại ở gốc | trượt một lượt trên `repeat` | `clamp` và chừa biên |
| vân chạy ngược | `way` ngược, hoặc mesh có v ngược chiều (`cylinder-taper`, `torus` trong kho) | bật Lưới UV, đổi `way` |
| vân dày đặc ở đỉnh vòm, giãn ở chân | cực của quả cầu | mờ đỉnh, hoặc `polar` nhìn từ trên |
| vân gãy chéo ở chỗ dải thon | hai tam giác nội suy riêng | mesh đều bản, để ô vẽ thon |
| vành cắt cụt ở miệng ống | thiếu `ends` | vertex color hoặc `uv2` |
| hai tấm chéo như soi gương | cùng `u`, cùng ô | lệch u, hoặc ô khác |
