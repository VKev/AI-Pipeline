---
name: vfx-post
description: Phân tích hiệu ứng màn hình và hậu kỳ (post processing) của một VFX, tức những gì xảy ra với cả khung hình chứ không với một vật trong cảnh, như tách màu đỏ lam (chromatic aberration), khung âm bản, chớp trắng, hai tông, rung và ép camera, nhòe tỏa tâm, sóng méo, nhiễu màu ở rìa, tối góc, đổi tông cảnh, bloom, khựng nhịp, chậm nhịp. Đo từng khung của ảnh ref hoặc video, chọn loại, curve theo giây, thông số, lực gây ra, soát an toàn chớp nháy, và chạy mẫu WebGL đặt cạnh ref. Dùng khi hỏi screen effect, post processing, hậu kỳ, impact frame, screen shake, hitstop, màn hình giật, nháy, méo, viền đỏ xanh; khi effect dựng xong đã đúng hình mà vẫn thiếu lực so với ref; hoặc là bước của quy trình VFX sau vfx-3d, trước vfx-texture. Chỉ phân tích, có mẫu chạy thử. Lớp sáng, vòng sóng, khói nằm trong cảnh là việc của vfx-parts, dựng effect là vfx-creator.
compatibility: Python 3.10+ với numpy, opencv-python; lệnh compare cần thêm playwright và Chrome. Các thư mục skill vfx-* phải nằm cạnh nhau.
---

# VFX Post

Trả lời hai câu: **cái gì xảy ra với cả khung hình, lúc nào, mạnh cỡ nào, vì lực nào?** và **vì thế ảnh ref nào không được tin khi lấy hình?** Thứ gì nằm trong cảnh, xoay camera thì đổi chỗ, là part của `vfx-parts`.

| | |
|---|---|
| Đọc | ảnh ref ở bước BBox, đồng hồ giây, điểm gắn, lực và part dạng `screen` ở bước 3D, trong `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Có video gốc thì đo trên video |
| Ghi | bước Màn hình của chính trang đó. Không tạo HTML nào khác |
| Tệp làm việc | `TAM/post.json`, trong thư mục tạm, ngoài `.output` |
| Bước kế | `vfx-texture` |

Đường dẫn script tính từ thư mục skill này.

- **Chạy trước `vfx-texture` và `vfx-animation`.** Sóng méo bẻ cong hình, tách màu tạo viền màu giả, nhòe làm mất mép, chớp và đổi tông làm sai dải màu. Chưa biết khung nào bị thì mọi texture nhấc ra, mọi số đo mép và mọi "hạt bị uốn" ở khung đó đều sai theo. Bước này ghi tình trạng **từng ảnh ref**, hai bước sau đọc và tự tránh.
- **Không có hiệu ứng nào cũng là một câu trả lời.** Khi đó `note` nói vì sao, và mọi loại hay dùng đều có lý do bỏ.
- **Hiệu ứng màn hình khuếch đại một lực đã có.** Hình của effect còn yếu thì sửa hình, đừng rung thêm.

## Kiến thức, cách làm, kinh nghiệm

Dòng **Loại** ở đầu mỗi tài liệu cho biết nó thuộc loại nào:

| Loại | Là gì | Dùng thế nào |
|---|---|---|
| **Kiến thức** | đúng với VFX nói chung | luôn theo |
| **Cách làm** | quy trình, kỹ thuật, công cụ dùng lại được ở nhiều effect | theo khi điều kiện "đọc khi", "dùng khi" đúng |
| **Kinh nghiệm** | rút từ một effect đã làm. Trong file chung thì ghi *(KN: nguồn)* | điểm xuất phát khi effect đang làm **cùng chất, cùng loại**; đo lại trên ref rồi mới chốt |

Kinh nghiệm trái với lời người dùng hoặc số đo trên ref thì bỏ kinh nghiệm. **Effect đã dựng sẵn trong dự án là bản cũ, có thể sai:** phân tích từ chính ảnh ref của effect đang làm, không chép part, dạng, lực hay số từ trang của effect khác, không lấy nó làm bằng chứng. Nổ năng lượng, laser khóa mục tiêu: [references/experience/energy.md](references/experience/energy.md). Đòn điện, gồng rồi bắn: [references/experience/electric.md](references/experience/electric.md).

## Quy trình

Chép danh sách này ra và đánh dấu dần:

- [ ] 1. Đã đo, có nháp
- [ ] 2. Đã mở đúng những khung có dấu hiệu ra nhìn
- [ ] 3. Mỗi hiệu ứng có loại, curve, thông số, lực, bằng chứng; mỗi loại hay dùng còn lại có lý do bỏ
- [ ] 4. `check` không còn dòng chặn, đã ghi vào trang
- [ ] 5. Đã `compare` với ref, sửa số tối thiểu một vòng
- [ ] 6. Đã xem bảng ảnh sạch, phải gỡ, phải tránh; ảnh gỡ ra nhìn thẳng lại
- [ ] 7. Đã báo lại

### 1. Đo và nháp

```sh
python scripts/measure.py INPUT_DIR TAM/m.json --video CLIP.mp4 --zero 13   # có video: đo mọi khung, --zero là khung ứng với giây 0
python scripts/post.py init INPUT_DIR TAM/post.json --measure TAM/m.json    # chỉ có ảnh ref thì bỏ --measure
python scripts/post.py plan INPUT_DIR TAM/post.json                         # sửa tiếp bản đang có trong trang
```

Có video thì **đo trên video**: khung âm bản và chớp chỉ sống một khung, bộ ảnh ref chọn lọc dễ bỏ sót. Đọc các cột và biết cái nào hay báo nhầm: [references/measure.md](references/measure.md).

### 2. Nhìn những khung có dấu hiệu

Dấu hiệu chỉ là chỗ đáng nghi. Mở khung đó cùng khung trước và sau, che giữa khung lại, nhìn bốn góc:

- Góc đổi màu, sáng lên, tối đi, vặn đi cùng lúc ở cả bốn phía: hiệu ứng màn hình.
- Chỉ một phía, hoặc dính vào một vật rồi đi theo vật đó: vật trong cảnh.
- Mờ quá không chắc: trừ đi một khung yên rồi nhân lên bốn lần. Nhiễu rìa, tối góc thường chỉ lộ ra ở bước này.
- **Ở từng cú bắn, trúng, nổ**: ô gạch, mép tường, viền người quanh đó có cong không? `measure.py` không thấy méo cục bộ, phải chạy `python scripts/bend.py read KHUNG_DIR TAM/bend.json` ([cách đọc](references/measure.md#méo-cục-bộ)). Không đo được thì ghi `warp` vào `skip` kèm lý do nhìn bằng mắt.

### 3. Chọn và ghi

Đọc [references/choose-effect.md](references/choose-effect.md): năm câu hỏi cho từng hiệu ứng, bảng nhầm hay gặp, nhịp mẫu. Từ vựng và khoảng số nằm trong `assets/effects.json`.

```json
{"note": "Hai đợt: lúc khóa mục tiêu và lúc nổ. Giữa khung luôn sạch.",
 "effects": [
  {"id": "FX3", "kind": "invert", "name": "Khung âm bản lúc chạm",
   "curve": [[4.933, 1], [4.967, 0]], "hold": true,
   "params": {"gain": 1.35, "mono": 1, "keep": 1, "colorIn": "#ffe890", "colorOut": "#ff1478"},
   "at": "HIT", "force": "F0", "seen": [22], "clean": 23,
   "reads": "Một khung nền đen thành vàng hồng, lõi vẫn trắng", "why": "Cú chạm mạnh nhất của cả effect, chỉ một lần",
   "proof": "Khung f161 sáng 0,65, hai khung bên 0,19 và 0,22", "confidence": "high"}],
 "skip": {"shake": "Camera của ref đứng yên, nền ở rìa không dời"},
 "leave": {"PT31": "ánh hắt trên sàn, là lớp sáng trong cảnh"}}
```

| Trường | Ghi gì |
|---|---|
| `curve` | `[[giây, độ mạnh 0–1], …]`, đỉnh là 1. Mạnh nhẹ chỉnh ở `params`. Bằng 0 ở ngoài hai đầu |
| `hold` | `true` khi nhảy bậc, giữ nguyên tới mốc kế: âm bản, chớp, hai tông |
| `at` hoặc `center` | tâm tỏa: điểm gắn của Motion hoặc `[x, y, z]` mét, để xoay camera vẫn đúng chỗ; `center` là `[ngang, dọc]` 0–1 khi tâm là giữa khung |
| `force` | ID lực gây ra nó, cùng ID ở bước Motion và bước 3D |
| `seen`, `clean` | số thứ tự ảnh ref thấy rõ nó nhất, và ảnh gần nhất **chưa có** nó để chạy mẫu lên |
| `with` | ID các hiệu ứng luôn chạy cùng, để `compare` đặt chung lên mẫu |
| `parts` | part mà các bước trước gọi là lớp phủ màn hình, thật ra là hiệu ứng này |
| `reads`, `why`, `proof` | người xem thấy gì; vì sao cần; số đo hoặc điều nhìn thấy trên ref |
| `added` | `true` khi ref không có mà tự thêm cho hay hơn, nói rõ trong `why` |

**`look`, bắt buộc**: `{"soft": "...", "glow": "..."}`, hai câu về cả khung hình mà không part nào chịu trách nhiệm. `check` in số đo để trả lời:

- `soft`: mép trên ref rộng bao nhiêu px lúc mạnh nhất, do texture vẽ mềm, do nhòe chuyển động, hay do hậu kỳ. Hạt nào cũng kéo vạch song song thì là cả khung nhòe: đo góc bằng `python ../vfx-texture/scripts/detail.py smear KHUNG_DIR`, dựng bằng `smear` (`angle` đúng số in ra). Lớp có hình nhấc từ chính khung nhòe đó thì đã nhòe sẵn: chỉ đặt `smear` khi phần lớn lớp là hình sạch.
- `glow`: sương và quầng phủ mấy phần khung hình; bao nhiêu là bloom, bao nhiêu phải là lớp riêng, và part nào nhận lớp đó. Có bloom trong `effects` chưa phải câu trả lời: bloom chỉ ôm quanh chỗ rất sáng, quầng rộng và sương luôn là lớp.

### 4. Soát rồi ghi

```sh
python scripts/post.py check  INPUT_DIR TAM/post.json
python scripts/post.py render INPUT_DIR TAM/post.json
```

`check` **chặn**: `look` chưa trả lời, loại hoặc thông số không có, số ngoài khoảng, thiếu bằng chứng hay lý do, chớp che khung quá 0,25 s, quá ba lần chớp trong một giây, part dạng `screen` chưa ai nhận, loại hay dùng chưa trả lời.

`check` **hỏi lại**: bắt đầu lệch với đỉnh của lực, lên đỉnh chậm hơn lúc tắt, tách màu mạnh kéo dài, nhiễu lấn vào giữa khung, nhiều hiệu ứng cùng đỉnh, đo thấy mà không khai. Sửa, hoặc giữ và nói vì sao trong `why`.

An toàn và chi phí: [references/safety-and-cost.md](references/safety-and-cost.md).

### 5. So mẫu với ref

```sh
python scripts/post.py compare INPUT_DIR TAM/so.png --only FX1,FX3
```

Mỗi hàng ba ảnh: ảnh sạch, ảnh sạch cộng hiệu ứng, ref; kèm số đo của cả ba. Mẫu và ref không cùng nội dung nên chỉ so **rìa khung**, màu, hướng vân, độ lệch, không so phần giữa. Sửa `params` tới khi:

- che giữa khung lại thì khó phân biệt mẫu với ref;
- `lam ngoài đỏ`, `sáng ở góc`, `nhiễu màu ở rìa` của mẫu nằm trong khoảng từ 0,7 tới 1,4 lần của ref.

Rồi báo người dùng tải lại trang, mở bước **Màn hình**: ảnh ref và mẫu chạy cạnh nhau, làn thời gian của từng hiệu ứng, nút bật tắt từng cái. Kéo thanh thời gian qua từng mốc: tắt cái nào cũng phải thấy cú đánh nhẹ đi.

### 6. Ảnh nào còn tin được

`check` và `render` tự tính từ các hiệu ứng vừa khai và in ra; xem lại bất cứ lúc nào bằng:

```sh
python scripts/clean.py list INPUT_DIR                   # mỗi ảnh ref thuộc loại nào
python scripts/clean.py out  INPUT_DIR TAM/sach --at 3,8  # ghi ảnh đã gỡ để nhìn
```

| Tình trạng | Hiệu ứng | Bước sau làm gì |
|---|---|---|
| sạch | không có, hoặc chỉ rung | lấy thẳng. Rung chỉ dời cả khung, hình còn nguyên |
| gỡ | sóng méo, tách màu, ép khung, chớp mờ, đổi tông, tối góc | `clean.py` tính ngược đúng công thức của runtime; `warp.py` của `vfx-texture` tự gỡ trước khi nắn |
| giữa | nhiễu rìa, vạch tập trung | chỉ lấy hình trong bán kính ghi kèm |
| tránh | âm bản, hai tông, chớp trắng, nhòe, sóng méo quá dốc | lấy hình ở ảnh khác. Part chỉ hiện ở ảnh này thì vẽ, và nói rõ |

**Mở ảnh đã gỡ ra nhìn**: đường thẳng của nền (gạch, chân trời) phải thẳng lại, mép không còn viền đỏ lam. Còn cong nghĩa là `amount`, `width`, `radius` hoặc tâm khai chưa đúng: sửa ở bước 3, đừng để bước Texture gánh. Đây cũng là phép thử chặt nhất cho số của hiệu ứng.

### 7. Báo lại

Mấy hiệu ứng, cái nào mạnh nhất, lúc nào; loại nào đã xét mà bỏ; chỗ nào chỉ là suy đoán vì ref thiếu khung; hiệu ứng nào engine phải tự làm (khựng nhịp, chậm nhịp).

## Chuyển sang bản dựng

`vfx-creator` chép `effects` vào `effect.json` khi nháp: loại `post` vào `spec.post`, rung và ép khung vào `spec.shake`, bloom vào `spec.bloom`. Khối shader là `HAUKY` trong `../vfx-creator/assets/web/runtime.js`, trang phân tích và bản dựng dùng chung một bản. Thêm một loại mới: thêm vào `effects.json`, vào khối `HAUKY`, vào `judge` (và `restore` nếu tính ngược được) của `clean.py`, chạy lại `build` và `check` của trang.

## Bẫy hay gặp

- Dựng nhiễu rìa, chớp, tối góc thành tấm phủ trong cảnh: xoay camera là lộ tấm.
- Thấy vệt đỏ lam ở mép hình rồi vẽ luôn vào texture: đổi màu effect là sai hết.
- Chỉ xem ảnh ref đã chọn: khung âm bản nằm đúng khung không ai chọn.
- Vòm sáng choán khung bị đọc thành chớp phủ. Chớp phủ làm sáng đều cả góc xa.
- Sóng trên sàn bị đọc thành sóng méo khung. Sóng méo làm **nền** cong đi, sóng sàn thì không.

## Script

Chạy script kèm `INPUT_DIR`: chữ nó in ra và ảnh nó xuất tự vào hồ sơ của bước này trên trang ([cách giữ](../vfx-pipeline-visualization/SKILL.md#hồ-sơ-của-từng-bước)). Lệnh nào xuất được ảnh thì cứ xuất, để người dùng thấy đúng thứ bạn đã nhìn.

| Script | Việc |
|---|---|
| `scripts/measure.py` | đo từng khung của ảnh ref hoặc video, in dấu hiệu |
| `scripts/bend.py` | `read`: nền quanh từng cú dời bao nhiêu theo bán kính, nhiễu bẻ hay sóng nở, ref cạnh bản dựng; `test` tự kiểm |
| `scripts/post.py` | `init`, `plan`, `check`, `render`, `compare` |
| `scripts/clean.py` | `list` ảnh ref nào sạch, phải gỡ, phải tránh; `out` ghi ảnh đã gỡ; `test` tự thử công thức |

Lệnh nào cũng có `--help`.
