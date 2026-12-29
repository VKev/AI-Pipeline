# Cổng dựng lại

**Loại:** Cách làm.

Đọc khi một bước báo HỎNG ở cổng, khi một bước bị khóa không cho ghi, và khi bản dựng lệch ref mà chưa biết sai từ bước nào.

Ý chính: **mỗi bước phải dựng lại được ref từ chính điều nó kết luận**, đo trên điểm ảnh. Bước đầu tiên không dựng lại được là bước sai. Sửa ở bước sau chỉ che lỗi, và effect sau lại sai y như vậy.

```sh
python scripts/gate.py bbox INPUT_DIR --save        # sau mỗi lần ghi một bước. Bước sau chỉ ghi được khi cổng này QUA
python scripts/gate.py all  INPUT_DIR               # đo hết, sửa từ bước hỏng đầu tiên
python scripts/gate.py see  INPUT_DIR TAM/hai.png   # part có hai đồng hồ: hai thứ đó nằm ở đâu
python scripts/gate.py eye  INPUT_DIR TAM/mat.png   # mỗi part lớn một hàng theo tuổi, để nhìn rồi ghi lời soát
python scripts/gate.py why  INPUT_DIR motion HOM.than1 "lý do thấy trên ảnh"
```

Sửa một bước thì cổng của nó hết hiệu lực, phải đo lại.

## Từng cổng đo gì, hỏng thì sửa gì

| Cổng | Đo | Hỏng nghĩa là | Sửa |
|---|---|---|---|
| `bbox` | điểm sáng của effect nằm ngoài mọi hộp, từng ảnh | có thứ chưa ai thấy; mọi bước sau sẽ thiếu nó | nới hộp hoặc thêm hộp ở đúng khung được nêu |
| `parts` | trong một part, các điểm có cùng một đường nguội không; part lớn đã có người nhìn chưa | hai thứ gộp làm một, hoặc mảnh của part khác lọt vào | tách part; đóng hộp mảnh kia; chạy `see` để thấy chỗ |
| `motion` | đo lại trên ảnh hướng dời, độ nở, chiều lộ, chiều trượt của từng part, so với lực đã khai. Trang cũ còn mô phỏng ở bước này thì đo như `d3` | lực, hướng hoặc việc của part khai sai | sửa đúng lực hoặc part được nêu; số đo sai thì ghi `against` |
| `d3` | chỗ đứng trong không gian: part có nằm ở điểm gắn hay trên trục của lực không, hay bị đẩy theo hướng nhìn của ref; rồi chiếu điểm gắn, độ lệch, cỡ của part xuống ảnh, so với hộp to nhất; thả hạt của từng emitter xuống ảnh, so với hộp của ID ở `like`; so vector 3D với mũi tên 2D | sai chỗ gắn, sai cỡ mét; đường bay, bán kính, giờ sinh hoặc `like` khai sai | sửa `anchor`, `offset`, `size`; vật bay hoặc có nhiều bản thì `place: particles`; sửa đúng emitter được nêu |
| `texture` | ô có alpha, thuần xám, nhiều bậc tông, không chạm mép | ô phẳng, còn màu, hoặc hình bị cắt thẳng ở mép | cắt lại bằng `cool.py` hoặc `warp.py` |
| `animation` | tuổi thọ so với số khung đếm được | sống quá lâu hoặc tắt quá sớm | sửa `life`, hoặc thiếu hộp ở vài khung |
| `creator` | bản đồ cháy của ô khác, số màu tràn, **bậc nhiệt**, **góc khuất** | bản dựng lệch dù phân tích đúng | xem hai mục dưới |

**Cổng `bbox` không thấy hộp con bị thiếu** khi đã có hộp bao ngoài trùm lên chỗ đó. Gieo thử: hộp đứng riêng bị bỏ thì bắt được 4 trên 5, hộp nằm trong hộp khác thì 0 trên 14. Phần đó do `vfx-bbox/scripts/sweep.py` và mắt lo.

### Ref chỉ có vài ảnh rời (dưới tám ảnh)

Không ai biết hai ảnh cách nhau bao lâu, nên máy **không đo** đồng hồ, tuổi thọ, thứ tự nguội. `status` ghi "máy không đo được gì, chỉ dựa vào mắt". Khi đó mọi part lớn phải có lời soát, kể cả part chỉ hiện ở một ảnh (dẫn `ảnh 2` thay cho số khung), và số giây trong `notes` phải nói là phỏng đoán.

Chỗ sáng **và giữ nguyên màu** ở mọi ảnh (thác nước, đèn, thanh máu) được coi là cảnh nền và in ra dưới "chú ý". Đọc dòng đó: có effect lọt vào thì đóng hộp. Vật nền chỉ sáng ở vài ảnh thì khai trong `skip` của bước BBox.

## Part trước, Motion sau

Đường bay là đường bay **của một part**. Part gộp nhầm thì đường bay đo được là trung bình của hai thứ, và mọi bước sau thừa hưởng nó. Vì vậy Part chỉ cần BBox, còn Motion dùng đúng các component mà Part đã chốt.

Một part là **các điểm nguội theo cùng một đường**. Ba thứ dễ nhầm:

- **Rìa nguội trước lòng** vẫn là một part: hai đường giống nhau, chỉ lệch giờ.
- **Quầng quanh lõi** vẫn là một part: đường của quầng bằng đường của lõi nhân một số cố định.
- **Một hình đặt ở nhiều chỗ** (ba quả cầu, năm nhát chém) phải đo từng chỗ. Hộp bao cả ba chỗ trộn ba đồng hồ lại.

### Vì sao phải có lời soát bằng mắt

Thử trên tám effect, cố tình gộp các part khác nhau cùng component: đặc trưng đo được (độ nóng, màu, độ đặc, dáng, tuổi thọ) chỉ bắt được khoảng **một phần ba** số lần gộp nhầm khi cho phép báo oan 10%. Cổng `parts` vì vậy **không chứng minh được** part đúng. Nó bắt lỗi rõ, còn lại là mắt:

1. `gate.py eye INPUT_DIR TAM/mat.png`: mỗi part lớn một hàng, các ảnh theo tuổi.
2. Với từng hàng trả lời: một vật hay hai, hình gì, nguội ra sao, thứ gì nằm đè lên.
3. Ghi `{"CUT3": "nhiều cánh cắt từ một nhát; f235 kem đặc, f239 cam còn lõi vàng, f241 đỏ cam, cánh dưới nguội chậm hơn"}` rồi `gate.py eye INPUT_DIR notes.json`.

Lời soát phải dẫn số khung của chính part đó. Part đổi thành viên thì lời cũ hết hiệu lực. Chép một câu cho nhiều part thì bị từ chối.

## Mô phỏng ở bước 3D: giữ luật bay, chỉ dời và phóng

Emitter ghi `like` thì bề rộng của đám hạt lấy từ hộp của ID đó: **phóng một lần cho cả đời**, quanh chỗ sinh. Chỗ sinh không dời: dời theo tâm hộp là dời trên mặt ảnh của ref, xoay ra thì hạt tóe từ khoảng không. Chỉ `along` và `rise` được trượt, và chỉ dọc trục của nó. Hướng, nhanh dần, hãm lại, bề dày theo chiều sâu là của luật bay (`vfx-3d/scripts/pin.py`).

Không ghim theo từng ảnh. Đã thử: hộp nhiễu vài điểm ảnh làm hạt giật, các phép soát lực hỏng hàng loạt, và cổng tự khớp với chính nó nên không còn đo được gì.

## Bậc nhiệt

`vfx-creator/scripts/bands.py measure SPEC PAGE INPUT_DIR`. Chia ảnh thành năm bậc sáng, so diện tích từng bậc từng khung giữa ref và bản dựng, theo component. Nó gọi tên lỗi:

| Câu | Sửa |
|---|---|
| nguội muộn, nguội sớm | bảng màu theo tuổi, hoặc giờ sinh |
| tắt muộn, tắt sớm | `life` |
| quá to, quá nhỏ | cỡ, hoặc số lớp chồng |

## Góc khuất

Ở góc ref, mọi điểm trên cùng một tia nhìn trông như nhau, nên khớp ref tuyệt đối vẫn có thể sai khối. `vfx-creator/scripts/unseen.py measure SPEC PAGE INPUT_DIR` đọc vị trí thật bằng mét, không cần ref có góc đó:

| Lỗi | Nhìn từ bên sẽ thấy | Sửa mà góc ref không đổi |
|---|---|---|
| lệch dọc tia nhìn so với điểm gắn | hình rời khỏi người, khỏi sàn | kéo điểm về dọc tia nhìn, nhân cỡ theo tỉ lệ khoảng cách |
| cả đám nằm trên một mặt vuông góc với máy quay | chỉ còn một vệt | cho mỗi hạt một góc chĩa tới hoặc lui, giữ nguyên tia nhìn |
| gai chỉ chĩa trong mặt ảnh | xoay 90° thì mất chùm | như trên |

`unseen.py seed` gieo hai loại lỗi mà góc ref không thấy, để thử chính phép kiểm. Hình chính vẫn phải được nhìn ở 45, 90, 180 độ và từ trên, theo câu `views` của bước 3D.

## Khi nào được nhận một chỗ báo (`why`)

Chỉ khi đã nhìn ảnh và thấy **thước không áp dụng được**: vật bị lớp khác phủ kín, hộp chỉ đóng được phần ló ra. Lý do phải nói thấy gì, ở khung nào. "Sai số nhỏ", "trông ổn" không phải lý do.

Lý do chỉ che đúng **loại lỗi** đang báo lúc ghi. ID đó hỏng kiểu khác về sau vẫn bị báo. Đừng nhận lỗi chỗ đứng của `d3` bằng `why`: sửa `offset`, hoặc ghi `aside` trong plan.

Đổi thước thì phải thử lại hai chiều: lỗi gieo sẵn vẫn bị bắt, bản đúng không bị báo oan (`gate.py test`, `unseen.py seed`). Một cổng bỗng im là dấu hiệu nghi ngờ thước trước, mừng sau.

## Lỗi đã gặp

| Thấy | Vì sao | Sửa |
|---|---|---|
| cổng báo oan 26 tuổi thọ trên ref bốn ảnh | coi số thứ tự ảnh là số khung | ref ảnh rời thì không đo theo thời gian |
| miễn cho cảnh nền thì miễn luôn cả nhát chém | chỉ xét "ảnh nào cũng sáng" | phải giữ nguyên cả màu |
| cổng `motion` cũ báo 3 lỗi, cổng mới báo 132 | đo cả component gộp lại, nhóm này bù nhóm kia; `ref error px 0` vì chế độ `remake` không đo gì | đo từng emitter với `like` của nó |
| bước Animation báo tuổi thọ sai, hóa ra BBox đóng nhầm một mẩu than cho cả chùm tia mờ ở tay | tia mờ dưới ngưỡng sáng nên không ai thấy | cổng sau lần ngược ra bước đầu; xem ảnh gốc phóng to ở đúng khung |
| bản dựng khác hẳn mà cổng `parts` QUA | cổng chỉ nhìn độ sáng gộp cả hộp | thêm lời soát bằng mắt |
