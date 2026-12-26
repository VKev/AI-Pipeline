---
name: vfx-animation
description: Phân tích part nào của một VFX phải động nhờ shader làm texture thay đổi (cuộn UV, quét một lần, tan theo nhiễu, méo, ruột cuộn, flipbook, nháy dáng, đổi màu theo tuổi, hiện dần theo thứ tự, biến hình), part nào để texture đứng yên và chỉ cần cỡ, vị trí, độ đặc. Ghi kỹ thuật, tốc độ UV, curve theo tuổi hạt, loại nhiễu, họ shader, và trang có mẫu chạy thử cho từng part. Dùng khi hỏi chỗ nào cần shader animation, flipbook hay cuộn UV, dissolve, distortion, noise nào, tốc độ pan, effect nhìn đứng hình hoặc như tấm dán trôi, kỹ thuật animate texture; hoặc là bước của quy trình VFX nằm sau vfx-texture và trước vfx-creator. Kết quả ghi vào bước Animation của trang HTML chung. Đường bay của hạt là việc của vfx-motion.
---

# VFX Animation

Có hai loại chuyển động. **Hạt đi đâu** do `vfx-motion` lo. **Hình trên hạt thay đổi thế nào** là việc ở đây: shader có cần kéo, bẻ, khoét hay đổi texture không, và bằng cách nào.

Đứng yên cũng là một câu trả lời. Gần một nửa số lớp trong thư viện để texture nguyên, chỉ đổi cỡ và độ đặc. Lớp nào cũng cuộn thì cả effect sôi như nhau, mắt không có chỗ nghỉ.

Mọi skill VFX dùng chung một trang `INPUT_DIR/.output/vfx-pipeline-visualization.html`. Skill này đọc bước Motion, Part, 3D, Texture và ghi bước Animation. Không tạo HTML nào khác. Nên có đủ bước 3D và Texture trước, vì dạng hình quyết định một nửa câu trả lời.

## 1. Nháp

```sh
python scripts/anim.py init INPUT_DIR TAM/anim.json
python scripts/anim.py plan INPUT_DIR TAM/anim.json    # sửa tiếp bản đang có trong trang
```

`init` in khoảng thời gian thấy được, đời một hạt và số hạt của từng part, rồi gợi ý kỹ thuật theo dạng 3D và kiểu texture. Tệp để ngoài `.output`.

## 2. Chọn kỹ thuật

Trả lời **bốn câu trong [references/choose-technique.md](references/choose-technique.md)** cho từng part. Mười một kỹ thuật nằm trong `assets/techniques.json`, mỗi cái ghi nó cần gì ở texture và đặt bằng thông số nào.

```json
{"id": "PT14", "life": 0.5, "loop": false, "family": "erosion", "noise": "vein", "noiseScale": 2,
 "tech": [
   {"id": "sweep", "slot": "main", "dir": "v+", "from": -0.7, "to": 0.7, "curve": [[0, 0], [0.4, 0.85], [1, 1]], "how": "Vành sáng chạy từ tâm ra mép, nhanh rồi chậm lại"},
   {"id": "dissolve", "slot": "erode", "curve": [[0, 1], [0.45, 1], [1, 0]], "how": "Từ nửa đời trở đi vỡ ra theo vân, mép trong thủng trước"}],
 "body": "Mesh nở từ 40% tới 100% trong 0,15 s rồi gần như đứng, độ đặc giữ tới 60% đời",
 "why": "Sóng sàn trong ref ảnh 3 liền mạch, ảnh 4 chỉ còn từng mảng.", "confidence": "high"}
```

- `how`: nhìn vào thấy gì. Không viết tên thông số.
- `stages`: bắt buộc với khói, hơi, xoáy. Ít nhất ba mốc `[tuổi, đường bao lúc đó]`. Bốn mốc cùng một dáng nghĩa là hình đứng yên trôi đi.
- `vary`: bắt buộc với đám hạt từ 6 bản trở lên (`place: particles`) và mọi khói, hơi, xoáy. `life` (giây), `speed`, `size` (hệ số), mỗi cái `[nhỏ nhất, lớn nhất]`; khói thêm `shape`: bản nào lấy dáng nào, lật, cuộn chiều nào, vào ở khung nào.
- `body`: phần chuyển động của hạt đi kèm (cỡ, xoay, độ đặc). Kỹ thuật shader luôn đi cùng nó.
- `curve` là `[tuổi 0–1, giá trị]`. `wipe` không theo một chiều thì ghi `order`: `centre` là lan từ tâm ra (băng, vết loang), `steps` là từng khúc mọc xong mới tới khúc kế. `ramp` có `curve` thì giá trị là độ trắng: 1 là trắng nóng, 0 là đúng dải màu của part; không có `curve` thì nguội về xám. Mỗi part tối đa ba kỹ thuật, bỏ bớt tới khi tắt cái nào cũng thấy thiếu.
- Ảnh ref tĩnh không cho thấy UV chạy thế nào. So **cùng một part ở hai ảnh liền nhau**: dáng đổi hẳn, vỡ dần, hay chỉ dời chỗ. Chỗ nào là suy ra thì `confidence` là `medium` hoặc `low`.

## 3. Soát rồi ghi

```sh
python scripts/anim.py check  INPUT_DIR TAM/anim.json
python scripts/anim.py render INPUT_DIR TAM/anim.json
```

`check` chặn luồng khói không đổi đường bao, đám đông có đời, tốc độ, cỡ gần bằng nhau, biên độ nhỏ tới mức mắt không thấy. Nó hỏi lại hai lớp khói cạnh nhau động y hệt nhau, chỗ cuộn mà ô để Clamp, cuộn quá nhanh, quét UV trên sprite, sheet không khớp lưới, sét không nháy dáng, mesh đứng hình, curve quá chậm nên mắt không thấy. Sửa, hoặc giữ và nói vì sao trong `note`.

Báo người dùng tải lại trang, rồi tự mở bước **Animation**: tường mẫu chạy cả effect cùng lúc, bấm một part để xem mẫu lớn, curve và ghi chú. Soát ba điều:

- Bấm dừng rồi nhích từng nhịp: không mẫu nào nhảy hình, trừ `flicker` và khung chạm.
- Che hết trừ một luồng khói, dừng ở 1/4, 1/2, 3/4 đời: ba lần phải ra ba dáng.
- Nhìn cả tường: có chỗ động mạnh, có chỗ yên. Mọi ô cùng một nhịp là sai.
- Mẫu lặp thì không thấy chỗ nối.
- Lỗ thủng và vệt nhiễu nằm dọc theo chiều nét chạy. Cắt ngang nét như mã vạch là sai chiều.

Mẫu chỉ để so kỹ thuật, không phải effect hoàn chỉnh.

## 4. Báo lại

Bao nhiêu part cần shader đổi texture, bao nhiêu đứng yên; texture nào phải vẽ thêm ô, thêm ảnh nhiễu hay ảnh thứ tự (quay lại `vfx-texture` sửa); chỗ nào suy ra từ ảnh tĩnh. Bước kế là `vfx-creator`.
