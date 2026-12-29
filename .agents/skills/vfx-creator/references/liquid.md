# Nước, lửa dải, chất chảy: nhiều dòng tách rời, không phải một tấm

**Loại:** Cách làm, cho mọi chất chảy thành dải. Số của riêng nước ở [experience/water.md](experience/water.md).

Đọc khi dựng dải nước, dải lửa, dải năng lượng có lòng chảy, nước văng, bọt, hoặc khi dùng họ shader `water`, `splash`. Công thức gốc của mask chồng, tan, méo nằm ở [techniques.md](techniques.md). Có ảnh hoặc video ref thì đọc thêm [from-ref.md](from-ref.md) trước khi vẽ. Effect là nước hoặc có bọt thì đọc thêm [experience/water.md](experience/water.md): số đã dùng và lỗi đã gặp của nhát chém nước.

Mục: [Giờ tới và giờ rút](#giờ-tới-và-giờ-rút) · [Hình theo khung bằng trường khoảng cách](#hình-theo-khung-bằng-trường-khoảng-cách) · [Trong mờ và khúc xạ](#trong-mờ-và-khúc-xạ) · [Tông và quầng](#tông-và-quầng) · [Nước văng](experience/water.md#nước-văng) · [Mask cắt](#mask-cắt-từ-một-tấm-thành-nhiều-dòng) · [Bóng nổi](#bóng-nổi) · [Dòng riêng lệch cao độ](#dòng-riêng-lệch-cao-độ) · [họ `water`](#họ-water) · [họ `splash`](#họ-splash)

## Giờ tới và giờ rút

Vệt không hiện và tắt cùng lúc. Mỗi quãng đường có một giây nước **tới** và một giây nước **rút**: `born: [[phần đường, giây]…]`, `gone: […]`. Đuôi rút dần về phía đầu, chỗ mỏng đứt trước, chỗ trắng còn sau cùng.

- Đọc hai bảng đó từ ref: `closeup.py flow`.
- Tính ở đỉnh lưới rồi nội suy. Lưu vào ảnh 8 bit thì đầu nước chạy nhanh bị bậc thang.
- Sát giờ tới và giờ rút thì mép mòn vào trong (`wear`), nên hai đầu nhọn chứ không cụt.

## Hình theo khung bằng trường khoảng cách

Dùng khi dải là **hình chính của cả effect** và dáng ngoài đổi rõ mà giờ tới, giờ rút, `wear` và mask cắt chưa tả hết. Bình thường một dáng cộng bốn thứ đó là đủ. Bốn tới sáu dáng là nhiều, không cần đủ mọi khung của ref.

1. Trải phẳng dải ở từng khung: `closeup.py strip`. Đọc mép trên, mép dưới theo cột, thành mảnh `[cột, trên, dưới]`.
2. Vẽ mỗi khung thành **khoảng cách tới mép** (0,5 là mép), xếp mỗi khung một hàng: `water.py band`.
3. Shader trộn hai hàng liền nhau **rồi mới cắt ngưỡng**: mép đi từ dáng này sang dáng kia, không có bóng đôi.
4. Vì là khoảng cách nên có luôn viền, độ mềm mép, và chỗ cho vân ăn vào.

Ảnh band có bốn kênh, mỗi kênh một bản đồ xám: **R** chỗ trắng, **G** tông lớn, **B** khoảng cách tới mép phần nước dày, **A** khoảng cách tới mép ngoài. Giữa A và B là màng mỏng nhìn xuyên được. Chỉ có A thì mọi chỗ đều dày như nhau và dải thành tấm nhựa.

Khử răng cưa bằng **bề rộng một điểm ảnh trên mặt dải** (`length(vec2(dFdx(v), dFdy(v)))*wid`), không dùng `fwidth(khoảng cách)`. Ngay sống của một dòng mảnh, đạo hàm của khoảng cách bằng 0 nên điểm ảnh bật sáng lẻ tẻ thành hàng chấm.

Nét mỏng hơn bề mềm của mép thì shader ăn mất: nới thêm 1–2 đơn vị ở các khung cuối. Dải nhìn gần cạnh cũng phải nới, vì phối cảnh nén bề ngang.

Đường 3D lấy vòng tròn từ `arc.py fit`, rồi nắn theo điểm chấm trên ảnh bằng `closeup.py fit`, xem lại bằng `closeup.py ride`. Đo lệch **trên ảnh**, không đo trên mặt phẳng vòng: chỗ nhìn gần cạnh nổ số và đường bị gập.

## Trong mờ và khúc xạ

- Độ đặc đi theo tông: chỗ lam đặc 70–85%, chỗ trắng đặc 100%. Đặc đều là sơn.
- Nền phía sau lấy từ ảnh cảnh đã vẽ, lệch 10–16 px theo vân. **So depth trước khi lấy**: vật đứng trước mặt nước mà bị lấy vào thì viền nhân vật nhòe ra nước.
- `backColor` nhân nhẹ lam vào nền thấy xuyên qua. Tối quá thì nước thành khói.

## Tông và quầng

- Dải màu của lớp phải **trùng dải màu đã dùng để đọc ref** (`--ramp` của `trace.py`). Đọc bằng một dải, tô bằng dải khác nhạt hơn thì cả dải bạc màu dù texture đúng.
- Phải có bậc giữa: lam đậm, lam nhạt, gần trắng. Nhảy thẳng từ lam sang trắng là sọc vằn.
- Chỉ cộng sáng thì quầng lam trên cát vàng ra màu kem. Chỉ phủ alpha thì ra sương xám. Lấy alpha khoảng 0,6 của phần quầng, phần còn lại cộng.

## Mask cắt: từ một tấm thành nhiều dòng

Nước mỏng không mờ đi mà **thủng**: lỗ dài hình hạt thóc mở ra giữa màng, lan rộng, phần còn lại co thành dây, dây đứt. Nhìn ref thấy nền lọt qua giữa hai dòng trắng là phải có lớp này.

- Ảnh `wt-clip` (`water.py tiles`): ô Worley kéo dài 5 lần theo dòng chảy. **R** là khoảng cách tới vách ô, **G** là số riêng của ô.
- Mỗi ô một giờ mở: `mở = smoothstep(0, w, tuổi - trễ - lệch*G)`. Lỗ là chỗ `R` lớn hơn nửa bề dây.
- Giờ mở phải **chuyển dần dọc dòng chảy** qua ranh hai ô. Để nhảy bậc thì màng bị cắt thẳng ngang như kéo cắt.
- Mask chạy chậm hơn sợi một chút (0,9 lần) để lỗ đi cùng nước mà vẫn đổi hình.
- Mép lỗ cũng là mép nước: có viền sáng riêng. Trong lỗ chừa lại màng rất mỏng (0,2–0,35) ở lúc đầu, về sau thủng hẳn.
- Chỗ khuôn ref đã có lỗ thật (mục [Kéo thẳng ref rồi suy ra texture](from-ref.md#kéo-thẳng-ref-rồi-suy-ra-texture)) thì để ref quyết, mask chỉ thêm ở quãng ref bị che và ở nhịp giữa hai khung.

## Bóng nổi

Mỗi dòng nước tròn như ống. Lấy độ cao (sợi, khoảng cách tới mép, khoảng cách tới vách lỗ) ở điểm đang xét trừ đi độ cao ở điểm lệch ra ngoài 6 mm: dương là sườn hứng sáng, âm là sườn khuất. Cộng nhẹ vào tông (±0,15), chỗ rất dốc thêm đốm bóng. Tắt dần ở nơi nhìn gần cạnh.

## Dòng riêng lệch cao độ

Một mặt phẳng có vẽ đẹp tới đâu thì xoay camera vẫn là một mặt phẳng. Tách hai tới ba dòng rõ nhất trong lòng dải thành **lớp riêng**, rồi kéo chúng về phía máy quay dọc tia nhìn 5–13 cm ở giữa, 0 ở hai đầu:

`P' = C + (P - C) * (1 - k / |P - C|)`, `C` là vị trí camera ref.

Ảnh ở góc ref không đổi một điểm nào, xoay đi thì dòng tách khỏi tấm rồi nhập lại, đúng cảm giác bện. Làm bằng `closeup.py lift`.

## Họ `water`

Cho `mesh: "path"` có `band`. Năm ô: `main` hình theo khung, `mask` sợi, `foam` bọt, `warp` nhiễu méo, `clip` mask cắt (không bắt buộc). `flowCurve` là quãng nước đã trượt (m), `heatCurve` là độ nóng trắng.

| `params` | Bốn số | Mặc định |
|---|---|---|
| `body` | tầm trường khoảng cách (m), độ đặc của màng, bề mềm mép (m), tương phản sợi | `.1, .78, .008, .7` |
| `wave` | cỡ gợn, gợn dọc, gợn ngang (m), lớp sợi hai nhanh gấp mấy | `.6, .1, .01, 1.6` |
| `tile` | một ô sợi dài, rộng; một ô bọt dài, rộng (m) | `2, .6, .6, .4` |
| `wear` | giây mọc, giây tan, mòn từ mép (m), sợi ăn sâu vào mép (m) | `.02, .05, .05, .04` |
| `lip` | viền trắng rộng (m), độ sáng, giây còn nóng sau khi nước tới, độ bọt | `.016, .38, .03, .7` |
| `back` | khúc xạ (px), phần nền thấy qua, cuối đường loãng dần từ, tới (phần đường, 0 là tắt) | `14, .8, 0, 0` |
| `aura` + `auraColor` | quầng loang ra ngoài (m), độ đậm, loang vào lòng (m), đỉnh cách mép ngoài tấm (m) | |
| `veil` | lòng trong dần từ, tới (m tính từ đỉnh), còn đặc bao nhiêu, mép trong rách sâu thêm mấy lần | |
| `clip` | giây lỗ đầu mở (tính từ lúc nước tới), lỗ cuối trễ thêm, nửa bề dây còn lại (m), màng còn trong lỗ | `99, 0, .01, .3` (tắt) |
| `cut` | một ô mask dài, rộng (m), tốc độ so với sợi, giây một lỗ mở hết | `1.6, .5, .9, .12` |
| `relief` | bóng nổi theo sợi, theo mép dòng, đốm bóng, bề lấy mẫu (m) | `.6, .5, .6, .006` |

Bộ số đã chạy đẹp cho nước: [experience/water.md](experience/water.md#trắng-tông-quầng).

## Họ `splash`

Cho `mesh: "quad"`, `frame.run` là số bước của một dáng, `frame.blend: true`.

| `params` | Bốn số |
|---|---|
| `body` | tầm trường (phần ô), độ đặc của màng mỏng nhất, bề mềm mép (có `drift` thì tối đa chừng hai điểm ảnh màn hình), tương phản |
| `drift` | tầm trôi của kênh G B (phần ô), độ cong đường trôi. Hai số. Có nó thì `main` là ảnh dữ liệu bốn kênh |
| `wave` | méo (phần ô), mòn thêm lúc già (nhân với `dpx`), bề viền, độ trắng viền |
| `tile` | cỡ nhiễu dọc, ngang, tốc độ trôi, nhiễu làm lệch tông bao nhiêu (0 là mặc định .7) |
| `back` | khúc xạ (px), phần nền thấy qua, mòn đều từ mép (1) hay ăn theo sợi (0) |
| `aura` + `auraColor` | quầng loang ra (cùng đơn vị với tầm trường), độ đậm, dồn về gốc tấm bao nhiêu, gốc trong hơn bao nhiêu |

`frame.empty: true` khi bước cuối của mọi mảng thật sự trống (`foam.py take` tự ghi, theo số đo): bộ kiểm hiểu lớp tự hết hình, không cần mờ alpha.

Trắng trên màn hình theo HDR của màu, đo qua tonemap của runtime: 0,7 ra 218, 0,8 ra 229, 1 ra 234, 1,3 ra 237, 1,9 ra 240, 4 ra 244. Đo chỗ trắng nhất của ref rồi tra ngược, đừng để mọi thứ trắng ở mức cao nhất.

Lưỡi nước cầm tay, đuốc, kiếm năng lượng: `quad` + `orient: "held"` + `points[].pose`. Trục dài khóa theo tay, mặt quay về mắt, viền sôi bằng flipbook sáu bước, tan bằng `dpx` với `back` số thứ ba là 1. Mesh thấu kính ở đây xoay ngang là thành sợi chỉ.
