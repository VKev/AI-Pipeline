# Soi bản dựng từ mọi góc

**Loại:** Cách làm.

Đọc ở mục 3.5 của component đầu tiên và ở mục 4, với mọi effect: có ref nhiều góc, có ref một góc, hay không có ref. Đường dẫn lệnh tính từ thư mục skill.

Mục: [Vì sao phải soi đủ góc](#vì-sao-phải-soi-đủ-góc) · [Vòng làm việc](#vòng-làm-việc) · [Đọc kết quả: sai ở mấy góc thì sửa ở bước nào](#đọc-kết-quả-sai-ở-mấy-góc-thì-sửa-ở-bước-nào) · [Sửa trong không gian 3D, không sửa theo góc](#sửa-trong-không-gian-3d-không-sửa-theo-góc) · [Góc không có ref](#góc-không-có-ref) · [Số nói một đằng, mắt thấy một nẻo](#số-nói-một-đằng-mắt-thấy-một-nẻo) · [Chấm và dừng](#chấm-và-dừng)

## Vì sao phải soi đủ góc

Một góc không nói được độ sâu. Mảng bọt đặt gần camera gấp rưỡi mà nhỏ đi đúng bằng ấy thì trùng khít ở góc đó, và vắt ngang mặt nhân vật ở góc bên cạnh. Mọi phép so ở một góc (`likeness.py`, `closeup.py`, `foam.py like`) đều mù với lỗi này. Ngược lại, có hai góc trở lên thì mỗi lỗi chỉ còn một cách giải thích, nên góc phụ của ref là thứ quý nhất để tìm ra **bước** nào sai chứ không chỉ thấy là sai.

| Ref có | Soi thế nào |
|---|---|
| nhiều góc (nhiều clip, hoặc clip có camera đi vòng) | so **từng góc** với ref ở ít nhất ba giây, tìm part sai, sửa, đo lại **tất cả** góc. Các hướng mà ref không quay thì vẫn xoay mà nhìn |
| một góc | so góc đó với ref, rồi xoay 45, 90, 135, 180, 270°, sát sàn, chếch cao, từ trên |
| không có | xoay đủ các góc trên |

## Vòng làm việc

1. **Camera của từng góc ref.** Giải một lần ở bước 3D: [several-views.md](../../vfx-3d/references/several-views.md) ra `views.json`. Ref một góc thì bỏ qua mục này.
2. **Chọn góc và giây sẽ soi.** Mặc định ba giây: lúc nhiều thứ cùng hiện nhất, giữa chừng, lúc tan. Lúc tan hay bị bỏ quên và thường sai nhiều nhất. Effect dài hoặc nhiều pha thì tự đặt `--at`, mỗi pha một giây.

   ```sh
   python scripts/angles.py take TAM/effect.json views.json    # không có ref nhiều góc: bỏ views.json
   ```

3. **Đo.** In mỗi góc sai gì, ở đâu trong khung, rồi gộp lại thành danh sách "sửa ở đâu", nặng trước nhẹ sau. Kèm tờ ảnh `ref | dựng | chỗ thiếu, chỗ thừa`, một tờ cho các góc xoay, và phần [đi một vòng](#đi-một-vòng-máy-chặn-gì-mắt-chấm-gì).

   ```sh
   python scripts/angles.py measure TAM/effect.json TAM/RA.html TAM/goc.png
   ```

4. **Nhìn tờ ảnh trước khi sửa.** Số chỉ ra chỗ cần nhìn, mắt quyết định nó là lỗi gì. Hai lệnh giúp tách ra:

   ```sh
   python scripts/angles.py sheet TAM/effect.json TAM/RA.html TAM/g5.png --view g5 --only VB1,VB2    # một góc, chỉ vài lớp, đặt cạnh ref
   python scripts/angles.py flat  TAM/effect.json TAM/RA.html TAM/trai.png --views views.json --on A --at 0.24,0.4    # trải mặt vành hoặc mặt sàn từ mọi góc
   ```

   `flat` là cách nhanh nhất để thấy nét còn thiếu: trên mặt đã trải, ref và bản dựng nằm chồng cùng một thước góc quanh vành, nên đọc thẳng được "thiếu nét ở 150–190°, lệch ra ngoài 0,2 m". Thêm nét theo số đó thì đúng ở mọi góc cùng lúc, thay vì chỉnh cho vừa từng góc.
5. **Sửa ở bước đầu tiên sai**, theo bảng dưới, và chỉ bằng thứ có nghĩa trong không gian: [Sửa trong không gian 3D](#sửa-trong-không-gian-3d-không-sửa-theo-góc). Mỗi thay đổi một bản riêng, đừng gộp rồi mới đo.
6. **Đo lại mọi góc, không chỉ góc vừa sửa.** Lệnh so với lần đo trước và báo góc nào kém đi. Nhận hay bỏ theo luật ở cuối mục đó.

## Đọc kết quả: sai ở mấy góc thì sửa ở bước nào

Số góc cùng báo một lỗi là manh mối chính, `measure` đã gộp sẵn:

| Lỗi | Ở hầu hết các góc | Chỉ ở một hai góc |
|---|---|---|
| **thiếu** hình | thiếu hẳn một part hoặc một lớp: `vfx-parts`; cung đi chưa đủ dài: `vfx-3d` | có nét chỉ thấy từ góc đó: thêm vào kiểm kê ở `vfx-bbox` rồi `vfx-parts`; hoặc dạng quá mỏng khi nhìn cạnh: `vfx-3d` |
| **thừa** hình | to quá, sống lâu quá: cỡ, curve | tấm quay về camera hoặc tấm sàn xòe ra ở góc đó: đổi dạng ở `vfx-3d`, hoặc cho mờ theo góc nhìn (`edgeOn`, `band.graze`) |
| **lệch** chỗ | sai giờ hoặc sai hướng ngay trên ảnh: `vfx-motion`; sai tâm: `vfx-3d`. Góc chính khớp mà **mọi góc còn lại** cùng lệch: sai độ sâu, `vfx-3d` | sai trục, độ nghiêng, hoặc sai **kiểu quay**: `axis`, `lean`, `form` ở `vfx-3d` |
| **sáng** hơn, tối hơn | mức sáng, `ramp` | lớp cộng sáng chồng nhau theo hướng nhìn đó, hoặc mặt trước mặt sau khác nhau |
| **quầng** thiếu | quầng hẹp hoặc tắt sớm: curve của lớp quầng | quầng nằm trong một mặt nên mất ở góc nhìn sát mép: cho quầng quay về camera dọc đúng đường của hình. Quầng lệch hẳn sang một bên thì sai tâm |
| **nét** nhiều hơn, ít hơn | mật độ nét của texture: `vfx-texture` | texture bị ép hoặc giãn ở góc đó: chiều UV, cỡ |
| chỉ sai **lúc tan** | tan sớm hoặc muộn: `vfx-animation`; hoặc thiếu những nét mảnh ref còn giữ tới cuối | hai dải tan ở hai hướng khác nhau: giờ rút theo từng chỗ trên dải |

Sửa xong nhớ ghi ngược về bước đó (part mới, dạng mới, điểm gắn mới), nếu không trang nói một đằng, effect chạy một nẻo.

## Sửa trong không gian 3D, không sửa theo góc

Một lớp chỉ có **một** chỗ đứng, một trục, một kiểu quay cho mọi góc. "Dời sang trái 10 điểm ảnh ở góc 4" không phải một cách sửa: nó phải dịch ra được thành mét, độ, hoặc kiểu quay, rồi cả sáu góc cùng đổi theo. Không dịch ra được thì chưa hiểu lỗi. Đừng cho lớp nào đổi chỗ, đổi cỡ theo camera để vừa từng góc; người chơi xoay tới giữa hai góc là lộ. Hai thứ được phép, vì hình không đổi chỗ: khói, lửa, vòm sáng xoay cả khối theo camera (`rig`), và đổi êm giữa hai bản của **cùng một hình** (`sight`). Vật đặc và mặt sàn thì không.

Một chỗ sai có thể do năm thứ. Đi từ trên xuống, vì thứ đứng trên mà sai thì thứ đứng dưới có thử cũng không ra khác biệt:

| Thứ tự | Hỏi | Dấu hiệu | Công cụ | Bước |
|---|---|---|---|---|
| 1. camera | mọi lớp cùng lệch một phía ở đúng một góc? | `measure` in dòng Camera | `views.py check` | Motion |
| 2. chỗ đứng | góc chính trùng khít, mọi góc còn lại có đủ mảnh mà nằm lệch? | chồng ref lên bản dựng thấy đôi mảnh giống nhau đứng cách nhau | mảnh rời: `views.py depth`. Vành, bụi: `flat` | Motion |
| 3. kiểu quay | lớp rộng ở góc này, mất hoặc dẹt ở góc kia, trong khi ref không vậy (hoặc ngược lại)? | `turn` ra một kiểu hơn hẳn | `angles.py turn` | 3D |
| 4. cỡ, độ nghiêng | hụt hoặc dư đều một phía ở mọi góc? | `flat` lệch cùng một khoảng mét | `flat`, `turn` (dòng "nghiêng") | 3D |
| 5. hình, giờ | đúng chỗ, đúng cỡ mà khác nét, khác lúc | chỉ sai nét hoặc chỉ sai lúc tan | `sheet` | Texture, Animation |

**Độ sâu của mảnh rời.** Mảnh theo dõi ở một góc thì độ sâu là đoán. `depth` giữ mảnh trên tia nhìn của góc chính, trượt ra xa hoặc lại gần, phóng cỡ theo cùng tỉ lệ, rồi chọn chỗ mà các góc kia ở nhiều giây đều có hình cỡ đó. Góc chính không đổi một điểm ảnh nào. Chỉ dùng mảnh ghi `sure`; giọt dưới 12 cm thì để nguyên, chúng khớp nhầm sang nhau.

**Kiểu quay.** Độ sâu xong mới chạy:

```sh
python scripts/angles.py turn TAM/effect.json TAM/RA.html --views views.json --only BO1,VA5,VN1
```

Mỗi lớp một bảng: dòng là kiểu quay, cột là góc, số là độ giống với phần mà lớp đó phải lo (ref trừ đi mọi lớp khác). Đọc như sau:

- `tb` không tính góc chính. Hai kiểu cách nhau dưới 0,02 thì coi như bằng, giữ kiểu đơn giản hơn.
- **Góc nhìn sát mép mặt đó** là góc phân xử. Một kiểu chỉ thua ở đúng góc ấy là bằng chứng mạnh, không phải ngoại lệ.
- Mọi kiểu đều gần 0: chỗ hoặc giờ còn sai. Quay lại hàng 2.
- Một kiểu hơn trung bình nhưng có góc tụt: thường là lớp gộp hai loại mảnh. Tách lớp rồi thử lại, đừng lấy số trung bình.

**Luật nhận một thay đổi**, đủ cả ba:

1. Trung bình mọi góc của `measure` tăng.
2. Không góc nào tụt quá 1–2 điểm phần trăm.
3. Nhìn tờ `sheet` ở góc đổi nhiều nhất **và** các góc xoay không thấy thứ gì mới lạ: vệt dài, chùm gai, mép tấm. Số chỉ đếm chỗ trùng nên không thấy những thứ này.

Tăng dưới nửa điểm mà mắt thấy lạ thì bỏ. Nhận rồi thì sửa cả ở bước đã chọn sai (`form`, `why`, `turn` của `3d.json`, điểm gắn của Motion).

## Ref chỉ có một góc: dựng đủ 360° ngay từ đầu

Hình nhấc hoặc vẽ theo một góc rồi chiếu lên mặt 3D thì chỉ đúng ở góc đó: xoay ra là thủng, kéo dãn, lộ mép cắt. Trước khi dựng, xếp **từng part** vào một dòng dưới đây, và làm luôn phần ref không cho thấy.

| Part | Cách làm để đúng mọi góc | Đừng |
|---|---|---|
| vật đặc (vỏ đá, băng) | mesh đủ vòng; texture ghép từ các bản xoay của mảng ref thấy được, chỗ nối đi theo nhiễu. Bản tách từ ref để `sight.near`, bản đủ vòng để `sight.away`, bản đủ vòng hiện **trước** khi bản ref tắt | nửa vỏ cầu quay về góc ref |
| khói, lửa, vòm sáng, quầng | `rig` quanh tâm khối. Nhìn từ trên (khoảng 55–75° trở lên) đổi sang bản vòng tròn bằng `sight.up`, bản đứng tắt bằng `sight.flat` | ghép thêm tấm ở hai bên hông |
| sàn (vòng sóng, vết nứt, ký hiệu) | tờ vuông, tâm nổ ở giữa. Chỗ ref không thấy (ngoài khung, khuất sau cầu, khói, cột sáng) lấy từ chỗ thấy được ở **cùng bán kính**, xoay quanh tâm | để trống, soi gương thẳng, xoay sàn theo camera |
| vòng, vũng trông lệch tâm về sau | giữ sát sàn, **dời tâm** ra sau cho vòng khít (`film.py`, `z:"fit"`). Chỉ ký hiệu bay lơ lửng thật mới có độ cao | đặt lên mặt nhô, nâng lên cho khớp |
| cột sáng đứng | tấm `upright`; nhìn từ trên thì lõi tròn | tấm cố định |
| tia, mảnh, dải lửa | đường 3D thật | tấm quay về camera |
| chớp một, hai khung đầy màn hình | quay về camera ở mọi góc | |

Soi ít nhất 45, 90, 135, 180, 225, 270, 315°, sát sàn, chếch cao, từ trên, **mỗi pha một giây**, trên cùng một tờ ảnh có góc ref ở hàng đầu. Sửa xong thì so lại góc ref: nó không được đổi.

Khi ghép phần ref không cho thấy:

- **Vỏ đặc cần viền tối và mặt lồi lõm thật.** Bật `depth` cho lớp để mặt sau không lộ qua mặt trước, `params.fres` cho rìa tối đi. Thiếu hai thứ đó thì quả đá nhìn ra viên bi thủy tinh.
- **Vỏ đứng đúng tâm và đúng cỡ của bản ref.** Lệch một chút thì lúc đổi bản thấy hai đường viền.
- **Nhiễu ở chỗ nối tính theo hướng 3D**, không theo UV, nếu không vân túm lại ở hai cực. Chỗ mọi mảng đều trống thì lấp bằng màu trung bình, không để đen.
- **Đừng tin nửa sau của tờ sàn khi có khối sáng cao đứng trên nó.** Ngọn lửa và vòm ở ref chiếu xuống sàn thành mảng dài có góc nhọn. Bỏ nửa đó, lấy bản xoay của nửa trước.
- **Bản nhìn từ trên chia vòng không đều** (mốc góc lệch nhau, biên độ nhỏ), nếu không thì ra kính vạn hoa hoặc hình có góc.
- **Thứ dính sàn thì nằm sát sàn ở mọi góc.** Vòng sóng, vũng sáng, vết nứt, ký hiệu nhìn thấp thì dẹt thành một vệt: đó là đúng. Đừng dựng tấm đứng, ụ sáng hay mặt nhô để bù cho nó.
- **Lớp đứng không được mang hình của sàn.** Ở góc ref nửa sau của vòng sàn chồng lên chân tia, chân lửa, chân khói, nên lúc tách hay dính theo. Góc ref trùng khít, xoay ra là một tấm dựng 90°.
- **Vật đứng trên sàn thì chân chạm sàn và vẽ sau sàn.** Vật lơ lửng (sương, quầng) thì tan dần ở chân. Chân cắt phẳng là hỏng.

## Đi một vòng: máy chặn gì, mắt chấm gì

`measure` không kèm `--view` tự đi một vòng: từng component đứng một mình, ở mười một góc và ở góc giữa lúc đổi bản, năm giây trong đời nó, so với **chính nó ở góc ref**. Camera xoay quanh tâm các hạt đang sống ở giây đó, nên component nổ ở nhiều chỗ khác nhau vẫn đứng giữa khung. Bản đo cả khung hình không thấy gì: bản hỏng và bản đúng ra cùng một số.

| Máy báo | Thường là | Sửa |
|---|---|---|
| hở N° ở phía camera ref không thấy | khói hoặc vỏ chỉ có nửa trước (component có dải chạy dọc đường thì không xét) | vòng kín khi nhìn từ trên, hoặc vỏ đủ 360° |
| thủng, hình vỡ, rỗng một bên | nửa vỏ cầu, tấm ghép ở hông | vật đặc, khiên: vỏ đủ 360°, hoặc `rig`. Vỏ nổ, cụm điện vốn đã rách: đừng làm vỏ, dùng 2–3 tấm quay về camera lệch sâu (`card` của `vfx-3d`) |
| quả bóng nhăn, mảnh vỏ cong, lưỡi liềm ôm một quả tròn; góc ref vẫn trùng khít | hình của một góc trải lên cầu, chén, vòm thật | về bước 3D: đổi sang `card`, thứ có trục thì tấm khóa trục `velocity` kèm một `disc` chỉ hiện khi mắt gần thẳng trục (`graze`). `form3d.py check` báo `DÁN CONG` khi uv là đúng phép chiếu của một camera; trường hợp đã vẽ lại theo kinh vĩ thì nó im, phải xoay gần mà nhìn |
| chỉ còn N% diện tích, mất hẳn hình | tấm đứng yên nhìn đúng mép | `rig`, hoặc bản thứ hai với `sight` |
| tối còn N% | hình vẽ chưa trọn, trải tới chỗ trống | vẽ cho trọn |

Lỗi **nặng** (mất hẳn hình, thủng, hở) thì `publish` từ chối; lỗi nhẹ (co, tối, dẹt, phình) thì chỉ nhắc, mắt quyết. Thứ nằm sàn dẹt khi nhìn thấp là đúng, máy không tính. Component vốn chỉ có một phía (bụi hất về trước, máu văng theo nhát chém) thì ghi `"oneSide": "lý do"` vào component đó, từ 20 chữ trở lên. Đừng dùng nó để cho qua một khối làm dở.

**Máy không thấy** mép cắt thẳng, mép đĩa lộ, góc nhọn, mảng xám sống một khung: effect vẽ tay vốn đầy mép thẳng nên không có số nào tách được. Hai tờ `*-vong1.jpg`, `*-vong2.jpg` dành cho việc đó: mười hai góc, mười bốn giây, hàng đầu là góc ref. Đọc **từng cột**, hỏi hàng nào kém hàng đầu. Rồi phóng to từng khung của đoạn chớp và đoạn khối này nhường chỗ cho khối kia, vì lỗi hay chỉ sống một tới ba khung.

### Từng lớp đứng một mình

`measure` ra thêm `*-lop.jpg`: mỗi lớp một ô ba ảnh, **góc ref | sát sàn | từ trên**, không có lớp nào khác. Phép đo gộp cả component nên báo 0 lỗi trong khi một lớp mang hình của vật khác; chỉ tờ này thấy. Đi từng ô và hỏi:

1. Ô này có hình của **vật khác** không? Tấm laser có nửa vòng, tấm sương có vũng sáng: tách lại ở phim.
2. Lớp nằm sàn thì ảnh giữa có dẹt, ảnh phải có tròn không? Không thì nó đang đứng hoặc đang nhô.
3. Có đáy phẳng, cạnh thẳng, góc vuông không?
4. Lớp chỉ hiện ở một góc (`sight`): góc kia trống là đúng.

Dòng `NGHI` là máy nhắc một tấm đứng có cùng nét với một tờ sàn. Xem xong ghi vào `effect.json` `solo.ok: true` và `solo.off` (đã xem gì, còn gì lạ, phần nào suy ra). Thiếu thì `publish` từ chối. Bản dựng đổi thì phải xem lại.

Xem riêng lúc đang dựng, không ghi gì vào `effect.json`:

```sh
python scripts/orbit.py solo  TAM/effect.json TAM/RA.html TAM/lop.jpg --only PT02,PT09
python scripts/orbit.py sheet TAM/effect.json TAM/RA.html TAM/goc.jpg --at 5.0,5.8,6.1 --views 0,30/5,210/5,45/12,0/84 --zoom 1.6
```

**Người dùng gửi ảnh một góc hỏng thì tìm theo thứ tự này:** chụp đúng góc và giây đó bằng `sheet` → bật từng lớp (`--only`) tới khi lỗi hiện ra một mình → mở tờ texture của lớp đó → sửa ở chỗ tạo ra tờ → `sheet` lại góc đó, và so lại góc ref. Đoán lớp theo tên là hay đoán sai.

## Góc không có ref

Không có ảnh để so thì so với chính góc ref của bản dựng: cùng một giây, một component không được mất hình, dẹt thành một nét, sáng gấp rưỡi hay rối hơn hẳn. `measure` báo sẵn bốn thứ đó. Phần còn lại nhìn bằng mắt trên tờ góc xoay, đi hết danh sách:

- Có đọc ra cùng một đòn không? Lực vẫn đi đúng hướng đó không?
- Tấm mỏng, mép vuông, vết cắt vào sàn hay vào người.
- Vòng, quầng có còn chung tâm, chung trục với hình chính không.
- Khói, bụi, bọt có cùng ngả về một phía ở mọi góc không.
- Từ trên và sát sàn: vết sàn còn nằm sàn không, thứ bay cao có nằm đúng trên đầu chỗ của nó không.
- Khớp với năm câu `views` của part `hero` ở bước 3D không.

Dải phẳng (vành chém, vòng phép) nhìn đúng mép thì **phải** mỏng đi. Đó là hình thật, ghi vào `off` một câu rồi cho đạt, miễn là còn bọt, nét, quầng giữ dáng ở góc đó.

## Số nói một đằng, mắt thấy một nẻo

- `trùng hình` thấp không có nghĩa là xấu. Nét mảnh lệch hai điểm ảnh đã mất nửa số trùng, và lúc tan hình chỉ còn nét mảnh. Dùng số để so **trước với sau**, đừng đặt một ngưỡng chung. Nó cũng không nói được là giống: chấm giống ref bằng `likeness.py`.
- Chỗ nhân vật đứng không được chấm: khối thay thế không có tay, tóc, áo như ref.
- Nền sáng hoặc nền xanh nuốt mất phần nhạt của ref (quầng trên trời, bọt trên mây). Thấy "thừa" ở đúng chỗ đó thì xem một góc khác có nền tối.
- Camera giải sai vài điểm ảnh thì **mọi** component cùng lệch một phía ở góc đó. Thấy vậy thì chạy lại `views.py check`, đừng dời effect.
- Một component mang nhiều lớp thì chạy `--by layer` để biết lớp nào.

## Chấm và dừng

Mỗi góc trong `angles` của `effect.json` điền sau khi nhìn tờ ảnh:

```json
{"id": "g5", "name": "Bên trái", "kind": "ref", "same": "hai vành, bụi, bọt cùng chỗ và cùng dáng", "off": "bọt cuối đòn thưa hơn", "ok": true}
```

- Góc ref cần `same`, `off`, `ok`. Góc xoay cần `off` (thấy gì lạ, không có thì ghi "không") và `ok`.
- `ok: true` nghĩa là đặt cạnh ref thấy cùng khối, cùng chỗ, cùng nhịp. Còn khác thì ghi thật vào `off`, đừng hạ chuẩn.
- **Góc nào còn `ok: false` thì `publish` từ chối.** Phải đẹp ở mọi góc, không chỉ góc ref. Chỉ được bỏ qua một góc khi người dùng nói game khóa camera: chép lời đó vào `"locked"` của góc ấy.
- Dừng khi góc nào cũng đạt, và vòng sửa cuối không còn làm góc nào tốt lên rõ rệt.
- `publish` chặn khi còn góc chưa chấm, còn lỗi ở phần đi một vòng, hoặc bản dựng đã đổi mà chưa đo lại. Trang chung hiện mọi góc ở bước Ghép lớp: ảnh ref bên trái, bản dựng vẽ trực tiếp bằng đúng camera đó bên phải.
