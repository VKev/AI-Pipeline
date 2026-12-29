# Dựng theo lớp: mỗi lớp một hình vẽ và một luật đổi, rồi ghép

**Loại:** Cách làm.

Đọc trước component đầu tiên của mọi effect. Đây là cách dựng mặc định, có ref hay không, ref là ảnh hay video. Cách tách lớp: [peel-layers.md](../../vfx-parts/references/peel-layers.md). Chọn kỹ thuật cho từng lớp: [choose-technique.md](../../vfx-animation/references/choose-technique.md).

Mục: [Cách nghĩ](#cách-nghĩ) · [Bộ đồ nghề](#bộ-đồ-nghề) · [Một component làm thế nào](#một-component-làm-thế-nào) · [Lớp nào dựng bằng gì](#lớp-nào-dựng-bằng-gì) · [Đổi dáng mà không vẽ từng khung](#đổi-dáng-mà-không-vẽ-từng-khung) · [Ghép](#ghép) · [So với ref ở mức nào thì đủ](#so-với-ref-ở-mức-nào-thì-đủ) · [Lỗi đã gặp](#lỗi-đã-gặp)

## Cách nghĩ

1. **Một lớp = một hình vẽ đứng yên + một luật đổi theo tuổi.** Luật lấy ở bất kỳ nhóm nào trong [Bộ đồ nghề](#bộ-đồ-nghề): lực, curve, UV, mask, thứ tự, màu, nhiễu, dời đỉnh, góc nhìn, ánh sáng. Ít số, chỉnh được, kéo dài hay rút ngắn được, dùng lại được chỗ khác.
2. **Hình lấy từ ref, từng part một, không lấy cả khung.** Bước Texture đã cắt mỗi part ra một ô sạch, tìm ô nhiễu cho part đổi hình mỗi khung, và đo bản đồ cháy: dùng đúng các tệp đó, đừng vẽ lại theo lời tả. Chỗ, cỡ, hướng từng mảnh cũng lấy ở tệp `place-*.json` cạnh texture. Phần nào ref không cho thấy (`whyPaint`) mới vẽ mới, trọn vẹn.
3. **Sự phức tạp đến từ số lớp chồng nhau lệch giờ**, không từ một lớp phức tạp. Bảy lớp đơn giản lệch nhau hai ba khung nhìn giàu hơn một tấm trăm ô.
4. **Khớp từng điểm ảnh không phải đích.** Đích là: đúng lớp, đúng dáng, đúng nhịp, đúng màu, đúng ở mọi góc, và mỗi lần nổ khác nhau một chút.

## Bộ đồ nghề

Nhiễu, thời gian và mesh chỉ là ba món trong nhiều món. Một lớp hay thường ghép **hai ba món khác nhóm**; cả component dùng từ năm nhóm trở lên. Effect mà lớp nào cũng "nhiễu khoét rồi mờ" thì mọi lớp tan giống nhau, nhìn ra ngay là một mẹo lặp lại.

| Nhóm | Ra được | Khóa trong `effect.json` |
|---|---|---|
| **Texture** | dáng, khe tối, bậc tông, thớ: thứ không luật đổi nào bù được | `tex.main, erode, mask, warp`; vẽ bằng `tex/paint.json`, `trace_puff.py`, `form3d.py` |
| **Hạt: số lượng và lệch nhau** | đám đông sống động từ 3–4 hình; dày thưa có nhóm | `count, stagger, emit.arc, pitch, r`, `frame.pick`, `mirror`, `spinBoth`, `points[]` khi cần đặt tay |
| **Lực và đường bay** | bắn rồi hãm, hút về, xoáy, rơi, bốc, dội khỏi mặt cứng | `move.type` (`burst, fly, orbit, fall`), `gravity, rise, swirl, drift, floor, stretch, dir + spread`, `out` |
| **Curve theo tuổi** | vọt rồi chững, khựng một khung, phồng quá cỡ rồi về, dài ra trước rồi mới tắt | `sizeCurve, lenCurve, widCurve, alphaCurve, hdrCurve, spinCurve, blurCurve` |
| **UV** | vân chạy dọc dải, quét một lần, ruột xoáy mà viền đứng, vân tỏa từ tâm | `params.panWarpMain`, `dpz` + `scroll`, `points[].roll` + `rollCurve`, mesh vòng (u quanh vòng, v ra ngoài), `uv: even / stroke / loop` |
| **Mask** | hình này cắt vân kia, ánh sáng chạy trong khe, dải tan hai đầu | `tex.mask` + `maskUV` + `panErodeMask[2..3]`, `params.cap`, `params.ends`, `params.half` |
| **Hình từ công thức** | đĩa sáng, quầng, vòng, viền: đổi cỡ thoải mái không vỡ hạt, không cần vẽ | `white` + `params.fall`, `params.halo`, `params.blur` |
| **Ảnh thứ tự** | nứt lan, cháy từ đầu tới đuôi, cánh rụng từ gốc, chữ tự viết | `tex.erode` đuôi `-order`, `dpx`, `params.front` |
| **Nhiễu** | thủng, xé, liếm, cuộn, run mép | `tex.erode` + `dpx`, `params.curl, flow, melt, warp, loose` |
| **Màu** | nóng tới nguội, lửa thành khói, bậc toon, lòng tắt trước viền | `ramp.hot / cool` theo tuổi, `heat` + `heatCurve`, `params.tone, paint, bands` |
| **Mesh và dời đỉnh** | vòng, vòm, trụ, dải cong có bản, dải lượn, ống, gai mọc | `mesh`, `path` + `head / tail / profile / wave / tube / band`, `path2` + `morphCurve`, `scale3`, `orient: stand`, `lay` |
| **Vệt theo sau** | đuôi hạt, đuôi tên, vệt lướt | `mesh: ribbon` + `trail`, `path` + `tail`, `stretch` |
| **Góc nhìn** | dày ở rìa, mờ khi nhìn cạnh, đứng đúng mặt khi xoay, không cắt vào sàn | `params.fres, rim, soft`, `edgeOn`, `sight`, `rig`, `aim`, `ztest`, `bias` |
| **Che nhau và hòa trộn** | lõi nổi nhờ lớp tối sau lưng, khối liền một độ đặc | `order`, `blend: alpha / add`, lớp `tier: tối`, `fuse` |
| **Ánh sáng lên cảnh** | sàn, tường, người hắt màu lửa: effect dính vào cảnh | `lights[]`, `fire.stage`, `params.lit, dusk` |
| **Phản ứng của vật** | người trúng giật, ngả, nén; vật rung | `stage.actors[]`: `move, lean, squash, jitter`; `stick` cho lớp đi theo |
| **Camera và màn hình** | lực: rung, ép, nhòe tỏa, chớp, tách màu | `shake`, `post[]`, `bloom` |

Chọn bằng câu hỏi **"thứ gì ngoài đời làm nó đổi?"**: bị ném thì lực; bị kéo dài thì curve chiều dài; nguội thì dải màu; bị che thì thứ tự; cháy lan thì ảnh thứ tự; bị gió xé thì nhiễu; quay thì UV hoặc `spin`; sáng lên cả phòng thì đèn. Nhiễu chỉ trả lời câu "bị xé, bị ăn mòn".

### Texture là nhóm đứng đầu

Luật đổi chỉ làm một hình đẹp sống lên, không cứu được hình xấu. Vẽ xong bộ texture, xem từng tờ trên nền trơn thấy đẹp rồi mới dựng lớp. Một effect cần đủ các loại dưới, không phải chỉ có hình chính:

| Loại texture | Việc | Cần gì |
|---|---|---|
| **Hình chính** (sao, lưỡi, mảng, bông, vết) | người xem nhận ra effect nhờ nó | vẽ riêng, 3–4 dáng khác hẳn nhau trong một lưới, bậc xám đủ rìa / thân / lõi, khe tối bên trong |
| **Nét chạy dọc** (thân tên, dải lướt, vòng) | trải trên `path`, mesh vòng | thớ dọc theo chiều chạy; khép kín theo u, hoặc một nét trọn có đầu có đuôi |
| **Mask** | cắt, che, cho ánh sáng chạy qua | to, mềm, một kênh |
| **Ảnh thứ tự** | nói chỗ nào hiện trước, mất trước | khớp từng điểm với hình chính, đuôi `-order` |
| **Vân lặp và nhiễu** | khoét, uốn, chảy | trải đều độ xám; thớ theo chất: lửa thì lưỡi, khói thì múi, đá thì mảnh |
| **Hạt nhỏ** (kim, chấm, vụn) | nhịp và tỉ lệ | 3–4 dáng, nét gọn, đọc được ở 16 px |

Dùng lại thì dùng lại cả tờ: cùng một tờ lưỡi lửa phục vụ gai lúc trúng, cánh hoa lúc nổ, viền vết cháy, chỉ khác dải màu, cỡ và luật đổi. Quyết định từng tờ: `vfx-texture`; cách vẽ: [painting.md](painting.md).

## Một component làm thế nào

- [ ] **Tách**: `python ../vfx-parts/scripts/peel.py sheet` rồi `curve`. Mỗi lớp một dòng: hình gì, sinh lúc nào, sống bao lâu, to bao nhiêu mét, màu gì
- [ ] **Vẽ từng hình một**, xám, trên nền trơn. Mở tờ texture ra xem: tự nó đã là một hình đẹp và trọn chưa
- [ ] **Dựng từng lớp một mình**: `orbit.py sheet … --only LỚP` ở sáu bảy giây liền nhau. Chưa đẹp khi đứng một mình thì chưa ghép
- [ ] **Ghép dần**: thân trước, rồi lõi, khe tối, vòng, quầng, hạt, tàn dư. Thêm lớp nào xem lại ngay, lớp nào thêm vào mà không thấy gì thì bỏ
- [ ] **So với ref cạnh nhau**, cùng giây. Khác ở đâu thì gọi tên **lớp** chịu trách nhiệm rồi sửa lớp đó

## Lớp nào dựng bằng gì

| Lớp | Hình đứng yên | Luật đổi (`effect.json`) |
|---|---|---|
| **lõi chớp** | sao 5–9 cánh lệch nhau, 2–4 dáng, hoặc chỉ `fall` | bật đủ cỡ trong một khung, co hoặc đổi dáng một lần, tắt sau 2–4 khung |
| **lưỡi lửa, cánh hoa lửa** | 3–4 lưỡi rời, gốc dày, ngọn xé, có bậc tông | 5–12 hạt `radial` quanh tâm, mỗi hạt lệch giờ, cỡ, góc; `lenCurve` vọt rồi hãm; `dpx` 1 → 0 khoét từ gốc; `ramp` nguội |
| **khối lửa, khói bông** | 3–4 cụm bông, bóng vẽ theo khối | 8–20 hạt, `size` nở rồi hãm, `params.curl` hoặc `flow` cho viền cuộn, `melt`/`dpx` ăn dần, `heat` từ lửa sang khói |
| **khe tối, mảng than** | sao hoặc mảnh nhọn tối, `alpha` | đặt sau lõi, to hơn lõi 1,2–1,6 lần, tắt sau lõi vài khung |
| **vòng sóng** | dải vẽ theo chiều dài, có chỗ đứt | mesh vòng, `sizeCurve` vọt rồi chững, `widCurve` mỏng dần, `dpx` tan |
| **đĩa, vũng sáng nằm sàn** | nhiễu cực (vân tỏa tia) nhân gờ mép | `ground`, nở, `dpz` cho vân chạy ra ngoài, `dpx` thủng từ tâm |
| **vết nứt** | một bản vẽ nứt phân nhánh + một ảnh thứ tự từ tâm ra | `dpx` theo ảnh thứ tự mọc trong 2–4 khung, `ramp` nguội từ vàng về đỏ về than, ánh chạy trong khe bằng nhiễu ở `mask` |
| **dải lướt, đuôi tên** | nét lụa lặp theo chiều dài | `path`, `head`/`tail`, hai lớp vân lệch tốc, `tail` rút |
| **kim, tia, đốm, vụn** | thoi mảnh, chấm, mảnh | hạt `burst` có hãm, `stretch`, đời lệch nhau |
| **quầng, ánh hắt** | không vẽ: `white` + `fall` | `alphaCurve`, sinh cùng lõi, tắt chậm hơn lõi |

## Đổi dáng mà không vẽ từng khung

| Ref thấy | Tái tạo |
|---|---|
| mép lửa lởm chởm đổi liên tục | `warp` hoặc `flow` bằng nhiễu trôi lên, biên độ 0,05–0,12 ô |
| hình nở ra rồi vỡ thành mảng | `sizeCurve` + `dpx` với nhiễu to (1–2 lần lặp trên hình) |
| cánh hoa mở ra | nhiều lưỡi rời lệch giờ 0–3 khung, `lenCurve` riêng |
| lửa thành khói | cùng hình, `heat` 1 → 0 đổi dải màu, hoặc hai lớp: lửa tắt trước, khói ở lại |
| ngọn lửa liếm lên | nhiễu trôi theo `v` ở ô `erode`, ngưỡng tăng dần về ngọn |
| khói cuộn | `curl` + vài cụm chồng nhau, mỗi cụm nở và tan một giờ |
| sao nháy, mỗi khung một dáng | `pick` 3–4 ô, mỗi hạt sống 1–2 khung, nối đuôi nhau |
| cả đám "khác nhau mỗi lần" | cùng 3–4 hình, xoay, lật, đổi cỡ, đổi giờ |

Đã thử bảng này cho đúng **một** lớp mà vẫn không ra thì mới xét vẽ theo khung cho riêng lớp đó, xem [Khi nào được vẽ theo khung](../../vfx-animation/references/choose-technique.md#khi-nào-được-vẽ-theo-khung).

## Ghép

- **Thứ tự từ dưới lên**: vết sàn → khói → khe tối → thân lửa → vòng → lõi → kim, đốm → quầng. Quầng rộng để sau cùng, `add`, rất nhạt.
- **`alpha` cho mọi thứ có hình**, `add` chỉ cho quầng và ánh hắt. Thân lửa `add` là cháy trắng mất nét.
- **Lệch giờ**: lõi trước, vòng cùng lúc, lưỡi lửa trễ 0–2 khung, khói trễ 3–6 khung, vết sàn ở lại lâu nhất.
- Mỗi lúc một lớp sáng nhất. Hai lớp cùng trắng thì lớp sau phải tối đi một bậc.
- Hai lớp chồng nhau mà cùng cỡ, cùng tâm, cùng giờ thì gộp lại hoặc đổi một bên.

## So với ref ở mức nào thì đủ

So **bằng mắt, từng lớp**: đủ lớp chưa, cùng cỡ (lệch dưới 20%), cùng số cánh số mảnh (lệch dưới một phần ba), cùng họ màu, sinh và tắt lệch không quá hai khung, cái che và cái bị che đúng thứ tự. Từng ngọn lửa, từng đốm nằm chỗ khác ref là **đúng**: lần nổ nào cũng khác.

Máy đo khớp hình (`likeness.py`) là lời nhắc xem lại, không phải đích. Màu, độ sáng, độ mềm, tổng sáng theo thời gian lệch nhiều thì sửa. Vị trí lệch thì hỏi mắt.

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| làm phim 100–144 ô cho gần hết các lớp rồi vá từng khung | coi video là nguồn hình; phép đo từng khung đẩy theo hướng đó | tách lớp, mỗi lớp một hình và một luật |
| lửa có bóng người, vết nứt nhìn ra lỗ, quầng mang nét của lớp dưới | cắt cả vùng ra khỏi video, không tách part đè lên | mỗi ô một part: khung nó đứng một mình, hoặc bóc lớp trên ([from-video.md](../../vfx-texture/references/from-video.md)) |
| đủ lớp, đúng nhịp mà nhìn vẫn là effect khác | texture vẽ theo lời tả thay vì cắt từ ref | cắt lại bằng `warp.py`, đặt cạnh ref rồi mới dựng |
| cánh, lưỡi lửa chồng nhau mà có viền đỏ chạy giữa đám | quầng đi cùng từng hạt nên quầng hạt trước đè lên thân hạt sau | tắt `halo` của lớp hình, thêm một lớp chỉ có quầng cùng vị trí, `order` thấp hơn cả cụm: cả đám thành một mảng, một viền |
| quầng lộ cạnh vuông của tấm | phần mờ còn khác 0 ở mép ô | ô quầng thu còn 0,56 giữa ô, mép ô về đúng 0 |
| dải mũi tên thành tia dính vào cung | dải `stroke` không có `len`, dài theo cả đường | ghi `len` đo trên ref, giữ `wid × tỉ lệ ô ≈ len` |
| chỉ đẹp ở một góc | hình của một camera | hình trọn vẹn trên đúng mặt, hạt 3D |
| muốn đổi dài ngắn, đổi cỡ phải làm lại từ đầu | nhịp nằm trong texture | nhịp nằm ở curve |
| lớp nào cũng tan lỗ chỗ như nhau | chỉ biết một món là nhiễu khoét | mỗi lớp một cách ra riêng: sao co lại, vòng mỏng đi, lưỡi rút theo ảnh thứ tự, kim ngắn lại, khói mới khoét |
| thêm mãi lớp mà vẫn phẳng | các lớp cùng giờ, cùng cỡ | lệch giờ, chênh cỡ, có lớp tối |
| cú đánh ra một quả bóng tròn trơn | đĩa loang (`fall`) to và trắng che hết hình | đĩa nhỏ và tắt sớm, phủ sao hoặc gai vẽ tay lên trên |
| gốc lửa lộ nét viền trong khi ref cháy trắng | lõi sáng chỉ nằm sau hình | thêm một đĩa loang nhỏ, nhạt, `add`, vẽ **trước** hình ở đúng gốc |
| hình nào cũng ngả hồng | quầng đỏ `add` quá to, cộng lên mọi lớp | thu quầng, quầng sát mép để `params.halo` của từng lớp lo |
| lớp được ghi là sinh sớm mà vài khung đầu không thấy gì | giấu hình bằng curve âm thay vì dời giờ sinh | dời `delay` tới khung hình hiện ra thật, curve bắt đầu từ 0 |
| cụm khói, cụm lửa nhìn ra con dấu | các ô cùng một dáng, hoặc mọi hạt cùng cỡ cùng đời | sáu dáng khác hẳn nhau, đời và cỡ chênh từ 1,6 lần |
