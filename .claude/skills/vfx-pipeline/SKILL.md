---
name: vfx-pipeline
description: Hướng dẫn agent chạy bộ skill vfx-* theo đúng thứ tự để phân tích rồi dựng lại một VFX từ video hoặc ảnh ref, gồm bước nào trước, mỗi bước gọi skill nào, qua cổng nào mới được đi tiếp, lỗi kiểu gì thì quay về bước nào, sửa xong phải làm lại những bước nào, lặp tới khi nào thì dừng. Đọc skill này TRƯỚC mọi skill vfx-* khác khi người dùng đưa video, ảnh effect và bảo làm full pipeline, làm từ đầu tới cuối, dựng lại cho giống ref, làm tiếp effect đang dở; khi hỏi tới bước nào rồi, chạy skill nào tiếp; khi chê bản dựng chưa giống ref, sai màu, sai shape, sai texture, thiếu mảng tối mà chưa rõ sai từ bước nào. Chỉ hướng dẫn dùng skill, không có script, không tự phân tích hay dựng. Chỉ hỏi hoặc sửa đúng một bước đã rõ thì gọi thẳng skill bước đó; xem, kiểm trang HTML là vfx-pipeline-visualization.
---

# VFX Pipeline

Trả lời: **giờ dùng skill nào, khi nào được đi tiếp, sai thì quay về đâu?** Skill này chỉ dẫn đường. Cách làm từng bước nằm trong `SKILL.md` của skill bước đó, lệnh cũng của skill đó.

Hai lệnh dùng suốt đường nằm ở `vfx-pipeline-visualization`, gọi tắt trong tài liệu này:

```sh
cd ../vfx-pipeline-visualization
python scripts/pipeline.py status INPUT_DIR            # đang ở đâu, bước nào cũ hoặc khóa, chạy skill nào tiếp
python scripts/gate.py BƯỚC INPUT_DIR --save           # đo cổng của một bước
```

`INPUT_DIR` là thư mục của **một** effect: ảnh ref cộng `.output/`. Tệp làm việc để ở thư mục tạm `TAM`, ngoài `.output`. Kết quả mọi bước nằm chung trong một trang, `INPUT_DIR/.output/vfx-pipeline-visualization.html`.

## 1. Nhận việc

| Người dùng đưa gì, muốn gì | Bắt đầu từ |
|---|---|
| Video hoặc ảnh ref mới, bảo làm cả quy trình | bước 1. Một video là một effect, một thư mục, một trang chung, kể cả khi video có nhiều đòn |
| Effect đang dở | `status`, rồi làm bước nó chỉ ra |
| Effect cũ, cổng ghi "chưa đo" | `gate.py all INPUT_DIR`, sửa từ bước hỏng **đầu tiên**. Đừng làm lại hết |
| Chê bản dựng chưa giống ref | [mục 4](#4-sai-thì-quay-về-đâu) |
| Chỉ một bước | skill của bước đó, cộng những bước nó đọc nếu còn thiếu |
| Dựng effect mới, không có ref | thẳng `vfx-creator`, nó có kho mẫu theo tình huống |

**Làm đúng phạm vi người dùng nói:**

- "Chỉ phân tích", "liệt kê cho tôi": trả lời bằng danh sách, không sửa trang HTML, không sửa skill.
- "Không cần thử, tôi tự thử": làm xong, không chạy thử, và nói rõ phần nào chưa được chạy.
- Giao cả quy trình hoặc bảo làm cho giống ref: làm liền tới khi đạt, không dừng hỏi giữa chừng.

Đang làm effect nào thì bỏ qua thư mục của effect khác, trừ khi người dùng bảo xem. **Effect đã dựng sẵn trong dự án là bản cũ, có thể sai:** phân tích từ chính ảnh ref của effect đang làm, không chép part, dạng, lực hay số từ trang của effect khác, không lấy nó làm bằng chứng.

## 2. Thứ tự

| # | Skill | Trả lời | Đọc từ | Cổng |
|---|---|---|---|---|
| 1 | `vfx-bbox` | trong ảnh có những gì, vật nào mới, vật nào cũ | ảnh ref | `bbox` |
| 2 | `vfx-parts` | thứ nào là một part, thứ nào là hai part đè lên nhau; đâu chỉ là ánh hắt, phản chiếu, bề mặt gì; đâu là vùng méo tàng hình, đâu là hiệu ứng màn hình (`screen.py`), ảnh ref nào bị nó bẻ méo | 1 | `parts`, cộng lời soát bằng mắt |
| 3 | `vfx-motion` | trên ảnh 2D: lực nào đẩy cái gì, mỗi part thật ra làm gì (dời, trượt vân, lộ dần, bay từng hạt) | 1, 2 | `motion` |
| 4 | `vfx-3d` | dựng lại trong 3D: camera, vector, mô phỏng đường bay; mỗi part là quad billboard, mesh phẳng, Crossed Planes, mesh kéo dài hay khối đặc, và UV; đèn nào hắt lên mặt nào | 1, 2, 3 | `d3` |
| 5 | `vfx-parts`, lệnh `screen.py settle` | treo hiệu ứng màn hình của bước 2 vào lực, điểm gắn và đồng hồ vừa có ở 3, 4. Chỉ một lệnh | 2, 3, 4 | không có, so bằng `screen.py compare` |
| 6 | `vfx-texture` | cần hình gì, lấy từ đâu, chỗ nào là nhiễu | 2, 4, 5 | `texture` |
| 7 | `vfx-animation` | hình đổi thế nào trong một đời hạt | 2, 4, 5, 6 | `animation` |
| 8 | `vfx-creator` | effect chạy được, đặt cạnh ref | 2 tới 7 | `creator` |
| 9 | `vfx-pipeline-visualization` | vì sao từng part làm như vậy, trang có lỗi không | 8 | `check` |

Thứ tự này không đổi chỗ được:

- **Motion đọc trên ảnh, 3D dựng trong không gian**: Motion chỉ dùng điểm ảnh và số ảnh. Mét, camera, độ sâu, mô phỏng hạt đều ở 3D. Bay sai trong 3D mà mũi tên trên ảnh đúng thì sửa ở 3D.
- **Part trước Motion**: đường bay là của một part. Gộp nhầm hai thứ thì đường bay đo ra là trung bình của cả hai.
- **Màn hình tìm ngay ở Part, trước Motion và Texture**: rung máy trông y như vật dời, còn méo, tách màu, chớp bẻ hỏng chính tấm ảnh dùng để lấy texture. Biết ảnh nào bị thì mới trừ, tránh hoặc gỡ được. `settle` sau 3D vì lúc đó mới có mét và giây.
- **Texture trước Animation**: phải biết hình là vẽ sẵn, cháy dần hay do nhiễu thì mới chọn được cách cho nó động.

Bước sau **không ghi được** khi một bước nó đọc chưa qua cổng. Script in `Dừng:` nghĩa là chưa có gì được ghi.

## 3. Vòng làm một bước

```text
đọc SKILL.md của bước → lấy bản đang có (plan) hoặc nháp (init) → làm → check → render → nhìn cạnh ref → đo cổng
        ↑                                                                                                   │
        └── hỏng: sửa đúng ID được nêu ←────────────────────────────────────────────────────────────────────┤
                                                                                                            └→ qua: status, báo một dòng, sang bước kế
```

1. **Đọc hết `SKILL.md` của skill bước đó**, và `references/experience/<chất>.md` của nó nếu có tệp cùng chất với effect (nước, lửa, năng lượng, điện). Đừng làm theo trí nhớ từ effect trước.
2. Trang đã có bước này thì lấy bản đó ra bằng `plan` rồi sửa. `init` là nháp lại từ đầu.
3. Làm hết quy trình của skill. Chạy script của skill với `INPUT_DIR`: kết quả in ra và ảnh nó xuất được giữ lại trên trang, ở hồ sơ của bước.
4. `check` còn dòng chặn thì sửa. Dòng nghi ngờ thì mở ảnh ra nhìn, sửa hoặc ghi lý do.
5. `render` (với `vfx-creator` là `publish`). Đọc hết những gì nó in, có `Dừng:` thì quay lại 4.
6. **Nhìn cạnh ref** và hỏi: *hình này còn nguyên số lượng, dáng ngoài, chỗ nối không?* Chưa thì chưa sang bước kế, dù script không báo gì.
7. Đo cổng. Bước Part thì thêm `gate.py eye`: nhìn từng part lớn rồi ghi lời soát.
8. Qua thì chạy `status`, báo người dùng một dòng để họ tải lại trang, rồi làm bước kế.

**Hai vòng liền sửa mà số lỗi không giảm** thì thôi sửa ở bước này: đầu vào của nó sai. Lùi về bước nó đọc, tìm đúng ID đang hỏng ở đó. Ví dụ `d3` báo mãi một emitter lệch hộp, sửa đường bay không hết: mở ảnh ở khung đó, thường là hộp BBox khoanh nhầm hai vật, hoặc part đang gộp hai thứ.

Qua cổng là mức sàn, không phải bằng chứng đúng. Cổng nào đo gì, không thấy gì: [gates.md](../vfx-pipeline-visualization/references/gates.md#từng-cổng-đo-gì-hỏng-thì-sửa-gì).

### Đọc `status`

| Dòng | Nghĩa là | Làm |
|---|---|---|
| `chưa` | chưa chạy | chạy skill đó |
| `cổng CHƯA ĐO` | chưa đo, hoặc đã sửa sau lần đo; bước sau đang bị chặn | đo cổng |
| `cổng HỎNG` | bước này chưa dựng lại được ref | sửa đúng chỗ nêu tên, đo lại |
| `cũ hơn` | bước trước vừa sửa, bước này vẫn xem được | `plan`, soát phần bị ảnh hưởng, ghi lại |
| `KHÓA` | bộ ảnh, hộp hoặc danh sách part đã đổi, dữ liệu không còn khớp | chạy lại skill đó |

## 4. Sai thì quay về đâu

Hình sai mà sửa thẳng ở bản dựng thì chỉ che lỗi, lần sau vẫn sai. Luôn sửa ở **bước đầu tiên bị sai**. Tìm nó theo ba nấc, dừng ở nấc nào ra:

1. `gate.py all INPUT_DIR`: bước hỏng đầu tiên theo thứ tự ở mục 2.
2. `pipeline.py trace INPUT_DIR [ID]`: mỗi họ khối trong ref đi qua các bước ra sao. Dòng `ĐỨT` là chỗ hình bị rơi mất. Dòng `HỞ` là điều đã phân tích mà bản dựng chưa trả lời, trả lời ở `carry` trong `effect.json`: `{"PT39": {"nối:PT45": "K12 vắt qua chân cầu", "lúc:fade": "bỏ: …"}}`.
3. Cổng qua hết, `trace` không đứt mà mắt vẫn thấy sai: dùng bảng dưới. Cột "Kiểm lại" là cách xác nhận trước khi sửa, vì cùng một triệu chứng có thể do hai bước.

| Thấy | Quay về | Kiểm lại bằng |
|---|---|---|
| Thiếu hẳn một thứ: tia lửa, mảng đen, vầng sáng ngoài | 1 BBox, rồi 2 Part | `sweep.py gaps`, `soft`: có hộp chưa. Có hộp thì xem part nào nhận |
| Một hình nửa đen nửa sáng, mỗi khung một khác, "hai vòng nằm lên nhau" | 2 Part | `peel.py`, `cover.py`, `gate.py see`: hai đồng hồ thì là hai part |
| Thiếu lực, không giật, không dội, hiểu nhầm vân trượt là vật bay | 3 Motion | mũi tên trên ảnh ở bước Motion |
| Đúng ở góc ref mà bay sai khi xoay, sai độ sâu | 4 3D, mục `space` | góc 90° và từ trên của bước 3D, dòng "against the 2D arrow" |
| Vân chạy ngược, có đường nối, miệng ống lộ vết cắt | 4 3D, mục `uv` | Lưới UV ở bước 3D |
| Xoay ra thì dẹt thành một tờ, mất hình | 4 3D: cả đám hạt dẹt thì sửa emitter, một hình dẹt thì đổi kiểu hoặc ghi `fill` | bản đồ góc nhìn ở bước 3D, `angles.py measure` |
| Lộ tấm, sai cỡ, trượt khỏi điểm gắn | 4 3D | `turn.py`, cổng `d3` |
| Góc ref trùng khít mà xoay ra thành quả bóng nhăn, mảnh vỏ cong | 4 3D: tấm quay về camera bị đọc thành cầu thật | mục "Four rungs of round" trong `choose-form.md`, `form3d.py check`, `orbit.py sheet --only --zoom` |
| Đủ hình, đúng màu mà nhìn nghèo, trơn, thiếu nét so với ref | 6 Texture | `../vfx-texture/scripts/detail.py compare --box` ở vùng bận nhất: vùng dày nét dưới 0,75 lần ref, hoặc nét đúng chỗ dưới 50% |
| Nền, gạch, người bị cong; viền đỏ lam; nháy; rung; đúng hình mà thiếu lực | 2 Part, mục màn hình (`screen.py plan`), rồi 5 | `bend.py read`, `screen.py compare` |
| Vũng sáng trên sàn, vệt phản chiếu trôi khỏi chỗ khi xoay; sàn bóng mà dựng ra mờ, hoặc ngược lại | 2 Part (`light`, `materials`), rồi 4 3D (`space.lights`) | `surface.py` của `vfx-parts`, dòng `light` khi `shape.py check` |
| Texture mang theo màu, gạch nền, hoặc hình của part khác | 6 Texture. Lấy từ ảnh bị méo hoặc dính part khác thì về 2 | `clean.py list`, `cover.py table` |
| Sai dáng, sai nét, mép quá gắt hoặc quá nhòe | 6 Texture | `texture.py compare` |
| Vân mỗi khung một khác mà dựng ra đứng yên hoặc giật như lật ảnh | 6 Texture (`made`: nhiễu hay cháy dần), rồi 7 Animation | `noisefit.py read` |
| Đứng hình, tan sai kiểu, tắt quá sớm hoặc quá muộn | 7 Animation | `life.py strip`, cổng `animation` |
| Sai màu, thiếu mảng tối, thiếu quầng, quầng nhòe, sai nhịp, mà các bước trước đúng | 8 Bản dựng | `bands.py measure`, `feel.py power` |
| Chỉ sai ở một góc nhìn | tùy số góc báo lỗi | [angles.md](../vfx-creator/references/angles.md#đọc-kết-quả-sai-ở-mấy-góc-thì-sửa-ở-bước-nào) |
| Trang trắng, xám, chữ `undefined` | không phải lỗi phân tích | `pipeline.py check` của `vfx-pipeline-visualization` |

### Sửa xong bước đó thì làm lại những gì

Đi xuôi lại từ bước vừa sửa, theo đúng thứ tự, bỏ qua bước không đọc nó:

| Sửa ở | Đi lại qua |
|---|---|
| 1 BBox | 2 tới 8. Hộp đổi thì 2, 3 bị `KHÓA`, và 4, 6, 7 khóa theo cho tới khi chạy lại `vfx-parts` |
| 2 Part | 3, 4, 5, 6, 7, 8 |
| 3 Motion | 4, 5, 6, 7, 8 |
| 4 3D | 5, 6, 7, 8 |
| Chỉ phần màn hình của 2 | 5, 6, 7, 8 |
| 6 Texture | 7, 8 |
| 7 Animation | 8 |
| 8 Bản dựng | chỉ đo lại cổng `creator` và các góc |

**Đi lại không phải là làm lại từ đầu.** Mỗi bước: `plan`, xem đúng những ID bị đổi, sửa nếu cần, `render`, đo cổng. Không cần sửa gì thì vẫn `render` để hết `cũ hơn`, và đo cổng lại.

## 5. Vòng lớn: dựng, so, quay về, dựng lại

```text
dựng → so với ref → liệt kê chỗ lệch → tìm bước sai đầu tiên → sửa ở đó → đi xuôi lại → dựng → so lại
 ↑                                                                                              │
 └──────────────────────────────── còn lệch ────────────────────────────────────────────────────┘
```

1. So với ref ở **mọi khung** và mọi góc, không chỉ khung đẹp nhất. Bộ lệnh so nằm ở mục Ghép và duyệt của `vfx-creator`.
2. Ghi mỗi chỗ lệch một dòng: ở khung nào, thấy gì khác, quay về bước nào.
3. **Gom các chỗ lệch cùng một bước sai rồi sửa một lượt**, bước đứng trước sửa trước. Sửa bước 6 rồi mới sửa bước 2 thì phải làm lại bước 6.
4. Cách sửa còn chưa chắc thì **thử trên một chỗ nhỏ trước**: một part, vài khung. Ra kết quả tốt thì thử sang hai ba chỗ khác, rồi mới áp dụng cho cả effect.
5. Đi xuôi lại, dựng, so lại **đúng những khung đã ghi**, và nhìn các component khác xem có cái nào tệ đi không.
6. Còn lệch thì quay lại 2.

**Dừng, báo xong khi đủ cả:** mọi cổng qua; `status` không còn `KHÓA`, `cũ hơn`; `trace` không còn `ĐỨT`, `HỞ`; mọi vùng và mọi góc của bản dựng đã chấm đạt; mắt nhìn cạnh ref nhận ra cùng khối, cùng nét, cùng màu, cùng nhịp.

**Dừng, báo chưa xong khi:** hai vòng lớn liền không bớt chỗ lệch nào, dù đã lùi về tới bước đầu; hoặc ref không đủ dữ liệu để biết (vật bị che suốt, chỉ có một góc). Nói thẳng chỗ nào còn lệch, đã thử gì, cần gì thêm. Đừng nới ngưỡng cho qua.

Nhận một chỗ cổng báo kèm lý do (`why`) chỉ khi đã nhìn ảnh và thấy thước không áp dụng được. "Sai số nhỏ", "trông ổn" không phải lý do.

### Ví dụ một vòng (ID và số khung là minh họa)

Người dùng: "vòng lửa sai, nó phải mỏng và có nửa tối".

1. Trên ref, vòng ở khung 31 nửa sáng nửa tối, khung 33 nửa tối quay sang chỗ khác. Bản dựng là một vòng sáng đều.
2. `gate.py all`: các cổng đều qua. `trace RING1`: không đứt. Vậy dùng bảng ở mục 4: "nửa đen nửa sáng, mỗi khung một khác" là bước 2 Part.
3. Kiểm lại: `peel.py` cho thấy hai đường nguội khác nhau. Đây là **hai vòng đè lên nhau**, một vòng lửa mảnh ở trên, một vòng khói tối ở dưới.
4. Sửa ở `vfx-parts`: tách `RING1` thành `RING1` và `RING2`, ghi thứ tự che, đo cổng `parts`, ghi lời soát.
5. Đi xuôi lại, chỉ hai ID đó: Motion cho mỗi vòng một lực và một lúc, 3D cho cùng một mesh hai cỡ, Màn hình không đổi gì, Texture lấy lại từng vòng bằng mask riêng, Animation cho mỗi vòng một cách tan.
6. Dựng lại, so khung 31, 33 và hai khung quanh đó. Nửa tối đã đúng, vòng lửa còn dày hơn ref: lệch mới này thuộc bước 6, nên vòng sau chỉ đi lại 6, 7, 8.

## 6. Lỗi lặp lại thì sửa skill

Cùng một kiểu sai hiện ở nhiều part, hoặc người dùng chê đúng điều đã chê ở effect trước, thì lỗi nằm trong cách làm. Sửa effect trước, thử cách mới ở chỗ khác cho chắc, rồi mới ghi vào skill của bước đó theo [maintain.md](../vfx-pipeline-visualization/references/maintain.md#khi-người-dùng-góp-ý-về-một-effect). Chỉ sửa skill khi người dùng muốn vậy.

## 7. Ref có nhiều góc quay, và nhiều agent

**Nhiều góc quay:** các góc phụ đi cùng quy trình từ đầu. `vfx-bbox` ghi có những góc nào và kiểm kê thứ chỉ góc phụ mới thấy, `vfx-3d` giải camera từng góc và tả hình theo ảnh thật của góc đó, `vfx-creator` so bản dựng với ref ở từng góc. Ref một góc thì bước cuối vẫn xoay đủ vòng.

**Nhiều agent** chỉ dùng khi người dùng cho phép. Các bước nối đuôi nhau nên không chia bước cho chạy song song. Chia được là việc **nhìn và cắt** trong một bước: mỗi agent một dải khung hoặc một component, trả về danh sách. Chỉ một agent ghi vào trang. Giao việc thì nói đủ: `INPUT_DIR`, `TAM` riêng, skill phải đọc, ID hoặc khung được giao, dạng kết quả trả về, và "không chạy `render`, `publish`, `gate.py --save`".

## 8. Báo lại

- Xong mỗi bước: một dòng, tải lại trang và xem bước nào.
- Xong cả quy trình: đường dẫn trang, cổng nào qua, chỗ nào còn lệch ref và lệch gì, giả định lớn nhất, phần nào chưa được chạy hay chưa nhìn. Texture nhấc từ ref hoặc mượn từ game khác thì nói ra.

## Bẫy hay gặp

- Thấy sai màu ở bản dựng rồi chỉnh màu, trong khi thật ra thiếu một part tối ở bước 2.
- Sửa bước trước xong nhảy thẳng tới bản dựng, bỏ qua các bước giữa: texture vẫn cắt theo part cũ.
- Làm lại cả quy trình vì một ID sai. Chỉ đi lại với ID đó.
- Các cổng qua hết rồi báo "giống ref". Cổng không đo được giống hay đẹp, phải nhìn.
- Hỏi người dùng giữa mỗi bước khi họ đã giao cả quy trình.
- Tự viết script riêng ngoài skill để phân tích: kết quả không vào trang, người dùng không thấy và bước sau không đọc được.
