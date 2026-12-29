# Kinh nghiệm: nổ năng lượng tím, laser khóa mục tiêu

**Loại:** Kinh nghiệm. **Nguồn:** một video tham khảo 9,9 giây, 30 khung mỗi giây, hình gốc 640 × 339, một góc máy cố định. Dựng hai lần: lần đầu 74 lớp vẽ bằng công thức, trượt vì dựng hết một lượt rồi mới so; lần sau dùng phim tách từ video, 60 lớp, khớp góc ref nhưng xoay ra lộ tấm và phải vá nhiều. **Đừng lấy cách làm phim ở đây làm mẫu**: cách mặc định là [layers.md](../layers.md), phần dùng lại được là nhịp, màu, độ mềm.

**Đọc khi** effect là năng lượng, phép thuật, laser khóa rồi nổ trên nền tối. Nổ nói chung ở [situations/explosion.md](../situations/explosion.md), cách tách phim ở [film-from-video.md](../film-from-video.md) (có bảng lỗi khi tách và khi xoay), phần màn hình ở `../vfx-parts/references/experience/energy.md`.

## Nhịp đo được

| Lúc | Giây | Có gì |
|---|---|---|
| Khóa | 0,1–4,85 | cột laser và ba vòng cung nằm sàn; lóe khóa ở 2,85 |
| Vật phóng | 4,85–4,93 | hai khung, đuôi hạt còn thêm ba bốn khung |
| Khung nổ | 4,93 | **một** khung hồng, vàng, đen; hai khung gai tím sau đó |
| Vòm trắng | 5,03–5,2 | phồng hai khung, rút từ giữa ra mép |
| Vỏ đá | 5,08–5,4 | thủng đỉnh trước, đáy sau; lửa lộ qua lỗ |
| Lửa, vành khói | 5,4–6,1 | khói rách từ ngoài vào, lửa teo thành cột mảnh |
| Vết nứt | 6,1–7,3 | tắt từ ngoài vào tâm |

Lúc khóa dài gấp đôi phần nổ. Rút ngắn nó thì cú nổ mất sức.

## Hình và chất

- **Độ mềm không đồng đều.** Quầng và vòm có mép rộng 7–15 px, vỏ đá và khói 2–3 px, ngay trong cùng một khung. Cho mọi thứ một kiểu mép (cel cứng hoặc nhòe đều) là hỏng cả effect.
- **Khung nền của lúc nổ không đen.** Quầng tím phủ hơn nửa khung hình. Thiếu nó thì đủ mọi lớp mà vẫn trông như hình dán.
- **Khói gần đen vẽ bằng `alpha`** đè lên ánh tím. Dùng `add` cho đa số lớp là cháy trắng và mất khói; bản dùng được chỉ có khoảng một phần mười số lớp `add`.
- **Màu cam chỉ ở một lưỡi lửa** và vài tàn lửa. Đó là đối lập duy nhất của cảnh tím, đừng rải thêm.
- **Khung nổ không phải đảo màu.** Trông như âm bản, nhưng đảo màu cảnh dựng thì ra sọc và mảng ở chỗ khác hẳn. Dựng nó như một hình riêng.
- Các vòng trên sàn cắt nhau ở mọi khung: tách tờ theo màu (tím, lam, đen, hồng, cam), không theo từng vòng.
- **Ba vòng khóa xoay khác tốc độ** và trông lệch tâm về sau khi laser quét. Giữ chúng sát sàn, dời tâm; laser dùng chung đường dời đó.
- **Thứ tự vẽ đã đúng:** sương phía sau → vũng sàn → lửa, vòm đứng trên vũng → tia sét. Đổi chỗ lửa và vũng thì mép tối của vũng cắt mất chân lửa.
- Video không có người hay cạnh đứng để làm thước: tám viên đá văng rồi rơi đủ để giải camera (`camera.py fall`).

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| báo trùng hình 83–100% mà người dùng thấy khác hẳn | chỉ đo chỗ có và chỗ không, nền sáng choán khung thì luôn cao | đo đủ mép, nét nhỏ, mảng lớn, màu, sáng, quầng, đốm; xem ảnh cạnh nhau |
| từng vùng tự ghi `ok` hết | kịch bản điền sẵn `ok:true` | để máy đo quyết, `off` viết sau khi nhìn |
| dựng đủ 74 lớp rồi mới so | lỗi chồng lên nhau, không biết sửa đâu | xong một component thì so ngay |
| quầng lúc khóa đo thiếu dù mắt thấy có | nền sạch tính từ các ảnh vốn đã có quầng | khai `empty` |
| mười một múi lửa rời ra cục bông | hình trong video là một khối bị cắt khe | một khối chung khoét khe bằng nhiễu, thêm lớp khe tối; (KN: lần đó đã dùng mặt cầu mang phim) |
| vân rìa bằng nhiễu không bao giờ trùng | vị trí vân là ngẫu nhiên | `edge` chạy phim |
| xoay ra có hai bộ vòng khóa, một bộ dựng đứng | phim laser ôm nửa sau của vòng | mỗi điểm ảnh một lớp; xem từng lớp một mình |
| tấm sáng dựng 90° trên vũng trắng | thêm ụ sáng để góc thấp đỡ dẹt, và tấm sương ôm nửa sau của vũng | bỏ ụ sáng, trả vũng về sàn |
| đo đi một vòng 0 lỗi mà người dùng gửi ảnh hỏng | phép đo gộp cả component | cổng `solo` |

## Chỗ chưa giải được

- Quầng lúc khóa mới bằng 0,4–0,8 lần video ở năm khung.
- Khói và rãnh sóng mềm hơn video 2–3 px: phim lấy từ hình gốc nhỏ rồi trải lên mặt nghiêng.
- Lửa, khói, quầng quay theo camera nên đi vòng quanh thấy cùng một dáng. Video một góc không cho biết lưng chúng ra sao.
