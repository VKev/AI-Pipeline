# Chọn dạng: khối 3D, mesh hay tấm quay về camera

**Loại:** Kiến thức. Xoay thử bằng `turn.py` và nắn thẳng khối là Cách làm. Mục "Số đo từ thư viện" là Kinh nghiệm.

Đọc khi chọn `form`, `bake`, chỗ đứng cho từng part.

Mục: [xoay thử](#xoay-thử-trước-khi-cho-quay-về-camera) · [quay về camera hay nằm yên](#quay-về-camera-hay-nằm-yên) · [sáu câu hỏi](#sáu-câu-hỏi) · [chỗ hay chọn nhầm](#chỗ-hay-chọn-nhầm) · [đọc khối từ ảnh](#đọc-khối-từ-ảnh) · [chỗ đứng](#chỗ-đứng) · [số đo từ thư viện](#số-đo-từ-thư-viện)

"3D" không có nghĩa là khối đặc. Phần lớn VFX đẹp là **đường đi 3D và chỗ đứng 3D, còn mặt thì quay về camera**. Khối đặc và mesh chỉ dùng khi góc xoay phải làm hình đổi dáng.

## Xoay thử trước khi cho quay về camera

Tấm quay về camera **luôn cho thấy đúng một hình, từ mọi phía**. Nó chỉ đúng khi vật thật cũng trông như nhau từ mọi phía. Trước khi chọn dạng, nhìn hình sẽ vẽ trong ô và hỏi: *đi vòng ra sau lưng nó, hình này còn đúng không?* Câu trả lời ghi vào `bake`, là những gì **vẽ sẵn trong ô**:

| `bake` | Trong ô có | Xoay camera thì | Chọn |
|---|---|---|---|
| `round` | múi tròn, quầng, đốm, không trên dưới trái phải | vẫn đúng | `sprite` |
| `axis` | hình dài, thẳng | đúng, nếu trục dài khóa vào hướng thật | `streak`, `spike`, `upright`, `strip` |
| `bend` | liềm, móc, đuôi vẩy vẽ cong sẵn | **sai**: cong một phía ở góc này, vẫn cong phía đó khi nhìn từ sau | vẽ lại cho **thẳng**, chỗ cong giao cho đường đi: `band`, `arc`, `strip` mảnh |
| `tail` | cụm nặng một đầu, vuốt đuôi về một bên | **sai**: đuôi chỉ ngược hướng gió | tách đôi: đầu tròn là `sprite`, đuôi là `band` hoặc `streak` |
| `view` | vòng vẽ thành elip, mặt trên của đĩa, bóng đổ | **sai**: phối cảnh của đúng một góc | `ring`, `disc`, `ground`, để camera tự làm dẹt |
| `wrap` | hình ôm quanh thân, quanh chân | **sai**: nửa sau không bao giờ khuất | `band`, `vortex`, `tube`, `helix` |
| `contact` | đáy nằm trên sàn | **sai khi nhìn từ trên**: nó dựng đứng dậy | `ground`, `band` nghiêng 0–25° |

Bất kỳ dòng **sai** nào mà để `sprite`, `strip` thì `check` chặn. Đừng xin qua bằng `note`: người chơi xoay camera là thấy.

**Có ảnh nháp thì đo, đừng đoán:**

```sh
python scripts/turn.py TAM/bui.png --grid 4,8 --out TAM/xoay.png              # sprite
python scripts/turn.py TAM/gio.png --grid 1,2 --form strip                    # dải: chỉ được thẳng
```

Nó đo từng ô: dài gấp mấy lần rộng, trục giữa võng bao nhiêu, khối dồn về một đầu bao nhiêu. `--out` xếp các ô quanh một vòng sàn rồi xoay camera năm góc. Hình tròn vẫn ra một vành bụi ở cả năm ảnh. Hình có đuôi thì cả vòng vẩy đuôi về **một** phía của màn hình, không cái nào theo chiều gió. Đó là lỗi hay gặp nhất của bụi quanh chân lốc, khói quanh cú dậm, mây viền miệng xoáy.

**Bụi, mây, khí chạy theo vòng** thì gần như luôn là hai part, không phải một:

1. *Cuộn dài* vẽ thẳng, `band` uốn theo vòng, mang hướng gió và đường bao. Đây là hình chính.
2. *Múi tròn* `sprite`, chỉ đặt ở chỗ cuộn dày nhất, mang độ xốp. Ít thôi: rải đều ra là đàn cừu.

**Góc soát**: thấp 4–8°, vừa 16°, cao 45–50°, mỗi độ cao xoay 0°, 60°, 120°, 200°, 270°. Góc thấp lộ tấm nằm sàn, góc cao lộ tấm dựng đứng, góc 90° so với ref lộ tấm dẹt. Chỉ xem 45° và 90° ở độ cao của ref thì lọt.

## Quay về camera hay nằm yên

Mục trên hỏi *hình trong ô* có chịu được việc quay không. Mục này hỏi *vật thật* có quay không, và câu trả lời nằm ở các góc khác của ref. Trong một effect, hai loại luôn đứng lẫn nhau: thân dải nằm yên, còn bọt và quầng ngay cạnh nó thì quay. Vì vậy quyết định **cho từng part**, không quyết một lần cho cả effect.

Có năm kiểu. Mỗi kiểu đoán trước một điều khác nhau về các góc khác, nên nhìn ref là phân xử được:

| Kiểu | Ở góc khác thì | Thường là |
|---|---|---|
| **quay hẳn về camera** (`sprite`; dải mềm dọc đường cong) | bề ngang tính ra mét **bằng nhau ở mọi góc**, kể cả góc nhìn đúng mép | thứ có thể tích hoặc là ánh sáng: quầng, lóe, múi khói, màng nước mờ, đốm |
| **khóa trục dài, bề ngang quay** (`streak`, `spike`, `strip`) | dài ngắn lại khi trục chỉ vào mắt, bề ngang vẫn đủ | mảnh có hướng: bọt văng, giọt, tia, nét mảnh, lưỡi cầm tay |
| **nằm trong một mặt** (`arc`, `ring`, `ground`) | trải mặt đó ra (`views.py flat`) thì mọi góc ra một hình; nhìn đúng mép thì còn một vạch | thân dải dẹt, vòng phép, vết sàn |
| **đứng yên, nghiêng khỏi mặt** (`band` có `lean`) | góc nhìn đúng mép vẫn thấy một bản rộng, và bên gần khác bên xa | vách bụi, vành phễu, dải ôm thân |
| **khối thật** (`solid`, `tube`, `shell`) | mặt sáng mặt tối đổi chỗ | đá, băng, vỏ |

**Hỏi theo thứ tự: chỗ đứng, rồi kiểu quay, rồi hình.** Mảnh đặt sai độ sâu thì kiểu quay nào cũng lệch như nhau, và phép thử nào cũng trả lời "không khác gì". Dò độ sâu trước bằng `python ../vfx-motion/scripts/views.py depth`.

**Có ref nhiều góc thì thử, đừng cãi bằng lý lẽ.** Đã có bản dựng nháp:

```sh
python ../vfx-creator/scripts/angles.py turn TAM/effect.json TAM/RA.html --views views.json --only BO1,VA5
```

Lệnh thử từng kiểu ngay trong trang và chấm bằng mọi góc cùng lúc. Góc chính được giữ nguyên hình ở mọi kiểu nên không tham gia phân xử: ở góc đó kiểu nào cũng "đúng", đó là lý do nhìn một góc không bao giờ chọn được. Cách đọc và luật nhận: [angles.md](../../vfx-creator/references/angles.md#sửa-trong-không-gian-3d-không-sửa-theo-góc).

**Ref một góc** thì dùng cột "Thường là", ghi `confidence: "medium"`, rồi xoay bản dựng mà xét: vật có thể tích mà mất hình ở một góc là chọn nhầm sang nằm yên; vật dẹt mà góc nào cũng thấy rộng là chọn nhầm sang quay.

Hai bẫy khi đổi sang quay về camera:

- Dải rộng quay về camera **tòe thành chùm gai** ở chỗ đường cong gập về phía mắt. Trùng hình vẫn tăng nên số không báo, phải nhìn. Runtime có `uv: "even"` để vuốt khúc gập. Còn gai thì đổi sang chuỗi `sprite` tròn dọc đường.
- Dải có vân, có mép rõ mà rộng trên 15% bán kính thì vẫn nằm yên. Chỉ quầng và màng mờ, tức hình không có mặt trước mặt sau, mới được rộng mà quay.

## Sáu câu hỏi

**Hỏi trước: ref có hình đếm được không?** Số cánh xoáy, số luồng khói, số ô băng, số cụm nhũ là thứ mắt nhớ. Dạng 3D phải giữ số đó, chiều đó, khoảng trống đó, rồi mới thêm chiều sâu. Dạng nào làm mất chúng là chọn sai, dù xoay góc nào cũng "đủ dày".

Đi từ trên xuống, dừng ở câu đầu tiên trả lời "có".

| # | Hỏi | Có thì là |
|---|---|---|
| 1 | Khi nó xoay có thấy mặt sáng mặt tối đổi chỗ không, và nó có che được thứ phía sau không? | **khối 3D**: `solid`. Người chơi gọi được tên (kiếm, hoa băng) thì `prop` |
| 2 | Nó có dính vào một bề mặt không? | sàn phẳng: `ground`. Quanh chân mà dựng đứng: `wall`. Thân tròn: `dome`, `tube` ôm sát |
| 3 | Nó có ôm quanh một trục hoặc một người, và có mặt trong mặt ngoài không? | hoa văn phẳng: `ring`, `disc`. Xoáy có cánh: `vortex`. Vỏ chia ô ôm vật: `shell`. Vỏ trơn: `tube`, `dome`. Quấn: `helix`. Vệt vũ khí: `arc` |
| 4 | Nó có đi từ chỗ này tới chỗ kia, hay cong trong không gian không? | sợi mảnh: `strip`. Dải **có bản** (rộng trên 15% bán kính vòng nó ôm): `band`. Đường vật vừa bay qua: `trail` |
| 5 | Nó có gốc và ngọn không? | mọc từ một điểm: `spike`. Kéo theo hướng bay: `streak`. Luôn đứng thẳng: `upright`. Luồng khói, hơi có gốc dính nguồn và ngọn rách: `plume` |
| 6 | Còn lại, và hình trong ô là `round`: lóe, quầng, múi khói, mù không hình, đốm | `sprite`, nhiều tấm lệch nhau trong 3D |

Hai dạng ngoài sáu câu: `painted` khi chi tiết chỉ trôi theo khối chứa nó; `screen` khi nó là ánh hắt, rung, nháy cả khung hình. `cross` là lối rẽ của `spike` và `upright` khi không muốn tấm quay theo camera.

## Chỗ hay chọn nhầm

| Thứ | Hay chọn | Nên |
|---|---|---|
| Thân beam | mesh ống | `strip` là đủ vì trụ tròn nhìn ngang góc nào cũng ra một dáng, thêm hai ba dải quấn để thấy nó tròn. `tube` khi camera chui vào được, hoặc nhìn dọc theo tia |
| Khói nổ, lửa cụm | `dome`, khối cầu | nhiều `sprite` lệch nhau. Vỏ cầu ra bong bóng. Ngoại lệ: khối nổ toon đặc |
| Luồng khói, hơi lạnh | `sprite` tròn rải quanh | `plume`: 2–3 màng chung một gốc trên mặt vật, mỗi luồng một dáng. Cụm tròn rời gốc là cục bông |
| Tụ lực vẽ thành xoáy | dải rải khắp mặt cầu | `vortex` với `arms` đúng số cánh trong ref, phễu sâu 0,3–0,6 bán kính. Ba chục cung mảnh nghiêng đủ kiểu là cuộn dây rối |
| Dải của một nhát chém | mặt cong nối từ các điểm có độ sâu đoán, dải xoắn | `arc`: đoạn vành **phẳng**, bán kính ngoài không đổi, tâm ở vai. Tìm bằng `../vfx-motion/scripts/arc.py`, xem [meshes.md](meshes.md) |
| Vỏ băng, vỏ đá | ống trơn dán vân | `shell`: đường bao dày mỏng, gờ nhô, chỗ hở; viền ô và khe tối vẽ chung một tấm để khớp nhau |
| Gió quấn quanh thân, bụi cuộn sát sàn, mây viền miệng xoáy | `strip` bản rộng, `sprite` vẽ sẵn liềm | `band`: vẽ thẳng, đường đi lo chỗ cong. `lean` 0–25 cho bụi sàn, 60–80 cho gió quấn, trên 90 cho lọn áp vách phễu; `curl` 40–170 cho mặt cắt khum như cuộn khói |
| Cụm bụi, cụm mây | một ô vẽ cả cụm kèm đuôi | múi tròn `sprite` cộng cuộn dài `band` |
| Quầng quanh vật dài | `sprite` tròn mỗi vật một cái | viền sáng do shader của chính vật đó. Quầng tròn tách thành đốm khi xoay |
| Quầng của dải dẹt, vành chém | nằm chung mặt với dải | `strip` quay về camera dọc đúng đường của dải. Nằm chung mặt thì góc nhìn đúng mép mất hẳn quầng (KN: chém nước, nhiều góc) |
| Vòng quanh tia | `sprite` | `ring` với `axis` là trục tia. Vòng quay theo camera là sai ngay khi xoay |
| Sóng, vũng sáng, vết nứt, ký hiệu trên đất | `ring` lơ lửng, mặt nhô, thêm tấm đứng cho đỡ dẹt khi nhìn thấp | `ground` ở y = 0, và chỉ một mình nó. Nhìn thấp nó dẹt là đúng |
| Tia, lửa, khói đứng trên một vòng sàn | một tấm gồm cả nửa sau của vòng, vì trên ảnh chúng chồng nhau | hai part: vòng là `ground`, vật đứng là tấm có chân chạm sàn |
| Lưỡi nước, lửa, năng lượng cầm trong tay | mesh thấu kính mỏng | `streak` khóa trục dài theo tay, mặt quay về mắt. Mesh mỏng nhìn ngang ra sợi chỉ (KN: chém nước) |
| Bọt dưới chân | `sprite` đặt ở tâm mảng, chìm vào thân người | tấm đứng ở chỗ mép dưới mảng chạm sàn (KN: chém nước) |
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

**Kinh nghiệm.** 1846 lớp của 342 effect game đấu trường (`D:/Brainstorm/AsuraJang/.output/arena-modules-unity/Docs/visualization/vfx/library`, chỉ đọc). Đây là thói quen của một game, dùng để so, không phải luật.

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
