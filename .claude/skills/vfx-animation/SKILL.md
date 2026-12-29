---
name: vfx-animation
description: Phân tích hình trên từng hạt của một VFX tự đổi thế nào từ lúc sinh tới lúc tan (dời, uốn, trôi, thủng, đứt, mờ) và chọn kỹ thuật shader cho từng part, ưu tiên nhiễu và thời gian, ví dụ cuộn UV, quét, dissolve, méo, vân trượt trong mask, nhiều tầng lệch tốc, đổi màu theo tuổi, hoặc để texture đứng yên; flipbook, morph chỉ khi thật cần. Dùng khi hỏi shape motion của particle, bọt nước, khói đổi hình ra sao qua từng khung, shader animation, dissolve, distortion, noise nào, tốc độ pan; khi lọn xoáy thiếu chiều sâu, effect nhìn đứng hình hoặc như tấm dán trôi; hoặc là bước của quy trình VFX sau vfx-texture, trước vfx-creator. Chỉ phân tích, có mẫu chạy thử. Đường bay của hạt là việc của vfx-motion, dựng effect là vfx-creator.
compatibility: Python 3.10+; life.py cần thêm Pillow, numpy, scipy. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX Animation

Trả lời một câu cho mỗi part: **hình trên hạt thay đổi thế nào, và shader làm việc đó bằng gì?** Hạt **đi đâu** do `vfx-motion` lo.

| | |
|---|---|
| Đọc | bước Motion, Part, 3D, Màn hình, Texture của `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Nên có đủ bước 3D và Texture trước, vì dạng hình quyết định một nửa câu trả lời |
| Ghi | bước Animation của chính trang đó. Không tạo HTML nào khác |
| Tệp làm việc | `TAM/anim.json`, trong thư mục tạm, ngoài `.output` |
| Cổng | `python ../vfx-pipeline-visualization/scripts/gate.py animation INPUT_DIR --save`. Bước sau chỉ ghi được khi cổng này QUA ([gates.md](../vfx-pipeline-visualization/references/gates.md)) |
| Bước kế | `vfx-creator` |

Đường dẫn script tính từ thư mục skill này.

- **Khung có hiệu ứng màn hình không kể đời của hạt.** Sóng méo, tách màu, nhòe làm mọi thứ cùng méo một lúc. Ảnh nào phải tránh, ảnh nào phải gỡ thì bước Màn hình đã ghi: `python ../vfx-parts/scripts/clean.py list INPUT_DIR`. Hình méo ở đúng khung đó mà khung sau lành lại thì là màn hình, không phải `warp` của hạt.
- Một hạt thường là cả một mảng bọt, một lọn khói: phải đọc được mảng đó sinh, uốn, thủng, đứt, mất ra sao rồi mới chọn kỹ thuật.
- **Một hình vẽ, một luật đổi.** Biến đổi thấy trên ref gần như luôn tái tạo được bằng nhiễu, thời gian, và nhiều hạt lệch giờ. Vẽ từng khung là bậc cuối của [thang kỹ thuật](references/choose-technique.md#thang-kỹ-thuật-thử-từ-trên-xuống), kể cả khi có video ref.
- **Đứng yên cũng là một câu trả lời.** Gần một nửa số lớp trong thư viện để texture nguyên, chỉ đổi cỡ và độ đặc. Lớp nào cũng cuộn thì cả effect sôi như nhau, mắt không có chỗ nghỉ.

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm, hoặc đếm trên thư viện của một game. Trong file chung thì ghi *(KN: nguồn)* | điểm xuất phát khi effect đang làm **cùng chất, cùng loại**; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. **Effect đã dựng sẵn trong dự án là bản cũ, có thể sai:** phân tích từ chính ảnh ref của effect đang làm, không chép part, dạng, lực hay số từ trang của effect khác, không lấy nó làm bằng chứng. Không có cái nào cùng chất thì dùng kiến thức và cách làm, đừng mượn số của chất khác. Bọt, nước văng: [references/experience/water.md](references/experience/water.md).

## Quy trình

Chép danh sách này ra và đánh dấu dần:

- [ ] 1. Có nháp, mới hoặc lấy lại từ trang
- [ ] 2. Đã đọc đời từng mảnh và ghi `evolve` (ref là chuỗi ảnh, hoặc part họ `spray`)
- [ ] 3. Đã chọn một hai chỗ đáng chạy, mỗi part có kỹ thuật hoặc `none`
- [ ] 4. `check` không còn dòng chặn, đã ghi vào trang
- [ ] 5. Đã nhìn tường mẫu, dừng từng nhịp
- [ ] 6. Đã báo lại

### 1. Nháp

```sh
python scripts/anim.py init INPUT_DIR TAM/anim.json
python scripts/anim.py plan INPUT_DIR TAM/anim.json    # sửa tiếp bản đang có trong trang
```

`init` in khoảng thời gian thấy được, đời một hạt và số hạt của từng part, rồi gợi ý kỹ thuật theo dạng 3D và kiểu texture.

### 2. Đọc đời của một mảnh trên ref

**Bắt buộc** khi ref là chuỗi ảnh liền nhau và part là thứ xé, cuộn, tan được: nước văng, bọt, khói, lửa, mảnh vỡ. Đọc [references/read-life.md](references/read-life.md): cách đo bằng `scripts/life.py`, bảng đọc số, và cách viết `evolve`.

Tóm tắt thứ tự: `life.py scale` → `life.py read` cho từng part → mở băng hình ra **nhìn trước, đọc số sau** → viết `evolve` với `unit`, `texture`, `stages`, `build`. Mảng trong hoặc lẫn màu nền thì đọc bằng mắt với `--eye`.

Ref chỉ có ảnh tĩnh thì không đo bằng `life.py`; part họ `spray` vẫn phải viết `evolve`, nhìn bằng mắt. Ảnh tĩnh không cho thấy UV chạy thế nào: so **cùng một part ở hai ảnh liền nhau**, dáng đổi hẳn, vỡ dần, hay chỉ dời chỗ. Chỗ nào là suy ra thì `confidence` là `medium` hoặc `low`.

### 3. Chọn kỹ thuật

1. Đọc [references/choose-technique.md](references/choose-technique.md). Xem mục **Chỗ nào chạy texture thì đẹp** trước để chọn đúng một hai chỗ đáng chạy, rồi trả lời **bốn câu hỏi** cho từng part.
2. Part là thân xoáy hay thân beam, dải chảy, cung chém, khói: đọc đúng mục của nó trong [references/matters.md](references/matters.md). Bọt, nước văng: [references/experience/water.md](references/experience/water.md).
3. Điền tốc độ, curve, nhiễu theo [references/numbers.md](references/numbers.md).

Mười lăm kỹ thuật nằm trong `assets/techniques.json`, mỗi cái ghi nó cần gì ở texture và đặt bằng thông số nào.

```json
{"id": "PT14", "life": 0.5, "loop": false, "family": "erosion", "noise": "vein", "noiseScale": 2,
 "tech": [
   {"id": "sweep", "slot": "main", "dir": "v+", "from": -0.7, "to": 0.7, "curve": [[0, 0], [0.4, 0.85], [1, 1]], "how": "Vành sáng chạy từ tâm ra mép, nhanh rồi chậm lại"},
   {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [0.45, 1], [1, 0]], "how": "Từ nửa đời trở đi vỡ ra theo vân, mép trong thủng trước"}],
 "body": "Mesh nở từ 40% tới 100% trong 0,15 s rồi gần như đứng, độ đặc giữ tới 60% đời",
 "why": "Sóng sàn trong ref ảnh 3 liền mạch, ảnh 4 chỉ còn từng mảng.", "confidence": "high"}
```

**Mọi part:**

- `how`: nhìn vào thấy gì. Không viết tên thông số.
- `body`: phần chuyển động của hạt đi kèm (cỡ, xoay, độ đặc). Kỹ thuật shader luôn đi cùng nó.
- `curve` là `[tuổi 0–1, giá trị]`.
- Mỗi part tối đa ba kỹ thuật, bỏ bớt tới khi tắt cái nào cũng thấy thiếu.

**Theo trường hợp:**

| Trường hợp | Ghi thêm |
|---|---|
| Thân ôm kín (xoáy, ống, vòm) sống trên 1,2 s | `strata`: chia tầng, `"layers": [{"name": "Nền chàm", "speed": 0.55, "climb": 0.2, "lift": 0, "cover": 1, "look": "mảng to, tối, đặc"}, …]` từ trong ra ngoài. `speed` lấy theo `layers` của gió ở bước 3D. Đây là lọn **trong** thân; dải gió bay ngoài thân là hạt, không ghi vào đây |
| Part vẽ theo khung: `flipbook`, `vectors`, `morph` | `whyFrames`, **bắt buộc**: đã thử nhiễu, thời gian, nhiều hạt lệch giờ ra sao, còn thiếu gì |
| Khói, bụi, hơi nước dùng `flow` | thêm `"swirl": true` khi cả viền cũng phải cuộn; bỏ trống khi dáng ngoài đứng yên |
| Dải mà lòng phải chảy trong khi dáng đứng đúng chỗ | `masked`, `"layers": [{"name": "Sợi lớn", "speed": 4.2, "look": "dài, mềm, tông giữa"}, …]`, `speed` là mét mỗi giây dọc đường |
| Đuôi rút dần | `drain`, cần `curve` từ 1 về 0 và `dir` |
| Khói, hơi, xoáy | `stages`, **bắt buộc**: ít nhất ba mốc `[tuổi, đường bao lúc đó]`. Bốn mốc cùng một dáng nghĩa là hình đứng yên trôi đi |
| Đám hạt từ 6 bản trở lên (`place: particles`) và mọi khói, hơi, xoáy | `vary`, **bắt buộc**. `life` (giây), `speed`, `size` (hệ số), mỗi cái `[nhỏ nhất, lớn nhất]`; khói thêm `shape`: bản nào lấy dáng nào, lật, cuộn chiều nào, vào ở khung nào. Part mà bước Texture ghi `made: noise` là một thân, không cần `vary`, trừ khi có từ 6 bản |
| Đám hạt đổi hình khi ref là chuỗi ảnh, và mọi họ `spray` | `evolve`, **bắt buộc**: đời của một mảnh, bước 2 |
| Part dùng lại của part khác (`reuse` ở bước Part) | giữ nguyên kỹ thuật, nhiễu và curve của nguồn, đổi giờ sinh, chỗ bắt đầu của nhiễu và tốc độ một chút. Hai bản tan cùng lúc cùng chỗ thì lộ ngay là một |
| `wipe` không theo một chiều | `order`: `centre` là lan từ tâm ra (băng, vết loang), `steps` là từng khúc mọc xong mới tới khúc kế |
| `ramp` có `curve` | giá trị là độ trắng: 1 là trắng nóng, 0 là đúng dải màu của part; không có `curve` thì nguội về xám |

### 4. Soát rồi ghi

```sh
python scripts/anim.py check  INPUT_DIR TAM/anim.json
python scripts/anim.py render INPUT_DIR TAM/anim.json
```

`check` **chặn**:

- thân xoáy, ống, vòm quay cả tấm một tốc độ; các tầng gần bằng tốc độ nhau hoặc chạy ngược chiều; trượt tầng trên tấm quay về camera;
- luồng khói mà viền đứng yên (không `flow` có `swirl`, không `warp`, không `dissolve`); đám đông có đời, tốc độ, cỡ gần bằng nhau;
- part vẽ theo khung (`flipbook`, `vectors`, `morph`) mà thiếu `whyFrames`, hoặc quá 16 ô một dáng;
- biên độ nhỏ tới mức mắt không thấy;
- với `evolve`: mốc chỉ tả dáng mà không nói cái gì đổi, cả đời không nói chỗ nào trôi hay chỗ nào mất trước, số đo hỏng, và chọn hình mới mỗi khung trong khi ref vẫn là hình cũ.

`check` **hỏi lại**: quá một phần năm số part vẽ theo khung, hai lớp khói cạnh nhau động y hệt nhau, chỗ cuộn mà ô để Clamp, cuộn quá nhanh, quét UV trên sprite, sheet không khớp lưới, sét không nháy dáng, mesh đứng hình, curve quá chậm nên mắt không thấy.

Sửa, hoặc giữ và nói vì sao trong `note`. Chạy lại `check` tới khi không còn dòng chặn rồi mới `render`.

### 5. Nhìn mẫu chạy

Báo người dùng tải lại trang, rồi tự mở bước **Animation**: tường mẫu chạy cả effect cùng lúc, bấm một part để xem mẫu lớn, curve và ghi chú. Soát:

- Bấm dừng rồi nhích từng nhịp: không mẫu nào nhảy hình, trừ `flicker` và khung chạm.
- Mảng bọt, mảng khói: dừng ở giây bất kỳ, phải thấy một mảng đang uốn và mòn, không thấy hai hình mờ chồng nhau.
- Che hết trừ một luồng khói, dừng ở 1/4, 1/2, 3/4 đời: ba lần phải ra ba dáng.
- Nhìn cả tường: có chỗ động mạnh, có chỗ yên. Mọi ô cùng một nhịp là sai.
- Mẫu lặp thì không thấy chỗ nối.
- Thân nhiều tầng: nhìn theo một lọn sáng nửa giây, nó phải vượt qua ít nhất một lọn tối. Không vượt thì tốc độ còn gần nhau quá.
- Lỗ thủng và vệt nhiễu nằm dọc theo chiều nét chạy. Cắt ngang nét như mã vạch là sai chiều.

Mẫu chỉ để so kỹ thuật, không phải effect hoàn chỉnh.

### 6. Báo lại

Bao nhiêu part cần shader đổi texture, bao nhiêu đứng yên; texture nào phải vẽ thêm ô, thêm ảnh nhiễu hay ảnh thứ tự (quay lại `vfx-texture` sửa); chỗ nào suy ra từ ảnh tĩnh.

## Bẫy hay gặp

- Trộn mờ hai ô không phải là uốn: ra hai hình chồng nhau, mép nhòe rồi béo. Hình cũ còn nhận ra được thì giữ một hình, uốn bằng `warp`, mòn bằng `dissolve`.
- Thấy "đổi hẳn mỗi khung" thì hoặc hai lớp đang dính nhau (quay lại bước Part tách tiếp), hoặc một ô nhiễu đang chạy trong mask (bước Texture ghi `made: noise`). Không cái nào là `flipbook`.
- `flow`, `warp`, `dissolve` khuấy bên trong, **đường bao vẫn là một**. Khói phải có `stages`.
- Vân chạy nhanh theo lưỡi kiếm thì ra băng chuyền: nước ở lại phía sau gần như đứng.
- Đời dưới 0,3 s thì mắt không kịp thấy cuộn đều.
- Đứng lâu rồi mất ào là do độ xám của ô nhiễu dồn ở giữa, không phải lỗi của curve.

## Script

Chạy script kèm `INPUT_DIR`: chữ nó in ra và ảnh nó xuất tự vào hồ sơ của bước này trên trang ([cách giữ](../vfx-pipeline-visualization/SKILL.md#hồ-sơ-của-từng-bước)). Lệnh nào xuất được ảnh thì cứ xuất, để người dùng thấy đúng thứ bạn đã nhìn.

| Script | Việc |
|---|---|
| `scripts/anim.py` | `init`, `plan`, `check`, `render`: bản phân tích và bước Animation |
| `scripts/life.py` | `scale`, `read`, `strip`: đo đời của từng mảnh qua các khung ref |

Lệnh nào cũng có `--help`.
