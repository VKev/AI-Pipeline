# Vẽ texture stylized

**Loại:** Cách làm. Số đo trên tranh là Kinh nghiệm.

Đọc trước: nét stylized trông thế nào và lỗi hay gặp ở `../vfx-texture/references/styles.md`, quyết định của từng part ở `page.py brief INPUT_DIR GOM`. Có ref thì khai vùng để chấm: [match-ref.md](match-ref.md). File này là bộ cọ và các loại vẽ sẵn. Số đo trên tranh hiệu ứng vẽ tay của game fantasy, phong cách khác thì đo lại bằng `look.py`.

**Vẽ bằng nhiều sắc, lưu ra xám.** Bộ cọ làm việc với bảng năm màu vì bậc tông có đổi sắc thì dễ nhìn hơn khi vẽ. Lúc lưu, `paint.py make` tự đổi: độ sáng thành vị trí trên dải màu (R), độ phủ giữ ở A, dải màu ghi vào `tex/ramps.json` theo id texture. Lớp dùng nó chỉ cần `"params": {"ramp": "<id>"}`. Muốn đổi hệ màu thì sửa dải, không vẽ lại. `make` báo tên hình có hai sắc khác nhau ở cùng độ sáng: tách thành hai texture, mỗi cái một dải.

Mục: [Một ô ảnh là một nét trọn](#một-ô-ảnh-là-một-nét-trọn) · [Đo trước khi vẽ](#đo-trước-khi-vẽ) · [Vẽ](#vẽ) · [Tia điện và tia năng lượng](#tia-điện-và-tia-năng-lượng) · [Soát](#soát)

## Một ô ảnh là một nét trọn

Lụa, vệt, khói, tia: vẽ trọn nét từ gốc tới ngọn trong một ô, đúng tỉ lệ dài rộng của ref, 3–4 nét khác nhau trong một lưới. Khi dựng, `uv:"stroke"` đặt nguyên nét đó lên đường 3D: dài bao nhiêu do tỉ lệ ô quyết định, đường có dài ra nét cũng không giãn. Muốn phủ đường dài hơn thì cho nhiều nét nối nhau lệch nhịp.
Dải dài hơn mọi nét trên ref (lụa quấn quanh beam) thì dùng `silkband`, `beamsilk`, hoặc tự viết kind với tỉ lệ 12–16, có một hai chỗ vặn: ở đó dải thắt lại và mép sáng đổi bên, đọc ra hai mặt của dải.

## Đo trước khi vẽ

```sh
python scripts/look.py stroke ref.png 815,405,90,75 905,500,75,105 --out net.png
python scripts/look.py cut ref.png 822,440 840,452
```

`stroke` tách năm bậc tông của từng nét và in dòng mã màu để thêm vào `brush.PAL` hoặc đưa thẳng vào `pal`. Chọn hộp ôm sát một nét, đừng lấy cả nền. `cut` cắt ngang nét: lòng có sạch không, mép nào sắc.

## Vẽ

Dùng loại có sẵn trong `paint.json`, `pal` là tên bảng hoặc năm mã màu tối → sáng:

| Loại | Hình | Lớp |
|---|---|---|
| `beampaint` | lòng ống: mây tách bậc, khe tối, màng quanh trục, bản sáng hai mép | `path`, họ `energy` |
| `bandpaint` | vài bản cọ to trên mặt ống | như trên, 5–7 dải quấn trục |
| `corepaint` | trục trắng to nhỏ, màng ôm ngoài, lưỡi rời | như trên |
| `silkpaint` | dải lụa, vòng: `strands`, `film`, `loose`, `fat` | `path` dọc đường cong hoặc cung vòng |
| `clawpaint`, `webpaint`, `nodepaint`, `fleckpaint` | lưỡi điện, mạch điện mềm, nút sáng, vụn nét | quad, `pick` |
| `refpaint` | nét trọn đồ lại từ vùng đã khai trong `style.json`; `up` dựng đứng nét, `pal` đổi bảng màu giữ bậc tông | `path` với `uv:"stroke"`, hoặc quad `radial` |
| `reftile` | thân dòng ghép liền: nhiều nét ref chồng trên mảng nền | `path` với `uv:"even"` |
| `boltpaint`, `hotpaint`, `thornpaint`, `raypaint` | sét, sét chẻ gốc, gai, tia mềm; xem mục Tia điện | quad đặt từ gốc tới ngọn, `pick` |
| `spindlepaint` | thoi lửa: ruột gần trắng, mảng ngoài mềm | quad, `velocity`, `pick` |
| `orbpaint`, `flashpaint`, `shardpaint`, `veilpaint` | quả cầu năng lượng, lóe, mảng lửa vụn, màn lụa hai sắc | quad; `veilpaint` đi với `path` |

Đây là điểm xuất phát. Dáng phải theo ref: tự viết hàm trong `tex/draw.py`.

```python
from paint import *
from brush import Canvas, PAL, anyswell, hexc, swell

@kind("lưỡi băng: thân sạch, đầu móc, màng ở chỗ rẽ", n=6)
def icetongue(g, i, N):
    P = PAL["lam"]
    C = Canvas(N, N, P[2], 0., wrap=False)
    C.styl(g, [(N*.3, N*.85), (N*.35, N*.5), (N*.55, N*.25), (N*.75, N*.3)], N*.06, P, .97, 1, lo=2,
           form=swell((0, 0), (.16, .75), (.32, 1), (.55, .3), (1, 0)))
    C.web(g, (N*.35, N*.5), (N*.5, N*.42), (N*.42, N*.36), N*.03, P[4])
    C.shine(.014, .05, (.35, .3), .85)
    return C.rgb, C.a
```

- `styl`: một nét ba mảng, sườn đậm rộng hơn, thân một tông, mảng sáng nhỏ lệch về mép sắc. `side` là phía của mép sắc.
- `lay`: một mảng đơn. `sharp` ±1 một mép sắc, 2 cả hai, 0 không mép nào; `lost` là mép kia mất trên bao xa; `form` là dày mỏng.
- `swell(...)` đặt dày mỏng bằng tay, `anyswell(g, thin)` lấy ngẫu nhiên. `web` là màng, `shine` loang rất nhẹ, chỉ dùng trong lòng hình.
- Hàm trả ảnh màu `(N, N, 3)` hay ảnh xám `(N, N)` đều được, ảnh màu tự đổi sang xám.
- `halo`, `shine` bán kính lớn không gọi: quầng và nhòe đặt ở lớp bằng `params.halo`, `params.blur`, xem [effect-json.md](effect-json.md#params-màu-quầng-nhòe-ánh-xoáy).

Lớp dùng nó ghi `ramp`, thêm `"paint": 0.5` tới `0.8` khi muốn riêng phần sáng của nét vượt lên HDR cho bloom bắt. Cao hơn thì mọi bậc tông cháy trắng và công vẽ mất hết.

## Tia điện và tia năng lượng

"Sét" không phải một thứ. Phóng ref 6 lần, xếp từng tia vào đúng loại rồi mỗi loại một texture, một lớp, một nhịp. Dùng chung một kiểu vẽ là ra cùng một dải gãy khúc phẳng ở mọi chỗ.

| Loại | Nhận ra bằng | Vẽ | Sống |
|---|---|---|---|
| sét dày | leo bậc thang về một hướng: khúc dài chạy gần đúng trục, khúc ngắn bẻ ngang, 7–9 góc, lệch khỏi trục dưới 1/10 chiều dài; gốc dày ngọn mảnh; góc phình có màng tam giác, mấu đi quá góc, nhánh mảnh bằng nửa thân, có chỗ khép thành ô rỗng | `boltpaint` với `steps` 8, `fat` .011, `bend` .1 | 0,15–0,3 s |
| sét uốn | lượn dài rồi gập gắt một hai chỗ, nhánh móc, gốc chìm trong quầng | `boltpaint` với `corners` 3, `sway` .13, `bend` .16 | 0,18–0,3 s |
| sét mảnh | một hai px, khúc thẳng, không quầng | `boltpaint` với `steps` 6, `fat` .0075, `glow` 0 | 0,15–0,35 s |
| sét nóng chẻ gốc | hai chân mảnh chập lại, ngọn phình như mũi giáo, viền san hô | `hotpaint` | 0,2–0,35 s, nguội dần |
| gai | chân rộng tan vào nguồn, thon một mạch, mút kim ngả màu | `thornpaint` | 0,3–0,5 s, co về gốc |
| tia mềm, tia lụa | màn trong loe dần, không mép, vài thớ sáng | `raypaint`; tia lụa thì `spread` .07, `strands` 9 | 0,5–1,3 s, gối nhau |

Nhìn một tia, trả lời đủ sáu câu rồi mới vẽ: **gốc** bám vào đâu, **thân** dày mỏng mấy lần, **chỗ gập** có gì, **nhánh** rẽ từ đâu và mảnh bao nhiêu, **đầu mút** nhọn hay chẻ hay tan, **quầng** rộng bao nhiêu và màu gì.

- **Vẽ trọn một tia trong một ô, chân ở đáy ô, rồi đặt tấm từ điểm này tới điểm kia trong 3D** (`at`, `to`, `len`, `wid`, `orient: radial`, `pivot: [.5, 0]`, `pick`). Đừng ghép sét từ `path` gãy khúc: mesh chia đều bề ngang nên góc nào cũng phẳng, không có màng, mấu, nhánh. `page.py build` nhắc lớp nào còn làm vậy.
- Tia dài hơn 3 m thì nối hai, ba tấm khác ô, điểm nối nằm lệch khỏi đường thẳng.
- Có lệnh làm sẵn: `form3d.py make strike` ra điểm đặt, `frame`, curve; chỉ cần thêm `tex` là ảnh `boltpaint`. `make bolt` là kiểu `path`, dành cho realistic.
- Lật ngẫu nhiên bằng `wid` âm; tám dáng thành mười sáu.
- Cỡ trên màn hình phải khớp số đo của ref. Đo bằng `sweep.py lines` của `vfx-bbox`. Sét ở ref dày 4 px mà bản dựng 12 px thì đẹp mấy cũng sai.
- Quầng của sét chỉ 4–6 px, một màu đậm. Loang rộng để bloom lo; vẽ quầng rộng vào texture thì tia nhòe thành ống neon.

| Thấy | Vì sao | Sửa |
|---|---|---|
| dải gãy khúc phẳng, bề ngang đều | `path` với texture một vạch | vẽ trọn tia bằng `boltpaint` |
| gập vài lần thật rộng, như chữ Z | ít góc, lệch trục quá xa, hai bên đều nhau | thêm `steps`; đặt cạnh crop ref đếm số góc |
| nét trong thân nguồn trông như chữ viết | dáng đứng rời, hướng ngang dòng, đậm đều | kéo dài 1,5 lần theo dòng, `asp` khoảng .4, `alpha` .6, bỏ dáng hình chữ Y |
| củ hành ở mỗi góc | màng và chỗ phình quá to | giảm `fat`, giữ tỉ lệ dày mỏng dưới 1:3 |
| mọi tia giống nhau dù khác màu | một texture cho nhiều loại | tách loại, mỗi loại một `kind` hoặc bộ tham số |
| ống neon | quầng rộng, thân đều | `glow` dưới 1, bề ngang đổi trong một khúc |
| thoi lửa có viền cam cứng như nhãn dán | mảng ngoài cũng mép sắc | mảng ngoài mềm, chỉ ruột sắc |
| gai nổi rời khỏi nguồn | chân gai đặc và sắc | cho chân mờ 25% ô, đặt gốc nằm trong lõi |

## Soát

`paint.py make` báo ô phẳng, ô chỉ khác độ sáng mà không đổi sắc, ô trùng nhau, lộ mối nối. Rồi tự nhìn `check.png` cạnh dải cắt từ ref.

| Thấy | Vì sao | Sửa |
|---|---|---|
| như sợi vải, như tóc | quá nhiều nét mảnh cùng cỡ | bỏ 70% số nét, tăng bề ngang gấp ba, để cỡ nét chênh 5 lần |
| như nhựa, như thủy tinh | các bậc tông cùng một sắc | xoay sắc 15–25° mỗi bậc |
| như củ hành | mảng sáng nằm chính giữa mảng tối | lệch mảng sáng về mép sắc, chỉ phủ phần bụng |
| đầu nét xơ như chổi | nhiễu lông cọ ở đầu nét | `form` về 0 ở hai đầu, `hair` dưới 0,08 |
| chấm chấm dọc sợi | sợi dưới 1,5 px trên màn hình, đẩy HDR | tăng bề ngang, giảm số sợi |
| rối mà vẫn phẳng | thiếu mảng lớn và khe tối | thêm 5–9 mảng lớn, 6–9 khe; đo lại bằng `look.py detail` |
| hiện đen trắng | lớp chưa có `ramp` | ghi `"ramp": "<id texture>"`; `page.py build` có nhắc |
| sai màu dù hình đúng | dải màu đo nhầm, hoặc hai sắc cùng độ sáng | sửa mã màu trong `tex/ramps.json`, hoặc tách hai texture |
| cháy trắng | `paint` hoặc `hdr` cao | hạ `paint`, giữ trắng cho lõi |
| sáng tối gắt hơn ref | nền quá tối | nâng nền lên bậc hai của bảng màu |
