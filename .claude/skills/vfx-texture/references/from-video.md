# Lấy hình từ ref: cắt đúng một part, hoặc tìm ô nhiễu đang chạy

**Loại:** Cách làm. Số ghi *(KN: fire arrow)* là Kinh nghiệm từ một effect lửa stylized dựng theo video 30 hình mỗi giây.

Đọc khi có ref mà phải quyết texture lấy từ đâu, khi bản dựng đủ lớp đúng nhịp mà nhìn vẫn là effect khác, hoặc khi một part mỗi khung một hình khác.

Mục: [Thứ tự](#thứ-tự) · [Một hình hay nhiễu](#một-hình-hay-nhiễu) · [Nhiễu giả](#nhiễu-giả) · [Cắt đúng một part](#cắt-đúng-một-part) · [Nắn thẳng](#nắn-thẳng) · [Bản đồ cháy](#bản-đồ-cháy) · [Part nhiễu](#part-nhiễu) · [Nhiễu làm ba việc](#nhiễu-làm-ba-việc) · [Một mesh hay nhiều lớp](#một-mesh-hay-nhiều-lớp) · [Mép mềm, mép cứng](#mép-mềm-mép-cứng) · [Thứ mờ nhạt dễ bỏ sót](#thứ-mờ-nhạt-dễ-bỏ-sót) · [Giao cho bước dựng](#giao-cho-bước-dựng) · [Lỗi đã gặp](#lỗi-đã-gặp)

## Thứ tự

1. **Ảnh có tin được không.** `python ../vfx-parts/scripts/clean.py list INPUT_DIR`. Khung bị méo, tách màu thì `warp.py` tự gỡ; khung phải tránh thì chọn khung khác.
2. **Part nào đè part nào.** `python ../vfx-parts/scripts/cover.py table INPUT_DIR`: khung nào part đứng một mình.
3. **Một hình hay nhiễu.** `python scripts/noisefit.py read TAM/warp.json TAM/n`.
4. **Cắt** những part là hình, **khớp nhiễu** cho những part là nhiễu.
5. Nhìn tờ soi, sửa tới khi mỗi ô là đúng một part.

## Một hình hay nhiễu

Duỗi part qua các khung liền nhau (bỏ phần nó dời, xoay, to ra) rồi hỏi một câu: **một ô hình cộng một ngưỡng có dựng lại được cả chuỗi khung không?**

| Thấy sau khi duỗi | `made` | Texture | Cái chạy theo thời gian |
|---|---|---|---|
| khung nào cũng là hình đó | `drawn` | một ô | cỡ, hướng, màu |
| hình cũ mất dần, chỗ mất không mọc lại | `erode` | một ô, một bản đồ cháy cùng lưới | một ngưỡng |
| cùng một vân nhưng dời đều theo một chiều | `pan` | mask, ô vân lặp được | tốc độ trôi |
| hình khác hẳn, nhưng cùng cỡ đốm, cùng chỗ hay có | `noise` | mask, ô nhiễu của riêng part | tốc độ trôi, uốn, mức |

Luật cắt của hai dòng cuối: **có hình ở chỗ `nhiễu(uv, giây) > 1 − mask(uv) × mức(tuổi)`**. Ô nhiễu trải đều 0..1 nên mask chính là xác suất có hình: trung bình độ phủ qua nhiều khung. Đo được, không phải vẽ.

**Không chép từng khung thành flipbook.** Chuỗi khung đó chỉ là một ô nhiễu nhìn ở nhiều giây. Chép thì nặng, cứng nhịp, lặp là lộ, và mỗi khung mang theo cả rác của nó.

**Hai đồng hồ.** Có nhiều bản của part (ba quả cầu, năm nhát chém) thì so chéo: giống nhau ở cùng giây của video là nhiễu chạy theo giờ chung (`world`); giống nhau ở cùng tuổi là chạy theo tuổi hạt (`age`). `read` tự so.

## Nhiễu giả

Máy nói "nhiễu" thì chưa chắc là nhiễu. **Hai part đè nhau, trôi khác tốc độ, cũng làm mỗi khung một hình khác.**

- Cách nhận ra: nhìn hai ba khung liền nhau. Mảnh nào **giữ nguyên đường viền**, chỉ đổi chỗ so với thân thì là một part riêng nằm trên. Nhiễu thật thì đốm đổi cả viền.
- `read` và `fit` đọc bước Part và in `CÓ PART KHÁC ĐÈ LÊN`. Bước Part ghi sai thứ tự trước sau thì nó không báo được: soát lại `order`.
- Nét dài bị mũi nhọn, tia của part khác cắt ngang **cùng tông** thì không kênh màu nào tách được: `"trim": .2` ở ô `strip`, `ring`. Mép thật của nét đổi từ từ, nhánh chìa ra thì vọt lên rồi tụt ngay nên bị bỏ. Nhìn ô xám: nét nào còn mọc nhánh chéo là còn dính part khác.
- Gỡ bằng trung vị đi theo part: `at` là 3–5 khung, `move` là quãng part dời mỗi khung. Thứ đè lên đứng chỗ khác ở mỗi khung nên biến mất.
- *(KN: fire arrow)* Thân mũi tên bị báo là nhiễu. Gỡ ra thì thân là một vệt sao chổi mềm trơn; cái sôi là than viền sáng ruột tối **đứng yên trong không gian** trong khi thân bay qua. Dựng thành hai part: một dải mềm, và than sinh dọc đường rồi ở lại.

## Một hình bị bẻ mỗi lần một kiểu

Cú nào cũng cùng một ngôi sao mà không khung nào trùng khung nào: thường là **một ô** bị nhiễu bẻ. Cắt riêng từng cú ra chín texture thì vừa thừa, vừa mang theo rác của từng khung.

```sh
python scripts/straighten.py read KHUNG_DIR TAM/so.json TAM/duoi    # căn các cú vào nhau, duỗi, lấy trung vị; in một hình hay nhiều hình
```

- Quyết định bằng **độ khớp trước khi duỗi** (từ .90 là một hình; .82 tới .90 thì phải duỗi xong lên từ .95). Độ khớp sau khi duỗi không phải bằng chứng: phép duỗi kéo được cả chín hình khác nhau lên .94.
- Trung vị xóa luôn kim, tia lạc nằm đè, vì mỗi cú chúng nằm một chỗ.
- Phần đã duỗi ra chính là độ bẻ của nhiễu: số đó đặt vào `params.curl` hay ô uốn, đừng nướng vào texture.

## Cắt đúng một part

Mỗi ô **một part**. Hai part chung một ô thì về sau không part nào tự bay, tự nguội, tự tắt được. Thử theo thứ tự:

1. **Khung nó đứng một mình.** Thường là khung thứ hai, thứ ba của đời nó, hoặc lúc lớp trên đã tắt. `cover.py` chỉ khung. Cụm nhiều cánh, nhiều lưỡi cùng loại thì lấy ở **khung chúng đã mở và rời nhau**, dù lúc đó đã nguội: đường bao ở đó là mép thật, còn ở khung đỉnh các cánh dính nhau, cắt ra chỉ được đường của đa giác.
2. **Kênh màu.** `by` tách lớp theo màu. *(KN: fire arrow)* Lửa: `g` bỏ quầng đỏ, giữ thân cam và lõi kem; `b` chỉ giữ lõi sáng và gai vàng trên nền cam; `dark` cho gai đen và khói. `key` là mức cắt, đặt ở mép nét chứ không ở mép quầng.
3. **Bóc lớp nằm trên**: `thin` cho kim, tia mảnh; `over` cho mảng sáng hơn; `heal` khoanh tay chỗ bị che; rồi tông được lấp từ xung quanh.
4. **Trung vị nhiều khung**: vết nứt, vòng sàn, thân tên.
5. **Khoanh tay**: `keep`, `drop`. Mép do đa giác cắt là mép giả: để `torn` cho nó rách như mép thật, hoặc khoanh sát theo mũi nhọn có thật. Tờ soi in `CẮT NGANG` khi quá nhiều chu vi là mép giả.

Vật viền sáng ruột tối (than, vòng cháy): `core: true`, không thì ruột bị thủng.

Không cách nào được thì `paint`, ghi `whyPaint`. Bị che quá 40% ở mọi khung, dưới 24 px, hay cháy trắng mất hình là đủ lý do.

Nhìn tờ `so-*.png`, bốn cột: ref, mask chồng lên ref, ô xám, ô tô lại màu. Soát từng ô:

- Cột hai: chỗ bị bỏ (xanh) còn mảnh nào của part này không, chỗ giữ có mảnh nào của part khác không.
- Cột ba: có mép thẳng vô lý, lỗ hình tia, bậc sáng hình của vật khác thì là part khác còn dính.
- Hai ô trùng dáng trên 74% thì bỏ một. Hai mảnh ở hai nhát khác nhau mà trùng dáng khi lật hay xoay nghĩa là chính ref dùng lại một ô: lấy một, tìm dáng khác ở khung khác.
- `bị đa giác cắt ngang` trên 60% chu vi thì ô đó là hình của đa giác, không phải hình của ref: đổi khung, đừng sửa điểm. Từ 40 tới 60% thì nhìn cột hai, chỗ cắt phải nằm ở gốc.
- Gốc cánh bị cắt thì được, vì gốc nằm khuất dưới cụm giữa.

## Nắn thẳng

Ô phải ở hướng mà bước 3D cần: ngọn lên trên, dải nằm dọc u, vòng trải thành dải, sàn nhìn từ trên xuống. `as`: `cut`, `strip`, `ring`, `quad`, `floor`. Phối cảnh còn trong ô thì xoay máy là sai.

`place-*.json` ghi tâm, hướng, cỡ của từng mảnh trên ref. **Bước dựng đặt mảnh theo số này**, không rải ngẫu nhiên: cùng những mảnh đó mà rải khác chỗ thì mắt vẫn thấy là effect khác.

## Bản đồ cháy

`"burn": [khung đầu, khung cuối]`: hình lấy ở khung đầy nhất, mọi khung sau chỉ ghi vào **một** ô: chỗ này mất lúc mấy phần đời. Ra `ID-chay.png` và curve ngưỡng. Lúc chạy: `alpha = hình × (cháy > ngưỡng)`. Mười khung thành hai ô và một curve.

Cánh lửa, khối lửa, cầu khói, vết nứt đều ra được bằng cách này. Chỗ mất bị part khác che nên không đo được thì `"burn": "rim"`: mòn từ mép và khe tối vào.

## Part nhiễu

```sh
python scripts/noisefit.py fit TAM/warp.json TAM/n ORB4
```

Ra `nz-ORB4.png` (ô nhiễu), `nz-ORB4-uon.png` (ô uốn), `ORB4-mask.png`, `noise.json` (số đặt vào `params.noise`), và phim so `ORB4-so.png`.

1. **Mỗi part nhiễu một ô riêng**, đúng cỡ đốm và đúng họ của part đó. Đừng mượn một ô nhiễu lửa chung cho cả effect.
2. **Lặp mấy lần.** Vòng kín hay dùng một ô lặp nguyên lần: hai nửa vòng giống hệt nhau là lặp hai. `fit` tự tìm.
3. **Tốc độ đo ở vài khoảng cách khung.** Chỉ so hai khung liền nhau của một vân lặp thì dễ ra ngược chiều.
4. **Chọn họ bằng mắt.** Con số khớp chỉ xếp hàng vài họ gần nhất. Mở phim so, xem họ nào cùng kiểu đốm, kiểu nối, bề dày nét, rồi ghi `"pick": "ridge"`.
5. Một lớp nhiễu thường có **mảng tối cùng họ nằm dưới**: thêm lớp thứ hai cùng ô, lệch chỗ lấy.

*(KN: fire arrow)* Vành lửa quanh cầu: nhiễu gấp nếp 4 × 2 đốm, lặp hai lần quanh vòng, quay 1 vòng mỗi giây, uốn nhẹ 0,08, giờ chung. Đốm béo nối nhau bằng sợi mảnh cuộn.

### Quy trình cho vòng, vành lửa

Làm trên **một** đoạn nhỏ cho trúng đã, rồi mới đem cách đó sang chỗ khác.

1. **Tâm thật.** Trải vòng quanh tâm sai thì vân cong thành sóng, mọi số sau đều sai. Dò tâm sao cho mép vòng trải ra thẳng nhất.
2. **Đếm số lần lặp** quanh vòng, rồi gấp vòng lại đúng số lần đó và lấy trung vị.
3. **Chuẩn hóa bề dày** trước khi so các khung: vòng to nhỏ theo tuổi, chưa đưa về cùng cỡ thì tưởng là nhiễu.
4. **Tách ba lớp nhiễu** ở mục dưới, mỗi lớp đo cỡ và tốc độ riêng.
5. **Chỉnh ô cho khớp** bằng cách dựng thử, so từng bậc xám với ref, sửa ô, lặp lại.
6. **Kiểm trên khung chưa dùng để đo.** Chỉ khớp ở khung đã dùng là chép lại khung đó, không phải tìm ra nhiễu.

### Nhiễu làm ba việc

Một part cháy thường có tới ba nhiễu, tốc độ khác nhau. Gộp vào một ô thì chỗ thủng luôn trùng chỗ sẫm, nhìn là biết giả.

| Việc | Dấu hiệu trên ref | Đặt vào |
|---|---|---|
| cắt hình | lỗ thủng nhìn xuyên ra nền, mép lỗ có nét sáng | `tex.erode`, `noise.cut` |
| đổi màu | **mảng sẫm, mảng kem vẫn đặc**, trôi qua lòng hình mà đường viền không đổi | `tex.mask`, `noise.colour` |
| bẻ mặt nạ | mép ngoài lượn, chỗ lồi chỗ lõm | `tex.warp`, `noise.maskBend` |

Phân biệt lỗ với mảng sẫm: lỗ thì thấy nền phía sau, mảng sẫm thì che nền. Bản dựng thiếu mảng sẫm là do coi nhiễu chỉ để cắt.

### Dải dài: luồng, vệt lướt, tia

Duỗi thẳng dọc đường đi rồi mới đọc. Hai việc phải làm trước khi đo:

1. **Bỏ thứ nằm đè.** Cục lửa, sợi, than trên luồng ngắn hơn thớ nhiều lần: `"live": {"comb": 40}` bỏ mọi thứ ngắn hơn 40 px dọc luồng. Không bỏ thì máy khớp ra họ đốm.
2. **Mỗi bản một chỗ lấy mẫu.** So các lần lướt với nhau ở cùng tuổi: không bản nào trùng nhưng cùng số thớ, cùng bề dày thì là một ô nhiễu, đồng hồ `each`.

Họ của dải dài là `streak`: thớ kéo theo u, đếm số thớ trên bề ngang rồi ghi vào `cells`. Tan bằng cách hạ mức: thớ mảnh đi rồi tách nhau, hai đầu và hai mép hết trước vì mask ở đó thấp.

*(KN: fire arrow)* Luồng lướt: 8 thớ trên bề ngang, mức 1,97 lúc sinh, 1,39 ở 40% đời, 0,54 ở 80%, 0,06 lúc hết; ôm ngoài là một dải đỏ đen cùng nhiễu, rộng gấp rưỡi, sống lâu hơn 2–4 khung.

## Một mesh hay nhiều lớp

Hình có nhiều đường lồng nhau thì hỏi hai câu theo thứ tự, trước khi cắt texture:

1. **Mấy đường?** Khớp một vòng tròn (hoặc elip) riêng cho từng nét. Tâm hoặc bán kính khác nhau rõ là nhiều vòng nằm chồng, không phải một texture. *(KN: fire arrow)* Vòng tụ lực nhìn như một vòng loang lổ, thật ra là hai vòng lệch tâm.
2. **Có công thức nào sinh ra cả bộ không?** Nét mảnh, sáng đều, bán kính và độ sáng lượn êm theo góc: đó là vài đường `sin`, `cos` trên **một** tấm (`params.rings`), không cần texture. Nét có đầu to đuôi nhỏ, có vết cọ thì là hình vẽ.

Dựng bằng công thức thì các đường tự đứt, tự chập sáng, không bao giờ vỡ hạt khi phóng to.

## Mép mềm, mép cứng

Trên cùng một part, mép không mềm đều. Kẻ vài trăm đường cắt vuông góc qua mép ở khung gốc của video, xếp riêng mép lỗ và mép ngoài, riêng chỗ sáng và chỗ sẫm, rồi đọc **hai** thứ khác nhau:

- **Độ đục** đổi trong mấy px: đó là độ cứng của đường viền.
- **Tông** đổi trong mấy px tính từ viền vào: đó là cái mắt gọi là mềm, loang.

*(KN: fire arrow)* Vành lửa, trên khung 1280 × 720: viền đục đổi trong 3,0 px ở chỗ sẫm và 3,6 px ở chỗ sáng, gần như nhau. Nhưng ở chỗ sáng tông leo dần suốt 10 px từ đỏ lên kem, ở chỗ sẫm tông phẳng ngay từ viền. Vậy đừng làm nhòe viền: giữ viền gọn, cho chỗ nóng **nguội dần khi ra tới mép** (`noise.edge.tone`, `rise`). Quanh lỗ thủng thì có một nét kem hẹp, sáng nhất ngay ở mép lỗ.

- Quầng ôm theo dáng nét, không phải đĩa tròn đặt sau lưng.
- **Độ đậm nhìn thấy không phải alpha.** Chỗ bán trong suốt của màu rất sáng bị cháy thành mảng đặc, nên mép vẽ mềm mà chạy lên lại cứng. Bật `params.softEdge`.

## Thứ mờ nhạt dễ bỏ sót

Lấy khung có effect **trừ đi khung sạch của cùng máy quay rồi nhân ba**. Đĩa trong như kính, vầng sáng, tia mảnh, khói loãng hiện ra ở đây, mắt nhìn khung gốc không thấy. Quanh mọi vòng và mọi cú nổ, hỏi đủ bốn thứ: **mảng tối, vầng sáng ngoài, tia lửa rời, đĩa trong**.

## Giao cho bước dựng

| Loại | Trong `effect.json` |
|---|---|
| `drawn` | `tex.main`, dải màu theo tuổi |
| `erode` | thêm `tex.erode` là bản đồ cháy, `params.burn`, `dpx` là 1 − ngưỡng |
| `pan`, `noise` | `tex.main` là mask, `tex.erode` là ô nhiễu, `tex.warp` là ô uốn, `params.noise` |
| `noise` có mảng sẫm, mảng kem | thêm `tex.mask` là ô nhiễu màu, `params.noise.colour` |
| vài đường lượn theo góc | không texture: `params.rings`; vầng tia quanh vòng: `params.rays` |

Màu đo riêng: `ramp` ở `place-*.json`, một dải lúc nóng, một dải lúc nguội.

## Bản quyền

Texture cắt từ game, từ tranh của người khác chỉ để học và dựng thử. Ghi rõ ô nào, và nói với người dùng là **phải vẽ lại trước khi phát hành**.

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| đủ lớp, đúng nhịp mà nhìn vẫn là effect khác | texture vẽ theo lời tả, chưa bao giờ đặt cạnh ref | cắt từ ref bằng mask, đặt cạnh ref trước khi dựng |
| định chép từng khung thành flipbook | mỗi khung một hình khác | đo: gần như luôn là một ô nhiễu trong mask, hoặc một hình đang cháy |
| một ô có cả sao, kim và vòng | cắt cả vùng theo hộp | mỗi ô một part, tách bằng `thin`, `over`, `keep` |
| thân mũi tên bị coi là nhiễu | than đè lên thân, thân trôi còn than đứng | trung vị đi theo thân; than là part riêng nằm trước |
| vòng lửa thiếu mảng đen, thiếu tia, thiếu tàn | nhiễu chỉ dùng để cắt; vòng ngoài và tàn không ai kiểm kê | nhiễu màu riêng, trừ khung sạch rồi nhân ba |
| một vòng loang lổ cắt thành một texture | hai vòng lệch tâm nằm chồng | khớp vòng tròn riêng cho từng nét |
| vành lửa quay ngược | vân lặp, so hai khung liền nhau thì có hai đáp án | đo ở ba khoảng cách khung |
| nhiễu khớp số cao mà nhìn khác họ | con số chỉ đo độ phủ, không đo kiểu nét | nhìn phim so, `pick` |
| ruột than thủng, nhìn xuyên ra sàn | lấy độ phủ theo độ sáng, ruột tối bị coi là nền | `core: true` |
| cánh lửa ra hình chữ nhật, mép cưa đều | cắt ở khung đỉnh, các cánh dính nhau, đa giác làm ra đường bao | lấy ở khung các cánh đã rời nhau |
| luồng lướt sáng đều một màu, không thấy thớ | dùng `params.noise` ở họ `energy` mà thiếu `params.paint` | thêm `paint`, để tông vào RGB của mask |
| quầng đỏ dính vào mép ô | `key` thấp hơn mép nét | nâng `key`, quầng để shader |
