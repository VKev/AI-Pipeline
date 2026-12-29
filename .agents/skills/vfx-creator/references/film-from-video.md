# Phim: dựng effect 3D từ chính video của người dùng

**Loại:** Cách làm.

**Lựa chọn cuối, cho từng lớp một, không bao giờ cho cả effect.** Cách mặc định là [layers.md](layers.md): tách lớp, mỗi lớp một hình vẽ, biến đổi bằng nhiễu và thời gian. Chỉ đọc tệp này khi đủ cả năm điều:

1. ref là video **của chính người dùng**;
2. đã tách tới lớp nhỏ nhất và đang nói về đúng **một** lớp;
3. lớp đó đã dựng thử bằng nhiễu, thời gian, nhiều hạt lệch giờ, nhìn thấy còn thiếu gì và ghi được vào `whyFrames`;
4. thứ còn thiếu là hoa văn riêng không theo luật nào (ký hiệu nhiều vòng, một khung nổ đặc biệt), không phải lửa, khói, bụi, bọt, vệt sáng;
5. người dùng chấp nhận lớp đó chỉ đúng một nhịp, một góc, không đổi dáng được. Không chắc thì hỏi.

Mất: khả năng đổi dáng, kéo dài, đặt nhiều bản cạnh nhau, nhìn từ góc khác. Hay kéo theo: người và vật khác dính vào hình, lỗ ở chỗ bị che, quầng mang nét của lớp dưới. Luôn báo tờ nào nhấc từ video.

Hay gặp hơn là chỉ cần **một** khung rõ nhất làm khuôn để vẽ một hình tĩnh: [lifting.md](lifting.md).

Mục: [Cách nghĩ](#cách-nghĩ) · [Mỗi thứ thuộc mặt nào](#mỗi-thứ-thuộc-mặt-nào) · [Các bước](#các-bước) · [Mặt khác](#mặt-khác) · [Hàm dùng lại](#hàm-dùng-lại) · [Lỗi đã gặp](#lỗi-đã-gặp)

## Cách nghĩ

1. **Video là một bức ảnh phẳng của nhiều vật ở nhiều độ sâu.** Việc của bạn là trả từng điểm ảnh về đúng vật của nó, rồi đặt vật đó vào đúng chỗ trong không gian.
2. **Một điểm ảnh chỉ thuộc MỘT lớp.** Trong video, nửa sau của vòng sàn nằm chồng lên chân tia laser, chân lửa, chân khói. Lớp đứng ôm luôn phần đó thì ở góc ref trùng khít, không ai thấy; xoay ra là có một tấm dựng đứng mang hình cái sàn.
3. **Thứ dính sàn thì nằm sát sàn, ở mọi góc.** Nhìn thấp nó dẹt thành một vệt: đó là đúng. Đừng dựng tấm đứng, ụ sáng hay mặt nhô để "bù".
4. **Góc ref không chứng minh được gì về 3D.** Một phim sai độ sâu vẫn khớp từng điểm ảnh ở góc ref. Muốn biết đúng sai phải nhìn **từng lớp đứng một mình** và nhìn **từ góc khác**.
5. **Thấy sai thì tìm đúng lớp trước, sửa sau.** Bật từng lớp một ở góc sai, mở tờ phim của lớp đó ra xem, rồi sửa ở bước tách phim. Đừng chỉnh độ mờ, góc xoay để che.

## Mỗi thứ thuộc mặt nào

Hỏi: *camera đi vòng quanh thì nó ở yên trên sàn, đứng tại chỗ, hay luôn trông như cũ?*

| Thứ thấy trong video | Mặt | Trong `film.json` | Khi nhìn từ trên |
|---|---|---|---|
| vòng ký hiệu, vòng sóng, vũng sáng, vết nứt, vết cháy, ánh hắt lên sàn | sàn | `face:"floor"`, `z:"fit"` | tự đúng |
| ký hiệu **bay lơ lửng** thật (thấy bóng, thấy khe hở với sàn) | mặt ngang ở độ cao h | `face:"floor"`, `y:"fit"` | tự đúng |
| tia laser, cột sáng, tia sét | tấm đứng | `face:"stand"`, `with` phim sàn | thêm `top:true` |
| lửa cháy trên sàn | không làm phim: nhiều lưỡi lửa, xem [layers.md](layers.md) | | tự đúng |
| sương, quầng, hơi phía sau | không làm phim: `fall` hoặc cụm khói có `curl` | | tự đúng |
| vỏ nổ rách, vỏ điện, chùm gai, sét quanh lõi | tấm quay về camera, 2–3 lớp lệch sâu | `card` ở bước 3D | tự đúng |
| quả cầu, vỏ đá: vật đặc, kín | mặt cầu | xem [Mặt khác](#mặt-khác) | vỏ kín |
| vành khói thấp | dải cong ôm trục | xem [Mặt khác](#mặt-khác) | vành kín |
| hạt, tia bắn, đá | không làm phim: hạt 3D | `foam.py`, `camera.py lift` | tự đúng |

## Các bước

Chạy ở thư mục skill, `TAM` là thư mục tạm. Windows thì đặt `PYTHONUTF8=1` trước.

**1. Trích khung, giải camera.** Khung PNG đúng cỡ gốc, đếm từ 000. Đừng trích bằng `ffmpeg` trần: nó đếm từ 1 và có video bị nhân đôi khung đầu, mọi mốc giây sau đó lệch một hai khung. Có vòng nằm sàn, có người: `camera.py solve`. Không có thước đo nào mà có đá văng rồi rơi: `camera.py fall` (trọng lực là thước). Thêm được vòng nằm sàn thì thêm, vì chỉ có đá thì camera lệch chừng 15%, thêm một vòng còn chừng 12%, hai vòng còn dưới 10%.

```sh
python ../vfx-bbox/scripts/frames.py ref.mp4 TAM/khung        # mọi khung, đếm từ 000
python scripts/camera.py fall TAM/roi.json --size 1280 678 --fps 30 --start 160 --origin 635,391 --ring 561,342,150,98 -o TAM/camera.json
```

**2. Viết cấu hình.** `python scripts/film.py init TAM/film.json`, rồi điền: `zero` là khung ứng với giây 0 của effect, `plate` là các khung chưa có effect, `films` xếp **từ xa tới gần camera**.

```json
{"frames": "khung/%03d.png", "camera": "camera.json", "fps": 30, "zero": 13, "plate": [2, 14],
 "films": [
  {"id": "vong_khoa", "name": "Vòng khóa", "face": "floor", "at": [0,0,0], "r": 2.2, "z": "fit", "fill": "rings", "hide": [0.3, 6], "frames": [60, 112]},
  {"id": "laser", "name": "Cột laser", "face": "stand", "with": "vong_khoa", "at": [0,0,0], "w": 1.9, "h": 5.5, "clean": 1.3, "top": true, "frames": [60, 112]}]}
```

**3. Kiểm camera bằng sàn.** Trải ảnh lên sàn, nhìn từ trên:

```sh
python scripts/film.py flat   TAM/film.json TAM/flat.jpg --at 60,104
python scripts/film.py height TAM/film.json --at 60,104
```

- Vòng của effect **tròn** và song song với vòng xanh: camera đúng. Ra hình bầu dục: giải lại camera, đừng đi tiếp.
- Tròn mà **lệch tâm về sau**: `height` in hai cách giải thích, "cao h m" và "dời tâm z m". Một góc quay không phân biệt được hai cách. Là thứ dính sàn thì **dời tâm**, `z:"fit"`.

**4. Tách thử, nhìn từng phim một mình.** Đây là bước hay bị bỏ, và là bước cứu cả effect.

```sh
python scripts/film.py peel TAM/film.json TAM/peel.jpg --at 60,98,104
```

| Nhìn ô nào | Phải thấy | Không phải thì sửa |
|---|---|---|
| ô phim đứng | chỉ có tia | còn nửa vòng ở chân: tăng `clean` (m), hoặc khoanh `owns` |
| ô phim sàn | đủ vòng, không có vệt tia | còn vệt: tăng nửa bề rộng trong `hide` |
| ô ghép lại | giống khung video | sáng hơn: hai phim cùng ôm một chỗ. Tối hơn: chưa phim nào nhận chỗ đó |
| ô lệch x4 | gần đen, trừ chỗ thuộc lớp khác | |

`fill`: hoa văn lặp theo vòng (nét đứt, bốn cung) dùng `rings`; vũng, vết nứt dùng `spin`; chớp ngắn không lặp dùng `none`.

**5. Ra tờ phim, dán vào effect.**

```sh
python scripts/film.py make TAM/film.json TAM       # TAM/tex, TAM/mesh, TAM/layers.json
```

Trong `effect.json` (có từ `page.py start`):

- `cameras.game` lấy nguyên khối `camera` của `camera.json`. Khác nhau một chút là phim không trùng ref.
- Dán các lớp của `layers.json` vào `layers`, điền `comp`, `tier`, `phase`, `job`. Lớp in trước nằm xa hơn.
- `components[].at` là tâm thật của component, sát chỗ nó chạm sàn. Lệnh soi xoay quanh điểm này; để ở giữa trời thì effect chạy khỏi khung.

Rồi `page.py build`. "Lệch màu" trên 12/255 thường là một tờ chứa hai màu ở cùng độ sáng: tách làm hai phim.

**6. Soi khi đã dựng.** Đúng thứ tự này, sai ở đâu dừng ở đó:

```sh
python scripts/orbit.py pair  TAM/effect.json TAM/RA.html TAM/a.jpg --at 1.6,3.1 --ref "TAM/khung/%03d.png" --fps 30 --zero 13
python scripts/orbit.py solo  TAM/effect.json TAM/RA.html TAM/b.jpg
python scripts/orbit.py sheet TAM/effect.json TAM/RA.html TAM/c.jpg --at 1.6,3.1 --views 0,45/8,30/5,210/5,90/20,180/30,0/84 --zoom 1.6
```

- `pair`: trên là bản dựng, dưới là video, cùng giây.
- `solo`: từng lớp một mình ở ba góc: ref, sát sàn, từ trên. Lớp nào mang hình của vật khác là hỏng. Dòng `NGHI` là máy nhắc: tấm đứng có cùng nét với tờ sàn. Chỗ nối cố ý (chân khói tan lên sàn) cũng bị nhắc, nhìn rồi ghi vào `solo.off`.
- `sheet`: **luôn có hàng sát sàn 5–8°**. Tấm đứng sai, khe hở, chân cắt phẳng chỉ lộ ở đó.
- Đoạn chớp và đoạn khối này nhường chỗ khối kia: xem **từng khung**, lỗi hay chỉ sống một tới ba khung.

**7. Chấm rồi đưa lên trang.** `python scripts/grade.py TAM/effect.json TAM/RA.html INPUT_DIR TAM/cham` chạy mọi phép đo cùng lúc. Nhìn ảnh, ghi `angles[].ok/off` và `solo.ok/off`, rồi `publish`.

**Xong khi** `pair` không chỉ ra được chỗ khác bằng mắt, `solo` sạch, và không hàng nào của `sheet` có tấm dựng đứng, khe tối hay cạnh phẳng.

## Mặt khác

`film.py` chỉ làm sàn và tấm đứng. Các mặt dưới viết mã riêng, `import film` để dùng lại hàm.

Công thức chung: với mỗi ô của tờ phim, tính điểm 3D của nó trên mặt, chiếu về ảnh bằng `Camera.px`, đọc màu ở đó (`Video.look`), tách độ phủ (`thin`), rồi `atlas` ra tờ.

| Mặt | Điểm 3D của ô (u, v) | Phải nhớ |
|---|---|---|
| **lửa đứng trên sàn** | tấm đứng qua **tâm vũng**, từ y = −0,05 lên | Vẽ **sau** sàn: lửa đứng ở tâm thì che nửa sau của vũng. Dưới mép vũng giữ đúng điểm ảnh video, thon dần rồi tan. Camera thấp thì phần chân đó thành cái bệ trắng: làm bản thứ hai có chân soi gương từ thân lửa, bo tròn, trắng dần, đổi bằng `sight.flat:[15,25]` và `sight.up:[15,25]` |
| **sương, quầng phía sau** | tấm sau tâm, `rig` quay theo camera | Vẽ **trước** vũng. Dưới mép vũng thì cho tan trong 0,5 m. Kéo màu ở mép xuống tới sàn là ra một khối đáy phẳng |
| **vòm vừa bùng** | như trên | Đáy vòm bị sàn sáng che nên phim có lỗ hình vòm. Thêm một tờ nối đáy, vẽ **sau** sàn, chỉ hiện khi camera thấp: `sight.flat:[16,28]` |
| **quả cầu, vỏ** | hướng (θ, φ) từ tâm, bán kính đo từng khung | Lưới to hơn hình 10% để viền rách do độ phủ cắt, không phải do lưới. Phim chỉ đúng quanh góc ref khoảng 20°: khối đặc thêm vỏ kín 360° ghép từ các bản xoay của mảng thấy được, đổi bằng `sight.near`, `sight.away`; lửa, hơi cho mặt có phim quay theo camera bằng `rig`. Xem tờ phim có hình tới góc nào rồi mới lấy mảng ghép |
| **vành khói** | dải cong ôm trục, chân ở sàn | Nhìn từ trên đổi sang vành kín bằng `sight.up`. Đáy dải tan lên sàn bằng một tờ sàn mỏng |
| **tia sét, sợi mảnh ngoằn ngoèo** | tấm nhỏ ở đúng độ sâu | Đọc tọa độ từng khúc ở từng khung, tô mặt nạ theo **đường gấp khúc** rộng 4–5 px. Khoanh bằng ô vuông thì cắt cụt tia và dính theo mẩu vũng |

Ở mọi mặt:

- **Mỗi mặt một nhóm tờ, tách thêm chỉ khi hai màu khác nhau ở cùng độ sáng**, vì một dải màu không chứa nổi cả hai. `carry` ghi part nào nằm trong tờ nào.
- **Phim ở giây nào thì đúng khung đó.** Lệch một khung là vỏ và lửa không còn khớp lỗ. Vật trượt cùng nhau (vòng và laser) dùng chung một `track`.
- **Mép ngoài khung hình** không có dữ liệu: cho tan trong khoảng 6–12% bề ngang.
- **Khung nổ nhiều màu** (tím, hồng, cam, vàng cùng độ sáng): ba tờ xám đỏ, lục, lam; tờ đầu `alpha`, hai tờ sau `add`. Chỉ đáng cho một hai khung.
- **Đừng thêm hình video không có.** Phần suy ra (lưng, chân, đáy) lấy từ chính hình bên cạnh nó, và ghi vào `off` là suy ra.
- Vân ở rìa màn hình: lấy khung video trừ đi bản dựng đã tắt hậu kỳ rìa, phần dư là phim cho `edge` (xem `screen.py` của `vfx-parts`).

## Hàm dùng lại

| Hàm trong `film.py` | Việc | Vì sao phải có |
|---|---|---|
| `dec`, `enc` | đổi giữa màu màn hình và ánh sáng mà trang trộn | trộn và tách độ phủ ở thang màn hình thì quầng thành tấm đục |
| `thin(V, nền)` | độ phủ nhỏ nhất mà vẫn ra đúng màu | quầng không che thứ nằm sau nó. Trần 0,5: để 0,9 thì vùng nhạt bị xám bẩn |
| `ringfit` | tìm độ cao hoặc tâm làm các vòng khít nhất | đúng tâm thì độ sáng trung bình theo bán kính đổi gắt nhất |
| `turns`, `turned` | mỗi bán kính tự tìm nhịp lặp rồi lấp chỗ khuất | ba vòng xoay khác tốc độ, không có một góc xoay chung |
| `bridge` | nối quầng trơn qua chỗ khuất | lấy trung vị theo bán kính thì để lại khía tối |
| `spin` | lấp sàn bằng chỗ cùng bán kính, nối theo nhiễu | soi gương thẳng ra hình đối xứng, kính vạn hoa |
| `clean` | thay đoạn chân bị dính sàn bằng đoạn sạch ngay trên | |
| `atlas` | đóng tờ xám, đo dải màu theo tuổi | xám = trung bình của kênh sáng nhất và trung bình ba kênh, để quầng nhạt không trùng độ xám với vạch đỏ gắt |

Độ nghiêng của tia lúc đang quét: thử từng góc, góc nào làm các hàng ảnh **chồng khít nhất** (tổng bình phương hiệu của hàng trung bình lớn nhất) là góc đúng.

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| xoay ra có hai bộ vòng, một bộ đứng | phim laser ôm luôn nửa vòng phía sau | `clean`, rồi xem `peel` |
| tấm sáng đứng 90° trên vũng | thêm ụ sáng cho đỡ dẹt; tờ sương ôm nửa sau của vũng | bỏ ụ sáng, trả nửa vũng về sàn |
| vũng phồng lên như cái nắp | đặt vòng lên mặt nhô để tâm khớp | mặt phẳng ở y = 0, dời tâm |
| khối sương đáy phẳng, có đường vòng cung | kéo màu ở mép vũng thẳng xuống sàn | cho tan dần dưới mép |
| khe đen hình vòm lúc vừa bùng | đáy vòm bị sàn sáng che ở góc ref | tờ nối đáy, vẽ sau sàn, chỉ hiện khi camera thấp |
| viền tối giữa lửa và vũng ở góc ref | vẽ lửa trước vũng, mép vũng đè lên chân lửa | vẽ lửa sau sàn, chân lấy đúng điểm ảnh video |
| tia sét cụt, đáy phẳng | mặt nạ hình ô vuông | mặt nạ theo đường gấp khúc |
| tia sét in trên sàn | vật trong không khí chưa được tách ra khỏi sàn | tách trước khi trải sàn |
| vũng có hai thùy, nửa xa sáng hơn | quầng tròn trên màn hình không tròn trên sàn | nửa xa không cho sáng quá nửa gần 1,1 lần |
| đường nối thẳng trên sàn | mặt nạ chỗ thấy được có mép cứng | làm mềm mép 3% bề ngang trước khi nối |
| quầng quanh ký hiệu cháy đỏ, bẩn | quầng nhạt và vạch gắt cùng độ xám | cách tính xám của `atlas`; hoặc tách hai phim |
| vỏ sau xoay ra rỗng | nửa vỏ cộng cầu lót, tấm khói dựng ở hông | đều đã thử và hỏng: vỏ kín 360° |
| lớp che đen thứ phía sau | giảm độ phủ của lớp đục | `thin` ở thang của máy vẽ, đừng nhân độ mờ |
| máy báo 0 lỗi mà mắt thấy hỏng | phép đo gộp cả component, lỗi nằm trong một lớp | `solo`, và hàng sát sàn của `sheet` |
| sửa góc này, góc ref xấu đi | đổi thứ tự vẽ hoặc cắt phim mà không so lại | `pair` sau **mỗi** lần sửa |
