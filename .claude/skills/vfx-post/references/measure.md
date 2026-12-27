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

## Hay báo nhầm

| Báo | Vì | Cách biết |
|---|---|---|
| nhiễu rìa | tia hoặc khói của effect chạm tới rìa | mở khung ra, nó có dính vào vật không |
| tách màu ở vòng trong | hình có viền màu sẵn | ba vòng gần bằng nhau, không tăng ra ngoài |
| nhòe tỏa tâm | khung ít nét, chỉ có quầng mềm | hai khung bên cũng mềm |
| rung | vân nhiễu ở rìa trôi | nhiễu rìa đang bật cùng lúc |
| chớp | vòm sáng choán khung | góc% không tăng |

Ảnh ref nén JPG hoặc video nén mạnh thì độ lệch dưới 0,2% chiều cao khung là nhiễu của bộ nén.
