# Đo trên ref

**Loại:** Cách làm.

Đọc khi chạy `measure.py`, khi một dấu hiệu nhìn vô lý, hoặc khi `compare` ra số khác ref nhiều.

## Chuẩn bị

- **Có video thì đo video.** `--zero` là số khung ứng với giây 0 của trang: khung của ảnh ref đầu trừ đi giây của ảnh đó nhân fps.
- `--range` khi chỉ cần một đoạn. Vài trăm khung mất khoảng mười mấy giây.
- `--centre` khi tâm tỏa không ở giữa khung. Sai tâm thì độ lệch gần tâm không về 0.

## Đọc các cột

| Cột | Là | Đọc ra |
|---|---|---|
| sáng% | sáng trung bình cả khung | bật một khung rồi về: chớp hoặc âm bản |
| góc% | sáng ở bốn góc | effect ít khi tới góc, nên góc đổi thường là hiệu ứng màn hình |
| bạc% | độ đậm màu | tụt cả khung: bạc màu |
| trắng%, giữa% | phần gần trắng, phần tông giữa | tông giữa gần 0 mà trắng nhiều: hai tông |
| lam ngoài đỏ | kênh lam nằm xa tâm hơn kênh đỏ bao nhiêu, theo % chiều cao khung, ở ba vòng | tăng dần từ trong ra ngoài: tách màu tỏa tâm |
| rìa | mảng đỏ lam cỡ vừa ở rìa dao động bao nhiêu | gấp mấy lần lúc yên: nhiễu rìa |
| giống | hình giống khung trước cỡ nào, 1 là y hệt | tụt sâu một khung: hình thay hẳn |
| dời% | nền ở rìa dời bao xa | rung |

`–` là **không đo được**, không phải bằng 0: chỗ đó không đủ nét, hoặc hai kênh không cùng hình.

## Đổi số đo thành thông số

- Tách màu: `amount` là độ lệch của **mỗi** kênh ở góc khung. Độ lệch lam so với đỏ đo ở bán kính r (1 là góc) bằng `2 × amount × r^power`. Hai vòng đo được thì tính ra cả `power`.
- Nhiễu rìa: chỉnh `ink` cho tới khi cột "nhiễu màu ở rìa" của mẫu bằng ref, rồi mới chỉnh `scale`, `polar`, `split` bằng mắt.
- Vân đỏ và lam cùng hình lệch nhau: `apart` là 0 và `split` là khoảng lệch. Hai vân khác hẳn nhau: `split` là 0, `apart` khác 0.

## Méo cục bộ

`measure.py` đo cả khung bằng một con số, nên méo chỉ quanh một cú nổ thì chìm mất: 95% ô gạch đứng yên. **Mỗi cú bắn, cú trúng, cú nổ đều phải hỏi riêng**: mở khung lúc nổ cạnh khung sạch, lần theo một hàng gạch, một mép tường, viền người.

```sh
python scripts/bend.py read KHUNG_DIR TAM/bend.json TAM/bend.png    # độ dời của nền theo bán kính quanh từng cú; thêm "build" để đặt bản dựng cạnh ref
```

| `bend.py` in | Là | Đặt |
|---|---|---|
| mỗi chỗ dời một hướng, nhỏ dần ra ngoài | nhiễu bẻ, hơi nóng | `warp`: `radius` là chỗ số về gần 0, `amount` theo độ dời ở vòng trong |
| cùng tỏa ra khỏi tâm, vành dời chạy ra theo thời gian | sóng nở | `shock` |
| `KHÔNG TIN ĐƯỢC` | máy quay đã đổi góc, hoặc mảnh vụn bay qua | chọn khung sạch gần hơn, hoặc xem bằng mắt |

- Vòng sát tâm hay trống vì lửa che nền. Số ở đó, nếu có, là lửa đang chạy: đừng chỉnh theo.
- Nền trống một màu thì không đo được và người xem cũng không thấy.

## Độ mạnh bloom: dò trên cả đoạn

Một khung không quyết được bloom. Tăng từng nấc (.1, .14, .18, .22, .25…), mỗi nấc đếm trên **mọi** ảnh ref: bao nhiêu khung thiếu quầng, bao nhiêu khung thừa. Dừng ở nấc mà số khung thiếu thôi giảm, hoặc số khung thừa bắt đầu tăng.

Rồi kiểm luật quầng: `python ../vfx-creator/scripts/halo.py TAM/effect.json TAM/RA.html INPUT_DIR` đo phần sáng thêm theo **khoảng cách tới mép hình**. Ref mà cú nào cũng theo một đường cong thì đó là bloom, chỉnh một số chung. Đừng thêm đĩa sáng riêng cho từng cú.

*(KN: fire arrow)* Từ .11 lên .25: khung thiếu quầng 42 xuống 21 trên 100, khung thừa vẫn 2.

## Hay báo nhầm

| Báo | Vì | Cách biết |
|---|---|---|
| nhiễu rìa | tia hoặc khói của effect chạm tới rìa | mở khung ra, nó có dính vào vật không |
| tách màu ở vòng trong | hình có viền màu sẵn | ba vòng gần bằng nhau, không tăng ra ngoài |
| nhòe tỏa tâm | khung ít nét, chỉ có quầng mềm | hai khung bên cũng mềm |
| rung | vân nhiễu ở rìa trôi | nhiễu rìa đang bật cùng lúc |
| chớp | vòm sáng choán khung | góc% không tăng |

Ảnh ref nén JPG hoặc video nén mạnh thì độ lệch dưới 0,2% chiều cao khung là nhiễu của bộ nén.
