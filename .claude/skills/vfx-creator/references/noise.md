# Sổ tay nhiễu

**Loại:** Cách làm.

Đọc khi cần một ô nhiễu: để tan, để méo, làm vân, làm hướng chảy, hoặc khi hình tan lốm đốm, tan ào một phát, lát ra thấy lặp.

Nhiễu trả lời **một** trong bốn việc. Nói được việc nào rồi mới chọn hình:

| Việc | Ô | Cần gì ở nhiễu |
|---|---|---|
| Quyết định chỗ nào mất trước | `erode` | độ xám trải đều, đốm to bằng 1/3–1/6 hình |
| Đẩy UV đi | `warp` | mềm, không cạnh gắt, đốm to |
| Làm vân nhìn thấy | `main`, vân thứ hai | có dáng đọc được, thớ theo chiều chạy |
| Che lặp, chia đậm nhạt | `mask` | to hơn vân 3 lần trở lên |
| **Là chính hình đó** (vành lửa sôi, lưỡi lửa mỗi khung một khác) | `erode`, cùng `params.noise` | độ xám trải đều 0..1, đốm đúng cỡ đo trên video, `tex.main` là mask |

Mục: [Vẽ và soát](#vẽ-và-soát) · [Chọn hình](#chọn-hình) · [Vì sao một ô nhiễu tan xấu](#vì-sao-một-ô-nhiễu-tan-xấu) · [Các núm](#các-núm) · [Vỡ từng mảnh](#vỡ-từng-mảnh) · [Nhiễu xoáy](#nhiễu-xoáy) · [Chi phí](#chi-phí) · [Nguồn](#nguồn)

## Vẽ và soát

```sh
python scripts/noise.py list                                  # công thức, dùng khi, tránh khi
python scripts/noise.py make smoke wisp TAM/tex --seed 5      # ra nz-smoke.png, nz-wisp.png và dòng index.csv
python scripts/noise.py make smoke TAM/tex --set cells=6,3 warp=.25 octaves=4
python scripts/noise.py sheet TAM/nhieu.png smoke fire ink    # lát 2×2 và hình tan ở 25, 50, 75%
python scripts/noise.py check TAM/tex/*.png                   # mép ghép, dồn cục, thớ, lưới
python scripts/noise.py even kho.png TAM/tex/nz-kho.png       # trải đều độ xám một ô có sẵn
```

Có video ref thì đừng chọn bằng cảm giác: `python ../vfx-texture/scripts/noisefit.py fit` tìm công thức, số ô, uốn, tốc độ trôi và ra luôn `nz-ID.png`, `nz-ID-uon.png`, mask, số cho `params.noise` ([from-video.md](../../vfx-texture/references/from-video.md)). Mỗi part nhiễu một ô riêng.

Nhìn tờ `sheet` trước khi chọn. Cột tan 50% nói thật hơn ảnh ô: hai ô nhìn giống nhau có thể tan ra hai dáng khác hẳn.

## Chọn hình

| Công thức | Hình | Dùng khi | Đừng dùng khi |
|---|---|---|---|
| `smoke` | mây có múi, mép hơi uốn | tan vạn năng: khói, bụi, sương | cần mảnh to rõ cạnh |
| `ink` | vân gấp nhiều lần, lưỡi cuộn | mực loang, phép tối, khói cuộn | chất chảy một chiều |
| `fire` | múi tròn, khe tối sắc | lửa, hơi nóng, nổ | khói nguội |
| `ridge` | gân sáng nối nhau | sống sóng, điện trong thân, dung nham | làm ô tan: thủng thành sợi mì |
| `bands` | vân đồng mức | năng lượng xếp lớp, khiên, dầu loang | chất tự nhiên |
| `bubble` | chấm tròn; `--set flip=1` là lỗ tròn | bọt, sủi, axit ăn | vỡ mảnh |
| `crack` | vách ô, vạch đều bề dày | nứt đá, băng, kính, lưới năng lượng | khói, lửa |
| `shard` | mỗi ô một độ xám phẳng | vỡ từng mảnh, mỗi mảnh biến mất một lúc | mép mềm |
| `scale` | ô vuông lệch nhẹ | số hóa, khiên công nghệ | chất hữu cơ |
| `caustic` | lưới sáng mềm | ánh nước trên sàn | tan |
| `streak` | thớ dọc u | vệt chém, gió, beam | khối tròn |
| `wisp` | sợi uốn theo xoáy | gió xoáy, khói lụa, năng lượng cuộn | ô tan to |
| `blotch` | mảng rất to | nhân lên vân khác để giấu lặp | dùng một mình |

Ô trong kho (`noise-01`…`noise-32`, `real-*`) vẫn dùng tốt cho `main`, `mask`, `warp`. Đo cả kho: 29 trên 32 ô `noise-*` có độ xám dồn cục, tức ngưỡng chạy đều mà diện tích mất không đều. Lấy một ô trong số đó làm `erode` thì chạy `even` trước, hoặc bẻ curve `dpx` cho bù lại.

## Vì sao một ô nhiễu tan xấu

| Thấy | Nguyên nhân | Sửa |
|---|---|---|
| Đứng yên lâu rồi mất ào trong hai ba khung | độ xám dồn quanh .5: cộng nhiều quãng tám thì ra hình chuông | `even`; công thức `make` đã trải đều sẵn |
| Lốm đốm như nhiễu sóng | đốm quá nhỏ so với hình | giảm `cells`, hoặc giảm số lần lặp `erodeUV` |
| Tan thành mảng tròn đều như phô mai | một tầng, không méo | `octaves` 4–5, `warp` .1–.2 |
| Tan thành sợi mì | dùng `ridge`, `wisp` làm `erode` | đổi sang `smoke`, giữ gân cho `main` |
| Lộ ô vuông | nhiễu giá trị trên lưới, ít quãng | `smoke`, `ink`: gốc là nhiễu gradient đã méo |
| Vạch chạy ngang dọc khi lát | ô không khép mép | `check` in `lộ đường ghép`; vẽ lại bằng `make` |
| Cùng một đốm lặp thành hàng | lát quá 3 lần trên hình | `params.loose`, hoặc nhân thêm `blotch` ở `mask` |

`tear` và `melt` trong runtime tự nắn dải .22–.78 vì ô trong kho dồn ở giữa. Đưa ô đã trải đều vào `tear` thì hai đầu mất sớm: vẽ với `--set span=.56`.

## Các núm

| Số | Tăng thì | Khoảng dùng |
|---|---|---|
| `cells` a,b | đốm nhỏ lại; a khác b là kéo thớ (`2,14` là thớ dọc u) | 2–8, thớ 10–20 |
| `octaves` | thêm chi tiết nhỏ. Mỗi quãng nhỏ một nửa, quãng thứ sáu mắt không thấy ở ô 512 | 3–5 |
| `gain` | chi tiết nhỏ mạnh lên, mép xù | .4–.6 |
| `weight` | chỗ trũng phẳng lại, chỗ cao nhiều chi tiết: khói có lòng êm và rìa xù | 0–.8 |
| `warp`, `turn` | uốn vân; `turn` 2 là méo trên cái đã méo, vân gấp lên nhau | .08–.3 · 1–2 |
| `sharp` | gân mảnh lại (`ridge`, `caustic`), nhiều lớp hơn (`bands`) | 1–4 |
| `jitter` | ô tế bào lệch hàng: 0 là bàn cờ, 1 là tự nhiên | .3 hoặc 1 |

Bốn cách gộp quãng tám cho bốn chất khác nhau từ cùng một nhiễu gốc:

- **Cộng thẳng** (`smoke`): đồi thoai thoải.
- **Lấy trị tuyệt đối** (`fire`): đáy thành khe sắc, đỉnh thành múi tròn.
- **Lật ngược trị tuyệt đối** (`ridge`): khe sắc thành gân sáng.
- **Gấp qua gấp lại** (`bands`): một sườn dốc thành nhiều vân song song.

Ô tế bào cũng một phép đo mà bốn hình: khoảng cách tới điểm gần nhất (`bubble`), tới **vách** ô (`crack`), tỉ số hai điểm gần nhất (`caustic`), số riêng của ô (`shard`). Lấy hiệu khoảng cách hai điểm để vẽ vạch nứt thì vạch chỗ to chỗ nhỏ; `crack` đo tới đường trung trực nên bề dày đều.

## Vỡ từng mảnh

Khiên vỡ, băng rã, kính nổ: `erode` là `nz-shard`, mép cứng (`shade: [.02, 0]`), `dpx` 1 → 0. Mỗi ô có một độ xám nên mỗi mảnh biến mất trọn vẹn vào giờ riêng.

- Vạch nứt đúng mép mảnh thì vẽ từ **cùng công thức, cùng `--seed`**: `make shard TAM/tex --name nz-shard-line --set give=wall sharp=.8 even=1`. Lấy `nz-crack` thì vạch không trùng mảnh, vì công thức đó gieo điểm riêng.
- Muốn vỡ lan từ chỗ trúng: trộn độ xám với khoảng cách tới chỗ trúng, tỉ lệ 35 : 65, lưu thành ảnh thứ tự (mục "Lan dần theo thứ tự" trong [shaders.md](shaders.md)).
- Mảnh phải **bay đi** thì đây không đủ: thêm lớp hạt mảnh vỡ, sinh đúng lúc ô đó biến mất.

## Nhiễu xoáy

Lấy một nhiễu cao độ, đi vuông góc với sườn dốc của nó: được một trường hướng chỉ xoáy, không có chỗ nào dồn vào hay thưa ra. Khói, bụi, đốm sáng trôi theo trường này trông như trong gió thật; cộng nhiễu thẳng vào vị trí thì hạt rung và tụ thành cục.

- Hình cuộn trong sprite: `params.curl` ([techniques.md](techniques.md#trôi-theo-xoáy)).
- Vân sợi: công thức `wisp`.
- Đường bay của hạt: `vfx-3d`, xem [curves.md](../../vfx-3d/references/curves.md) của skill đó.

## Chi phí

Trang và game đều đọc nhiễu từ ảnh, không tính trong shader: một lượt đọc ảnh rẻ hơn nhiều lần bốn quãng tám nhiễu gradient, và ô tế bào đắt gấp hai ba lần nhiễu gradient. Chỉ tính trong shader khi nhiễu phải đổi theo thời gian mà không được trôi, hoặc phải phủ một vùng rất rộng không lặp.

## Nguồn

Lời, số đo và mã ở đây là của skill này. Ý học từ:

- [FastNoise Lite](https://github.com/Auburn/FastNoiseLite) (MIT): quãng tám có trọng số, pingpong, kiểu trả về của ô tế bào, méo tọa độ. Phần viết lại trong `noise.py` theo giấy phép này, xem [licenses.md](licenses.md).
- [The Book of Shaders](https://thebookofshaders.com/) (giữ toàn quyền, chỉ học ý): ngẫu nhiên, nhiễu, ô tế bào, chuyển động Brown phân mảnh.
- [LYGIA](https://github.com/patriciogonzalezvivo/lygia) (Prosperity, chỉ phi thương mại; **không chép mã vào skill hay game**): danh mục kỹ thuật, nhiễu xoáy, phá lặp.
