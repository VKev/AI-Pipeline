# Kinh nghiệm: nước và bọt

**Loại:** Kinh nghiệm. **Nguồn:** một nhát chém nước hai vòng, stylized, dựng theo video ref: nước lam, bọt trắng, nền cát và đá.

**Đọc khi** effect có dải nước, bọt, nước văng. Chất khác (lửa, khói, bùn) thì chỉ tham khảo thứ tự việc, số phải đo lại trên ref. Cách làm chung nằm ở [liquid.md](../liquid.md) (dải chảy), [from-ref.md](../from-ref.md) (lấy hình từ ref), [measure.md](../measure.md) (đo).

Mục: [Nước văng](#nước-văng) · [Trắng, tông, quầng](#trắng-tông-quầng) · [Bọt lấy từ video ref](#bọt-lấy-từ-video-ref) · [Nét cuối và sợi mảnh](#nét-cuối-và-sợi-mảnh) · [Lỗi đã gặp](#lỗi-đã-gặp)

## Nước văng

Nước rời mặt theo ba bước: màng, dây, giọt. Vì vậy mảnh văng là **chuỗi mảnh dẹt có gai, cạnh lõm, nối nhau bằng cổ hẹp**. Cổ đứt trước, mảnh co lại, còn giọt.

- Nút tròn nối dây ra xương và rễ cây. Mảnh cạnh lồi ra giấy vụn.
- Sheet mỗi dáng một chuỗi 6 bước, lưu khoảng cách, trộn hai ô rồi mới cắt: `water.py splash`, họ `splash`.
- **Có ref là video thì theo mục [Theo dõi từng mảng của ref](../from-ref.md#theo-dõi-từng-mảng-của-ref)**: lấy cả dáng, chỗ đứng lẫn giờ của từng mảng. Phần dưới đây dành cho ref ảnh rời hoặc không có ref.
- Chỉ có vài ảnh ref thì lấy dáng, đừng tự vẽ: `trace.py bits` tìm mọi mảnh rời trong các khung, xoay thẳng, đánh số; chọn 12–16 mảnh rồi `--pick` để ghi thành sheet sáu bước. Bỏ mảnh có cạnh cắt thẳng, đó là vật khác đè lên. Mỗi hạt lấy ngẫu nhiên một dáng.
- Đời 0,15–0,45 s. Bung nhanh rồi hãm, bay theo tiếp tuyến dải ở chỗ nó rời ra, mỗi mảnh lệch pha và lệch cỡ từ 1,7 lần.
- Trắng đục, viền sáng, bụng hơi lam. Không phát sáng như tia lửa.
- Đẩy mảnh lệch sâu ±0,25 m so với mặt dải, nếu không xoay sang ngang thấy cả đám nằm trên một tấm.
- Chiều sâu của mảnh: dời dọc tia nhìn của camera ref thì góc ref không đổi. Chỉ dời khoảng ±1/3 quãng từ camera tới vòng. Sâu hơn thì xoay ra mảnh rời hẳn chỗ nó bứt ra, gần hơn thì mảnh sát ống kính bị làm mờ. `form3d.py` báo PHẲNG cho lớp này thì nhìn ảnh xoay trước, đừng kéo sâu cho qua số đo.
- So từng chùm ở ảnh phóng to: đúng khung bắt đầu, đúng cỡ chùm lớn nhất, rồi mới tới mảnh nhỏ. Chùm lớn thiếu thì thêm bao nhiêu giọt cũng không ra nước văng.

## Trắng, tông, quầng

- Trắng thật (mọi kênh trên 225) trong lòng nước của ref chỉ chiếm 1–9%, dồn ở viền và lúc nóng. Cộng nhiều nguồn sáng rất dễ lên 40%. Nén: `t < .5 ? t : .5 + (t - .5)*mix(.36, 1., max(nóng, viền))`.
- Nửa dưới cũng phải nén (`t < .3 ? .3 - (.3 - t)*.55 : t`). Ref đậm nhất cũng chỉ là lam vừa, để nguyên thì lòng nước thành xanh mực.
- Quầng loang nhiều về phía lòng, ít ra phía ngoài. Đều hai bên thì đọc thành ống sáng.

Số đã dùng cho nhát chém nước: thân `clip .13, .30, .009, .24`, quai nhiều lỗ `clip .09, .22, .010, .20` với `cut 1.3, .36, .9, .10`, dòng bện `clip 99` và `relief .6, .9, .55, .006`.

## Bọt lấy từ video ref

Quy trình `mark`, `take`, `like` ở [from-ref.md](../from-ref.md#theo-dõi-từng-mảng-của-ref). Riêng bọt còn phải lo:

- **Lưới bọt** (sợi trắng quanh ô màng xám) khoanh vào `lace`: chỉ giữ chỗ sáng hơn xung quanh, nếu không cả lưới thành một mảng đặc.
- Mảng nằm ở chỗ nước đổi hướng: đầu lưỡi lúc hãm, chỗ dải chạm sàn, dưới chân, quanh tay cầm. Bọt dưới chân và quanh tay hay bị bỏ sót nhất.

## Nét cuối và sợi mảnh

Lúc tan, nước còn một nét trắng dày vài điểm ảnh. Bản dựng hay mất nét này sớm hơn ref vì ba thứ cùng ăn nó: mép mềm, mòn theo sợi, tông đọc ra thấp do nét quá mảnh.

- **Khung cuối cũng lấy từ ref**, không để `gone` tự cắt cho xong. Đọc tới khung cuối cùng còn thấy nét.
- `bold` (của `trace`, chỉ dùng cho dải nước) ở các khung đó: nở nét ra trước khi shader cắt (đơn vị là phần của tầm trường khoảng cách).
- `hand: [.6–.9, .1–.3]` ở các khung đó: nước đã thành nét trắng, tông không được thấp hơn nền này. Đặt sớm một khung là cả màng xám hiện lên thành mảng bẹt.
- Đỉnh sóng chỉ chói theo `heatCurve`. Chói đều mọi lúc thì nét cuối đẹp nhưng thân ở giữa đòn trắng bệt.
- Quầng tính từ trường khoảng cách, nên mảnh lại cùng nét. Quầng vẽ theo khung tấm thì nét tan rồi mà ống sáng còn đứng đó.

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| bọt như giấy vụn, rải đều | rải hạt ngẫu nhiên, ít dáng, cỡ gần bằng nhau | lấy từng mảng của ref: `foam.py`, [from-ref.md](../from-ref.md#theo-dõi-từng-mảng-của-ref) |
| tia bọt béo hơn ref | cắt ngưỡng trên ảnh đã phóng to rồi nở ra cho đủ diện tích | `foam.py take` tìm hình sắc nét từ độ phủ ở cỡ điểm ảnh gốc. Không nở nét. Xem `like` cột bề dày |
| bọt trắng phẳng như giấy cắt | lòng mảng tô đặc, trong khi ref thiếu sáng vì có khe nhỏ hơn một điểm ảnh | mở khe dọc mảng, diện tích bằng phần sáng còn thiếu (`threads`) |
| giữa hai khung ref bọt mờ và béo ra | trộn hai dáng chồng nhau | `params.drift`: hai dáng trôi theo vector tới gặp nhau rồi mới cắt mép |
| lại gần thì bọt có viền sương | bề mềm mép tính theo ô nên phóng to cùng hạt | mép mềm chặn theo điểm ảnh màn hình (họ `splash` có `drift` tự làm) |
| bọt trên đá và trên cát cùng một màu trắng tím | một dải màu cho mọi mảng | tách lớp theo nền sau lưng: trên đá, cây ngả lục lam, trên cát trắng hơn |
| bọt quanh chân biến mất trong thân capsule | tấm đặt ở tâm mảng, chìm vào khối | mặt sàn với `stand` |
| nét cuối của dải nước tắt trước ref | mép mềm và tông thấp ăn nét mảnh | `bold`, `hand` ở khung cuối của `trace`, mục [Nét cuối và sợi mảnh](#nét-cuối-và-sợi-mảnh) |
| mảng rời bị cắt cạnh thẳng | vùng chọn là hình chữ nhật | để `foam.py` xé ranh, hoặc nới vùng |
| quầng lấp khe, nhiều dòng thành một tấm | lượt đèn cộng sáng cả vào khe | `lamp.keepOff` .8–.9, soát lại `trace.py split` và nhìn khe bằng mắt |
| vòng bụi quanh chân khớp ở góc trước, từ trên thì hiện nguyên một vòng trắng mà ref gần như không có | dựng tấm phẳng nằm sát sàn. Trong ref nó là vách thấp bay cách sàn cỡ một gang tay | `band` khép kín `lean` 60–70, `graze` rộng (.12–.6) để nhìn từ trên thì mờ đi. Đo độ cao bằng `views.py flat --on floor --y` |
| hai cung bụi nhìn như hai vệt rời | một vòng kín có hai chỗ dày, chỗ mỏng gần như mất trên nền sáng | vẽ một vòng trọn, hai liềm dày cách nhau nửa vòng, không tách thành hai part |
| lúc tan, góc trước giống mà góc trên cao và sau lưng trống trơn | ref còn hai ba chục nét chỉ tím lam ôm **phía ngoài** hai vành, góc trước chỉ thấy vài nét | đọc từng nét trên mặt vành đã trải (`angles.py flat`): góc đầu, góc cuối, lệch ra ngoài bao nhiêu phần bán kính (thường .05–.2), giờ sinh, giờ tắt |
| lúc tan vành ngả tím nhạt, trong khi góc trái và góc phải của ref còn một lưỡi trắng xanh dài | thân dải mỏng đi đều, không giữ lại sợi sáng nhất dọc đỉnh | thêm một lớp sợi trắng 4–5 cm dọc đỉnh, dài 60–100° quanh vành, lộ dần khi thân mỏng đi và rút hai đầu ở khung cuối. Góc đầu, góc cuối đọc trên mặt vành đã trải |
| vành nhìn từ sau và từ trên chỉ còn lưỡi sáng, mũi cụt | thiếu màng nước mỏng trong lòng vành, chạy quá mũi lưỡi thêm 40–60° | thêm lớp màng quay về camera (`path`, `uv: "even"`, không `lay`), mờ .4–.55, sinh sau đầu nước, rút trước thân. Để nằm trong mặt vành thì góc nhìn đúng mép mất hẳn màng, còn ref vẫn thấy rộng |
| quầng mất hẳn ở góc nhìn đúng mép vành, thiếu phía ngoài vành ở các góc khác | quầng nằm trong mặt vành (`lay`), hoặc hẹp hơn thân | quầng **quay về camera** dọc đỉnh vành, rộng cỡ nửa bán kính lúc sáng, thu hẹp và ngả tím dần lúc tan. Đổi một chỗ này trung bình sáu góc tăng 3,3 điểm phần trăm, không góc nào tụt |
| quầng quay về camera tòe thành chùm gai ở mũi vành | đường cong gập về phía mắt, các khúc dải chồng lên nhau | `uv: "even"` để runtime vuốt khúc gập. Số trùng hình không thấy lỗi này, phải nhìn riêng lớp quầng ở mọi góc |
| nét, mảnh sót hiện thành sọc răng cưa hay cung dày ở góc nhìn xiên | dải `path` rộng quay về camera trong khi hình thật nằm trong mặt vành | mảnh có vân, có mép rõ, rộng hơn 15 cm bám vành thì có `lay`. Nét chỉ mảnh, quầng và màng mờ thì không |
| mảng bọt lớn vắt ngang người ở góc khác, dù trùng khít ở góc đo | đo ở một góc nên độ sâu là đoán | `views.py depth --tone white` với mọi mảng từ 12 cm, dùng mảng ghi `sure`. Ở đòn này 81 trong 191 mảng sai độ sâu hơn 10%; sửa xong độ khớp của bọt ở năm góc kia tăng từ 0,18 lên 0,245 |
| không chắc bọt nên quay về camera hay nằm theo mặt vành | thử khi độ sâu còn sai thì kiểu nào cũng ngang nhau | sửa độ sâu rồi thử lại: khóa trục dài, bề ngang quay về camera được 0,240; nằm trong mặt vành 0,205; đứng yên 0,207 |
| bọt thành vệt trắng dài nằm ngang trước người ở một góc | đổi trục dài của mảng theo mặt sàn vì điểm trung bình nhích 0,1 | giữ trục đọc từ góc chính. Tăng dưới nửa điểm mà mắt thấy lạ thì bỏ |
| giọt cuối đòn thưa hơn ref ở mọi góc | theo dõi ở một góc chỉ bắt được giọt không bị che | nhân bản giọt nhỏ, xoay lệch quanh tâm vành 15–80°, sinh trễ hơn. Không nhân mảng lớn |
| bọt chờ sẵn trước khi lưỡi tới | chép cả tàn dư đòn trước ở khung đầu của ref | bỏ mảnh chỉ sống ở khung đầu, mảnh còn lại sinh sau: `feel.py cause` |
