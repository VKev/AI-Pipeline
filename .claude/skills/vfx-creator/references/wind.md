# Gió xoáy: lốc, vòi rồng, cột gió

**Loại:** Cách làm. Số trong ví dụ là Kinh nghiệm từ một lốc xoáy.

Đọc khi dựng thân xoáy: lốc, vòi rồng, cột gió, phễu nhiều tầng lọn chạy lệch tốc. Ống và vòm (thân beam, khiên) không có `shell`: mỗi tầng một lớp cùng mesh, khác `params.panWarpMain`, `scale3` nhích 1–2%.

Mọi thứ trong lốc quay theo **một** trường gió khai một lần ở `winds`. Mặt phễu, dải, sét, bụi cùng đọc góc quay, bán kính, độ cao ở đó, nên không lớp nào quay ngược lớp bên cạnh và lúc siết hay nổ thì cả khối đổi cùng nhau. Công thức trùng `../vfx-motion/scripts/cyclone.py`: số `profile`, `keys` lấy nguyên từ bước Motion.

```json
"winds": [{"id": "LOC", "at": [0,0,0], "height": 2.95, "slow": 0.6, "eye": 0.35, "sway": 0.3, "calm": 0.85, "tilt": [16, [0,0,1]], "ref": 2.5,
  "profile": [[0,0.05],[0.4,0.44],[1,1.75]], "dish": [[0,0.95,0.004],[1,1.3,1.9]],
  "keys": [[0,0.42,0.05,60],[1,1,1,450],[4,0.54,1.13,920],[7,2.75,0.8,8]]}]
```

| Khóa | Nghĩa |
|---|---|
| `keys` | `[giây, bán kính nhân, chiều cao nhân, độ/giây]`. Bán kính nhỏ lại và tốc độ tăng là siết; bán kính phình và tốc độ rơi là nổ |
| `profile` | vách ngoài: `[phần chiều cao, bán kính m]` đo ở giây `ref` |
| `dish` | lòng miệng: `[vị trí từ tâm ra vành, phần chiều cao, bán kính]` |
| `slow`, `eye` | trong quay nhanh hơn ngoài: tốc độ giảm theo bán kính mũ `slow`, tính từ bán kính `eye` |
| `sway`, `calm`, `tilt` | thân uốn bao nhiêu mét; `calm` giữ phần miệng khỏi lắc theo; `[độ, hướng]` thân ngả dần từ chân lên |

Lớp dùng gió ghi `wind: "LOC"` (thiếu thì lấy gió đầu tiên), theo một trong hai cách:

- **Mặt phễu**: `mesh: "wind"`, `family: "wind"`, kèm `shell`. `on` là `wall` hoặc `dish`; `f: [từ, đến]` là đoạn mặt; `path: [[v,[cao,bán kính]],…]` khi mặt không đi đúng theo `profile`; `grid`, `uv`, `ends` (mờ hai đầu), `off` (rời mặt bao nhiêu mét); `rib: [độ gồ, số vòng, số múi]` cho mặt nổi gờ xoắn, bóng dáng không còn trơn như cái ly.
- **Lọn trong thân chạy nhanh chậm khác nhau**: chồng ba tới năm lớp `mesh: "wind"` có `shell` giống hệt nhau (`on`, `path`, `grip`, `rib`), chỉ khác `flow` (số lần tốc độ gió của vân, vd .55 · .80 · 1.08 · 1.45), `climb` (ô leo lên mỗi giây, nhanh hơn thì leo nhanh hơn) và `lift` (nhô ra, phần bán kính, 0 · .005 · .010 · .015). Tầng trong cùng đặc và tối, tầng ngoài thưa, mảnh, sáng, mỗi tầng một texture có khoảng hở. Số lấy từ `layers` của bước Motion. Dải bay ngoài thân là `path`, không phải tầng.
- **Dải, sét, bụi**: `mesh: "path"`, mỗi điểm có `gust` thay cho `path`. `a: [góc đầu, quét, cong]` theo độ; `on` là `free` (dùng `r`, `y` theo mét), `wall`, `dish` (dùng `f`, `off`) hoặc `floor`; `tp` là giây mà dải nằm đúng các số ấy, dùng để khớp ảnh ref; `grip` ăn theo gió bao nhiêu; `climb` leo; `pull` bán kính theo tuổi.

`depth: true` cho mặt phễu tự che nửa sau của nó và che các lớp vẽ sau. `params.tear: [mức, độ mềm, lặp u, lặp v]` cho dải rách theo thớ khi tắt, thay vì nhạt đều.

Những chỗ đã vấp:

- Dải mảnh đặt sát ngoài mặt có `rib` thì bị gờ che. Vẽ nét đó thẳng vào texture của thân.
- Quầng lớn cộng sáng đặt trước thân làm thân như bị cắt đôi. Để `order` thấp hơn thân và `ztest: false`.
- Quầng quay về camera đặt sát sàn bị sàn xén thành vạch trắng. Thu nhỏ nó, thêm một tấm nằm sàn.
- `orient: "ground"` phải đi với `mesh: "plane"`. Họ `energy` cần `params.flow: [1,0,0,0]` thì nét vẽ mới chạy dọc dải.
- Nét vẽ có alpha trên họ `energy` phải có `params.paint` lớn hơn 0 (từ `.12`). Bằng 0 thì độ xám bị đọc thành độ đặc: phần tối của nét thủng, dải trong suốt và cụt hai đầu.
- Texture nét: mép trái ảnh là đuôi, mép phải là đầu. Vẽ **thẳng**, chừa trống hai đầu; chỗ cong để đường đi lo.
- Mặt phễu cần texture khép vòng ngang (`RepeatU` hoặc `Repeat`), nếu không sẽ thấy một đường nối chạy dọc thân.
