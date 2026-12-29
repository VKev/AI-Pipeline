# Làm từng component cho xong hẳn

**Loại:** Cách làm.

Đọc trước component đầu tiên, và đọc lại mục **Đúng khi xoay** khi có lớp phẳng, trượt hoặc mất hình lúc xoay camera.

Component, part, chi tiết đã chia ở `vfx-parts`, lực trên ảnh ở `vfx-motion`, dạng, UV, đường bay 3D và chỗ giữ hay đổi so với ref ở `vfx-3d`. `page.py start` đã đưa hết vào `effect.json`. Ở đây chỉ còn việc **dựng cho đẹp**, từng component một.

Trong `effect.json`:

```json
"components": [
  {"id": "CHG", "name": "Tụ lực ở đầu gậy", "at": [-3.6, 1.43, 7.7], "axis": [0.43, 0.06, -0.9], "radius": 1.2,
   "when": [-1.8, 0], "shape": "Khối cầu quanh đầu gậy", "ref": [{"i": 0, "box": [420, 330, 420, 400]}]}
],
"changes": [
  {"comp": "CHG", "ref": "Năm dải nằm trên một mặt phẳng, chỉ ở bên trái", "now": "Mười dải hút vào từ mọi phía quanh đầu gậy",
   "why": "Bản trong ref nhìn ngang chỉ còn một nét, và không đọc ra là đang hút vào."}
],
"details": [
  {"id": "K05", "comp": "BEM", "what": "Lưỡi điện lam gần nòng: vòm hai chân, đầu móc", "style": "Bụng phình 1:6, chỗ rẽ có màng", "make": "painted", "layers": ["V67"]},
  {"id": "K21", "comp": "HIT", "what": "Bậu cửa sáng sau lưng quái", "why": "Cảnh nền, không phải hiệu ứng"}
]
```

- `at` là tâm mà camera quay quanh. `radius` (m) bao trọn component. `when` là khoảng giây để soát. `ref[].i` đếm từ 0. `long: true` cho thứ dài như beam: bỏ góc nhìn dọc trục khi so diện tích. `flat: true` cho thứ vốn nằm phẳng: vết sàn, vòng phép, dải của một nhát chém.
- `changes`: chỗ nào bản dựng khác ref thì một dòng. Nháp mới có một câu chung cho component mà bước 3D chọn `remake`, viết lại cho cụ thể. Không đổi thầm.
- `details`: dòng nào cũng phải có lớp dựng nó hoặc lý do bỏ. `make` nói phần nhìn thấy đến từ đâu: `painted` hình vẽ, `ramp` hình đơn giản sống nhờ màu đổi theo nhiệt, `noise`, `shader`, `mesh`. Hai loại tia không chung một dòng.
- Effect không có trang phân tích thì tự khai ba mục này, cách chia nằm ở `../vfx-parts/references/components.md`.

Mục: [Vòng làm việc](#vòng-làm-việc) · [Một component dùng nhiều nơi](#một-component-dùng-nhiều-nơi) · [Đúng khi xoay](#đúng-khi-xoay) · [Công cụ đặt hình](#công-cụ-đặt-hình)

## Vòng làm việc

Thứ tự: component mang ý chính trước (thường là trúng đòn hoặc tia), rồi tụ lực, rồi phần phụ.

1. `page.py brief INPUT_DIR CHG`: đọc lại lực, dạng, nét, kỹ thuật của từng part.
2. Đủ lớp chưa: lóe hoặc lõi, thân, chi tiết bay, tàn dư, 4–12 lớp. Đứng một mình thì có đẹp không? Thiếu thì thêm lớp `PT07b`, `PT07c` theo ID part gốc để trang chung nối được.
3. Vẽ texture, dựng mesh riêng, đặt lại hạt, rồi xóa `todo` của từng lớp đã xong.
4. Dựng trang nháp và xem tờ duyệt. Component khác còn `todo` thì tự bị bỏ qua.

   ```sh
   python scripts/form3d.py check effect.json              # phẳng hay có khối, chưa cần dựng trang
   python scripts/page.py build effect.json RA.html
   python scripts/page.py comp RA.html CHG chg.png         # 8 nhịp, 7 góc xoay, nền sáng, ảnh ref cắt cùng vùng
   ```
5. **So từng vùng với ref.** Sửa nhỏ tới đâu cũng chạy lại, vì hình đúng ở bước trước có thể mất ở bước này.

   ```sh
   python scripts/likeness.py plan    effect.json INPUT_DIR              # số luồng, biên độ, nhịp sinh có đúng bản phân tích không
   python scripts/likeness.py regions effect.json INPUT_DIR              # khung chấm cho từng part hero
   python scripts/likeness.py sheet   effect.json RA.html INPUT_DIR so.png
   python scripts/likeness.py frames  effect.json RA.html INPUT_DIR khung.png   # cả khung hình ở mọi ảnh ref
   python scripts/likeness.py layers  effect.json RA.html INPUT_DIR lop.png --only TAY   # từng lớp của một vùng đứng riêng
   ```

   Vùng nào thấy khác mà chưa gọi được tên chỗ khác thì chạy `layers`. Bốn lỗi chỉ lộ ra khi lớp đứng một mình:
   - **Méo vì dải quá rộng.** `wid` của dải phải theo tỉ lệ ô: dài chia cho số lần cao trong ngang. Muốn nét dày hơn thì vẽ nét dày hơn trong ô, đừng tăng `wid`: bề rộng gần bằng bán kính cong thì vòng tròn bẹp thành hình thoi.
   - **Đúng hình, sai pha.** Cung xoay phải tới đúng chỗ ở giây của ảnh ref. Tính góc từ giữa đời của lần vẽ đang hiện, đừng tính từ lúc sinh.
   - **Lệch tâm.** Đo tâm của cụm trong ref bằng điểm ảnh rồi chiếu ngược ra 3D. Tâm xoáy, tâm quầng có thể nằm giữa tinh thể ở ảnh này và ở mũi gậy ở ảnh sau.
   - **Đúng chỗ, sai lúc.** Hơi, khói đang ở giây đầu hoặc cuối đời vào đúng khung ref nên gần như không thấy. Dời giờ sinh cho nó ở 20–40% đời.
   Vật nhỏ mà người xem nhìn vào (đầu gậy, tinh thể, viên ngọc) thì cắt sát và phóng ít nhất 8 lần, đặt cạnh ref ở lúc nghỉ, lúc tụ và lúc bắn. Ở cỡ thường nó chỉ là một chấm trắng nên cháy sáng, mất mặt cắt vẫn trông như đạt. Khối có mặt cắt thì xoay cho nút cạnh sống quay về người xem ở góc ref, mỗi mặt nhìn thấy một tông.
   Part vừa tách ra thì lớp phải đổi sang đúng ID của part đó. Còn mang ID cũ thì `trace` báo đứt, và lỗi của part cũ (mượn texture của part khác) bị che.

   Ghi `same`, `off`, `ok` cho từng vùng. `off` nói tới số mảng, dáng ngoài, chỗ nối, khoảng trống, hoặc nói còn thiếu gì, thì `ok` là `false`. Máy đo trượt thì `ok` cũng là `false`. **Dựng xong một component, vùng của nó đạt rồi mới sang component kế**: dựng cả chục lớp một lượt rồi chấm sau là không biết sai từ đâu. `publish` từ chối khi còn vùng chưa đo, chưa chấm, chấm trái số đo, hoặc bản dựng đổi sau lần đo; vùng chưa đạt hiện lên trang.
6. **Nhìn tờ duyệt và chê nó.** Tìm ba điểm yếu nhất, sửa, chụp lại. Tối thiểu hai vòng. Chỉ sang cái kế khi trả lời được cả bốn:
   - Cắt riêng ra đưa người lạ, họ gọi đúng tên không?
   - Góc 90° và góc từ trên có đẹp như góc chính không?
   - Đặt cạnh ref: cùng chất liệu, cùng màu, cùng nét vẽ không?
   - Có chỗ nào mắt dừng lại không, hay chỗ nào cũng đều đều?

   Đúng rồi vẫn phải **đẹp**. Không câu nào dưới đây được bỏ qua, và "không sai" chưa phải là "đẹp":
   - *Chiều sâu*: chỉ ra được cái gì gần, giữa, xa mà không cần xoay. Thân xoáy, beam, vòm có ít nhất ba tầng lọn trượt qua nhau (`shell.flow`).
   - *Tương phản nhịp*: có thứ nhanh, có thứ chậm, có chỗ gần như đứng. Mọi thứ cùng tốc độ là phẳng.
   - *To nhỏ*: hình lớn nhất gấp từ bốn lần hình nhỏ nhất cùng loại. Chùm và khoảng trống, không rải đều.
   - *Dòng chảy*: nheo mắt lại, các nét cùng dẫn về một chiều hoặc một điểm. Nét nào chỉ lung tung thì bỏ.
   - *Lúc tan*: dừng ở giữa đoạn tan vẫn là một bức hình đẹp, còn mang chiều của lực cũ, không phải vài cục khói sót lại.
   - *Màu*: có một chỗ sáng nhất, một họ màu chính, một màu nhấn ít hơn một phần mười diện tích.
7. Lớp nào thêm lúc dựng (PT07b, PT07c) thì ghi ngược về bước Part, 3D, Texture, Animation: cập nhật `shapes`, `stack`, `count`, rồi `render` lại bước đó. Trang nói một đằng, effect chạy một nẻo thì lần sau sửa sẽ mất.
8. `page.py publish effect.json INPUT_DIR` rồi báo người dùng tải lại trang.

Ghép xong thì soát phần **giao nhau**: cái trước chưa tắt hẳn thì cái sau đã bắt đầu, lóe của nòng che được lúc tụ lực đổi thành tia, tia chạm enemy trước đỉnh của cú trúng đòn 1–2 khung. Ở mỗi thời điểm chỉ một component sáng nhất.

## Một component dùng nhiều nơi

Bước Part có bảng `reuse`: nguồn nào, dùng ở đâu, mỗi chỗ đổi gì. Không có trang phân tích thì tự soát theo [reuse.md](../../vfx-parts/references/reuse.md) trước khi vẽ.

1. **Làm nguồn trước, một mình nó, cho xong hẳn.** Nguồn chưa đạt mà đã đặt mười bản là mười chỗ sai.
2. **Đặt bản sao từ nguồn, không chép rời.** Cùng texture, cùng mesh, cùng nhóm thông số shader. Trong một lớp thì mỗi bản là một điểm của `emit.points` với `at`, `delay`, góc, cỡ, ô riêng. Khác giờ hoặc khác dải màu mới tách lớp, và vẫn trỏ về cùng một `tex.main`. Cả component lặp lại (ba mục tiêu cùng trúng) thì sinh các lớp từ một hàm nhận chỗ đứng, trục, giờ, cỡ.
3. **Lực xoay theo bản sao.** Tóe, tia, khói của mỗi bản đi theo trục của chính nó. Mọi bản cùng văng một phía trong cảnh là lộ.
4. **Phá lặp**: hai bản trong một tầm mắt khác nhau ít nhất ba thứ trong góc, lật, cỡ, giờ, tốc độ, chỗ cắt, màu. Hai tay, các mục tiêu, bốn góc vùng thì cố ý giống nhau, để nguyên.
5. **Soát**: dừng hình ở lúc nhiều bản cùng hiện, thu nhỏ còn một phần tư. Mắt nhảy qua lại giữa hai hình giống nhau nghĩa là chưa phá đủ. Rồi soát ngược: chỗ ref dùng lại mà bản dựng mỗi nơi một kiểu thì effect rời rạc, không ra một bộ.

## Đúng khi xoay

Dạng đã chọn ở bước 3D. Dựng xong mà xoay vẫn sai thì gần như luôn do một trong sáu nguyên nhân:

| Nhìn thấy | Nguyên nhân | Cách sửa |
|---|---|---|
| **Cụm khói, bụi, mây cùng ngả đuôi về một phía ở mọi góc, vòng bụi vỡ thành từng con dấu** | ô vẽ sẵn chỗ cong, đuôi, phối cảnh rồi cho quay mặt về camera | tách hình: khối **tròn** quay về camera, còn đuôi vẽ **thẳng** rồi chạy trên `band` hoặc `path` theo đường thật |
| **Dải rộng quấn quanh thân bị xoắn, đổi bề rộng lúc quành** | dải `path` phẳng luôn quay về camera | thêm `band`: dải nằm theo mặt thật, khum như máng, có mặt trước mặt sau |
| Component thành một nét ở 90° | các điểm nằm ở cùng một độ sâu | sinh lại bằng `form3d.py`: `converge`, `bands`, `burst`, `bolt` |
| Vòng, quầng trượt khỏi nòng | canh theo camera ref bằng mắt, sai độ sâu | đặt `at` bằng đúng tâm component |
| Vòng thành bầu dục kỳ lạ | dùng `billboard` cho vòng phải ôm một trục | `orient: "face"` với `axis` của component |
| Lớp biến mất ở vài góc | `fixed`, `plane` mỏng nhìn đúng cạnh | sprite quay về camera, `cross-planes`, hoặc mesh có dày |

- `form3d.py check` tự đo từng texture của tấm quay về camera (`../vfx-3d/scripts/turn.py`) và in `XOAY SAI`. `turnNote` chỉ nói về độ dẹt, không tha được lỗi này. Có lý do thật thì ghi `faceNote`, và nói với người dùng.
- Quay về camera hay nằm yên: quyết cho từng lớp theo [choose-form.md](../../vfx-3d/references/choose-form.md#quay-về-camera-hay-nằm-yên). Ref nhiều góc thì `angles.py turn` thử từng kiểu trên mọi góc cùng lúc.
- `angles.py measure`: so từng góc với ref khi ref có nhiều góc, và báo component mất hình, dẹt, chói ở các góc không có ref. Cách đọc và sửa: [angles.md](angles.md).
- `page.py orbit RA.html xoay.png --t 2.5,4.4,5.3`: cả effect ở sáu góc, mỗi giây một hàng. Xem ở **lúc giữ, lúc nổ, lúc tan**, vì khói lúc tan hay bị bỏ quên.
- Khối tròn quay về camera thì xếp **thành chùm** ba bốn cụm to nhỏ dính nhau, chùm cách nhau không đều. Rải lẻ và cách đều là ra bông gòn.
- **Giữ hình trước, thêm bề dày sau.** Đo ở góc 90° đủ dày mà không còn đếm được cánh xoáy, cụm nhũ, luồng khói thì vẫn hỏng.
- Quầng tròn riêng của từng mảnh bay sẽ tách khỏi mảnh khi xoay. Viền sáng để `fres` của mesh lo.
- Mỗi hạt một độ nghiêng, độ xoắn, tầm xa, tuổi khác nhau. Một nhóm cùng cong một kiểu nhìn góc nào cũng ra cái quạt. Đó là hạt rời: **dải** của cùng một lực thì là đường dòng của một trường chung, cùng chiều xoắn, dải kề nhau gần song song, chỉ khác dài ngắn, bề ngang, giờ sinh.
- Dải: hai đầu luôn tan mềm (`params.cap`), sợi mảnh vẫn giữ một bề ngang tối thiểu. Vòng dựng bằng cung 3D, không bằng tấm phẳng. Tấm phẳng còn lại thì mờ dần khi nhìn sát cạnh (`edgeOn`, `band.graze`).
- Cho vài mảnh bay về phía camera và vài mảnh ra sau lưng mục tiêu.
- `rig` (cả khối xoay theo camera) chỉ dành cho khối lửa, khói vẽ tay ghép nhiều cụm. Đừng dùng nó để giấu một component phẳng.

`page.py check` chụp riêng từng component ở 0, 45, 90, 135, 180, 270° và từ trên. Hỏng khi góc gầy nhất còn dưới 40% diện tích góc ref, có lớp mất hình ở từ hai góc trở lên, có lớp bay hoặc lớp dải nằm trên một mặt phẳng, hoặc có vòng, quầng lệch tâm quá 35% bán kính. Lớp cố ý như vậy thì ghi `turnNote` là lý do. Quá một phần năm số lớp phải ghi note thì vấn đề nằm ở hình, không ở phép đo: `likeness.py plan` liệt kê ra.

## Công cụ đặt hình

`start` lấy đường bay từ bước 3D. Muốn đặt lại hoặc thêm:

```sh
# tụ lực: mười dải hút vào từ mọi phía
python scripts/form3d.py make converge --at -3.6,1.43,7.7 --radius 1.1 --count 10 --turn 150 --time -1.8,-0.5 --life 0.9,1.3 --wid 0.07
# gai, tia trúng đòn: nón 100° quanh hướng dội ngược
python scripts/form3d.py make burst --at 0,1.9,0 --axis -0.5,0.1,0.86 --cone 100 --radius 2.2 --count 28 --time 0,0.03 --life 0.25,0.5 --wid 0.5
# dải quấn quanh người, sét quanh điểm trúng, dải xoắn quanh tia
python scripts/form3d.py make bands --at -4.8,1,7.7 --radius 0.8 --height 1.7 --count 5 --turn 200 --time -1.8,-1 --life 1.5,2
python scripts/form3d.py make bolt --at 0,1.9,0 --core 0.3 --radius 1.6 --count 9 --time 0,2.6 --life 0.06,0.1 --wid 0.05
python scripts/form3d.py make strike --at 0,1.9,0 --core 0.3 --radius 1.6 --count 14 --time 0,2.6 --life 0.18,0.28 --wid 0.95
python scripts/form3d.py make helix --at -3.6,1.43,7.7 --to 0,1.9,0 --radius 0.35 --turn 900 --count 4 --time 0,0.2 --life 2.5,2.8
```

`converge` chỉ dùng cho hạt rời và cho tụ lực không có hình xoáy trong ref. Ref có cánh xoáy thì vẽ từng cánh theo bước 3D (`vortex`, đúng `arms`).

Kết quả là phần `mesh, orient, emit…` của một lớp, thay vào lớp đang có. Số chỉ là điểm xuất phát: sửa tay vài dải chính cho có dáng, vì rải đều tuyệt đối cũng là một kiểu nhàm.
