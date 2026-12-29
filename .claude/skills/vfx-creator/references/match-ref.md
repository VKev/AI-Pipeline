# Khớp nét với ref

**Loại:** Cách làm.

Đọc khi có ảnh ref: trước khi vẽ từng nét, và khi bản dựng đặt cạnh ref thấy khác.

Chỗ nào cần vẽ, kiểu nét gì, hình gì đã chốt ở bước Texture của trang chung (`page.py brief INPUT_DIR GOM`). File này lo phần còn lại: vẽ xong thì **so từng nét với đúng vùng ref của nó**. Bỏ bước này thì bố cục đúng mà vẫn "chưa giống ref".

Mục: [0. So từng vùng trước, từng nét sau](#0-so-từng-vùng-trước-từng-nét-sau) · [Thứ tự sửa](#thứ-tự-sửa) · [Dò dải màu khép vòng](#dò-dải-màu-khép-vòng) · [1. Khai vùng](#1-khai-vùng) · [2. Vẽ](#2-vẽ) · [3. Chấm](#3-chấm) · [Lỗi đã gặp](#lỗi-đã-gặp)

## 0. So từng vùng trước, từng nét sau

`likeness.py sheet` cắt cùng một hộp trên ref và trên bản dựng ở đúng giây của ref, đặt cạnh nhau, kèm bản chỉ còn nét. Mỗi vùng đo ở ba lúc: vừa sinh, đỉnh, đang tan. Lệnh này chỉ so ở góc của ref chính; ref có góc khác thì so tiếp theo [angles.md](angles.md).

| Số đo | Trượt khi | Sửa ở đâu trước |
|---|---|---|
| khớp hình | dưới 50% | dáng, chỗ nối, khoảng trống: bước Part (`stages`), 3D |
| mép (px, ref / dựng) | mép dựng hẹp hơn 0,6 lần ref | kiểu nét ở bước Texture, `blur`, nhòe chuyển động |
| nét nhỏ, mảng lớn | ngoài 0,6–1,7 và 0,7–1,45 lần | số lớp vân, độ tương phản giữa các mảng |
| lệch màu | quá 11 (ΔE) | `ramp` |
| sáng, quầng | ngoài 0,8–1,25 và 0,7–1,4 lần | lớp sương, quầng riêng; bloom không thay được |
| đốm | ngoài 0,55–1,8 lần | số hạt, bước BBox `count` |

**Khớp hình đọc giữa hai mốc**: 0% là một cục sáng mờ cùng chỗ cùng màu, 100% là khung ref kế bên. Thước cũ đếm "chỗ khác nền trùng nhau" đã cho một cục mờ vô nghĩa điểm bằng hoặc hơn bản dựng thật ở 10 trên 13 vùng, và một bản dựng khác hẳn ref được ghi là giống 83–100%. Nghi ngờ thước thì thử: `python scripts/alike.py test REF.png KHUNG_KE.png x,y,w,h`.

Máy nói trượt thì không ghi `ok: true` được. Máy nói đạt thì vẫn phải nhìn: người chấm chỉ được hạ điểm. **Không nới ngưỡng trong `alike.py`, `likeness.py` để một effect qua cổng.** Chưa đạt thì ghi `ok: false` kèm chỗ còn khác, `publish` vẫn cho ra trang và trang nói thật là chưa đạt. Nghi thước sai thì chứng minh bằng `alike.py test`, sửa thước cho mọi effect, rồi nói với người dùng. Vùng là hạt rải ngẫu nhiên thì ghi `"scatter": true` để không đòi đúng chỗ.

Sau từng vùng là cả khung hình, ở **mọi** ảnh ref: `likeness.py frames` và `feel.py power`. Vùng đạt mà khung trượt là có thứ chưa ai nhận: sương, hạt, nền.

Trả lời thêm bằng mắt, theo thứ tự này:

1. **Đếm**: số luồng khói, số ô, số cụm, số gân, số cánh.
2. **Dáng ngoài**: tầm vươn mỗi phía, chỗ lõm, chỗ trống.
3. **Chỗ nối**: gốc dính vào đâu, tấm này chuyển sang tấm kia thế nào.
4. **Lòng hình**: chỗ trong, chỗ đục, bao nhiêu phần vật bên trong còn thấy.
5. **Nét**: lúc này mới sang [khai vùng](#1-khai-vùng).

Với dải, vệt, thân dài thì hỏi thêm bốn câu, trên ảnh phóng to và ảnh trải phẳng của `closeup.py`:

6. **Vân trong lòng**: dài bao nhiêu mét, đứt nối, bắt chéo hay song song.
7. **Độ trong**: chỗ nào thấy nền, trắng thật nằm ở đâu, chiếm mấy phần trăm.
8. **Chảy**: hai ảnh liền nhau, vân và lỗ thủng đã đi bao xa, đầu tới và đuôi rút ở đâu.
9. **Tách**: cắt ngang dải thì gặp mấy dòng riêng, hở bao nhiêu, nền lọt qua lỗ nào. Đếm bằng `trace.py split`. Dải "đúng dáng, đúng màu" mà ref có ba dòng còn bản dựng một tấm thì người xem gọi là phẳng.

10. **Mảnh rời**: mảng lớn nhất ở đâu, dáng gì, khung nào to nhất; quanh chân, quanh tay, cuối dải có mảng nào ref có mà bản dựng không. Đo bằng `foam.py like`.
11. **Khung cuối**: ba khung cuối của ref còn lại nét gì. Bản dựng tắt trước ref là thiếu.

12. **Theo thời gian**: máy quay, đường năng lượng, quầng, đoạn giữa hai khung, nhân quả. Mười một câu trên hỏi từng ảnh đứng yên, trả lời đúng hết vẫn có thể "motion chưa giống". Chạy `feel.py`, bảng ở [timing-motion.md](timing-motion.md) mục "Từng khung đúng mà vẫn không giống".

Màu đúng, độ sáng đúng mà bốn câu đầu sai thì người xem vẫn nói "khác hẳn".

## Thứ tự sửa

Sửa sai thứ tự thì chỉnh xong cái sau, cái trước đổi là mất hết. Đi từ trên xuống, mục trên chưa đạt thì chưa sang mục dưới:

1. **Cỡ, chỗ, giờ** của từng part: `likeness.py sizes`. Part to gấp ba hoặc sinh trễ bốn khung thì màu, nét đúng cũng vô ích.
   - Mở từng part bị báo lệch: ref có hộp, bản dựng, và part đó một mình. Lỗi có thể ở **hộp** chứ không ở bản dựng.
   - `không thấy` là chưa dựng, hoặc hộp gán nhầm cho part khác: mở đúng ảnh đó xem trong hộp thật ra là gì. Gán nhầm thì sửa từ bước Part.
   - Nhiều bản của một part cùng sống thì hộp ôm cả đám, nên lệch chỗ ở đây chưa chắc là sai.
2. **Hình**: đúng ô, đúng số lớp, đúng loại nhiễu.
3. **Quầng chung**: dò `bloom` trên cả đoạn, rồi `halo.py`.
4. **Đường màu**: lấy mọi điểm ảnh thuộc effect, xếp theo kênh đổi nhiều nhất. Các đòn chung một đường thì cả effect dùng chung một dải.
5. **Dải của từng lớp**: dò khép vòng, mục dưới.
6. **Mép và nét nhỏ**.

**Tìm thủ phạm bằng cách tắt từng lớp.** Chỗ sai có nhiều lớp chồng nhau thì tắt lần lượt, chụp, đo lại. Đừng đoán.

**Đừng tin riêng mắt, cũng đừng tin riêng một con số.** Số đạt mà mắt thấy sai thì thước đang đo nhầm thứ: tìm xem nó đo gì. Mắt thấy giống mà số trượt thì phóng to đúng chỗ số chỉ.

**Số cũ là số sai.** Trước khi đọc một phép đo, kiểm ảnh chụp có mới hơn `effect.json` không, và lần dựng cuối có báo lỗi không. Dựng hỏng mà ảnh cũ còn đó thì mọi số vẫn in ra đẹp. Script tự viết phải dừng hẳn khi dựng hỏng, và không bao giờ ghi kết quả chấm vào tệp mà bước dựng đọc vào.

## Dò dải màu khép vòng

Màu trong dải không phải màu trên màn hình: HDR, bloom, nén tông, lớp chồng đều làm nó đổi. Đừng tính ngược bằng công thức.

1. Có ô xám của lớp và một khung ref mà lớp đó đứng một mình, đã căn trùng nhau.
2. Dựng, chụp riêng lớp đó, xếp điểm ảnh theo **bậc xám của ô**, so màu trung vị từng bậc với ref.
3. Sửa mốc của dải theo phần lệch tính ở thang tuyến tính, mỗi vòng đi khoảng tám phần mười quãng cho khỏi vọt qua. Lặp tới khi phần lệch thôi giảm. Bậc nào vẫn lệch là có lớp khác chồng lên, không phải dải sai.
4. Sau đó mới bật các lớp khác. Đổi `bloom` thì phải dò lại.

## 1. Khai vùng

Một tệp `tex/style.json`, mỗi vùng của ảnh ref một mục. Đường dẫn ref là `ref/N.*` mà `page.py start` đã xuất.

```json
{"refs": ["../ref/1.png", "../ref/3.png"],
 "regions": [
  {"id": "lua1", "ref": 0, "what": "Lụa hút, cánh trên", "treat": "stylized",
   "read": "một mảng màng rộng, mép trong sắc gần trắng, mép ngoài tơi, đuôi tan",
   "path": [[505,263],[552,270],[590,306],[609,384]], "width": 28, "taper": [0.4, 0.36], "fade": [0.2, 0.12],
   "tex": ["gom-01"]},
  {"id": "quang", "ref": 0, "what": "Quầng quanh lõi", "treat": "shader", "box": [442,428,24,20],
   "why": "loang mềm, không có mép"}],
 "film": {"b-shell": "băng trong, sương phủ lòng ô là chất liệu"},
 "seen": {"b-rune": "vùng ref có cả viên thoi, bản dựng tách thoi sang lớp khác"}}
```

| Hình của vùng | Khi nào |
|---|---|
| `path` + `width` | nét dài: lụa, vệt, khói, tia. Đi theo sống nét, từ gốc ra ngọn |
| `ring:[cx,cy,rx,ry]` + `band` (`disk` khi texture là cả cái đĩa) | vòng, vành chữ |
| `box` + `rot`, thêm `poly` | vật rời: mảnh, tinh thể, viên đá |

- `read` lấy từ `outline`, `stroke` của bước Texture rồi viết lại sau khi phóng ref 4–6 lần: mảng nào lớn nhất, mép nào sắc, mép nào mất, mấy bậc tông, đầu và đuôi kết thúc thế nào.
- Một họ nét ba tới bốn vùng, ở chỗ rõ nhất và chỗ khác dáng nhất, để các ô không giống nhau.
- Vùng hẹp hơn 12 px thì ref không đủ điểm ảnh: lấy dáng ở đó, lấy tông ở nét lớn cùng họ, hoặc tự viết kind.
- Đốm, mảnh nhỏ đè lên nét: `refpaint` tự lấp bằng `specks`.

```sh
python scripts/style.py scan ref/1.png --box 380,140,480,400 --out scan.png   # chỗ là nét, chỗ chỉ là loang; để không bỏ sót
python scripts/style.py read tex/style.json --out read.png                    # số vệt, độ sạch, độ sắc mép, bậc tông của từng vùng
```

## 2. Vẽ

Texture bước Texture đã cắt từ ref thì dùng nguyên. Còn thiếu thì cắt bằng `../vfx-texture/scripts/warp.py` (video) hoặc theo [lifting.md](lifting.md) (ảnh tĩnh); chỉ vẽ mới theo [stylized-painting.md](stylized-painting.md) khi ref không cho thấy hình. `asp` lấy đúng tỉ lệ dài chia rộng của vùng.

Ba loại sau vẽ bằng cách rải nhiễu cho giống luôn ra sai. Đo, đặt, rồi mới vẽ.

1. **Khối trong (băng, kính)** (KN: beam băng). Đo cao độ và tầm vươn của từng mép ra mét trước: chỏm, đai, chân lệch 20 cm là nhìn ra ngay, không nét vẽ nào cứu được. Chép tâm và cỡ từng ô từ ref, chiếu ngược từ camera lên mặt khối rồi mới chia ô. Lòng ô gần như trong suốt, đặc chỉ ở viền ô, chỗ ba ô gặp nhau, đỉnh và chân. Viền khối dày và mặt khuất tối là `params.fres`, `params.dusk`, không vẽ.
2. **Vòng khép kín.** Đếm số sợi thật trong ref, thường hai tới năm sợi mảnh lệch tâm và lệch nghiêng nhau. Mỗi sợi một dải `uv:"loop"`. Màng giữa hai sợi có mép thì vẽ, loang ra ngoài là `params.halo`.
3. **Mặt sàn.** Nền bậc thềm sáng dày ở gốc và loãng dần, rễ to gãy khúc chẻ nhánh vượt ra ngoài nền, màng tối giữa các rễ. Thêm vài rễ hướng thẳng về camera ref, vì phối cảnh nén chúng còn rất ngắn.

Lớp trong suốt chồng lên thân nhân vật thì dải màu dùng tông giữa. Alpha thấp mà màu gần trắng sẽ cháy thành đốm sau bloom.

## 3. Chấm

```sh
python scripts/style.py match tex/style.json --out match.png
python scripts/look.py detail ref/1.png shot.png 780,400,200,120 990,370,170,70
```

`match` đặt nét ref đã nắn thẳng ngay trên texture đã vẽ, texture xám được tô bằng `tex/ramps.json`. Báo **SỬA** khi: ít mảng hơn ref (phẳng), nét nhỏ lấn mảng lớn (ra tóc), mép chưa sắc, lệch màu, loang nướng sẵn quá 30% diện tích, hoặc có vùng chưa ô nào giống. Che nhãn của `match.png` đi, phải nhận ra texture nào thuộc nét nào.

`detail` đo độ lệch sáng và lệch màu theo cỡ nét ở cùng vùng của ref và bản dựng. Tranh vẽ tay mạnh nhất ở **mảng lớn** rồi giảm dần về nét nhỏ, bản dựng hay ngược lại. Số gần nhau chưa có nghĩa là đẹp: vẫn xếp hai ảnh cạnh nhau, phóng to, chỉ từng dòng `details`.

Máy chấm sai thì ghi lý do vào `seen`, lớp phủ mỏng cố ý trong thì ghi vào `film`. Mỗi lý do phải chỉ được cái máy không thấy.

**Xong khi** mọi vùng `stylized` có texture ĐẠT, hoặc XEM kèm lý do, mọi vùng `shader` có lớp dùng `halo`, `blur` hoặc `fall`.

## Lỗi đã gặp

Lỗi riêng của nước và bọt: [experience/water.md](experience/water.md#lỗi-đã-gặp). Của beam, băng: [experience/beam.md](experience/beam.md).

| Thấy | Vì | Sửa |
|---|---|---|
| số trung bình đẹp mà một hai khung mạnh nhất có khe, mép thẳng, cục bệt | chỗ hỏng nhỏ và sống ngắn, trung bình cả khung nuốt mất | `../vfx-texture/scripts/detail.py compare --box` ở vùng bận nhất, phóng to ba khung mạnh nhất, rồi tắt từng lớp để tìm |
| ảnh nào cũng khớp mà chạy lên thấy yếu, thấy khác | chưa đo máy quay, tổng sáng, quầng, đoạn giữa | `steady.py` rồi `feel.py power`, `glow`, `between` |
| mỗi chỗ một kiểu, không ra một bộ | ref dùng lại một hình ở nhiều nơi mà mỗi nơi vẽ một hình mới | tìm nguồn theo `../vfx-parts/references/reuse.md`, vẽ một lần, đặt lại có xoay, lật, lệch giờ |
| nhìn ra con dấu đóng nhiều lần | bản sao cùng góc, cùng cỡ, cùng giờ | đổi ít nhất ba thứ giữa hai bản cạnh nhau |
| như tóc, như vải | vẽ từng sợi đều nhau | một mảng lớn, hai ba khe tối, một mép sắc; `silkband` với `n`, `hair` 0–2 |
| vẽ đi vẽ lại vẫn "na ná" | nét ref có quá nhiều chi tiết không theo luật nào | cắt hoặc nhấc từ ref ngay từ đầu, đừng vẽ theo lời tả |
| kéo giãn khi dải dài ra | một ô ảnh trải hết đường | `uv:"stroke"` hoặc `"even"`, thêm nét chứ không kéo dài nét |
| quầng thiếu (`feel.py power`, `likeness.py frames`) | nguyên nhân chung, hay thiếu lớp | thiếu gần cùng một tỉ lệ ở mọi khung, mọi component: `bloom` thấp, nâng một số đó rồi đo lại, đừng nâng từng lớp. Chỉ thiếu ở vài component: thiếu lớp quầng riêng |
| đám màu mờ còn lơ lửng sau khi hình đã tan | quầng là lớp riêng, sống lâu hơn thân | cho quầng về 0 trước khi thân cháy hết, so ở khung ref vừa tan |
| lớp sáng phụ trôi khỏi thân | nó có đường và giờ riêng, thân đã chỉnh mà nó thì không | dùng chung đường, giờ của thân |
| sửa rồi mà trang không đổi | tệp chấm điểm hoặc bản lưu ghi đè lên tệp mà bước dựng đọc | tách tên tệp; sau mỗi lần sửa, tìm đúng chỗ vừa sửa trong ảnh mới |
| thêm đĩa sáng tròn cho đủ quầng, nhìn như có mặt trăng sau lưng | đo quầng theo bán kính quanh tâm, gai chạy qua vòng đo | đo theo khoảng cách tới mép: `halo.py` |
| gai, móng bay rời thành từng mảnh quanh khối | đặt tâm mảnh ở chỗ ngọn của ref | gốc nằm trong khối, chỉ ngọn ló ra: đo gốc và ngọn trên ref, tâm ở giữa hai điểm đó |
| vệt dài trên sàn sai hướng, ngắn hơn ref | đoán hướng trong không gian | chiếu hai đầu vệt trên ảnh xuống mặt sàn bằng camera đã giải, lấy độ dài và hướng từ hai điểm đó |
| trắng bệt giữa thân | dải màu quá sáng cộng HDR cộng bloom | hạ mốc giữa của dải xuống một bậc, lõi là lớp riêng |
