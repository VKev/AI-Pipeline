---
name: vfx-texture
description: Quyết định mỗi part của một VFX có cần texture không, cần thì kiểu nét gì (nét tay stylized, mảng cứng 2–3 tông, nét sắc lõi sáng, mềm nhiều tầng xám, hoa văn, nhiễu, mask), hình của ô, bậc xám, lưới, tỉ lệ, chiều chảy, và việc nào để shader lo (tô màu, quầng, nhòe, loang). Texture luôn thuần xám cộng alpha để đổi màu bằng dải màu. Dùng khi hỏi chỗ nào cần texture, style texture là gì, nên vẽ hình gì, chỗ nào chỉ cần shader; khi texture nhìn phẳng, bị kéo giãn, hoặc cần đổi texture màu sang trắng đen; hoặc là bước của quy trình VFX sau vfx-3d, trước vfx-animation. Texture tự đổi hình theo thời gian là việc của vfx-animation, vẽ bản cuối và dựng effect là vfx-creator.
compatibility: Python 3.10+ với Pillow và numpy. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX Texture

Trả lời bốn câu cho mỗi part: **có cần texture không**, cần thì **kiểu gì và hình gì**, **lấy hình từ đâu** (cắt thẳng từ ref, hay là nhiễu cắt trong mask, hay vẽ), và **phần nào để shader làm?**

| | |
|---|---|
| Đọc | bước BBox, Part, 3D của `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Thiếu bước Part thì chạy `vfx-parts` trước; thiếu bước 3D thì vẫn làm được nhưng tỉ lệ ô chỉ là đoán |
| Ghi | bước Texture của chính trang đó. Không tạo HTML nào khác |
| Tệp làm việc | `TAM/texture.json` và ảnh nháp, trong thư mục tạm, ngoài `.output` |
| Cổng | `python ../vfx-pipeline-visualization/scripts/gate.py texture INPUT_DIR --save`. Bước sau chỉ ghi được khi cổng này QUA ([gates.md](../vfx-pipeline-visualization/references/gates.md)) |
| Bước kế | `vfx-animation` |

Đường dẫn script tính từ thư mục skill này.

**Texture thuần xám.** Độ xám (R) là vị trí trên dải màu, alpha là chỗ có hình. Không có màu nào nằm trong texture: màu đo từ ref ghi vào `ramp`, shader tô lại lúc chạy. Nhờ vậy một hình đổi được sang lửa, băng, độc mà không vẽ lại, và màu nguội dần theo tuổi được. 92% texture trong thư viện là xám.

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm, hoặc đếm trên thư viện của một game. Trong file chung thì ghi *(KN: nguồn)* | điểm xuất phát khi effect đang làm **cùng chất, cùng loại**; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. **Effect đã dựng sẵn trong dự án là bản cũ, có thể sai:** phân tích từ chính ảnh ref của effect đang làm, không chép part, dạng, lực hay số từ trang của effect khác, không lấy nó làm bằng chứng. Không có cái nào cùng chất thì dùng kiến thức và cách làm, đừng mượn số của chất khác. Bọt, nước văng: [references/experience/water.md](references/experience/water.md). Điện, sét, vụn chớp: [references/experience/electric.md](references/experience/electric.md).

## Quy trình

Chép danh sách này ra và đánh dấu dần:

- [ ] 1. Có nháp, đã nhìn tờ soi của từng part
- [ ] 2. Mỗi part có `need`, part dùng chung có nguồn và bằng chứng
- [ ] 3. **Ref là video: mỗi part có hình đã được đo xem nó là hình vẽ, hình cháy dần, vân trôi hay nhiễu** (`made`), part nhiễu có ô nhiễu riêng
- [ ] 4. Texture đã cắt từ ref bằng mask, mỗi ô đúng một part, đã nhìn tờ soi
- [ ] 5. Mỗi part cần hình có kiểu, bậc xám, tỉ lệ, việc của shader
- [ ] 6. Part `hero` đã so cạnh ref ít nhất hai vòng, ghi `score`
- [ ] 7. `check` không còn dòng chặn, đã ghi vào trang và nhìn lại
- [ ] 8. Đã báo lại

### 1. Nháp và tờ soi

```sh
python scripts/texture.py init INPUT_DIR TAM/texture.json       # nháp mới
python scripts/texture.py plan INPUT_DIR TAM/texture.json       # sửa tiếp bản đang có trong trang
python scripts/texture.py look INPUT_DIR TAM/soi.png            # hoặc --part PT03,PT07
```

`init` đo mép, bậc xám, dải màu của từng part. `look` xếp mỗi part một hàng bốn ô: ref phóng to, bỏ màu, ba bậc xám, mép. **Nhìn tờ soi trước khi quyết**: ô "ba bậc" cho thấy mảng nào lớn nhất, ô "mép" cho thấy đó là nét vẽ hay chỉ là loang. Vùng `ref` tự chọn mà dính vật khác đè lên thì sửa `ref` rồi chạy lại `look`.

**Chi tiết dồn ở đâu, giản lược ở đâu.** Ref không bao giờ dày nét đều. Đo rồi ghi `where` cho từng part:

```sh
python scripts/detail.py read INPUT_DIR TAM/chitiet.json --out TAM/chitiet.png    # đỏ: dày nét nhỏ, lục: mảng phẳng có mép, lam: loang mềm
python scripts/detail.py smear KHUNG_DIR --from 80 --to 90                         # đốm nào cũng kéo vạch cùng một hướng: cả khung nhòe vì camera rung
```

- **Đỏ**: chỗ mắt dừng lại. Vẽ đủ nét nhỏ nhất, ô phải đủ to để nét đó còn từ 3 điểm ảnh trở lên.
- **Lục**: cố ý để phẳng. Rải nét vào đây là mất chỗ nghỉ mắt, nét ở vùng đỏ cũng chìm theo.
- **Lam**: quầng, sương, nhòe. Không vẽ vào ô: shader, lớp loang riêng hoặc hiệu ứng màn hình lo.
- Khung bị `smear` báo thì hình cắt ra **đã mang sẵn vết nhòe**. Lấy khung khác, hoặc giữ và nói với bước Màn hình để khung đó không bị nhòe thêm lần nữa.

Dựng xong thì đo lại: `detail.py compare KHUNG_REF KHUNG_DUNG`. Vùng dày nét dưới 0,75 lần ref là **nghèo nét**, sửa texture chứ đừng tăng sáng. Số thứ hai, **nét đúng chỗ**, dưới 50% là nét rải bừa: đủ lượng mà sai nhánh, sai khuỷu, sai chỗ rách, mắt vẫn thấy nghèo. Đo thêm bằng `--box` ở vùng bận nhất, vì cả khung thì chỗ hỏng nhỏ bị trung bình nuốt mất.

### 2. Có cần texture không

Đọc [references/need.md](references/need.md) và trả lời ba câu hỏi trong đó. Kết quả là `need`:

| `need` | Khi nào |
|---|---|
| `draw` | mắt đọc được hình của nó |
| `stock` | mù nền, nhiễu lót, không ai nhớ hình. Luồng khói, ô băng, tấm sàn không bao giờ thuộc loại này |
| `shared` | cùng họ nét **và cùng đường bao** với part khác. Ghi `share`, `outline` của chính nó và `same`: giống ở chỗ nào trên ref. Hoặc bước Part ghi `reuse`: cùng một hình nhưng xoay, lật, cắt, đổi cỡ, đổi màu |
| `shader` | loang trơn, quầng, viền theo góc nhìn |
| `none` | vật rắn, màu và đèn lấy từ material; ánh hắt và phản chiếu (`light` ở bước Part, đèn và độ bóng lo); vùng méo tàng hình (`carrier: warp`, chỉ cần nhiễu dời nền) |

**Một hình dùng nhiều nơi.** Bước Part có bảng `reuse` ([cách nhận ra](../vfx-parts/references/reuse.md)). `init` đọc bảng đó và đặt sẵn `shared`. Khi soi ở 300% mà thấy thêm một cặp cùng dấu lạ (cùng khía, cùng lỗ, cùng móc) thì quay lại bước Part ghi thêm, đừng chỉ ghi ở đây.

- **Vẽ ở nguồn**: chọn chỗ hình rõ nhất, to nhất, ít bị che nhất làm nguồn. Vẽ một ô cho thật đủ, mọi nơi dùng lại cùng được hưởng.
- **Ô phải chịu được mọi chỗ dùng**: có chỗ lật, xoay thì trong ô không vẽ sẵn hướng sáng, bóng đổ hay chỗ cong theo cảnh. Có chỗ phóng to gấp đôi thì vẽ theo cỡ của chỗ to nhất. Có chỗ chỉ thấy một nửa thì vẫn vẽ trọn, phần cắt để `mask`.
- **Chỗ khác nhau để shader lo**: màu bằng dải màu, dày mỏng bằng ngưỡng khoảng cách tới mép, cụt đầu bằng mask, giờ bằng curve.
- Từ ba bản trong một tầm mắt mà phải khác nhau thì vẽ 2–4 ô cùng họ trong một lưới, mỗi bản giữ một ô. Ref lộ rõ một hình đóng dấu nhiều lần thì vẫn một ô, đổi góc và lật.
- Vân, nhiễu, mask thì nên dùng chung ngay từ đầu: trong 367 effect của thư viện, một mask có mặt ở 285, một ô nhiễu ở 165.

### 3. Hình lấy từ đâu

Có ref thì **hình đến từ ref**, không đến từ trí nhớ về "lửa" hay "gai". Vẽ lại theo lời tả luôn ra một hình khác, và bước dựng sẽ dựng đúng cái hình khác đó. Đọc [references/from-video.md](references/from-video.md) rồi làm theo thứ tự:

1. **Đo trước khi cắt** (ref là video): `python scripts/noisefit.py read TAM/warp.json`. Mỗi part ra một trong bốn loại, ghi vào `made`:

   | `made` | Trên video | Texture cần có |
   |---|---|---|
   | `drawn` | một hình giữ nguyên, chỉ dời, xoay, to nhỏ, đổi màu | một ô |
   | `erode` | hình cũ mòn dần, chỗ mất không mọc lại | một ô **và** bản đồ cháy cùng lưới (`burn`) |
   | `pan` | vân trôi đều trong một dáng đứng yên | mask **và** ô vân lặp được, tốc độ trôi |
   | `noise` | mỗi khung một hình khác, nhưng cùng cỡ đốm, cùng chỗ hay có | mask **và** ô nhiễu **riêng của part đó** (`noise`), cỡ, tốc độ, uốn |

   **Không bao giờ chép từng khung thành flipbook.** Khung nào cũng khác tức là có một ô nhiễu đang chạy: tìm ô đó, cỡ của nó, tốc độ của nó.
   **Điện, sét, vụn chớp là trường hợp riêng:** mỗi tia sống một hai khung rồi tắt, tia sau không phải tia trước đổi dáng. Đó là **nhiều hạt, mỗi hạt một hình vẽ trọn**, không phải nhiễu cũng không phải flipbook. Vẽ 6–16 tia khác hẳn nhau, có thân, nhánh con, chỗ dày mỏng và quầng, rồi cho mỗi lần chớp bốc một ô. Kiểm trước khi khai như vậy: đặt hai khung liền nhau cạnh nhau, tia ở khung sau trùng tia khung trước quá nửa thì nó là một hình đang đổi, quay lại bảng trên.
2. **Hỏi lại khi máy nói "nhiễu".** Hai part đè nhau cũng làm mỗi khung một khác. `read` in `CÓ PART KHÁC ĐÈ LÊN` thì tách trước, đo lại sau.
3. **Cắt, nắn, đổi xám**: `python scripts/warp.py make TAM/warp.json`. Mỗi ô **đúng một part**: lấy ở khung nó đứng một mình (`../vfx-parts/scripts/cover.py table`), không có khung đó thì bóc lớp nằm trên ra.
4. **Part nhiễu**: `python scripts/noisefit.py fit TAM/warp.json` ra ô nhiễu, ô uốn, mask và số đặt vào shader. Nhìn tờ so rồi chọn họ nhiễu bằng mắt, con số chỉ để xếp hàng.
5. **Một hình hiện nhiều lần, mỗi lần méo một kiểu**: `python scripts/straighten.py read KHUNG_DIR TAM/so.json TAM/duoi` nói là một ô bị nhiễu bẻ hay nhiều ô, và trả ô đã duỗi.
6. **Trước khi cắt một vòng**: đếm mấy vòng nằm chồng, và công thức có sinh ra được không ([mục này](references/from-video.md#một-mesh-hay-nhiều-lớp)). Nhiễu có thể tô màu chứ không chỉ cắt ([ba việc](references/from-video.md#nhiễu-làm-ba-việc)). Mép sáng và mép sẫm mềm khác nhau, đo riêng.
7. Chỉ `paint` khi có lý do ghi vào `whyPaint`: bị che quá 40% ở mọi khung, nhỏ dưới 24 px, cháy trắng mất hình, hoặc chỉ hiện ở ảnh mà bước Màn hình bảo phải tránh.

**Mảnh lửa, khói, bụi đổi màu khi nguội** (cánh lửa, khối lửa, cầu lửa, lưỡi lửa) thì tông xám phải là **thứ tự nguội**, không phải độ sáng của một khung:

```sh
python scripts/cool.py cut INPUT_DIR CUT3 TAM/cat --id F1 --at f237 --hot .5        # --hot bỏ quầng đỏ, --poly khoanh mảnh khi có part đè sát
```

Hình lấy ở khung rõ nhất. Điểm nào nguội trước thì xám tối, nguội sau thì sáng. Bảng màu tuổi × tông đo dưới đúng mặt nạ đó, đưa vào `params.ramp.hot`. Nhờ vậy khối tự nguội từ rìa vào hay từ chân lên như ref, không phải mờ đều. Script tự dựng lại từng khung ref và in sai số: trên 0,10 là mảnh còn lẫn part khác, quay lại `vfx-parts`. Một nhát lớn thì cắt từng cánh, từng gai một, mỗi mảnh một ô và một đồng hồ.

**Cụm múi súp lơ và khói mềm thì cắt thẳng thường hỏng** (múi trắng cháy mất khe, khói lẫn nền). Dùng `scripts/clump.py`:

1. `ages`: xếp từng lần xuất hiện theo tuổi. Cùng một hàng mà nửa đỏ nửa kem là **hai cụm lệch tuổi**: quay về bước BBox và Part tách ra, chưa vẽ gì cả.
2. `lobes`: khoanh từng múi trên ref theo thứ tự sau ra trước. Mỗi múi có tông khe riêng (khe ngoài mở trước) và hướng nguội riêng. Lòng múi gần phẳng, khe mảnh.
3. `smoke`: cụm khói mép nhòe, không ô nào trùng dáng ô nào, không ô nào có hướng sẵn.

**Cùng một bức dùng nhiều chỗ thì chỉ cắt một lần.** So hai lần xuất hiện sau khi xoay về cùng trục, ở cùng tuổi. Trùng thì lấy lần ít bị che nhất.

### 4. Kiểu gì, hình gì

Đọc [references/styles.md](references/styles.md) để chọn kiểu nét, rồi [references/shapes.md](references/shapes.md) để chọn hình của ô. Từ vựng của `style`, `shape` nằm trong `assets/styles.json`.

```json
{"id": "PT21", "need": "draw", "style": "brush", "shape": "streak",
 "outline": "Gốc rộng tan vào nguồn, thon một mạch tới mút kim, bụng lệch về trái, vài gai có mấu gãy ở 2/3.",
 "stroke": "Mép trái sắc, mép phải mất dần. Trong lòng một mảng thân, một khe tối, một vệt sáng sát mép sắc.",
 "tones": [[255, "vệt sáng sát mép"], [200, "thân"], [130, "nửa bên kia"], [60, "khe và gốc"]],
 "made": "erode", "burn": "Cháy từ hai mép vào, gốc mất trước, ngọn sau cùng: gai-chay.png", "source": "warp", "alone": "Khung 38, đứng một mình; hai kim đè ngang đã bóc bằng thin.", "cell": [128, 512], "grid": [4, 2], "wrap": "clamp", "flow": "v+", "pivot": "bottom",
 "ramp": [[0, "#12355c"], [0.4, "#3f86c4"], [0.75, "#a9dcf5"], [1, "#f4feff"]],
 "shader": [["colour", "Tô theo ramp, lõi nhân 3 để bloom bắt"], ["halo", "Quầng lam hẹp 0,15 bề rộng"], ["cool", "Nguội về lam đậm từ nửa đời"]],
 "ref": {"image": 3, "box": [812, 250, 96, 140]}, "why": "Ref phóng 6 lần thấy rõ mép sắc một bên và khe tối.", "confidence": "high"}
```

| Khóa | Quy tắc |
|---|---|
| `outline`, `stroke` | `outline` tả dáng ngoài, `stroke` tả nét. Viết như dặn người vẽ chưa thấy ref. "Tia sáng đẹp" là câu trống |
| `where` | `{"dense": "chỗ dày nét, nét gì", "plain": "mảng để phẳng", "soft": "chỗ loang, nhòe"}`, đo bằng `detail.py read`. Bắt buộc `dense` và `plain` với part `hero` |
| `soft` | `{"px": bề rộng mép đo trên ref, "by": "texture" \| "blur" \| "halo" \| "layer" \| "motion"}`: thứ gì làm ra độ mềm đó. Bắt buộc khi mép rộng từ 3,5 px |
| `made` | `drawn`, `erode`, `pan`, `noise`: bảng ở mục 3. Bắt buộc khi ref là video |
| `alone` | lấy ở khung nào, lúc đó có part nào đè lên, đã bóc bằng gì. Bắt buộc khi `source` là `warp` hoặc `lift` |
| `noise` | khi `made` là `pan`, `noise`: `{"tex": "nz-ORB4.png", "mask": "ORB4-mask.png", "scale": [2, 1], "pan": [1, 0], "clock": "world" hoặc "age", "bend": 0.08, "look": "đốm béo nối bằng sợi mảnh"}`. Mỗi part nhiễu một ô riêng |
| `burn` | khi `made` là `erode`: tệp bản đồ cháy và chỗ nào mất trước |
| `whyPaint` | vì sao không lấy được từ ref. Bắt buộc khi có video mà vẫn `paint` |
| `tones` | từng bậc xám nằm ở chỗ nào của hình |
| `layers` | **bắt buộc** với khói, vỏ, tấm sàn, tinh thể, nhũ, xoáy, nước văng. Ít nhất ba mục `["tên lớp", "vẽ thế nào"]` từ sau ra trước, theo bảng lớp trong [references/shapes.md](references/shapes.md) |
| `sheet` | `[ngang, dọc]` của tờ dựng thật khi mỗi dáng là một chuỗi khung (khói, hơi). `grid` và `draft` khi đó chỉ để một khung giữa cho mỗi dáng, vì khung liền nhau của cùng một dáng dĩ nhiên giống nhau |
| `cell` | theo đúng tỉ lệ dài rộng mà bước 3D ghi. Sai tỉ lệ thì hình bị kéo giãn |
| `shader` | việc và cách làm. Quầng, nhòe, loang không bao giờ vẽ vào texture |

Ba trường hợp phải làm khác đi:

- **Nước văng, bọt** (`shape: splash`): mục "Mảng rời và nét mảnh lấy từ video" trong [references/shapes.md](references/shapes.md), rồi [references/experience/water.md](references/experience/water.md). Ghi sợi mảnh nhất theo **điểm ảnh gốc** của ref và bề rộng ô sao cho sợi đó còn ít nhất 3–4 điểm ảnh trong ô.
- **Hình luôn quay về camera**: không vẽ đuôi, chỗ cong, phối cảnh vào ô. Mục "Vẽ gì khi hình luôn quay mặt về camera" trong [references/shapes.md](references/shapes.md).
- **Vùng ref có hai họ màu ở cùng độ sáng** (tím và lam cạnh nhau): một dải màu không giữ được, tách thành hai lớp xám, mỗi lớp một `ramp`.

### 5. Texture thật cho hình chính (bắt buộc với part `hero`)

Trang tự vẽ hình phác từ `style`, `shape`, `tones`. Part nào bước Part đánh dấu `hero` thì phải có texture thật, vì chữ không chốt được nét, và bước sau dựng đúng theo ảnh này.

1. Có ref: lấy ở mục 3 bằng `scripts/warp.py`, `scripts/noisefit.py`. Không có ref, hoặc có `whyPaint`: vẽ bằng bộ cọ của `vfx-creator`, `../vfx-creator/scripts/paint.py`, cách vẽ ở [painting.md](../vfx-creator/references/painting.md).
2. Ghi đường dẫn ảnh vào `draft`, tính từ chỗ để `texture.json`. Ảnh có màu bị từ chối, đổi bằng:

   ```sh
   python scripts/texture.py grey MAU.png XAM.png    # in luôn ramp cho bước này và cho effect.json
   ```
3. Dải màu lấy từ ref. Không có ref, hoặc cần soát dải:

   ```sh
   python scripts/ramp.py mix "#0b1e4a" "#2f8fff" "#f4feff"    # không có ref: pha dải từ vài màu, không xỉn giữa; heat cho lửa
   python scripts/ramp.py check TAM/effect.json     # bậc sáng bị đảo, chỗ xỉn, nhảy sắc
   ```
4. Đặt cạnh ref rồi mới tính là xong:

   ```sh
   python scripts/texture.py compare INPUT_DIR TAM/texture.json TAM/so.png            # hoặc --part P70,P57
   ```
5. Ghi vào `score`: `{"same": "giống ở đâu", "off": "còn khác ở đâu"}`. `off` nói tới dáng, số mảng, chỗ nối hay khoảng trống thì vẽ lại từ mục 1, đừng để bước dựng gánh. **Tối thiểu hai vòng.**

### 6. Soát rồi ghi

```sh
python scripts/texture.py check  INPUT_DIR TAM/texture.json
python scripts/texture.py render INPUT_DIR TAM/texture.json
```

- `check` **chặn**: hình chính chưa có nháp hoặc chưa so, tấm quay về camera mà ô vẽ sẵn chỗ cong hay đuôi, khói lấy trong kho, texture dùng chung mà không chứng minh cùng dáng, hai ô trùng dáng trên 74%.
- `check` **chặn** khi ref là video mà part cần hình không ghi `made`, khai nhiễu mà không có ô nhiễu, khai mòn mà không có bản đồ cháy, tự vẽ mà không nói vì sao, cắt từ ref mà không nói part nào đè lên.
- `check` **chặn** khi mép trên ref rộng từ 3,5 px mà không nói ai làm ra độ mềm, hoặc khai kiểu nét cắt cứng (`cel`, `flat`, `line`) rồi để mặc. Số đo trên ref đứng trên thói quen của phong cách: cùng một video, vệt lửa mềm và cung lệch màu sắc nằm cạnh nhau.
- `check` **hỏi lại**: chỗ khai shader mà ref có mép sắc, khai vẽ mà ref không có mép, ô sai tỉ lệ, nhiều part trùng kiểu trùng hình, hai họ màu. Nhìn lại ảnh rồi sửa, hoặc giữ và nói vì sao trong `note`.

Sửa rồi chạy lại `check` tới khi không còn dòng chặn, sau đó mới `render`. Báo người dùng tải lại trang, rồi tự mở bước **Texture**: đặt ô xám cạnh vùng ref, che màu đi vẫn phải chỉ ra được cái nào thuộc cái nào. Bật màu thì phải ra đúng màu ref.

### 7. Báo lại

Bao nhiêu texture cắt từ ref (của game khác thì chỉ để học, phải vẽ lại trước khi phát hành), bao nhiêu part là nhiễu, bao nhiêu phải vẽ, bao nhiêu dùng chung hoặc lấy trong kho, bao nhiêu part chỉ cần shader; part nào khó vẽ nhất; dải màu nào đo chưa chắc.

## Bẫy hay gặp

- **Tia sét nhét vào ô hẹp dài** rồi dán lên dải 3D: mất nhánh con, mất chỗ dày mỏng, mất quầng, còn một sợi đều. Cả tia nằm trong một ô vuông hoặc gần vuông.
- **Đốm sáng nào cũng là chấm tròn mềm**: đốm của ref là cụm méo, có đuôi, có hạt chập đôi. Cắt vài đốm thật ra ở 800% mà nhìn trước khi quyết là chấm.
- **Vệt lóe ống kính vẽ thành một vạch dày đều**: đo từng khung, vệt thật mảnh 1–3 px, có vạch phụ, sáng tối theo nhịp của lõi.
- **Đổi ô mà giữ bản đồ cháy cũ**: bản đồ cháy của lưới khác cắt hình bằng một đường thẳng. Đổi `main` thì đổi luôn `erode`. Cổng `creator` bắt lỗi này.
- **Cắt theo độ sáng thì dính thân nhân vật** đang bị lửa hắt sáng: ô ra hình đầu và vai người. Khoanh mảng bằng tay ở khung đó.
- **Chân gai bị cắt ngang**: ô có cạnh thẳng tắp, chụm lại quanh tâm là lộ. Chân hình phải mờ dần. Cổng `creator` đo cạnh này.
- **Lấy khung kề làm nền** khi khung kề đang có chớp: lõi kem thành nền và bị khoét. `cool.py` lấy phần tối nhất của các ảnh quanh đó.
- **Chỉnh màu vòng kín mà không chặn 0–255**: số tràn khi đổi sang mã hex, lửa thành xanh lam.

- Texture chỉ có phần góc ref thấy. Sàn và vật đặc cần tờ đủ 360°: chỗ ref không thấy phải được lấp, theo bảng ở [angles.md](../vfx-creator/references/angles.md#ref-chỉ-có-một-góc-dựng-đủ-360-ngay-từ-đầu).
- **Vẽ theo lời tả rồi tin là giống ref.** Bản dựng sai hình gần như luôn bắt đầu ở đây. Cắt từ ref trước, tả sau.
- **Hai part dính trong một ô**: hình có hai màu ở cùng độ sáng, có nét cắt ngang, có mép thẳng vô lý. Quay lại tìm khung khác hoặc bóc lớp trên.
- **Nhiễu giả**: than đè trên thân mũi tên làm mỗi khung một khác, máy báo nhiễu. Lấy trung vị nhiều khung khi đi theo thân (`at` nhiều khung cộng `move`) thì than biến mất, còn lại một vệt mềm trơn.
- **Quầng dính vào ô**: phần mờ quanh nét là việc của shader, cắt ở mép nét bằng `key`.
- Mọi texture cùng một kiểu là dấu hiệu chưa nhìn kỹ: chọn kiểu theo **từng part**, không theo cả effect.
- Một ô là một hình trọn từ gốc tới ngọn. Không vẽ nửa hình rồi trông vào shader kéo ra.
- Cùng chất chưa phải cùng hình: năm luồng khói là năm đường bao.
- Texture nhìn phẳng thường do thiếu mảng lớn và khe tối, không phải do thiếu chi tiết nhỏ.

## Script

Chạy script kèm `INPUT_DIR`: chữ nó in ra và ảnh nó xuất tự vào hồ sơ của bước này trên trang ([cách giữ](../vfx-pipeline-visualization/SKILL.md#hồ-sơ-của-từng-bước)). Lệnh nào xuất được ảnh thì cứ xuất, để người dùng thấy đúng thứ bạn đã nhìn.

| Script | Việc |
|---|---|
| `scripts/texture.py` | `init`, `plan`, `look`, `check`, `compare`, `render`, `grey`: bản phân tích và bước Texture |
| `scripts/warp.py` | `grid`, `mask`, `make`, `match`: cắt đúng một part ra khỏi khung ref bằng mask, bóc lớp đè lên, nắn thẳng, đổi xám, đo bản đồ cháy |
| `scripts/cool.py` | `cut`: cắt một mảnh, tông xám là thứ tự nguội, kèm bảng màu tuổi × tông và sai số dựng lại từng khung. `test`: tự kiểm |
| `scripts/clump.py` | `ages`: bảng từng lần xuất hiện × tuổi, lộ hai cụm lệch tuổi. `lobes`: vẽ cụm múi theo đường khoanh trên ref. `smoke`: cụm khói mép nhòe. `test` tự kiểm |
| `scripts/noisefit.py` | `read`: part là hình vẽ, hình mòn, vân trôi hay nhiễu. `fit`: tìm ô nhiễu, mask, cỡ, tốc độ, kiểu uốn dựng lại được part đó |
| `scripts/straighten.py` | `read`: căn nhiều lần xuất hiện của một hình vào nhau, duỗi, lấy trung vị; nói một hình bị bẻ hay nhiều hình. `test` tự kiểm |
| `scripts/ramp.py` | `mix`, `heat`, `check`, `sheet`: pha và soát dải màu |

`grey.py` là module, không phải lệnh. Lệnh nào cũng có `--help`.
