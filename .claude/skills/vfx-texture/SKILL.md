---
name: vfx-texture
description: Quyết định mỗi part của một VFX có cần texture không, cần thì kiểu nét gì (nét tay stylized, mảng cứng 2–3 tông, nét sắc lõi sáng, mềm nhiều tầng xám, hoa văn, nhiễu, mask), hình của ô, bậc xám, lưới, tỉ lệ, chiều chảy, và việc nào để shader lo (tô màu, quầng, nhòe, loang). Texture luôn thuần xám cộng alpha để đổi màu bằng dải màu. Dùng khi hỏi chỗ nào cần texture, style texture là gì, nên vẽ hình gì, chỗ nào chỉ cần shader; khi texture nhìn phẳng, bị kéo giãn, hoặc cần đổi texture màu sang trắng đen; hoặc là bước của quy trình VFX sau vfx-3d, trước vfx-animation. Texture tự đổi hình theo thời gian là việc của vfx-animation, vẽ bản cuối và dựng effect là vfx-creator.
compatibility: Python 3.10+ với Pillow và numpy. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX Texture

Trả lời ba câu cho mỗi part: **có cần texture không**, cần thì **vẽ kiểu gì và hình gì**, và **phần nào để shader làm?**

| | |
|---|---|
| Đọc | bước BBox, Part, 3D của `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Thiếu bước Part thì chạy `vfx-parts` trước; thiếu bước 3D thì vẫn làm được nhưng tỉ lệ ô chỉ là đoán |
| Ghi | bước Texture của chính trang đó. Không tạo HTML nào khác |
| Tệp làm việc | `TAM/texture.json` và ảnh nháp, trong thư mục tạm, ngoài `.output` |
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

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. Không có cái nào cùng chất thì dùng kiến thức và cách làm, đừng mượn số của chất khác. Bọt, nước văng: [references/experience/water.md](references/experience/water.md).

## Quy trình

Chép danh sách này ra và đánh dấu dần:

- [ ] 1. Có nháp, đã nhìn tờ soi của từng part
- [ ] 2. Mỗi part có `need`, part dùng chung có nguồn và bằng chứng
- [ ] 3. Mỗi part cần vẽ có kiểu, hình, bậc xám, tỉ lệ, việc của shader
- [ ] 4. Part `hero` đã vẽ thử, so cạnh ref ít nhất hai vòng, ghi `score`
- [ ] 5. `check` không còn dòng chặn, đã ghi vào trang và nhìn lại
- [ ] 6. Đã báo lại

### 1. Nháp và tờ soi

```sh
python scripts/texture.py init INPUT_DIR TAM/texture.json       # nháp mới
python scripts/texture.py plan INPUT_DIR TAM/texture.json       # sửa tiếp bản đang có trong trang
python scripts/texture.py look INPUT_DIR TAM/soi.png            # hoặc --part PT03,PT07
```

`init` đo mép, bậc xám, dải màu của từng part. `look` xếp mỗi part một hàng bốn ô: ref phóng to, bỏ màu, ba bậc xám, mép. **Nhìn tờ soi trước khi quyết**: ô "ba bậc" cho thấy mảng nào lớn nhất, ô "mép" cho thấy đó là nét vẽ hay chỉ là loang. Vùng `ref` tự chọn mà dính vật khác đè lên thì sửa `ref` rồi chạy lại `look`.

### 2. Có cần texture không

Đọc [references/need.md](references/need.md) và trả lời ba câu hỏi trong đó. Kết quả là `need`:

| `need` | Khi nào |
|---|---|
| `draw` | mắt đọc được hình của nó |
| `stock` | mù nền, nhiễu lót, không ai nhớ hình. Luồng khói, ô băng, tấm sàn không bao giờ thuộc loại này |
| `shared` | cùng họ nét **và cùng đường bao** với part khác. Ghi `share`, `outline` của chính nó và `same`: giống ở chỗ nào trên ref. Hoặc bước Part ghi `reuse`: cùng một hình nhưng xoay, lật, cắt, đổi cỡ, đổi màu |
| `shader` | loang trơn, quầng, viền theo góc nhìn |
| `none` | vật rắn, màu và đèn lấy từ material |

**Một hình dùng nhiều nơi.** Bước Part có bảng `reuse` ([cách nhận ra](../vfx-parts/references/reuse.md)). `init` đọc bảng đó và đặt sẵn `shared`. Khi soi ở 300% mà thấy thêm một cặp cùng dấu lạ (cùng khía, cùng lỗ, cùng móc) thì quay lại bước Part ghi thêm, đừng chỉ ghi ở đây.

- **Vẽ ở nguồn**: chọn chỗ hình rõ nhất, to nhất, ít bị che nhất làm nguồn. Vẽ một ô cho thật đủ, mọi nơi dùng lại cùng được hưởng.
- **Ô phải chịu được mọi chỗ dùng**: có chỗ lật, xoay thì trong ô không vẽ sẵn hướng sáng, bóng đổ hay chỗ cong theo cảnh. Có chỗ phóng to gấp đôi thì vẽ theo cỡ của chỗ to nhất. Có chỗ chỉ thấy một nửa thì vẫn vẽ trọn, phần cắt để `mask`.
- **Chỗ khác nhau để shader lo**: màu bằng dải màu, dày mỏng bằng ngưỡng khoảng cách tới mép, cụt đầu bằng mask, giờ bằng curve.
- Từ ba bản trong một tầm mắt mà phải khác nhau thì vẽ 2–4 ô cùng họ trong một lưới, mỗi bản giữ một ô. Ref lộ rõ một hình đóng dấu nhiều lần thì vẫn một ô, đổi góc và lật.
- Vân, nhiễu, mask thì nên dùng chung ngay từ đầu: trong 367 effect của thư viện, một mask có mặt ở 285, một ô nhiễu ở 165.

### 3. Kiểu gì, hình gì

Đọc [references/styles.md](references/styles.md) để chọn kiểu nét, rồi [references/shapes.md](references/shapes.md) để chọn hình của ô. Từ vựng của `style`, `shape` nằm trong `assets/styles.json`.

```json
{"id": "PT21", "need": "draw", "style": "brush", "shape": "streak",
 "outline": "Gốc rộng tan vào nguồn, thon một mạch tới mút kim, bụng lệch về trái, vài gai có mấu gãy ở 2/3.",
 "stroke": "Mép trái sắc, mép phải mất dần. Trong lòng một mảng thân, một khe tối, một vệt sáng sát mép sắc.",
 "tones": [[255, "vệt sáng sát mép"], [200, "thân"], [130, "nửa bên kia"], [60, "khe và gốc"]],
 "source": "paint", "cell": [128, 512], "grid": [4, 2], "wrap": "clamp", "flow": "v+", "pivot": "bottom",
 "ramp": [[0, "#12355c"], [0.4, "#3f86c4"], [0.75, "#a9dcf5"], [1, "#f4feff"]],
 "shader": [["colour", "Tô theo ramp, lõi nhân 3 để bloom bắt"], ["halo", "Quầng lam hẹp 0,15 bề rộng"], ["cool", "Nguội về lam đậm từ nửa đời"]],
 "ref": {"image": 3, "box": [812, 250, 96, 140]}, "why": "Ref phóng 6 lần thấy rõ mép sắc một bên và khe tối.", "confidence": "high"}
```

| Khóa | Quy tắc |
|---|---|
| `outline`, `stroke` | `outline` tả dáng ngoài, `stroke` tả nét. Viết như dặn người vẽ chưa thấy ref. "Tia sáng đẹp" là câu trống |
| `soft` | `{"px": bề rộng mép đo trên ref, "by": "texture" \| "blur" \| "halo" \| "layer" \| "motion"}`: thứ gì làm ra độ mềm đó. Bắt buộc khi mép rộng từ 3,5 px |
| `tones` | từng bậc xám nằm ở chỗ nào của hình |
| `layers` | **bắt buộc** với khói, vỏ, tấm sàn, tinh thể, nhũ, xoáy, nước văng. Ít nhất ba mục `["tên lớp", "vẽ thế nào"]` từ sau ra trước, theo bảng lớp trong [references/shapes.md](references/shapes.md) |
| `sheet` | `[ngang, dọc]` của tờ dựng thật khi mỗi dáng là một chuỗi khung (khói, hơi). `grid` và `draft` khi đó chỉ để một khung giữa cho mỗi dáng, vì khung liền nhau của cùng một dáng dĩ nhiên giống nhau |
| `cell` | theo đúng tỉ lệ dài rộng mà bước 3D ghi. Sai tỉ lệ thì hình bị kéo giãn |
| `shader` | việc và cách làm. Quầng, nhòe, loang không bao giờ vẽ vào texture |

Ba trường hợp phải làm khác đi:

- **Nước văng, bọt** (`shape: splash`): mục "Mảng rời và nét mảnh lấy từ video" trong [references/shapes.md](references/shapes.md), rồi [references/experience/water.md](references/experience/water.md). Ghi sợi mảnh nhất theo **điểm ảnh gốc** của ref và bề rộng ô sao cho sợi đó còn ít nhất 3–4 điểm ảnh trong ô.
- **Hình luôn quay về camera**: không vẽ đuôi, chỗ cong, phối cảnh vào ô. Mục "Vẽ gì khi hình luôn quay mặt về camera" trong [references/shapes.md](references/shapes.md).
- **Vùng ref có hai họ màu ở cùng độ sáng** (tím và lam cạnh nhau): một dải màu không giữ được, tách thành hai lớp xám, mỗi lớp một `ramp`.

### 4. Vẽ thử hình chính (bắt buộc với part `hero`)

Trang tự vẽ hình phác từ `style`, `shape`, `tones`. Part nào bước Part đánh dấu `hero` thì phải vẽ thử thật, vì chữ không chốt được nét, và bước sau dựng đúng theo ảnh nháp.

1. Vẽ bằng bộ cọ của `vfx-creator`: `../vfx-creator/scripts/paint.py`, cách vẽ ở [painting.md](../vfx-creator/references/painting.md) của skill đó.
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

### 5. Soát rồi ghi

```sh
python scripts/texture.py check  INPUT_DIR TAM/texture.json
python scripts/texture.py render INPUT_DIR TAM/texture.json
```

- `check` **chặn**: hình chính chưa có nháp hoặc chưa so, tấm quay về camera mà ô vẽ sẵn chỗ cong hay đuôi, khói lấy trong kho, texture dùng chung mà không chứng minh cùng dáng, hai ô trùng dáng trên 74%.
- `check` **chặn** khi mép trên ref rộng từ 3,5 px mà không nói ai làm ra độ mềm, hoặc khai kiểu nét cắt cứng (`cel`, `flat`, `line`) rồi để mặc. Số đo trên ref đứng trên thói quen của phong cách: cùng một video, vệt lửa mềm và cung lệch màu sắc nằm cạnh nhau.
- `check` **hỏi lại**: chỗ khai shader mà ref có mép sắc, khai vẽ mà ref không có mép, ô sai tỉ lệ, nhiều part trùng kiểu trùng hình, hai họ màu. Nhìn lại ảnh rồi sửa, hoặc giữ và nói vì sao trong `note`.

Sửa rồi chạy lại `check` tới khi không còn dòng chặn, sau đó mới `render`. Báo người dùng tải lại trang, rồi tự mở bước **Texture**: đặt ô xám cạnh vùng ref, che màu đi vẫn phải chỉ ra được cái nào thuộc cái nào. Bật màu thì phải ra đúng màu ref.

### 6. Báo lại

Bao nhiêu texture phải vẽ, bao nhiêu dùng chung hoặc lấy trong kho, bao nhiêu part chỉ cần shader; part nào khó vẽ nhất; dải màu nào đo chưa chắc.

## Bẫy hay gặp

- Texture chỉ có phần góc ref thấy. Sàn và vật đặc cần tờ đủ 360°: chỗ ref không thấy phải được lấp, theo bảng ở [angles.md](../vfx-creator/references/angles.md#ref-chỉ-có-một-góc-dựng-đủ-360-ngay-từ-đầu).
- Mọi texture cùng một kiểu là dấu hiệu chưa nhìn kỹ: chọn kiểu theo **từng part**, không theo cả effect.
- Một ô là một hình trọn từ gốc tới ngọn. Không vẽ nửa hình rồi trông vào shader kéo ra.
- Cùng chất chưa phải cùng hình: năm luồng khói là năm đường bao.
- Texture nhìn phẳng thường do thiếu mảng lớn và khe tối, không phải do thiếu chi tiết nhỏ.

## Script

| Script | Việc |
|---|---|
| `scripts/texture.py` | `init`, `plan`, `look`, `check`, `compare`, `render`, `grey`: bản phân tích và bước Texture |
| `scripts/ramp.py` | `mix`, `heat`, `check`, `sheet`: pha và soát dải màu |

`grey.py` là module, không phải lệnh. Lệnh nào cũng có `--help`.
