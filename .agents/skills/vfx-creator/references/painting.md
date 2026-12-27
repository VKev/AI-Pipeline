# Vẽ texture cho effect

**Loại:** Cách làm.

Đọc khi vẽ texture cho part được giao `draw`.

Bước Texture của trang chung đã nói part nào vẽ (`draw`), dùng chung, lấy trong kho hay để shader. File này là cách vẽ. Làm **chủ động**, không đợi người dùng nhắc: hình người xem nhận ra thì phải vẽ cho đúng effect đang làm. Lớp vẫn mượn hình chính trong kho thì ghi `note` là vì sao, `page.py check` hỏi mục này.

**Texture luôn xám**: R là vị trí trên dải màu, A là độ phủ, import tuyến tính. Màu nằm ở `params.ramp` của lớp. Phong cách stylized thì đọc [stylized-painting.md](stylized-painting.md) trước mục dưới.

Mục: [Cách làm](#cách-làm) · [Các loại có sẵn](#các-loại-có-sẵn) · [Tự viết một hình](#tự-viết-một-hình) · [Luật của hình vẽ riêng](#luật-của-hình-vẽ-riêng)

## Cách làm

1. **Đọc lại quyết định** bằng `page.py brief INPUT_DIR CHG`: `outline`, `stroke`, các bậc xám, tỉ lệ ô, lưới. Phóng ref 4–8 lần để kiểm lại. Dải màu cần đo thêm thì:

   ```sh
   python scripts/paint.py palette ref.png 1010,220,420,330 --back 60,60,200,120 --n 5
   ```

   In ra mã màu, tỉ lệ, số HDR tuyến tính và một `params.ramp` để dán vào lớp.
2. **Chọn cách vẽ** cho từng hình:

   | Tình huống | Cách |
   |---|---|
   | Hình thuộc loại hay gặp | `paint.py` với loại có sẵn, chỉnh tham số |
   | Dáng riêng, phải giống ref | đồ nét bằng `trace_puff.py`, mục "Đồ nét từ ảnh ref" trong [textures.md](textures.md) |
   | Không loại nào hợp | tự viết một hàm trong `tex/draw.py` bằng các cọ của `paint.py` |
   | Khói, lửa realistic | `real-*`, hoặc mô phỏng rồi render ra lưới ô |

3. **Khai** trong `tex/paint.json` cạnh `effect.json`:

   ```json
   {"draw": "draw.py",
    "textures": [
      {"id": "chg-strand", "kind": "strand", "comp": "CHG", "seed": 3, "style": "braid", "why": "Dải hút trong ref bện nhiều sợi."},
      {"id": "hit-spike", "kind": "spike", "comp": "HIT", "seed": 7, "bend": 0.12, "torn": 4, "why": "Gai trong ref cong và rách ở thân."},
      {"id": "hit-ring", "kind": "ring", "comp": "HIT", "seed": 9, "strands": 6, "broken": 0.5, "why": "Vòng sóng nhiều sợi, hở một phía."}
    ]}
   ```
4. **Vẽ và soát**:

   ```sh
   python scripts/paint.py kinds
   python scripts/paint.py make fx/tex/paint.json
   ```

   Mở `tex/check.png`: nền tối, nền sáng, một ô phóng to (hoặc lát ba lần), và 64 px. Máy báo hình chạm mép ô, lộ đường ghép, tròn hoặc đối xứng như máy vẽ, ô giống nhau, một tông phẳng.
5. **Chê rồi vẽ lại.** Đặt cạnh ảnh ref cùng cỡ. Bản đầu gần như luôn quá đều và quá sạch: đổi `seed` để chọn dáng, tăng độ cong, thêm nhánh, cho vài ô khác hẳn. Tối thiểu hai vòng cho hình chính.
6. **Gắn vào lớp**: `tex.main` là id vừa vẽ, `params.ramp` là dải của bước Texture hoặc `"<id texture>"` khi hình được đổi từ màu sang xám. Id trùng với kho thì bản vẽ riêng thắng. Trang nhúng luôn texture; `page.py spec` trả lại cả thư mục `tex/`.

## Các loại có sẵn

| Loại | Dùng cho | Lớp |
|---|---|---|
| `flash` | sao lóe ở nòng, điểm trúng | billboard, `pick` |
| `spike` | gai mọc từ điểm chạm | `radial`, pivot chân |
| `leaf` | lưỡi sáng, cánh năng lượng | `radial` hoặc `velocity` |
| `needle` | tia bay | `velocity` |
| `ember`, `shard` | đốm, mảnh năng lượng | billboard, `pick` |
| `bolt` | sét dạng tấm, ô cao gấp đôi rộng | `radial`; sét 3D thì dùng `path` + `strand` style `line` |
| `puff`, `flame` | khói, lửa vẽ tay | billboard nhiều cụm; `flame` pivot chân |
| `orb` | quả cầu năng lượng | billboard |
| `haze`, `spray` | bụi mềm, bụi hất | billboard, `upright` |
| `ring`, `shock` | vòng sóng sợi, vành khói | `face` hoặc `ground` |
| `circle`, `rune` | vòng phép, ký tự bay | `face`; `rune` là billboard |
| `crack` | vết nứt cháy | `ground` |
| `swirl` | vệt xoáy quanh lõi | billboard có `spin` |
| `strand` | mặt cắt dải: `braid` dải bện, `shell` vỏ, `core` lõi, `line` sợi | họ `energy`, `mesh: "path"` |
| `flow` | vân chảy ghép liền | ô `erode`, `warp` của họ `energy` |
| `hexes` | lưới lục giác | mesh `tube`, `sphere` |
| `refpaint` | nét đồ lại từ ảnh ref, mỗi ô một nét trọn; cần `style.json` | `path` + `uv:"stroke"`, quad `radial` |
| `reftile` | thân dòng ghép liền từ các nét ref | `path` + `uv:"even"` |
| `liftcut`, `liftstrip` | mảnh rời, dải sương lấy thẳng từ nét ref, xem [lifting.md](lifting.md) | quad `radial`, `random`; `path` + `uv:"stroke"` |
| `silkband`, `beamsilk` | dải lụa, dải quấn tia; bậc màu đo trên ref | `path` + `uv:"stroke"` |
| `beambody`, `beamdash` | thân tia ghép liền, vệt sáng rời trong tia | `path` + `uv:"even"`, `"stroke"` |
| `softburst` | lóe tâm trắng, chùm tia mềm | billboard, `pick` |

Một texture vẽ cho hình 3D của riêng effect (vỏ ôm thân, sàn đóng băng) thì tính màu theo **toạ độ 3D của điểm ảnh**, không theo u, v: chỗ nối hai mảnh tự khớp và nét không bị méo ở chỏm.

Tham số của từng loại xem bằng `kinds`. Texture nhiều ô được vẽ song song, hình ra không đổi. Thử nhiều bộ số cùng lúc: `paint.py try`. Mỗi loại nhận `seed`, `grid`, `frames`, `cell` (cạnh dài một ô, px).

## Tự viết một hình

`tex/draw.py`. Mỗi hàm vẽ một ô `N`×`N`, trả `(r, a)`; `g` là bộ ngẫu nhiên có hạt giống, `i` là số ô.

```python
from paint import *

@kind("tinh thể băng gãy, gân sáng lệch", foot=True, n=6)
def icicle(g, i, N, bend=.1):
    c = np.zeros((N, N), np.float32)
    x, b = N / 2, N * g.uniform(-bend, bend)
    P = [(x, N * .98), (x + b, N * .55), (x + b * .4, N * .06)]
    stroke(c, P, N * g.uniform(.12, .2), .5, g, .12, shape=lambda u: (1 - u) ** .8)
    stroke(c, [(x - N * .02, N * .9), (x + b * .8, N * .5), (x + b * .4, N * .15)], N * .02, 1, g, .4)
    return lines(glow(c, N * .006, N * .03), foot=True)
```

Cọ dùng được: `stroke` (nét hai mép gợn khác nhau, bề rộng theo `shape(u)`), `outline` + `fill` (múi méo), `curve`, `wobble`, `around`, `glow`, `noise` (ghép liền, kéo dài được), `polar` (cuốn thành vòng), `bleed` (chống viền đen cho hình đặc), `lines` (đóng gói hình nét sáng), `frame`.

## Luật của hình vẽ riêng

- Ba tông trở lên trong một hình: rìa tối, thân, lõi. Một tông thì tô màu gì cũng phẳng.
- Nét dày mỏng trong cùng một nét; hai mép không song song.
- Mỗi lưới ô có dáng dài, dáng ngắn, dáng gãy. Tám ô chỉ khác nhau độ cong thì vẫn là một hình.
- Chân gai, lửa, bụi hất chạm đáy ô. Các mép còn lại chừa trống.
- Chi tiết bên trong hình chính phải đọc được: mảng to, khe tối, vài nét nhấn. Loang đều từ tâm ra rìa là texture trống.
- Dải và vân ghép liền theo u. Vòng vẽ bằng `polar` hoặc `circle_line` để không lộ mối nối.
- Nhìn được ở 64 px. Chi tiết nhỏ hơn thế là công cốc ở camera game.
- Không vẽ sẵn quầng, nhòe vào hình: đó là việc của shader (`params.halo`, `blur`, `fall`), để chỉnh được và để nét còn sạch khi phóng to.
