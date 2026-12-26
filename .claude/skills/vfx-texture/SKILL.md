---
name: vfx-texture
description: Phân tích từng part của một VFX có cần texture không, cần thì kiểu gì (nét tay stylized, mảng cứng 2–3 tông, bóng một tông, nét sắc lõi sáng, mềm nhiều tầng xám, hoa văn, nhiễu ghép liền, mask), hình của ô là gì, mấy bậc xám, lưới, tỉ lệ, chiều chảy, và việc nào để shader lo (tô màu, quầng, nhòe, loang, viền dày). Texture luôn thuần xám, trắng đen cộng alpha, để đổi màu bằng dải màu trong shader. Dùng khi hỏi chỗ nào cần texture, style texture là gì, nên vẽ hình gì, chỗ nào chỉ cần shader, texture nhìn phẳng hoặc bị kéo giãn, đổi texture màu sang trắng đen; hoặc là bước của quy trình VFX nằm sau vfx-3d và trước vfx-animation. Kết quả ghi vào bước Texture của trang HTML chung.
---

# VFX Texture

Mỗi part trả lời ba câu: **có cần texture không**, cần thì **vẽ kiểu gì và hình gì**, và **phần nào để shader làm**.

**Texture thuần xám.** Độ xám (R) là vị trí trên dải màu, alpha là chỗ có hình. Không có màu nào nằm trong texture: màu đo từ ref ghi vào `ramp`, shader tô lại lúc chạy. Nhờ vậy một hình đổi được sang lửa, băng, độc mà không vẽ lại, và màu nguội dần theo tuổi được. 92% texture trong thư viện là xám.

Mọi skill VFX dùng chung một trang `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Skill này đọc bước BBox, Part, 3D và ghi bước Texture. Không tạo HTML nào khác. Thiếu bước Part thì chạy `vfx-parts` trước; thiếu bước 3D thì vẫn làm được nhưng tỉ lệ ô chỉ là đoán.

## 1. Nháp và tờ soi

```sh
python scripts/texture.py init INPUT_DIR TAM/texture.json
python scripts/texture.py look INPUT_DIR TAM/soi.png            # hoặc --part PT03,PT07
python scripts/texture.py plan INPUT_DIR TAM/texture.json       # sửa tiếp bản đang có trong trang
```

`init` đo mép, bậc xám, dải màu của từng part. `look` xếp mỗi part một hàng bốn ô: ref phóng to, bỏ màu, ba bậc xám, mép. Nhìn tờ soi trước khi quyết: ô "ba bậc" cho thấy mảng nào lớn nhất, ô "mép" cho thấy đó là nét vẽ hay chỉ là loang. Vùng `ref` tự chọn mà dính vật khác đè lên thì sửa `ref` rồi chạy lại `look`.

## 2. Có cần texture không

Theo [references/need.md](references/need.md). Kết quả là `need`:

| `need` | Khi nào |
|---|---|
| `draw` | mắt đọc được hình của nó |
| `stock` | mù nền, nhiễu lót, không ai nhớ hình. Luồng khói, ô băng, tấm sàn không bao giờ thuộc loại này |
| `shared` | cùng họ nét **và cùng đường bao** với part khác. Ghi `share`, `outline` của chính nó và `same`: giống ở chỗ nào trên ref |
| `shader` | loang trơn, quầng, viền theo góc nhìn |
| `none` | vật rắn, màu và đèn lấy từ material |

## 3. Kiểu gì, hình gì

Kiểu nét theo [references/styles.md](references/styles.md), hình của ô theo [references/shapes.md](references/shapes.md). Từ vựng nằm trong `assets/styles.json`.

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

- `outline` tả dáng ngoài, `stroke` tả nét. Viết như dặn người vẽ chưa thấy ref. "Tia sáng đẹp" là câu trống.
- `tones`: từng bậc xám nằm ở chỗ nào của hình.
- `layers`: bắt buộc với khói, vỏ, tấm sàn, tinh thể, nhũ, xoáy. Ít nhất ba mục `["tên lớp", "vẽ thế nào"]` từ sau ra trước, theo bảng lớp trong [references/shapes.md](references/shapes.md).
- `sheet`: `[ngang, dọc]` của tờ dựng thật khi mỗi dáng là một chuỗi khung (khói, hơi). `grid` và `draft` khi đó chỉ để một khung giữa cho mỗi dáng, vì khung liền nhau của cùng một dáng dĩ nhiên giống nhau.
- `cell` theo đúng tỉ lệ dài rộng mà bước 3D ghi. Sai tỉ lệ thì hình bị kéo giãn.
- `shader`: việc và cách làm. Quầng, nhòe, loang không bao giờ vẽ vào texture.
- Vùng ref có hai họ màu ở cùng độ sáng (tím và lam cạnh nhau) thì một dải màu không giữ được: tách thành hai lớp xám, mỗi lớp một `ramp`.

## 4. Vẽ thử hình chính (bắt buộc với part `hero`)

Trang tự vẽ hình phác từ `style`, `shape`, `tones`. Part nào bước Part đánh dấu `hero` thì phải vẽ thử thật, vì chữ không chốt được nét, và bước sau dựng đúng theo ảnh nháp. Bộ cọ nằm ở `vfx-creator` (`scripts/paint.py`, cách vẽ ở `references/painting.md` của skill đó). Ghi đường dẫn ảnh vào `draft`, tính từ chỗ để `texture.json`. Ảnh có màu bị từ chối, đổi bằng:

```sh
python scripts/texture.py grey MAU.png XAM.png    # in luôn ramp cho bước này và cho effect.json
```

Đặt cạnh ref rồi mới tính là xong:

```sh
python scripts/texture.py compare INPUT_DIR TAM/texture.json TAM/so.png            # hoặc --part P70,P57
```

Ghi vào `score`: `{"same": "giống ở đâu", "off": "còn khác ở đâu"}`. `off` nói tới dáng, số mảng, chỗ nối hay khoảng trống thì vẽ lại, đừng để bước dựng gánh. Tối thiểu hai vòng.

## 5. Soát rồi ghi

```sh
python scripts/texture.py check  INPUT_DIR TAM/texture.json
python scripts/texture.py render INPUT_DIR TAM/texture.json
```

`check` chặn hình chính chưa có nháp hoặc chưa so, khói lấy trong kho, texture dùng chung mà không chứng minh cùng dáng, hai ô trùng dáng trên 74%. Nó hỏi lại chỗ khai shader mà ref có mép sắc, khai vẽ mà ref không có mép, ô sai tỉ lệ, nhiều part trùng kiểu trùng hình, hai họ màu. Nhìn lại ảnh rồi sửa, hoặc giữ và nói vì sao trong `note`.

Báo người dùng tải lại trang, rồi tự mở bước **Texture**: đặt ô xám cạnh vùng ref, che màu đi vẫn phải chỉ ra được cái nào thuộc cái nào. Bật màu thì phải ra đúng màu ref.

## 6. Báo lại

Bao nhiêu texture phải vẽ, bao nhiêu dùng chung hoặc lấy trong kho, bao nhiêu part chỉ cần shader; part nào khó vẽ nhất; dải màu nào đo chưa chắc. Bước kế là `vfx-animation`.
