# Nhấc nét từ ref

**Loại:** Cách làm.

Đọc khi ref là **ảnh tĩnh** vẽ tay lớn, nét cầu kỳ. **Ref là video thì dùng `warp.py` và `noisefit.py` của `vfx-texture`** ([from-video.md](../../vfx-texture/references/from-video.md)): cắt từng part ở khung nó đứng một mình, bóc lớp đè lên, tìm ô nhiễu. Bước Texture đã làm thì lấy tệp ở đó, không nhấc lại.

Lấy thẳng nét cọ của ref, tách khỏi nền, nắn thẳng, rồi đặt vào không gian 3D. Làm cách này **trước**, đừng đợi vẽ lại hai ba vòng vẫn "na ná" rồi mới chuyển.

Nói rõ trong lời kết texture nào lấy từ ref. Lấy từ game khác, tranh của người khác thì chỉ để học và dựng thử: ghi vào `notes` là **phải vẽ lại trước khi phát hành**.

## Chọn cách theo loại nét

| Nét trên ref | Cách | Kind |
|---|---|---|
| mảnh, tinh thể, gai, rễ, nhũ băng: vật rắn có mép rõ | cắt theo `poly`, dựng đứng | `liftcut` |
| dải sương, vệt lạnh, khói mỏng dài trên 90 px | nắn thẳng theo `path`, tách nền | `liftstrip` |
| vỏ, sàn, vòng chữ, quả cầu | chiếu ngược từ camera ref lên mặt 3D rồi lấy mẫu | tự viết bằng `lift.py`, mục dưới |
| lụa, thân tia, vệt sáng: nét mềm, chảy, dài hơn mọi đoạn thấy được trên ref | vẽ mới, bậc màu đo thẳng trên nét ref | `silkband`, `beambody`, `beamdash`, `beamsilk` |
| hình đổi đường bao mỗi khung trong video | không nhấc từng khung: `noisefit.py` tìm ô nhiễu và mask, hoặc `warp.py` đo bản đồ cháy | [from-video.md](../../vfx-texture/references/from-video.md) |
| lóe tâm trắng | vẽ mới | `softburst` |
| nét gọn, nền đơn giản, dưới 90 px | đồ lại | `refpaint`, `reftile` |

Lụa không nên nhấc: ref luôn có hạt tuyết, mảnh vỡ, chỗ khuất đè lên, nắn thẳng ra thì lộ hết. Cần cái dáng "mảng rộng, một mép sắc, vài sợi lơi" và đúng bậc màu, chứ không cần đúng từng điểm ảnh.

```json
{"id": "c-manh", "kind": "liftcut",   "comp": "TRUNG", "regions": ["manh1","manh2","manh3"], "asp": 3.8, "root": 0, "grid": [3,1], "cell": 768},
{"id": "c-hoi",  "kind": "liftstrip", "comp": "TAN",   "regions": ["khoi1","khoi2"], "asp": 4, "clean": 7, "fade": [0.45,0.45], "side": 0.6, "grid": [1,2], "cell": 1024},
{"id": "c-lua",  "kind": "silkband",  "comp": "GOM",   "region": "lua1", "asp": 8, "seed": 11, "grid": [1,4], "cell": 1536}
```

`regions`, `region` là id trong `tex/style.json`, cách khai ở [match-ref.md](match-ref.md). Nét nhấc ra cũng được đổi sang xám lúc lưu, dải màu đo từ ref nằm trong `tex/ramps.json`. Lần đầu mỗi ảnh ref được phóng bốn lần và lưu cạnh ảnh gốc (`r1_x4.png`), các lần sau dùng lại.

- **`liftcut`**: `root` là phần chân tan mềm (0 cho mảnh bay), `hang:1` cho vật treo, `line` là gờ sáng thay chỗ viền dính nền. Gốc và mũi tự đoán là hai đỉnh xa nhau nhất; sai thì ghi `root`, `tip` bằng px vào vùng.
- **`liftstrip`**: `clean` là cỡ hạt (px ref) cần xóa khỏi nét, `solid` dưới 1 thì nét đục hơn, `gain` nhân độ phủ, `fade`, `side` là chỗ tan ở đầu, đuôi, hai mép.
- **`silkband`**: ít sợi, nhiều mảng. `n` và `hair` 0–2, `broad` 4–8, `soft` 5–9, `crisp` 1.3–2 gần tranh vẽ. Tăng `n`, `hair` là ra tóc.

- **`softburst`**: `core` .05–.06 khi trong lóe còn một vật phải nhìn thấy (tinh thể đầu gậy), .1 trở lên khi chỗ đó trắng hẳn. Muốn lóe rộng thì cho chùm tia dài ra và thêm quầng lam gọn, đừng phóng to cục trắng.

## Đúng tỉ lệ

Ô vuông mà mảnh dài thì chép vào sẽ bẹt. Hai cách: cho ô cao bằng `asp` lần rộng, hoặc giữ ô vuông rồi khai tỉ lệ thật cho runtime: `"frame": {"grid":[3,3], "asp":[0.41, 0.36, …]}`, mỗi ô một số rộng ÷ cao.

## Vỏ, sàn, vòng: chiếu ngược

Nét trên vật cong bị phối cảnh bóp. Dán thẳng ảnh lên mesh là sai ngay khi xoay. Trong `tex/draw.py`:

1. Mỗi điểm ảnh của texture → điểm 3D trên mặt vật (dùng **cùng hàm** với tệp sinh mesh) → px trên ref qua camera đã khớp. `lift.sample(up, 4, x, y)` lấy màu ở đó.
2. Tách nền bằng `lift.unmix(màu, nền)`. Nền là ảnh không có effect; không có thì `lift.lineback` hoặc màu lân cận.
3. Phần camera ref không thấy: ghép từ bản xoay ±130° của phần thấy được, không lật gương, cắt nối bằng `lift.seam` theo khe nứt có sẵn.
4. Chỗ vật khác đè lên thì lấp từ vùng cùng loại bên cạnh, đừng để trống.

Mặt gần như nằm ngang (sàn xa) có rất ít điểm ảnh theo chiều sâu: lấy hình ở phần gần, sinh tiếp ra xa.

## Phim: nhấc cả chuỗi khung từ video

Lựa chọn cuối cho đúng một lớp đã thử hết cách khác. Năm điều kiện, cách làm và `scripts/film.py`: [film-from-video.md](film-from-video.md).

## Lấy mẫu nhiều bộ số rồi chấm

Đừng chỉnh từng số rồi nhìn. Thử cả lưới một lần:

```sh
python scripts/paint.py try tex/paint.json c-lua soft=4/6/8 broad=4/8 --out THU_MUC_NHAP
```

Vẽ mỗi bộ một bản, chấm từng bản cạnh nét ref bằng `style.py match`, ra `match.png` để chọn bằng mắt. Tối đa 16 bộ. Không đụng vào `tex/`.

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| nét ngả tím ở mép | màu nét chạm trắng tuyệt đối rồi nhân với độ phủ thấp | để `top` của `unmix` ở .9–.94, chặn kênh cao nhất dưới .97 |
| viền đen, viền bẩn khi nhìn xa | điểm ảnh trong suốt mang màu đen, mip trộn vào | `lift.bleed`; `paint.save` đã tự loang màu |
| nét nhấc sáng bệch hơn ref | tách nền ở không gian màn hình | `unmix(linear=True)`, mặc định |
| đốm trắng dính trong dải sương | hạt tuyết đè lên nét | `clean` 3–7 |
| nhìn ngang ra mặt người | nửa sau là gương của nửa trước | hai bản xoay ±130°, dịch cao khác nhau |
| một mảng lạ mà không biết của lớp nào | nhiều lớp chồng | `page.py shot --solo LỚP`, rồi vẽ riêng từng hạt; kiểm texture sau cùng, thường lỗi ở lưới |
