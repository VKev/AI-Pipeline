# Đọc đời của một mảnh trên ref

**Loại:** Cách làm, dùng cho mọi mảng rời.

Đọc khi ref là chuỗi ảnh liền nhau và part là thứ xé, cuộn, tan được: nước văng, bọt, khói, lửa, mảnh vỡ. Đo để biết **luật đổi** (trôi về đâu, thủng chỗ nào trước, mòn hay nhạt), rồi tái tạo luật đó bằng nhiễu và curve trên một hình đứng yên. Không đo để chép từng khung.

## 1. Đo

```sh
python scripts/life.py scale INPUT_DIR                                       # một điểm ảnh gốc bằng mấy điểm ảnh của tệp
python scripts/life.py read  INPUT_DIR TAM/anim.json --part PS1,PS2          # đo từng mảng, ghi vào evolve, vẽ băng hình vào TAM/life/
python scripts/life.py read  INPUT_DIR TAM/anim.json --part PA1 --eye        # chỉ xếp ảnh ref: thân trong, lẫn màu nền thì đọc bằng mắt
python scripts/life.py strip INPUT_DIR TAM/soi.png --piece S10,S12           # một mảng qua các khung, phóng to
```

Mở băng hình ra nhìn trước, đọc số sau. Hàng trên là ref, hàng giữa là mảng tách ra, hàng dưới: xám là còn nguyên, đỏ là vừa mất, lục là mới có, mũi tên là trôi về đâu.

| Số đo | Nghĩa | Chọn |
|---|---|---|
| vẫn hình cũ ở quá nửa số bước | cùng một hình đang dời và mòn | một hình, `warp` hoặc `flow`, `dissolve` |
| uốn từ 0,08 | từng chỗ trôi một hướng | `warp` nhiễu to trôi theo hướng đo được, ngọn mạnh hơn gốc; dời cả tấm là sai |
| đổi hẳn ở phần lớn số bước | hai lớp trở lên đang dính nhau, hoặc nhiều mảng lệch giờ | tách tiếp ([peel-layers.md](../../vfx-parts/references/peel-layers.md)); vẫn thế thì nhiều hạt của 3–4 hình lệch giờ; cuối cùng mới `flipbook` |
| diện tích tụt mà bề dày giữ | mất từng mảng | lỗ, chỗ đứt vẽ sẵn trong ô, hoặc `dissolve` nhiễu to |
| diện tích và bề dày cùng tụt | mảnh dần thành sợi rồi hết | thu khoảng cách tới mép, không hạ alpha |
| diện tích giữ mà chỗ đặc nhất tụt | nhạt đi | hạ alpha |
| mảng mất rồi hiện lại | số đo hỏng, vì mảng trong hoặc lẫn nền | bỏ số, đọc lại bằng `--eye` |

## 2. Viết vào `evolve`

```json
"evolve": {
  "unit": "Một hạt là một mảng bọt. Cả part 34 mảng, mỗi mảng một hình và một giờ riêng",
  "texture": "Chùm đặc ở gốc, hai nhánh, sợi giữa 1,5 điểm ảnh gốc, hai lỗ dài, lòng có khe mảnh",
  "stages": [
    {"age": 0.0, "frame": 4, "look": "Chùm dính gốc, sợi ngắn", "move": "bật ra theo tiếp tuyến", "mask": "nhiễu khoét quanh, chừa lõi"},
    {"age": 0.4, "frame": 5, "look": "To nhất, đủ lỗ và nhánh", "move": "hãm còn một nửa", "shift": "ngọn trôi nhanh hơn gốc nên thân dài ra"},
    {"age": 0.7, "frame": 6, "look": "Hai khúc rời", "shift": "hai khúc tách về hai phía", "dissolve": "cổ giữa đứt trước, lỗ mở ra mép dưới"},
    {"age": 1.0, "frame": 7, "look": "Bốn năm vụn", "dissolve": "sợi mảnh dần tới hết, không mờ cả mảng"}],
  "build": {
    "shift": "Nhiễu warp trôi về phía ngọn, biên độ tăng từ gốc 0,02 tới ngọn 0,1 ô",
    "dissolve": "Ô erode nhiễu to, ngưỡng cao dần về ngọn nên chỗ mảnh hết trước",
    "mask": "Lỗ vẽ sẵn theo ref. Nhiễu chỉ dùng ở 10% đầu đời"}
}
```

- Mỗi mốc trả lời năm câu, câu nào không có thì bỏ, đừng bịa: cả hạt đi đâu (`move`), chỗ nào trong hình trôi hoặc uốn về đâu (`shift`), **chỗ nào mất trước** (`dissolve`), cái gì đang cắt hình (`mask`: lỗ, khe, nhiễu, hình khác che), chỗ nào trong đi (`tone`).
- Dải, vệt, thân dài: đo **vân trong lòng đi bao xa** giữa hai ảnh liền nhau, tính theo mét trên dải đã trải phẳng, sau khi trừ máy quay. Đầu dải quét rất nhanh nhưng nước ở lại phía sau gần như đứng, thường 0,4–1 m/s rồi hãm. Cho vân chạy nhanh theo lưỡi thì ra băng chuyền.
- Quầng sáng cũng có đời: đo nó rộng mấy xăng-ti-mét và mất bao lâu để còn một phần ba. Quầng nguội **theo tuổi của từng khúc**, khúc nào vừa bị quét thì sáng, nên nó chạy theo đầu dải chứ không mờ đều cả vòng.
- **Màu nguội theo tuổi hay theo chỗ?** So hai mảnh cùng tuổi, một ở gần tâm nổ, một ở xa. Cùng màu thì màu theo tuổi (`ramp` theo tuổi). Gần tâm nóng hơn thì màu theo **khoảng cách tới tâm** (`params.heat`, `hearts`). Chọn nhầm thì từng khung đều sai màu mà không đổi `ramp` nào chữa được.
- **Nhiễu cũng tô màu.** Mảng sẫm, mảng kem trôi trong lòng hình mà viền đứng yên là nhiễu màu, có tốc độ riêng, khác nhiễu cắt lỗ. Ghi cả hai tốc độ vào `build`.
- Nói vị trí: "ngọn", "cổ giữa", "mép dưới". "Tan dần" là câu trống.
- `build` nói shader làm từng việc bằng kênh nào, nhiễu nào. Không dùng thì ghi "không".
- Ba tới bốn mảng lớn có dáng khác nhau thì đọc từng mảng, đừng lấy một mảng suy cho cả đám.
- **Mảng dùng lại**: hai mảng khác chỗ mà đời đi qua cùng một chuỗi dáng, lệch nhau một số khung không đổi, thì là một nguồn dùng hai nơi. So chúng ở **cùng tuổi**, không so ở cùng khung. Đọc đời một lần ở mảng rõ nhất, mảng kia ghi lệch mấy khung, xoay, lật ra sao. Báo lại bước Part để vào `reuse`.
- Trên trang, mỗi mảng đo được có mẫu chạy thật trong shader ngay dưới băng ref: đặt cạnh nhau, dừng ở từng khung mà so.
