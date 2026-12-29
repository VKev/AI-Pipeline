# Đưa sang engine (chỉ khi được yêu cầu)

**Loại:** Cách làm.

Đích mặc định của skill là trang web: shader GLSL và cách đặt hình trong `assets/web/runtime.js` là bản chạy thật. Chỉ đọc file này khi người dùng nói rõ là cần mang effect vào Unity hoặc Niagara. Không tự thêm mục engine vào trang, vào báo cáo hay vào lời kết.

## Loại nào thành renderer nào

| Loại | `mesh` · `orient` | Unity | Niagara | Giá phải trả |
|---|---|---|---|---|
| sprite | `quad` · `billboard` | Particle System, Billboard | Sprite Renderer | rẻ nhất; tốn ở diện tích phủ màn hình |
| sprite theo hướng bay | `quad` · `velocity` | Stretched Billboard | Sprite, Alignment Velocity | như trên |
| mảnh nằm yên trong một mặt | `quad` · `velocity` + `points[].nrm` | Particle System, Mesh = Quad, Render Alignment World, 3D Start Rotation | Mesh Renderer | như trên |
| sprite có chân | `quad` · `radial` + `pivot` | Stretched Billboard, dời Pivot về chân | Sprite, Custom Alignment | như trên |
| dải 3D | `path` | mesh dải sinh bằng script, hoặc Line Renderer Alignment View | Ribbon Renderer | mỗi Line Renderer là một lần vẽ; nhiều dải thì gộp một mesh |
| vệt đuôi | `ribbon` | Trails, Trail Renderer | Ribbon theo Particle ID | rẻ |
| tấm theo trục | `quad` · `face` | Render Mode Mesh, Alignment Local | Mesh Renderer | rẻ; mờ dần khi nhìn sát cạnh |
| nằm sàn | `plane`, `flat-ring*` · `ground` | Render Mode Mesh; sàn gồ ghề thì Decal Projector | Mesh Renderer, Decal | decal cần bật tính năng decal của pipeline |
| mesh vỏ | `tube`, `dome`, `wall-ring-*` · `fixed` | Render Mode Mesh, chọn Cull | Mesh Renderer | vẽ cả mặt trong lẫn mặt ngoài |
| mesh riêng | id file trong `mesh/` · `fixed` | Render Mode Mesh hoặc MeshRenderer | Mesh Renderer, Static Mesh | như mesh vỏ |
| khối đặc | `rock`, `ice` · `random` | Render Mode Mesh, material ghi depth | Mesh Renderer | số đỉnh nhân số mảnh |

```sh
python scripts/game.py effect.json          # từng lớp thành renderer nào, đông nhất bao nhiêu tấm, tam giác, lần vẽ
python scripts/game.py effect.json --md     # bảng để bàn giao
python scripts/page.py ramp effect.json V06 ramp.png  # dải màu một lớp cho VfxRamp.shader
```

Lệnh in luôn danh sách "Phải làm khác trang HTML". Bốn việc gần như lần nào cũng gặp:

1. **Khoảng cách thay đổi.** Trang dựng ở một khoảng cách cố định, trong game người bắn và mục tiêu di chuyển. Lớp nằm giữa hai người thì lưu điểm theo *phần của trục* (0 ở nòng, 1 ở điểm trúng) và *mét quanh trục*. Kéo dài thì bán kính, cỡ nét vẽ và tốc độ cuộn vân giữ nguyên, số lần lặp vân tăng theo mét.
2. **Bám vào đâu.** Mỗi component ghi rõ một trong bốn: bám nòng, bám điểm trúng (đi theo thân), nằm giữa hai điểm, hoặc ở lại thế giới. Lóe và tụ lực thì bám. Spark, khói, đá sinh ra rồi thì ở lại thế giới.
3. **Đường ghi sẵn.** `track` là quỹ đạo tính trước. Vào game thì đổi về vận tốc đầu, hãm và trọng lực, hoặc cho script đặt vị trí.
4. **Dải nhiều.** Trên 6 dải cùng lúc thì một script dựng tất cả vào một mesh, đẩy tuổi, đầu, đuôi qua UV hoặc màu đỉnh.

Bớt cho máy yếu theo thứ tự ít ai nhận ra trước: hạt bụi và spark xa, sợi mảnh đi kèm dải lớn, vòng thứ hai trở đi, khói đệm. Giữ tới cùng: lóe lúc bắn, thân beam và lõi, lóe trúng đòn, vết để lại. Số trong bảng là đếm từ thông số, chưa phải đo trên máy: chưa chạy thử trong engine thì nói rõ như vậy.

Cách làm từng motion trong Unity và Niagara: tra theo id trong `assets/motion/motions.json`. Nhân vật thật thay cho khối thì chỉ đổi điểm gắn: nòng thành xương tay, `stick` thành xương ngực.

## Hậu kỳ

`post`, `shake`, `bloom` của `effect.json` thành Volume, Post Process Material hay Camera Shake theo bảng dưới. Riêng part có `carrier: warp`: bước Part ghi `spot` thì là hậu kỳ tại một chỗ như bảng; ghi `object` thì trong engine dựng thành một tấm hoặc mesh thật (dạng ở bước 3D), material đọc ảnh nền rồi dời UV theo nhiễu: Unity URP bật Opaque Texture và dùng node Scene Color, Unreal dùng Refraction hoặc `SceneTexture` trong material trong suốt. Vẽ nó sau vật đục, trước các lớp lửa.

### Chi phí từng loại

| Loại | Giá | Máy yếu |
|---|---|---|
| âm bản, chớp, hai tông, tối góc, tông cảnh, hạt nhiễu | gần như không | dùng được |
| tách màu | ba lần đọc ảnh | dùng được |
| nhiễu rìa, vạch | vài lần tính nhiễu mỗi điểm ảnh | thay bằng một texture nhiễu |
| sóng méo | một lần đọc ảnh, thêm bước chép khung hình | hạn chế số vòng cùng lúc |
| nhòe tỏa tâm, nhòe cả khung | mười sáu lần đọc ảnh | giảm còn tám, chạy ở nửa cỡ |
| bloom | nhiều lượt thu nhỏ và phóng to | giảm số bậc |

Trên GPU di động, mỗi lượt hậu kỳ riêng là một lần chép cả khung hình. Gộp mọi loại vào **một** lượt như runtime đang làm, và tắt hẳn lượt đó khi không có hiệu ứng nào đang chạy.

### Hiệu ứng màn hình sang engine

| Loại | Unity URP | Unreal |
|---|---|---|
| tách màu, tối góc, tông cảnh, hạt nhiễu, bloom | Volume override có sẵn, script kéo `weight` theo curve | Post Process Volume, kéo `Blend Weight` theo curve |
| âm bản, hai tông, nhiễu rìa, sóng méo, vạch, nhòe tỏa tâm | Full Screen Pass Renderer Feature với một material | Post Process Material trong Blendables |
| rung, ép khung | Cinemachine Impulse hoặc script | Camera Shake |
| khựng, chậm nhịp | đổi tốc độ của người đánh và người bị đánh, hoặc `Time.timeScale` | Custom Time Dilation hoặc Global Time Dilation |

Tên tính năng đổi theo phiên bản, kiểm lại trong tài liệu của đúng bản engine đang dùng.

## Shader

Bản dùng được: `assets/shaders/`.

| File | Nội dung |
|---|---|
| `VfxErosion.shader` | URP Unlit hoàn chỉnh cho họ Erosion, cho cả billboard và mesh |
| `VfxRamp.shader` | URP Unlit cho khói, bụi, lửa có dải màu theo tuổi: texture RGBA `real-*`, `puff-*` |
| `vfx_erosion.hlsl` | công thức họ Erosion, không phụ thuộc engine |
| `vfx_families.hlsl` | Simple, Flipbook, Gradient, Ramp, Trail, khối nổ toon |
| `vfx_common.hlsl` | pow an toàn, pan UV, soft particle, rim, dissolve, ô flipbook, dải 3 màu |
| `erosion-channels.jpg` | ảnh cho thấy từng thông số làm gì; xem ảnh này trước khi chỉnh |

HLSL đã biên dịch qua D3D với header URP; hai bản `.shader` cần mở trong Unity một lần để xác nhận trên đúng phiên bản URP của project. Dùng Shader Graph thì gọi hàm qua Custom Function.

Họ `energy` và các thông số `blur`, `halo`, `fall`, `fres`, `dusk`, `edgeOn` mới có bằng GLSL trong `runtime.js`. Chép công thức vào Custom Function trên Line Renderer, Trail hoặc mesh. `fres` là Fresnel Effect nhân với màu, `dusk` là Normal đổi sang View Space rồi chấm với hướng phải-dưới.

**Không kéo giãn trong Unity.** Line Renderer, Trail Renderer: Texture Mode **Stretch** kéo một ảnh trải hết dải, chỉ dùng khi độ dài không đổi. Thân beam ghép liền: **Tile** hoặc Distribute Per Segment, số lần lặp = chiều dài ÷ (bề rộng × tỉ lệ ảnh). Nét trọn (`uv:"stroke"`): mỗi nét một đoạn mesh dài đúng bề rộng × tỉ lệ ô, trượt dọc đường; đừng đổi độ dài đoạn. Beam co giãn theo mục tiêu thì tính lại số lần lặp mỗi khung, bề rộng giữ nguyên.

## Gắn vào Unity Particle System

- Custom Data: Custom1 = dp (Vector, 4 curve), Custom2 = màu HDR (Color, HDR gradient hoặc Vector).
- Renderer > Custom Vertex Streams theo thứ tự ghi đầu `VfxErosion.shader`. Thiếu UV2 thì dp lệch hai kênh.
- Module Trails không mang Custom2 trên đỉnh dải: đưa HDR qua màu đỉnh và nhân lại một hệ số trong shader.
- Module hay dùng: Custom Data, Size, Color, Velocity over Lifetime, Texture Sheet, Rotation. Emission là burst; rate để 0 trừ khói và đuôi.
- Simulation Space: Local cho lớp dính vũ khí hoặc nhân vật; World cho mảnh, khói, tàn dư (khoảng 1/3 số lớp).
