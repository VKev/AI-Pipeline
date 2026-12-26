# Khớp nét với ref

Chỗ nào cần vẽ, kiểu nét gì, hình gì đã chốt ở bước Texture của trang chung (`page.py brief INPUT_DIR GOM`). File này lo phần còn lại: vẽ xong thì **so từng nét với đúng vùng ref của nó**. Bỏ bước này thì bố cục đúng mà vẫn "chưa giống ref".

## 0. So từng vùng trước, từng nét sau

`likeness.py sheet` cắt cùng một hộp trên ref và trên bản dựng ở đúng giây của ref, đặt cạnh nhau, kèm bản chỉ còn nét. Bốn số: phần ảnh có hiệu ứng, độ trùng hình, lượng nét, độ sáng. Số chỉ để chỉ chỗ nhìn. Trả lời bằng mắt, theo thứ tự này:

1. **Đếm**: số luồng khói, số ô, số cụm, số gân, số cánh.
2. **Dáng ngoài**: tầm vươn mỗi phía, chỗ lõm, chỗ trống.
3. **Chỗ nối**: gốc dính vào đâu, tấm này chuyển sang tấm kia thế nào.
4. **Lòng hình**: chỗ trong, chỗ đục, bao nhiêu phần vật bên trong còn thấy.
5. **Nét**: lúc này mới sang mục 1.

Màu đúng, độ sáng đúng mà bốn câu đầu sai thì người xem vẫn nói "khác hẳn".

## 1. Khai vùng

Một tệp `tex/style.json`, mỗi vùng của ảnh ref một mục. Đường dẫn ref là `ref/N.*` mà `page.py start` đã xuất.

```json
{"refs": ["../ref/1.png", "../ref/3.png"],
 "regions": [
  {"id": "lua1", "ref": 0, "what": "Lụa hút, cánh trên", "treat": "stylized",
   "read": "một mảng màng rộng, mép trong sắc gần trắng, mép ngoài tơi, đuôi tan",
   "path": [[505,263],[552,270],[590,306],[609,384]], "width": 28, "taper": [0.4, 0.36], "fade": [0.2, 0.12],
   "tex": ["gom-01"]},
  {"id": "quang", "ref": 0, "what": "Quầng quanh lõi", "treat": "shader", "box": [442,428,24,20],
   "why": "loang mềm, không có mép"}],
 "film": {"b-shell": "băng trong, sương phủ lòng ô là chất liệu"},
 "seen": {"b-rune": "vùng ref có cả viên thoi, bản dựng tách thoi sang lớp khác"}}
```

| Hình của vùng | Khi nào |
|---|---|
| `path` + `width` | nét dài: lụa, vệt, khói, tia. Đi theo sống nét, từ gốc ra ngọn |
| `ring:[cx,cy,rx,ry]` + `band` (`disk` khi texture là cả cái đĩa) | vòng, vành chữ |
| `box` + `rot`, thêm `poly` | vật rời: mảnh, tinh thể, viên đá |

- `read` lấy từ `outline`, `stroke` của bước Texture rồi viết lại sau khi phóng ref 4–6 lần: mảng nào lớn nhất, mép nào sắc, mép nào mất, mấy bậc tông, đầu và đuôi kết thúc thế nào.
- Một họ nét ba tới bốn vùng, ở chỗ rõ nhất và chỗ khác dáng nhất, để các ô không giống nhau.
- Vùng hẹp hơn 12 px thì ref không đủ điểm ảnh: lấy dáng ở đó, lấy tông ở nét lớn cùng họ, hoặc tự viết kind.
- Đốm, mảnh nhỏ đè lên nét: `refpaint` tự lấp bằng `specks`.

```sh
python scripts/style.py scan ref/1.png --box 380,140,480,400 --out scan.png   # chỗ là nét, chỗ chỉ là loang; để không bỏ sót
python scripts/style.py read tex/style.json --out read.png                    # số vệt, độ sạch, độ sắc mép, bậc tông của từng vùng
```

## 2. Vẽ

Theo [stylized-painting.md](stylized-painting.md) khi vẽ mới, [lifting.md](lifting.md) khi nhấc nét. `asp` lấy đúng tỉ lệ dài chia rộng của vùng.

Ba loại sau vẽ bằng cách rải nhiễu cho giống luôn ra sai. Đo, đặt, rồi mới vẽ.

1. **Khối trong (băng, kính).** Đo cao độ và tầm vươn của từng mép ra mét trước: chỏm, đai, chân lệch 20 cm là nhìn ra ngay, không nét vẽ nào cứu được. Chép tâm và cỡ từng ô từ ref, chiếu ngược từ camera lên mặt khối rồi mới chia ô. Lòng ô gần như trong suốt, đặc chỉ ở viền ô, chỗ ba ô gặp nhau, đỉnh và chân. Viền khối dày và mặt khuất tối là `params.fres`, `params.dusk`, không vẽ.
2. **Vòng khép kín.** Đếm số sợi thật trong ref, thường hai tới năm sợi mảnh lệch tâm và lệch nghiêng nhau. Mỗi sợi một dải `uv:"loop"`. Màng giữa hai sợi có mép thì vẽ, loang ra ngoài là `params.halo`.
3. **Mặt sàn.** Nền bậc thềm sáng dày ở gốc và loãng dần, rễ to gãy khúc chẻ nhánh vượt ra ngoài nền, màng tối giữa các rễ. Thêm vài rễ hướng thẳng về camera ref, vì phối cảnh nén chúng còn rất ngắn.

Lớp trong suốt chồng lên thân nhân vật thì dải màu dùng tông giữa. Alpha thấp mà màu gần trắng sẽ cháy thành đốm sau bloom.

## 3. Chấm

```sh
python scripts/style.py match tex/style.json --out match.png
python scripts/look.py detail ref/1.png shot.png 780,400,200,120 990,370,170,70
```

`match` đặt nét ref đã nắn thẳng ngay trên texture đã vẽ, texture xám được tô bằng `tex/ramps.json`. Báo **SỬA** khi: ít mảng hơn ref (phẳng), nét nhỏ lấn mảng lớn (ra tóc), mép chưa sắc, lệch màu, loang nướng sẵn quá 30% diện tích, hoặc có vùng chưa ô nào giống. Che nhãn của `match.png` đi, phải nhận ra texture nào thuộc nét nào.

`detail` đo độ lệch sáng và lệch màu theo cỡ nét ở cùng vùng của ref và bản dựng. Tranh vẽ tay mạnh nhất ở **mảng lớn** rồi giảm dần về nét nhỏ, bản dựng hay ngược lại. Số gần nhau chưa có nghĩa là đẹp: vẫn xếp hai ảnh cạnh nhau, phóng to, chỉ từng dòng `details`.

Máy chấm sai thì ghi lý do vào `seen`, lớp phủ mỏng cố ý trong thì ghi vào `film`. Mỗi lý do phải chỉ được cái máy không thấy.

**Xong khi** mọi vùng `stylized` có texture ĐẠT, hoặc XEM kèm lý do, mọi vùng `shader` có lớp dùng `halo`, `blur` hoặc `fall`.

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| như tóc, như vải | vẽ từng sợi đều nhau | một mảng lớn, hai ba khe tối, một mép sắc; `silkband` với `n`, `hair` 0–2 |
| vẽ đi vẽ lại vẫn "na ná" | nét ref có quá nhiều chi tiết không theo luật nào | nhấc nét, đừng chỉnh số vòng thứ ba |
| kéo giãn khi dải dài ra | một ô ảnh trải hết đường | `uv:"stroke"` hoặc `"even"`, thêm nét chứ không kéo dài nét |
| trắng bệt giữa thân | dải màu quá sáng cộng HDR cộng bloom | hạ mốc giữa của dải xuống một bậc, lõi là lớp riêng |
| khối băng nhẵn như ống nhựa | vẽ trên mesh tròn của kho | mesh riêng có mặt đẽo, vẽ cạnh trùng cạnh mesh: `../vfx-3d/references/meshes.md` |
