# Soi gần và đo theo thời gian

**Loại:** Cách làm.

Đọc trước khi nói một component giống ref: hình chính là dải, vệt, thân dài; có mảnh rời; hoặc ref là video. Đường dẫn lệnh tính từ thư mục skill. Mọi phép đo ở đây chạy ở **một** góc máy; các góc còn lại soi theo [angles.md](angles.md).

Mục: [soi gần](#soi-gần-trước-khi-nói-giống) · [đọc số của `closeup.py`](#đọc-số-của-closeuppy) · [đo theo thời gian](#rồi-đo-theo-thời-gian) · [trả lời bằng mắt](#trả-lời-bằng-mắt)

## Soi gần trước khi nói giống

Tờ toàn cảnh nhỏ luôn trông đạt, và phép đo cả ảnh không phân biệt được bản trơn với bản giàu chi tiết. Hình chính là dải, vệt, thân dài thì phải chạy đủ ba lệnh ở ít nhất ba ảnh ref:

```sh
python scripts/closeup.py zoom  TAM/effect.json TAM/RA.html INPUT_DIR TAM/gan.png --at 5,7 --box 700,120,560,440
python scripts/closeup.py strip TAM/effect.json TAM/RA.html INPUT_DIR TAM/trai.png --layer PA1 --at 5,6,7
python scripts/closeup.py rich  TAM/effect.json TAM/RA.html INPUT_DIR --layer PA1 --at 5,6,7
python scripts/trace.py   split TAM/effect.json TAM/RA.html INPUT_DIR --layer PA1 --at 5,6,7    # chất lỏng, lửa, khói dải: mấy dòng tách rời
```

Có mảnh rời thì thêm `foam.py like`: tổng diện tích dựng/ref từ 0,85 tới 1,15, phần trùng từ 60%, bề dày lệch ref dưới 20%. Lệnh này so ở cỡ điểm ảnh gốc của video. Rồi phóng to quanh chân, quanh tay cầm và chỗ mảng lớn nhất. Ba chỗ này hay bị bỏ sót vì tờ so toàn cảnh quá nhỏ.

## Đọc số của `closeup.py`

- `trace.py split` đếm số dòng tách rời và phần hở. Dưới 80% số dòng hoặc dưới 60% phần hở của ref là chất còn dính thành tấm. Số của ref tính cả dải khác vắt ngang qua, nên đọc cùng ảnh trải phẳng.
- `rich` chỉ đo **trong lòng dải**. Đo cả ảnh thì viền, nhân vật, nhiễu nén lấn hết: bản trơn và bản nhiều sợi ra số như nhau.
- Đọc `ngang dải` và `dọc dải` cùng nhau. Ngang cao mà dọc thấp là sọc chải thẳng.
- `bề dày` của ref gồm cả sương loãng quanh dải nên thường lớn hơn bản dựng. Nhìn `zoom` để quyết, đừng nới dải theo số.
- Số lệch thì sửa hoặc nói rõ còn lệch. Không ghi `note` cho qua.

## Rồi đo theo thời gian

Các lệnh trên so ảnh đứng. Ref là video thì phải chạy thêm nhóm này, vì "motion, feel chưa giống" nằm ở đây:

```sh
python ../vfx-bbox/scripts/steady.py INPUT_DIR --effect TAM/effect.json --json TAM/view.json    # máy quay ref có đi thì chép vào `view`
python scripts/feel.py power   TAM/effect.json TAM/RA.html INPUT_DIR                # đỉnh sáng cùng khung, tổng sáng 0,8–1,2 lần ref
python scripts/feel.py glow    TAM/effect.json TAM/RA.html INPUT_DIR --layer PA1 --cut .4-.5
python scripts/feel.py slip    TAM/effect.json TAM/RA.html INPUT_DIR --layer PA1    # dưới 1,5 cm
python scripts/feel.py between TAM/effect.json TAM/RA.html TAM/giua.png --from 5 --to 8
python scripts/feel.py cause   TAM/effect.json
```

Làm nhóm này **trước** khi chỉnh vân và bọt: máy quay và đường đỉnh đổi thì texture kéo từ ref phải làm lại. Cách đọc và cách sửa: [timing-motion.md](timing-motion.md#từng-khung-đúng-mà-vẫn-không-giống).

## Trả lời bằng mắt

Vân trong lòng có cùng độ dài, độ đứt nối không; mép trơn hay rách; trắng nằm ở đâu và bao nhiêu; chỗ nào nhìn xuyên qua; hai ảnh liền nhau thì vân đã đi được bao xa. `rich` in XEM LẠI thì sửa, hoặc báo lại là còn lệch.
