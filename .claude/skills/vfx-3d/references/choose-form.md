# Chọn dạng: khối 3D, mesh hay tấm quay về camera

"3D" không có nghĩa là khối đặc. Phần lớn VFX đẹp là **đường đi 3D và chỗ đứng 3D, còn mặt thì quay về camera**. Khối đặc và mesh chỉ dùng khi góc xoay phải làm hình đổi dáng.

## Sáu câu hỏi

**Hỏi trước: ref có hình đếm được không?** Số cánh xoáy, số luồng khói, số ô băng, số cụm nhũ là thứ mắt nhớ. Dạng 3D phải giữ số đó, chiều đó, khoảng trống đó, rồi mới thêm chiều sâu. Dạng nào làm mất chúng là chọn sai, dù xoay góc nào cũng "đủ dày".

Đi từ trên xuống, dừng ở câu đầu tiên trả lời "có".

| # | Hỏi | Có thì là |
|---|---|---|
| 1 | Khi nó xoay có thấy mặt sáng mặt tối đổi chỗ không, và nó có che được thứ phía sau không? | **khối 3D**: `solid`. Người chơi gọi được tên (kiếm, hoa băng) thì `prop` |
| 2 | Nó có dính vào một bề mặt không? | sàn phẳng: `ground`. Quanh chân mà dựng đứng: `wall`. Thân tròn: `dome`, `tube` ôm sát |
| 3 | Nó có ôm quanh một trục hoặc một người, và có mặt trong mặt ngoài không? | hoa văn phẳng: `ring`, `disc`. Xoáy có cánh: `vortex`. Vỏ chia ô ôm vật: `shell`. Vỏ trơn: `tube`, `dome`. Quấn: `helix`. Vệt vũ khí: `arc` |
| 4 | Nó có đi từ chỗ này tới chỗ kia, hay cong trong không gian không? | đường có sẵn: `strip`. Đường vật vừa bay qua: `trail` |
| 5 | Nó có gốc và ngọn không? | mọc từ một điểm: `spike`. Kéo theo hướng bay: `streak`. Luôn đứng thẳng: `upright`. Luồng khói, hơi có gốc dính nguồn và ngọn rách: `plume` |
| 6 | Còn lại: lóe, quầng, lửa cụm, mù không hình, bụi, đốm | `sprite`, nhiều tấm lệch nhau trong 3D |

Hai dạng ngoài sáu câu: `painted` khi chi tiết chỉ trôi theo khối chứa nó; `screen` khi nó là ánh hắt, rung, nháy cả khung hình. `cross` là lối rẽ của `spike` và `upright` khi không muốn tấm quay theo camera.

## Chỗ hay chọn nhầm

| Thứ | Hay chọn | Nên |
|---|---|---|
| Thân beam | mesh ống | `strip` là đủ vì trụ tròn nhìn ngang góc nào cũng ra một dáng, thêm hai ba dải quấn để thấy nó tròn. `tube` khi camera chui vào được, hoặc nhìn dọc theo tia |
| Khói nổ, lửa cụm | `dome`, khối cầu | nhiều `sprite` lệch nhau. Vỏ cầu ra bong bóng. Ngoại lệ: khối nổ toon đặc |
| Luồng khói, hơi lạnh | `sprite` tròn rải quanh | `plume`: 2–3 màng chung một gốc trên mặt vật, mỗi luồng một dáng. Cụm tròn rời gốc là cục bông |
| Tụ lực vẽ thành xoáy | dải rải khắp mặt cầu | `vortex` với `arms` đúng số cánh trong ref, phễu sâu 0,3–0,6 bán kính. Ba chục cung mảnh nghiêng đủ kiểu là cuộn dây rối |
| Vỏ băng, vỏ đá | ống trơn dán vân | `shell`: đường bao dày mỏng, gờ nhô, chỗ hở; viền ô và khe tối vẽ chung một tấm để khớp nhau |
| Quầng quanh vật dài | `sprite` tròn mỗi vật một cái | viền sáng do shader của chính vật đó. Quầng tròn tách thành đốm khi xoay |
| Vòng quanh tia | `sprite` | `ring` với `axis` là trục tia. Vòng quay theo camera là sai ngay khi xoay |
| Sóng trên đất | `ring` lơ lửng | `ground` |
| Sét | khối, hoặc dải gãy khúc | `spike`: vẽ trọn một tia vào ô, đặt từ gốc 3D tới ngọn 3D |
| Mảnh băng nhỏ xa | `solid` hết | mảnh to hơn bàn tay là `solid`, vụn nhỏ là `sprite` hoặc `streak` |
| Quả cầu năng lượng | khối cầu đặc | một `sprite` có viền, thêm hai ba `strip` quấn quanh. `dome` khi viền phải dày lên theo góc nhìn |
| Lửa bám thân | một tấm to | nhiều `upright` nhỏ đặt trên mặt thân |

## Đọc khối từ ảnh

Ảnh phối cảnh hay lừa mắt. Đọc theo bảng này trước khi trả lời sáu câu hỏi.

| Khối | Dấu hiệu | Hay đọc nhầm thành |
|---|---|---|
| trụ | hai mép thẳng, chụm về phía xa đúng theo phối cảnh | nón, thoi chụm vào điểm trúng |
| nón, phễu | mép thẳng nhưng chụm nhanh hoặc ngược với phối cảnh | trụ |
| cầu, bán cầu | mép cong kín, sáng ở viền hoặc ở tâm | đĩa |
| vòng quanh trục | elip, độ dẹt cho biết góc nghiêng của trục | vòng quay thẳng vào camera |
| dải dọc đường cong | bề ngang đổi theo góc xoắn, có chỗ lật mặt | nét phẳng trên ảnh |
| đám, cụm | nhiều múi che nhau, không có mép chung | một tấm |

Khối dài thì nắn thẳng và bỏ phối cảnh rồi mới kết luận (công cụ nằm ở skill `vfx-creator`):

```sh
python ../vfx-creator/scripts/look.py straight ref.png 660,520 1225,365 --depth 4.8,10.7 --out thang.png
```

Hai điểm là hai đầu trục trên ảnh, `--depth` là độ sâu hai đầu theo mét, lấy từ bước Motion. Mép song song với dòng vàng là trụ. Chỉ nhìn mép của chính khối đó, bỏ qua vòng, sét, lóe cắt ngang.

Ref vẽ sai khối (vòng tròn xoe quanh một tia bay ngang, đám hạt nằm trên một mặt phẳng) thì chọn dạng đúng nghĩa, ghi vào `note` là ref vẽ khác và vì sao đổi.

## Chỗ đứng

- **Mảnh rời không có cấu trúc** (tia lửa, vụn, đốm) quanh một điểm thì phủ cầu hoặc nón, độ dày nhỏ nhất từ 30% bề rộng. Hình có cấu trúc (xoáy, vòng, tấm sàn, vỏ) giữ cấu trúc, chỉ thêm độ sâu.
- **Thêm vật ra phía sau thì giữ mật độ và nhịp của ref.** Ref thấy 3 cụm nhũ ở nửa trước thì cả vòng khoảng 5–6 cụm, vẫn dài ngắn chênh nhau, vẫn có quãng trống. Rải đều quanh vòng thành răng lược. Ghi cách thêm vào `rhythm`.
- **Bề sâu trên sàn không đọc từ tỉ lệ của hộp.** Camera thấp làm sàn dẹt lại ba bốn lần. Chiếu ngược mép trước và mép sau xuống sàn rồi ghi `foot: [rộng, về phía camera, ra sau]`. `check` tính sẵn và báo số.
- Các tấm trong một nhóm lệch nhau theo trục nhìn. Cùng một độ sâu thì nhìn ngang chỉ còn một vạch.
- Vòng, quầng đặt đúng tâm điểm gắn, không canh bằng mắt trên ảnh ref: lệch độ sâu thì xoay là trượt.
- Lóe trên thân vật cứng thì tâm nằm ở **mặt** vật, không ở tâm vật. Vật cứng và điểm chạm lấy ở bước Motion.
- Hai ba vòng đặt lệch nhau dọc trục thì có chiều dày.

## Số đo từ thư viện

1846 lớp của 342 effect game đấu trường (`D:/Brainstorm/AsuraJang/.output/arena-modules-unity/Docs/visualization/vfx/library`, chỉ đọc). Đây là thói quen của một game, dùng để so, không phải luật.

| Dạng | Số lớp | Số effect có dùng |
|---|---|---|
| sprite quay hẳn về camera | 30% | 64% |
| tấm có trục riêng (gai, tia, tấm theo hướng) | 18% | 39% |
| vòng | 13% | 28% |
| tấm phẳng, tấm chéo | 10% | 22% |
| cung, vệt vũ khí | 8% | 15% |
| vỏ cầu, vòm | 8% | 25% |
| ống, trụ, xoắn | 4% | 11% |
| dải đuôi | 3% | 8% |
| vật rắn riêng | 2% | 10% |

Rút ra:

- Hai phần ba effect có ít nhất một sprite, nhưng hiếm effect nào chỉ có sprite. Không có vòng, vết sàn hay vỏ nào thì xem lại.
- Khối đặc rất hiếm: thường là đá văng, băng, vật triệu hồi. Trên 30% số part là khối đặc thì gần như chắc chọn nhầm.
- Mesh thì texture chạy trên mặt (quét, tan), tấm quay về camera thì đổi cỡ và độ đặc. Chọn dạng ở đây là đã chọn nửa phần của bước Animation.

Muốn xem một effect tương tự dựng bằng gì: `python ../vfx-parts/scripts/library.py find LIB <từ khóa>` rồi `sheet`.
