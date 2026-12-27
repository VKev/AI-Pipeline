# Shader và material

**Loại:** Cách làm.

Đọc khi chọn họ shader, đặt dải màu, quầng, nhòe, loang, hoặc khi sửa `runtime.js`.

Bản chạy thật là GLSL trong `assets/web/runtime.js`: một shader chung, mỗi họ một nhánh `FAMILY_…`, thông số lấy từ `params` của lớp. `assets/shaders/erosion-channels.jpg` cho thấy từng thông số làm gì, xem trước khi chỉnh. Bộ HLSL cùng thư mục là bản chuyển cho engine, chỉ dùng khi được yêu cầu: [engine-export.md](engine-export.md).

Công thức nhỏ (nắn số, hình từ khoảng cách, lặp, pha màu, bóng, lỗi hiện hình): [shader-math.md](shader-math.md). Nhiễu: [noise.md](noise.md).

Mục: [Chọn theo việc](#chọn-theo-việc) · [Lan dần theo thứ tự](#lan-dần-theo-thứ-tự) · [Màu nằm ở shader, không ở texture](#màu-nằm-ở-shader-không-ở-texture) · [Họ Erosion](#họ-erosion) · [Dải màu theo tuổi](#dải-màu-theo-tuổi) · [Họ Energy](#họ-energy) · [Nhòe, quầng, loang: shader làm, texture không vẽ](#nhòe-quầng-loang-shader-làm-texture-không-vẽ) · [Khối nổ toon](#khối-nổ-toon) · [Điểm dễ sai](#điểm-dễ-sai)

## Chọn theo việc

| Việc | Họ | Ghi chú |
|---|---|---|
| Cung chém, vệt xoay | Erosion | cuộn main bằng dp.z, wrap Clamp |
| Lóe, quầng, tia, đốm | Simple | add cho thứ phát sáng, alpha cho nét vẽ |
| Khói, bụi, lửa realistic | Gradient có ramp (`VfxRamp`) | flipbook trộn ô, `_Fade` 1, soft particle |
| Khói, lửa vẽ tay | Gradient có ramp, hoặc Erosion | `_Fade` 0: tan mép cứng |
| Khói, năng lượng từ texture xám | Gradient ba màu | không cần nướng dải màu |
| Gai, sao vỡ mảnh | Flipbook | 12–25 fps |
| Vòng sóng, tường, vỏ khiên, vùng | Erosion | vân `scroll`, viền bằng mask hoặc `Rim` |
| Beam, dòng | Erosion | hai lớp cuộn hai tốc độ |
| Dải năng lượng cong, thân beam nhiều vỏ, sét 3D | Energy | mặt cắt dải × hai lớp vân, tô bằng `ramp`; chỉ có ở trang HTML, xem dưới |
| Dải nước, dải lỏng có hình đổi theo khung, lòng chảy, trong mờ | Water | hình làm mask cho sợi đang trượt, mask `clip` khoét lỗ theo giờ; [liquid.md](liquid.md) |
| Mảnh nước văng, vụn dính nhau rồi đứt | Splash | sheet khoảng cách tới mép, trộn ô rồi mới cắt |
| Đuôi đạn, vệt lướt | Trail | |
| Khối nổ đặc, đá | Toon blast; solid có đèn | opaque, ghi depth |
| Vùng cảnh báo `fill` | Simple hoặc Erosion | cắt theo bán kính: `step(length(uv-.5)*2, fill)` |
| Méo không khí | chưa có trong runtime | thay bằng quầng mỏng gợn (`params.flow`) |

## Lan dần theo thứ tự

Băng lan khắp thân, vết nứt chạy, chữ tự viết: dùng họ `gradient` với `tex.erode` là **ảnh thứ tự**, mỗi điểm một độ xám nói nó hiện lúc nào.

- Lưu `.5 + .5 × thứ tự`, tối là hiện trước. Muốn hiện tới phần `o` thì `dpx = o / (1 + o)`; hiện hết là 1. Cho `dpx` lùi lại thì băng tan ngược về chỗ bắt đầu.
- `params`: `paint: 0`, `fade: true`, `shade: [.06–.1, 0]`, `front: [bề rộng, sáng thêm]` làm sáng mép đang lan (`[.06, .8]` cho băng, `[.12, 1.8]` cho vết nứt).
- Tính thứ tự bằng khoảng cách thật trên bề mặt tới chỗ trúng, cộng nhiễu, trừ đi chỗ có gân để gân chạy trước. Phần cuối phải thành hình nón (co đều về một điểm); để bằng phẳng thì cả mảng đóng một lúc.
- Đặt tên tệp đuôi `-order`: trang nén không mất dữ liệu. Nén như ảnh thường thì mép lan vỡ thành ô vuông. Rắc nhiễu nửa bậc trước khi làm tròn về 8 bit.
- Quanh thân thì `wrap: {main: "RepeatU", erode: "RepeatU"}`; mặc định lặp cả hai chiều nên đỉnh dính vào chân.

## Màu nằm ở shader, không ở texture

Mọi texture hình là xám. Họ nào có hình (`simple, erosion, flipbook, gradient, trail, energy`) cũng nhận `params.ramp`: độ xám `R` tra vào dải màu, `v` của dải là tuổi hạt, `heat` của hạt trộn `cool` sang `hot`. Lớp chỉ cần đổi dải là đổi hệ màu.

| `uRamp` | Khi nào | Độ phủ lấy ở |
|---|---|---|
| 0 | lớp không khai `ramp` | theo từng họ, màu là `hdr` |
| 1 | texture có alpha: hình vẽ riêng, `puff`, `real` RGBA | A |
| 2 | texture một kênh trong kho, trang tự nhận qua `texinfo.flat` | R |

`Cover()` chọn kênh độ phủ, `GreyColour()` tra dải màu và đẩy phần sáng lên HDR theo `params.paint`. `hdr` của lớp vẫn nhân thêm vào sau. Hai việc này tính ở một chỗ, thêm họ mới thì gọi lại chứ không viết riêng.

## Họ Erosion

Bốn texture, bốn kênh theo từng hạt:

| Kênh | Tác dụng | Dùng thật |
|---|---|---|
| dp.x | 1 nguyên → 0 tan hết theo nhiễu erode | 33% lớp Erosion |
| dp.z | kéo main chạy theo hướng cuộn, thường là u | 19%; là cách chính để cung chém "chạy" |
| dp.w | lực méo theo hạt, khi `_Warp.y` = 0 | 5%; đa số đặt lực méo cố định trong material |
| dp.y | dời dải sáng theo v | hiếm; chỉ có tác dụng khi độ gắt khác 1 |

Màu HDR đi riêng qua kênh thứ hai (rgb + alpha), không đi qua màu 8 bit của hạt.

Thông số thường gặp:

| Thông số | Giá trị |
|---|---|
| Số mũ erosion | 0 = mép cắt cứng; 1 = mép mềm; .1–.5 ở giữa. Lớp có tan: 1 (35%), 0 (25%), .5 (16%) |
| Lực méo | 0 ở đa số lớp; khi dùng: .05–.3, đẩy theo v |
| Edge offset | 0 sáng đều (80%); 1 tối ở mép trong, sáng ở mép ngoài |
| Glow | số mũ 1, cường độ 1–10; tăng số mũ lên 3 để lõi tách khỏi thân |
| Mask | số mũ 1 |
| Soft particle | 1–2 mỗi mét cho khói, glow; tắt cho cung và tia |
| Tiling | main 1×1; vòng đứng lặp main 1–3 lần quanh vòng; nhiễu của cung 1×2 |
| Ẩn mặt | vòng đứng: 28% ẩn mặt sau, 10% ẩn mặt trước, để vỏ không đè nhân vật |

Mặc định material: ZWrite Off, Cull Off, ZTest LEqual, Repeat (main của cung và vòng: Clamp), alpha blend.

Ba công thức nền:

- **Cung chém**: dp.z −.67 → .67 gần tuyến tính trong life; dp.x giữ 1 tới 60% rồi về .33. Hàng cuối của `erosion-channels.jpg`.
- **Khói tan**: số mũ .3–1, dp.x theo curve `erode`, erode là nhiễu mây, cỡ nở nhẹ.
- **Vỏ dome mảnh**: main là dải ngang (`mask-11`, `mask-12`), nhiễu kéo dọc (`noise-06`), số mũ 0–.1, nở ra trong khi dp.x giảm: vỏ rách thành mảnh.

## Dải màu theo tuổi

Một cụm khói đổi từ lửa sang khói trên cùng một hạt: `u` tra theo độ xám của texture, `v` theo tuổi hạt. Nướng dải màu của bất kỳ lớp nào có `params.ramp` trong một `effect.json`:

```sh
python scripts/page.py ramp assets/templates/explosion-realistic.json V06 ramp.png   # in ra _RampMax
```

Custom1 của `VfxRamp`: x tan, y tuổi 0 → 1, z ô flipbook. Dải màu import tuyến tính, Clamp, không mip, không nén. Shader này không nhận đèn: khói realistic thì nhân thêm màu môi trường và đèn chính vào Custom2, hoặc chuyển công thức `RampLayer` sang Shader Graph có đèn.

## Họ Energy

Dành cho `mesh: "path"`: dải dọc một đường cong 3D. Công thức ở nhánh `FAMILY_energy` của `runtime.js`.

- `tex.main` là mặt cắt dải (`strand` của `paint.py`), u lặp theo mét chiều dài, v ngang dải. `tex.erode` và `tex.warp` là hai lớp vân (`flow`) chạy khác tốc độ.
- `mainUV, erodeUV, warpUV`: phần tử đầu là số lần lặp mỗi mét, nên dải dài ngắn vân vẫn cùng cỡ.
- `params.flow:[nền, lớp vân 1, lớp vân 2]`: thường `[.5, .5, .4]`. `panErodeMask[0]` và `panWarpMain[0]` là tốc độ hai lớp, `panWarpMain[2]` là tốc độ mặt cắt; dương là chảy về cuối đường.
- `params.ends:[mềm ở đuôi, mềm ở đầu, mức nguội ở hai đầu]`. Đầu và đuôi dải chạy bằng `head`, `tail` của lớp.
- `params.ramp` tô màu, `hot` và `cool` trộn theo `heat` của từng dải.

## Nhòe, quầng, loang: shader làm, texture không vẽ

Dùng cho họ `simple` và `energy`, mặc định tắt. Công thức ở `runtime.js`.

- `blur`: lấy trung bình nhiều mẫu quanh điểm ảnh, bán kính tính theo bề cao ô nên nét to nhỏ nhòe như nhau. Nhân alpha trước khi cộng, chia lại sau, không thì mép ra viền đen.
- `halo`: đọc độ phủ ở mip thấp quanh nét, trừ phần nét, nhân màu quầng. Tấm phải nới thêm lề đúng bằng tầm quầng cộng trọn bán kính nhòe, không thì mép bị cắt thẳng. `room(L)` trong runtime tự làm việc này.
- `fall`: loang tính bằng công thức từ khoảng cách tới tâm, không cần texture.
- **Quầng rộng của dải nước, lửa, gió: một lượt đèn riêng.** Vẽ phần đang phát sáng của dải vào ảnh khác, nhòe qua chuỗi mip trên màn hình, rồi cộng vào cảnh nhưng chừa thân dải. Khai `params.lamp:[r,g,b]`, `params.lampTime:[giây nguội còn 1/e, phần còn lại lúc nguội, tông xám từ đâu mới phát]` ở lớp, `lamp` ở effect ([effect-json.md](effect-json.md#cả-effect)). Hai cách trông có vẻ gọn hơn đều đã hỏng:
  - vẽ sương rộng ngay trên mặt dải: lộ cạnh tấm ở chỗ hai dải giao nhau, quầng nghiêng theo mặt dải, xoay camera thì dẹt đi;
  - tăng HDR của thân cho bloom tự loang: thân cháy trắng mất hết vân mà quầng vẫn mỏng.
- Máy yếu: nướng bản nhòe thành **texture thứ hai** lúc xuất, giữ bản nét làm nguồn. Vẫn không vẽ quầng tay.

**Không kéo giãn.** Thân ghép liền thì `uv:"even"`: số lần lặp = chiều dài ÷ (bề rộng × tỉ lệ ô). Nét trọn thì `uv:"stroke"`: mỗi nét một đoạn dài đúng bề rộng × tỉ lệ ô, trượt dọc đường. Đường dài ra thì thêm nét.

Với khối trong như băng, viền dày và mặt khuất cũng là việc của shader: `fres = smoothstep(từ, tới, 1 − |N·V|)` trộn `fresColor` xuống dưới nét vẽ, `dusk` nhuộm tối theo `N` trong không gian camera. Cả hai cần pháp tuyến mượt của mesh.

## Khối nổ toon

Mesh `blob`, `sphere` hoặc `torus`, **opaque** kèm clip, 5–25 khối chồng nhau. Đèn giả cố định nhân nhiễu, so ngưỡng ra ba bậc: nóng, ấm, khói hai tông.
- `heat` 1 → 0 gần tuyến tính theo tuổi: vàng ở 0–.1 s, đỏ loang ở .15 s, xám từ .25 s.
- alpha 1 → 0: khối vỡ theo nhiễu ở nửa sau.
- Cỡ sinh ra ở 28% rồi nở theo `grow-dome`.

Nhìn đặc và rẻ hơn khói alpha chồng nhiều lớp vì có ZWrite. Hàm: `ToonBlastColour`, `ToonBlastClip`.

## Điểm dễ sai

- **Điểm ảnh gần trong suốt.** Đổi màu của dải về ánh sáng phải tính trên `màu × độ phủ` rồi chia lại cho độ phủ. Tính thẳng trên màu thì mép bán trong rơi vào đoạn HDR và ngả tím. Điểm trong suốt cũng không được để đen: lọc và mip sẽ kéo bậc tối nhất của dải vào mép.
- **Dải ở chỗ cong gắt.** Mép trong của dải bị thu lại để không gấp chồng. Cắt cụt ra mép cứng, dồn UV vào thì ra răng lược. Cách đúng là bốn cột đỉnh và để hai cột ngoài mờ dần đúng ở chỗ bị thu.
- **Mặt nạ tan rã.** Nhiễu độ phân giải thấp tan ra bậc thang: dùng ảnh từ 512 trở lên và cộng nhiễu hạt một mức xám.

- **Dải màu xỉn giữa, bậc sáng bị đảo**: `python ../vfx-texture/scripts/ramp.py check effect.json`. Chèn bậc giữa bằng `mix`, dải lửa bằng `heat`.
- Hàm pow với nền âm hoặc 0 ra NaN trên mobile: dùng `SafePow`.
- Cường độ HDR chỉ có nghĩa kèm tonemap và bloom đang dùng. Con số lấy từ recipe là để so bậc giữa các lớp, không chép thẳng.
- Add-alpha trên nền sáng mất hình: lớp mang hình dạng luôn là alpha.
- Texture xám có alpha import tuyến tính, vì R là số chứ không phải màu. Texture một kênh trích từ game trong kho thì giữ sRGB bật, công thức các họ cũ giả định như vậy. Normal map tắt sRGB.
