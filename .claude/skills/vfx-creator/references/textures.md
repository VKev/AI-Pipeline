# Texture

**Loại:** Cách làm (kho texture). Mục "Tổ hợp hay gặp trong bộ stylized" là Kinh nghiệm.

218 PNG trong `assets/textures/<vai>/`, mỗi vai có `sheet-<vai>.png` để nhìn nhanh. Tra bằng `assets/textures/index.csv`:

| Cột | Nghĩa |
|---|---|
| `file` | đường dẫn tính từ `assets/` |
| `slots` | ô shader hay dùng, tính theo phần trăm |
| `effects` | số effect dùng; cao nghĩa là vạn năng |
| `on` | hình hay mang nó làm main |
| `grid`, `frames` | cột × hàng, số ô có hình; đọc trái sang phải, trên xuống |
| `wrap` | chế độ wrap hay dùng |
| `tile_u`, `tile_v` | ghép liền được theo trục đó; `-` khi viền đen hoặc là flipbook |

Hai loại xám. **Một kênh**: đen là trong suốt, shader lấy `.r` làm cả độ phủ lẫn vị trí trên dải màu. **Có alpha** (nhóm `puff`, các file RGBA trong nhóm `real`, và mọi hình vẽ riêng): độ xám là vị trí trên dải màu, alpha là độ phủ. Trang tự nhận ra loại nào, cả hai đều dùng được `params.ramp`.

Mục: [Nhóm nào cho phong cách nào](#nhóm-nào-cho-phong-cách-nào) · [Nhóm `real`](#nhóm-real) · [Nhóm `puff`](#nhóm-puff) · [Bốn ô, bốn việc](#bốn-ô-bốn-việc) · [Tổ hợp hay gặp trong bộ stylized](#tổ-hợp-hay-gặp-trong-bộ-stylized) · [Chọn nhiễu](#chọn-nhiễu) · [Hướng trên cung](#hướng-trên-cung) · [Vẽ texture mới](#vẽ-texture-mới)

## Nhóm nào cho phong cách nào

| Phong cách | Hình | Nhiễu, mask, glow |
|---|---|---|
| Realistic | `real-*` | `real-fbm`, `real-worley`, `real-flow`, `real-caustic`; `mask-*` dùng chung |
| Stylized | `puff-*`, `slash-*`, `flash-*`, `spark-*`, `smoke-*`, `flip-*`, `strip-*`, `shape-*` | `noise-*`, `glow-*` |
| Nửa thực, sci-fi, casual | trộn, xem [styles/other.md](styles/other.md) | cả hai nhóm |

## Nhóm `real`

22 texture sinh bằng thuật toán riêng cho skill, không trích từ game.

| Texture | Dùng cho | Cách dùng |
|---|---|---|
| `real-fireball`, `real-smoke`, `real-dust`, `real-wisp` | nổ, khói, bụi, dải hơi | RGBA, 6×6, 36 ô chạy một lần; họ `gradient` có `ramp`, trộn ô |
| `real-fire` | lửa cháy liên tục | RGBA, 6×6, 36 ô **lặp khít**; pivot chân |
| `real-drop` (2×2), `real-shard` (4×2) | giọt nước, mảnh kính, băng | RGBA, mỗi hạt một ô, `pick` |
| `real-glow`, `real-flare`, `real-ember` | quầng, lóe, đốm than | add |
| `real-spark` | tia nóng | đầu tia ở v = 1; `velocity` |
| `real-muzzle` (2×2) | lửa đầu nòng | chân ở đáy; `radial`, pivot chân, mỗi phát một ô |
| `real-smear` | cung chém | **đầu vệt ở u = 1**, ngược với `slash-*`: đặt `mainUV:[-1,1,1,0]`; mask `mask-01` |
| `real-shock` | sóng, viền vòng | u quanh vòng, v từ trong ra ngoài |
| `real-beam` | thân beam | v dọc tia, ghép liền theo v |
| `real-bolt` (4×1) | tia sét | đổi ô mỗi 0,05–0,09 s |
| `real-crack`, `real-scorch` | nứt, cháy trên đất | `plane` ground hoặc decal |
| `real-fbm`, `real-worley`, `real-flow`, `real-caustic` | nhiễu tan, méo, vân chảy | ghép liền hai chiều |

Mọi file `real` import tuyến tính (tắt sRGB).

## Nhóm `puff`

Nhóm `puff` (7 lưới ô, vẽ tay cho một vụ nổ: hai dáng lửa, khói, gai, tia, vệt khói, khói tàn) cũng theo quy ước RGBA như trên, dùng với họ `gradient` có `params.ramp`. Nhóm này không trích từ game thương mại; ba lưới lửa và khói đồ theo ảnh ref của một vụ nổ cụ thể, nên phát hành thì vẫn vẽ lại theo thiết kế riêng.

## Bốn ô, bốn việc

| Ô | Việc | Lấy ở |
|---|---|---|
| main | bóng dáng và 2–3 tông | `slash`, `flash`, `glow`, `spark`, `smoke`, `strip`, `shape`, `flip-*` |
| erode | chỗ nào tan trước | `noise` |
| mask | mờ hai đầu hoặc hai mép | `mask` |
| warp | làm méo UV | `noise` mềm |

Hình và vân phải là **hai ảnh khác nhau**. Một ảnh vừa giữ dáng vừa có vân thì cuộn nó là mất dáng, để yên là đứng hình. Cách chồng: [techniques.md](techniques.md#mask-chồng-texture-này-cắt-theo-hình-của-texture-kia). Họ `splash` có `drift` cũng dùng ảnh dữ liệu: A khoảng cách tới mép, R độ đặc, G B hướng trôi. Họ `water` có thêm ô `foam` và `clip` (mask cắt khoét lỗ); ô `main` là ảnh dữ liệu bốn kênh (chỗ trắng, tông, mép nước dày, mép ngoài) chứ không phải tranh, mở ra thấy có màu là đúng.

Có ref thì khuôn của ô `main` lấy bằng cách kéo thẳng ref, bọt và mảnh văng vẽ 4–6 hình theo dáng mảng của ref: cả hai ở [from-ref.md](from-ref.md).

Ô không dùng thì để trắng.

## Tổ hợp hay gặp trong bộ stylized

| Hình | main | erode | mask | warp |
|---|---|---|---|---|
| Cung chém | `slash-01` | `noise-04` | `mask-01` | `noise-03` |
| Cung mảnh | `slash-07` | `noise-04` | `mask-31` | – |
| Cung kiểu mực | `slash-03` | `mask-21` | `mask-01` | `noise-03` |
| Khói, lửa trên vòng phẳng | `slash-13` | `noise-13` | `mask-04` | `noise-05` |
| Vòng gai đứng (main lặp) | `spark-02` | `noise-15` | trắng | – |
| Vòng mảnh vỡ đứng | `strip-02` | `noise-01` | `mask-01` | – |
| Vỏ dome | `mask-11` | `noise-09` | trắng | `noise-06` |
| Vỏ dome dày | `mask-12` | `noise-06` | trắng | – |
| Glow | `glow-01` | – | trắng | – |
| Tia lá | `spark-03` | `spark-04` | trắng | – |
| Sao nổ | `flip-hit-01` | `noise-01` | trắng | – |
| Lửa bật lên (mặt phẳng chéo) | `flip-smoke-08` | `noise-11` | trắng | – |
| Dây, sợi | `mask-25` | – | `strip-12` | – |
| Dải đuôi viền | `mask-28` | – | `mask-06` | – |

Ba mẹo đáng nhớ:
- **Tia lá dùng chính lá hai tông làm erode**: vùng xám của `spark-04` tan trước, nên tia tự mảnh lại từ ngoài vào.
- **Glow ngược (`glow-08`) làm erode**: hình tan từ tâm ra, thành vòng rỗng.
- **Gradient (`mask-21`) làm erode**: cung tan từ mép này sang mép kia, đọc như bị cuốn đi.

## Chọn nhiễu

Vẽ ô mới theo chất, soát ô có sẵn, chữa hình tan xấu: [noise.md](noise.md), `scripts/noise.py`. Phần lớn ô `noise-*` dưới đây có độ xám dồn cục: dùng làm `erode` thì chạy `noise.py even` trước, không thì đứng lâu rồi mất ào.

| Muốn | Dùng |
|---|---|
| Tan thành lỗ tròn, mảnh to | `noise-04`, `noise-10` |
| Tan đều, vạn năng | `noise-01` |
| Rách theo chiều dọc: vỏ, cột, aura | `noise-06`, `noise-18`, `noise-23` |
| Vệt xiên theo hướng gió | `noise-12`, `noise-15`, `noise-20` |
| Lửa, dung nham | `noise-13` |
| Méo mềm | `noise-02`, `noise-03`, `noise-05` |
| Số hóa, ô vuông | `noise-25`, `noise-26`, `noise-27` |

## Hướng trên cung

Với các mesh `arc-*` và texture `slash-*`: trái ảnh (u = 0) là **đầu** vệt, phải là **đuôi**; trên ảnh (v = 1) là mép ngoài. Vì vậy hình `slash-*` dày ở trái, vuốt nhọn dọc cạnh trên về phải. dp.z tăng thì vệt chạy về phía u = 0. Vung ngược chiều: lật scale mesh hoặc đảo dấu u.

## Vẽ texture mới

Có ref thì hình chính đã cắt sẵn ở bước Texture ([from-video.md](../../vfx-texture/references/from-video.md)), dùng nguyên. Không có thì vẽ riêng, theo [painting.md](painting.md): chọn cách vẽ, bộ cọ `scripts/paint.py`, tờ soát. Mục này giữ phần đồ nét từ ref và các luật chung về hình.

Realistic: mô phỏng khói lửa rồi render ra lưới 6×6 hoặc 8×8, kênh xám giữ sáng tối hoặc nhiệt, alpha giữ độ phủ; hoặc tô màu lại `real-*`. Hai cách dưới đây dành cho **hình vẽ tay**, nơi hình méo, lệch, dày mỏng khác nhau là yêu cầu chứ không phải lỗi:

### Đồ nét từ ảnh ref

Dùng khi có ảnh ref và hình trong kho khác nét. `scripts/trace_puff.py` nhận một tệp nét, ra lưới ô và chỗ đặt từng hình.

1. **Phóng ảnh 6–9 lần, kẻ lưới toạ độ**, ghi điểm đường bao của từng cụm. Một cụm là một khối người vẽ đã khoanh viền. Đồ cả phần bị cụm trước che, và lấy trọn viền tối bên ngoài.
2. **Đo màu** ở viền, thân, mảng sáng, lõi rồi xếp thành `ramp` 5–8 mốc. Hai họ màu (nóng ở tâm, ngả hồng mận ở rìa) thì khai hai dải.
3. **Khai `erase`** cho tia, đá, đốm sáng đè lên cụm; chúng thuộc lớp khác.
4. **Soát bằng `--over`**, rồi mới xuất.
5. **Hình dài** (gai, tia, vệt khói) khai `axis` từ chân tới mũi: ô được xoay thẳng đứng, chân sát đáy, dùng với `radial` hoặc `velocity`.
6. **Ảnh mờ** (khói, khói tàn): tự vẽ các mảng bằng `ink`, đặt `blend` .6–.75 để trộn nét dò thật vào. Chỉ dò thì rằn ri, chỉ vẽ thì tròn trịa.
7. **Khối đổi hẳn dáng giữa hai ảnh** thì đồ cả hai dáng thành hai lớp nối nhau bằng `show`. Kéo giãn một dáng cho cả hai thì mất viền.

```sh
python scripts/trace_puff.py net.json x --over so.png
python scripts/trace_puff.py net.json puff-lua        # puff-lua.png và puff-lua.json
```

`puff-lua.json` ghi tâm và cỡ (hoặc chân, mũi, bề rộng) của từng hình theo px ảnh ref; đưa qua `Camera.plane(x, y, z)` trong `scripts/camera.py` là ra mét. Tệp nét mẫu, chạy được ngay: `assets/textures/puff/net-*.json`. Để tệp trong `tex/` cạnh `effect.json` rồi khai trong `tex/paint.json` bằng `{"id", "file", "grid", "frames"}`, chạy `paint.py make` để trang tìm thấy; không cần sửa kho của skill.

### Vẽ từ đầu

1. Nền đen, hình trắng, thêm một tông xám 55–70% cho phần thân; tối đa ba tông. Mép cứng; chỉ glow và mask mới mờ.
2. Bóng dáng nhọn và lệch: gai dài ngắn khác nhau, một gai chính dài gấp đôi. Hình tròn đều đọc như bong bóng; `wobble` .5–1.5 trong `trace_puff.py` làm gợn đường bao, nhưng không cứu được hình gốc quá đều.
3. 512² là đủ cho đa số; flipbook 1024². Chừa viền đen ít nhất 2% mỗi ô để không lem ô bên cạnh.
4. Flipbook nổ 4 ô: nhỏ → to nhất ngay ô 2 (gấp 3–10 lần diện tích ô 1) → vỡ mảnh → gần trống. Flipbook khói 8–16 ô: to nhất ở khoảng 1/3 đầu, rồi vỡ dần và ô cuối trống.
5. Texture cuộn dọc cung: wrap Clamp, hình nằm gọn trong ảnh. Nhiễu và dải quấn vòng: ghép liền theo u.
6. Gai, cột, lửa bốc: chân hình chạm mép dưới ảnh, để đặt pivot ở chân.
7. Kiểm bằng cách thu về 64 px: vẫn nhận ra hình thì đạt.
