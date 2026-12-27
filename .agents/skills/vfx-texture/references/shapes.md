# Hình của ô

**Loại:** Kiến thức. Hai mục "Dải nước, dải lỏng" và "Mảng rời và nét mảnh lấy từ video" là Cách làm.

Đọc khi chọn `shape`, `cell`, `grid`, `layers` và viết `outline`.

Mục: [việc nào hình nào](#việc-nào-hình-nào) · [hình luôn quay về camera](#vẽ-gì-khi-hình-luôn-quay-mặt-về-camera) · [tỉ lệ, lưới, lặp](#tỉ-lệ-lưới-lặp) · [dải chém, dải nước, mảng rời trong video](#dải-chém-trải-thẳng) · [tia điện, tia năng lượng](#tia-điện-và-tia-năng-lượng) · [khối trong, vòng, mặt sàn](#khối-trong-vòng-khép-kín-mặt-sàn) · [nhiễu và mask](#hình-của-nhiễu-và-mask)

Một ô ảnh là **một hình trọn**, từ gốc tới ngọn, đúng tỉ lệ dài rộng của ref. Không vẽ nửa hình rồi trông vào shader kéo ra.

## Việc nào hình nào

| Part là | `shape` | Dáng phải có | `cell` | `flow` | `pivot` |
|---|---|---|---|---|---|
| lóe bắn, lóe chạm | `star` | một gai chính dài gấp đôi, các gai còn lại dài ngắn khác nhau, lõi lệch tâm | vuông | `none` | giữa |
| gai, tia mọc từ một điểm | `streak`, `petal` | gốc rộng tan vào nguồn, mút kim, bụng lệch | cao 3–5 lần rộng | `v+` | dưới |
| tia lửa, vụn bay | `streak` | một đầu tù sáng, một đuôi dài | dài 3–6 lần | `v+` | giữa |
| sét, tia điện | `bolt` | trọn một tia, có góc, màng, nhánh. Xem bảng dưới | dài 3–5 lần | `none` | gốc |
| thân beam, dải năng lượng | `strip`, `wave` | mảng lớn chảy dọc, khe tối, hai mép sáng | dài 2–8 lần | `u+` | trái |
| dải lụa, luồng hút | `wave` | một mảng rộng, một mép sắc, một hai sợi lơi, một chỗ vặn | dài 5–12 lần | `u+` | trái |
| vòng phép, vòng sóng | `ring` | một bản dày, hai tới bốn sợi rời hở, không đều quanh vòng | cuốn thẳng: u quanh vòng, v từ trong ra | `v+` | giữa |
| vệt chém | `arc` | trải thẳng theo cung: mép ngoài là một đường thẳng sắc, bụng phình lệch về đầu, đuôi vuốt thành sợi tóc nằm sát mép ngoài. Xem mục dưới | dài 2–4 lần | `u+` | giữa |
| lửa, khói nổ | `blob` | múi to nhỏ lẫn lộn, có mảng tối trong lòng | vuông | `none`, lửa `v+` | giữa, lửa ở dưới |
| luồng khói, hơi lạnh | `plume` | gốc dày dính nguồn, chỗ vặn chữ S, hai ba màng chồng, lỗ thủng, ngọn xé. Mỗi ô một dáng khác hẳn, và mỗi dáng có vài khung từ lúc bung tới lúc rách | dài 1,5–3 lần | `v+` | gốc |
| bọt, nước văng, bùn, máu | `splash` | một hai mảng đặc, cổ thắt, lỗ và khe dài theo hướng bay, sợi mảnh, vụn quanh mép. Mỗi mảng ref một chuỗi ô riêng | theo mảng, thường dài 1–2 lần | `v+` | giữa, bọt chân thì dưới |
| tấm băng, sương trên sàn | `plate` | một tấm liền: đặc ở chân, gân tỏa ra chẻ nhánh, vân hạt giữa gân, mép răng cưa | theo `foot` của bước 3D | `none` | giữa |
| băng, đá, kính vỡ | `shard` | mặt vát, mỗi mặt một bậc xám, một cạnh sáng | theo mảnh | `none` | giữa, mọc thì dưới |
| vết nứt, rễ băng | `crack` | gốc to, chẻ nhánh, nhánh vượt ra ngoài nền | vuông | `v+` | giữa |
| mạch điện mềm, mạng băng | `web` | ô to nhỏ không đều, có ô hở | vuông | `none` | giữa |
| chữ phép, ký hiệu | `glyph` | đọc được ở 64 px | vuông | `none` | giữa |
| xoáy quanh lõi | `swirl` | hai ba cánh dài ngắn khác nhau | vuông | `none` | giữa |
| nhiễu | `tile` | không có chỗ nào nổi bật | vuông | theo dòng | |
| quầng, mask tròn | `disc` | thường không cần, để shader | vuông | `none` | giữa |

## Vẽ gì khi hình luôn quay mặt về camera

Bước 3D ghi `form` là sprite, plume, upright, strip hay trail thì tấm giấy xoay theo người xem, còn vật trong không gian thì không. Cái gì vẽ sẵn hướng vào giấy sẽ chỉ sai hướng ngay khi camera xoay.

| Trong ref thấy | Đừng vẽ | Vẽ |
|---|---|---|
| cụm khói, bụi, mây có đuôi vuốt theo gió | cả cụm lẫn đuôi trong một ô | hai tệp: **cụm tròn** không đuôi, và **đuôi vẽ thẳng** để chạy trên `band` hoặc `path` |
| cuộn bụi hình liềm ôm quanh chân | cái liềm | vài cụm tròn xếp dọc cung, cộng một gờ bụi thẳng uốn theo cung thật |
| dải gió, dải lụa cong | dải đã cong | dải **thẳng**, dày mỏng đúng như ref; chỗ cong là của đường đi |
| vòng, đĩa thành elip | elip | vòng tròn nhìn từ trên, hoặc cuốn thẳng theo `ring` |

- Ô của dải: đuôi ở mép trái, đầu ở mép phải, chừa trống hai đầu. Thon cả hai đầu khi dải bay rời; đầu tù là ra khúc cây. Xoắn ốc tròn giữa một dải dài đọc thành mắt gỗ, để nó cho cụm tròn.
- Ánh sáng trong ô chỉ từ trên xuống. Sáng từ trái hay phải là một hướng nhìn vẽ sẵn.
- `check` đo từng ảnh nháp và chặn ô vẽ sẵn hướng nhìn. Xem bằng mắt: `python ../vfx-3d/scripts/turn.py TEX.png --grid 4,2 --out xoay.png`.

Cụm khói, bụi, mây tròn mà vẫn đẹp:

- **Một múi làm chủ**, chiếm gần nửa cụm, mang cuộn xoắn. Bốn tới bảy múi nhỏ lún sâu vào nó. Các múi cỡ gần bằng nhau, chạm nhau bằng cổ hẹp thì ra bong bóng xếp hình.
- Mép múi lồi lõm không đều, vài chỗ nhọn. Mép tròn trơn là quả bóng.
- Chân rộng hơn đỉnh, dài không quá 1,45 lần rộng. Dài hơn thì nằm chéo như quả tạ, camera nào cũng thấy nó ngả sai.
- Tan **từ mép vào**, cuộn xoắn còn sau cùng. Đục lỗ tròn giữa múi thành con mắt.
- Các ô phải khác dáng thật (trùng dưới 70%). Lật ngang không tính là dáng mới.

Thân xoáy, ống, vòm nhiều tầng lọn: **mỗi tầng một tệp**. Tầng trong cùng kín và tối, các tầng sau có khoảng hở thật trong alpha (phủ khoảng 45%, 25%, 8%), góc xoắn lệch nhau 5–15°. Một tệp chạy hai tốc độ chỉ ra bóng ma của chính nó.

## Tỉ lệ, lưới, lặp

- **`cell`** theo `size` của bước 3D. Lệch quá 1,7 lần là thấy kéo giãn. Dải dài hơn mọi nét thì cho nhiều nét nối nhau lệch nhịp, không kéo dài một nét.
- **`grid`**: hạt sinh nhiều thì 4–8 dáng khác hẳn nhau, có dáng dài, dáng ngắn, dáng gãy. Một thứ chỉ có một bản thì một ô.
- **`wrap`**: thứ chảy mãi thì ghép liền theo chiều chảy (`repeat-u`). Thứ quét một lần, gai, sao thì `clamp`, chừa trống hai đầu và ít nhất 2% viền mỗi ô.
- Chân gai, lửa, bụi hất chạm đáy ô để đặt pivot ở chân.
- 256 cho hạt nhỏ, 512 cho hình chính, 1024 cho sheet hoặc vật chiếm nửa màn hình. Thu về 64 px vẫn nhận ra hình là đạt.
- **Sheet chạy từng khung**: nổ 4 ô (nhỏ → to nhất ngay ô 2 → vỡ mảnh → gần trống), khói 8–16 ô (to nhất ở một phần ba đầu, ô cuối trống). Lưới hay gặp trong thư viện: 2×4, 3×2, 4×4, 4×3, 3×3.

## Dải chém trải thẳng

Ô của dải là mặt vành phẳng cuốn thẳng ra: ngang là mét dọc đường kiếm, dọc là mét từ mũi kiếm vào tay.

- **Mép ngoài thẳng băng** ở cùng một hàng điểm ảnh. Mép gợn trong ô thì trên cung thành dải lượn. Nhấc nét từ ref xong phải nắn mép ngoài về đường thẳng.
- Bề rộng là một đường liềm trơn: gần 0 ở đuôi, rộng nhất ở đầu kiếm hoặc sau nó một phần tư cung. Không phình thắt nhiều lần.
- Nét, mực, khe đều chạy **dọc**, chỉ lệch 3–8° so với cung. Nét đi ngang dải đọc thành vết bẩn, sợi cong rời giữa khoảng trống đọc thành rác.
- Vẽ dài hơn lưỡi kiếm 0,9–1,3 m để khi cuộn vẫn có nét mới lên lưỡi.
- Một ô riêng cho **nét chạy**: thoi mảnh đầu tù đuôi kim, dài ngắn lệch, thưa, ghép liền theo u.
- Lúc tan vẽ ô khác: sương cọ tụ về mép ngoài ở đuôi, xòe ra ở lưỡi, có cụm đậm cụm trống, vài sợi trắng ngắn đứt quãng, bụi mịn dày ở phía trong. Các vệt song song cách đều sẽ ra vân đĩa than.
- Vệt trúng đòn (móc, lưỡi lửa, sao) là chuỗi 8–16 dáng mỗi hình, không phải một ô. Các dáng ghi ở [slash.md](../../vfx-creator/references/situations/slash.md#3-vệt-trúng-đòn-phải-đổi-dáng) của `vfx-creator`.

### Dải nước, dải lỏng: bốn ảnh chứ không phải một

1. **Hình**: mỗi khung ref một hàng, độ xám là khoảng cách tới mép (128 là mép). Đọc bằng cách trải phẳng dải: `../vfx-creator/scripts/closeup.py strip`.
2. **Sợi**: ghép liền cả hai chiều, sinh bằng tích phân đường trên trường hướng (LIC). Sợi dài 0,5–2 m, đậm nhạt liên tục. Nét thoi vẽ tay thành que.
3. **Mảng loang**: nhiễu to để sợi không đều nhau.
4. **Mask cắt**: ô dài hình hạt thóc, một kênh là khoảng cách tới vách, một kênh là số riêng của ô để mỗi lỗ mở một lúc. Thiếu ảnh này thì dải mãi là một tấm.

Có ref thì **đừng đoán chỗ khe và lỗ**: kéo thẳng dải trên ref theo đường 3D rồi đọc độ phủ và tông, `../vfx-creator/scripts/trace.py look` để xem, `take` để lấy khuôn. Cách này dùng cho mọi hình bám đường cong, không riêng nước.

### Mảng rời và nét mảnh lấy từ video

Dùng cho mọi thứ rời và mảnh trong video: bọt, tàn lửa, vụn, sợi khói. Part là bọt hoặc nước văng thì đọc thêm [experience/water.md](experience/water.md).

Video thường nhỏ hơn tệp ảnh. Kiểm bằng `../vfx-animation/scripts/life.py scale` trước khi vẽ.

- **Đừng cắt ngưỡng.** Sợi rộng nửa điểm ảnh gốc hiện thành vệt xám rộng hai điểm. Cắt ngưỡng cao thì sợi mất, ngưỡng thấp thì sợi béo gấp ba. Coi độ sáng là **độ phủ**: 40% sáng nghĩa là nét trắng chiếm 40% điểm ảnh đó, rồi tìm hình sắc nét mà khi thu nhỏ lại ra đúng độ phủ ấy.
- **Độ mịn của ô** theo sợi mảnh nhất. Mảng to nhỏ chênh nhiều thì chia hai ba tờ ô khác cỡ, đừng ép chung một lưới.
- **Mỗi mảng một chuỗi ô**, mỗi ô đúng một khung ref, ô cuối trống hẳn.
- Ô là dữ liệu, bốn kênh: A khoảng cách tới mép, R độ đặc và tông, G B điểm này trôi đi đâu ở ô sau. Ảnh nháp trên trang dựng lại từ A và R, lấy ô lúc mảng to nhất.
- So với ref ở **cỡ điểm ảnh gốc**, đo cả diện tích lẫn bề dày. So ở ảnh phóng to thì luôn thấy ref "dày" hơn thật.

## Tia điện và tia năng lượng

"Sét" không phải một thứ. Mỗi họ nét của bước BBox là một texture riêng.

| Họ | Dáng | Bề ngang so với dài, cỡ chừng |
|---|---|---|
| `bolt` sét dày | leo bậc thang về một hướng: khúc dài gần đúng trục, khúc ngắn bẻ ngang, 7–9 góc, lệch trục dưới 1/10; góc phình có màng tam giác, mấu đi quá góc, nhánh bằng nửa thân | 1/40–1/60 |
| `bend` sét uốn | lượn dài rồi gập gắt một hai chỗ, nhánh móc, gốc chìm trong quầng | 1/40 |
| `thread` sét mảnh | khúc thẳng, không quầng | 1/70 |
| `fork` sét chẻ gốc | hai chân mảnh chập lại, ngọn phình như mũi giáo, viền khác sắc | 1/15 |
| `thorn` gai | chân rộng tan vào nguồn, thon một mạch | 1/6 |
| `ray` tia mềm | màn loe dần, không mép, vài thớ sáng | 1/3 |
| `silk` tia lụa | cong dài, một mép sắc, sợi lơi | 1/8 |
| `spindle` thoi | lõi sáng, một đầu tù, một đuôi dài | 1/5 |

Bề ngang thật thì đo trên ref bằng `sweep.py lines` của `vfx-bbox`. Trả lời đủ sáu câu cho mỗi họ rồi viết vào `outline`, `stroke`: gốc bám vào đâu, thân dày mỏng mấy lần, chỗ gập có gì, nhánh rẽ từ đâu, đầu mút nhọn hay chẻ hay tan, quầng rộng bao nhiêu.

## Khối trong, vòng khép kín, mặt sàn

Rải nhiễu cho giống luôn ra sai. Đo ra mét trước, đặt chỗ, rồi mới vẽ.

- **Vẽ theo lớp, từ sau ra trước**, ghi vào `layers`. Một lượt vẽ gộp ra mảng bệt.

| Khối | Lớp, từ sau ra trước |
|---|---|
| luồng khói | thân mờ, đặc ở gốc → màng hai lệch hướng, trượt lên màng một → một mép sắc 2–3 px, mép kia mất → lỗ thủng dài theo dòng, ngọn xé 2–4 ngón → bụi mịn trong thân, vài bông tuyết lớn ngoài mép |
| vỏ băng chia ô (KN: beam băng) | lòng ô trong, sương ăn vào từ **một** phía → viền ô phồng ở chỗ ba ô gặp nhau → đường sáng mảnh hai bên viền → khe tối 1–2 px nằm **giữa** viền → bụi tuyết đọng ở góc dưới ô |
| tấm băng sàn (KN: beam băng) | sương đặc ở chân, loãng dần → 7–12 gân lớn, gốc to ngọn mảnh → mỗi gân chẻ 2–4 nhánh → vân hạt giữa gân → mép vỡ vụn, vài gân vượt ra ngoài |
| nước văng, bọt (KN: chém nước) | mảng đặc ở lõi → khe mảnh trong lòng theo phần sáng còn thiếu → lỗ dài, cổ thắt → sợi và tua sắc mép → vụn |
| tinh thể | mặt tối → mặt sáng → cạnh sáng mảnh → vết trong lòng → chân chìm vào tấm băng |
| nhũ băng (KN: beam băng) | dải gốc liền → thanh dài ngắn chênh 3–6 lần, có quãng trống → cạnh sáng một bên → mút kim |

- Khe tối, viền sáng và sương của cùng một vỏ nằm **chung một hệ ô**. Vẽ thành hai tấm rời thì phải dùng chung bộ tâm ô, nếu không đường nứt chạy lạc giữa lòng ô.
- **Đo ô trên ref trước**: đếm số ô nhìn thấy, đo cỡ ô lớn nhất và nhỏ nhất, phần thân còn lộ ở ba đoạn trên, giữa, dưới. Vẽ xong đo lại đúng các số đó.
- **Khối trong** (băng, kính): lòng ô gần như trong suốt, đặc chỉ ở viền ô, chỗ ba ô gặp nhau, đỉnh và chân. Viền khối dày lên là `fresnel` của shader.
- **Vòng khép kín**: đếm số sợi thật trong ref, thường hai tới năm sợi mảnh lệch tâm và lệch nghiêng nhau. Mỗi sợi là một dải khép vòng.
- **Mặt sàn**: nền bậc thềm sáng dày ở gốc và loãng dần, rễ to gãy khúc chẻ nhánh vượt ra ngoài nền, màng tối giữa các rễ để rễ nổi. Vẽ thêm vài rễ hướng thẳng về camera ref vì phối cảnh nén chúng lại còn rất ngắn. Cỡ lấy ở `foot` của bước 3D, đừng lấy theo tỉ lệ hộp trên ảnh. Vết nứt vẽ rời thành từng nét mảnh gãy khúc thì đọc ra tia sét: gân phải mọc ra từ tấm sương, cùng một hình.

## Hình của nhiễu và mask

| Muốn | Hình nhiễu | Trong thư viện |
|---|---|---|
| tan thành mảng to, vạn năng | mây mềm | `Noise_GE_000`, 008 |
| tan thành ô, vân băng, đá | ô tế bào, vân viền ô | `Noise_GE_005`, 006, 026 |
| rách theo chiều dọc: vỏ, cột, aura | vệt dọc | 001–003, 010 |
| kéo theo gió, theo cú quét | vệt xiên | 019, 024, 027 |
| lửa, dung nham, dòng xoáy | vân cuộn | 015 |
| bọt, dịch, độc | bong bóng | 007, 009 |
| tan cứng kiểu toon | mảng loang lổ cứng | 020, 023 |
| số hóa | ô vuông, thoi | 017, 018, 025 |
| điện chạy trên mặt | tia gấp khúc | 022 |

Ô nhiễu mới: `python ../vfx-creator/scripts/noise.py list`, mười ba công thức theo chất, đã trải đều độ xám. Ô làm `erode` mà độ xám dồn ở giữa thì tan ào một phát, `noise.py check` đo được.

Mask hay dùng: tối dần một đầu (đầu dải), nhọn (đuôi), nón (luồng phụt), mép lửa (cột), viên nhộng (thân tia). Mask là dải xám trơn thì `gradient`, đừng vẽ tay.

Tên `Noise_GE_*` là của thư viện tham khảo. Texture dùng được ngay nằm trong kho của `vfx-creator`: `../vfx-creator/assets/textures/index.csv`.
