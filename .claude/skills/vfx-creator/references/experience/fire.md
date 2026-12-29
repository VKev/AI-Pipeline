# Kinh nghiệm: lửa stylized, mũi tên lửa

**Loại:** Kinh nghiệm. **Nguồn:** một video 12,7 giây, 1280 × 720, 30 khung mỗi giây, lửa vẽ kiểu anime trên sàn ca rô tối, gồm bốn đòn: ba phát tên, tụ lực thả ba cầu lửa, lao chém, nổ đất. Dựng ba lần. Hai lần đầu trượt vì phân tích sai, không phải vì chỉnh chưa tới.

**Đọc khi** effect là lửa vẽ tay có viền gọn, lõi kem, rìa đỏ. Cách đo nằm ở [match-ref.md](../match-ref.md) và `../vfx-texture/references/from-video.md`, ở đây chỉ có số.

## Màu: cả effect một đường

Mọi mảng lửa, ở mọi đòn, nằm trên **một** đường màu. Biết kênh lục là biết hai kênh kia:

| Lục | 80 | 110 | 140 | 170 | 200 | 230 | 245 |
|---|---|---|---|---|---|---|---|
| Đỏ | 227 | 249 | 252 | 253 | 253 | 253 | 253 |
| Lam | 51 | 62 | 78 | 99 | 128 | 174 | 210 |

Màu trên là màu **đã lên màn hình**, sau bloom và nén tông. Dải màu trong shader phải dò ngược bằng vòng dựng, chụp, so ([cách làm](../match-ref.md#dò-dải-màu-khép-vòng)). Chép thẳng số này vào dải thì ra nhạt và bệt.

Màu nguội theo **chỗ đứng**, không chỉ theo tuổi: hai mảnh cùng tuổi, mảnh sát tâm nổ còn kem, mảnh ngoài rìa đã đỏ sẫm.

## Quầng

Phần sáng thêm theo khoảng cách tới mép hình, đo ở cú trúng, chém, nổ: cùng một đường cong. Vậy là bloom, không phải lớp quầng riêng.

| Cách mép (px) | 3 | 8 | 14 | 22 | 32 | 45 | 65 |
|---|---|---|---|---|---|---|---|
| Sáng thêm (kênh đỏ, tuyến tính) | .86 | .50 | .32 | .21 | .13 | .08 | .04 |

`bloom` của effect là .25. Mức quen dùng .03–.11 thiếu quầng ở 42 trên 100 khung.

## Từng part

| Part | Thật ra là | Dựng |
|---|---|---|
| sao bốn mũi lúc trúng | một ô, mỗi cú bị nhiễu bẻ 4 px | một texture đã duỗi cộng nhiễu bẻ |
| vành lửa quanh cầu | ba nhiễu: cắt lỗ, tô màu, bẻ mép; mỗi cái một tốc độ | `params.noise` có `colour`, `edge` |
| hai vòng tụ lực | hai đường lệch tâm, nét mảnh | `params.rings`, một tấm, không texture |
| vầng tia quanh vành | tia vót nhọn, đổi chỗ chậm | `params.rays` |
| đốm cam ở tay lúc cầu bay | quầng mềm, tia đổi hướng mỗi 7–13 khung, một vệt ngang; rất mờ nên dễ bỏ sót | trừ khung sạch mới thấy; `fall` có `fallCore`, tia là vệt thoi mềm |
| đĩa xám trên sàn trước lúc bung | ba đĩa kính lồng nhau, mép ngoài gọn | trừ khung sạch mới thấy; nằm sàn, `under: true` |
| thân mũi tên | sao chổi mềm; than rỗng nằm trước nó và ở lại | hai part |

## Méo nền

| Chỗ | Nền dời xa nhất | Khung | `radius` | `amount` |
|---|---|---|---|---|
| dây cung bật | 14 px ở bán kính 112 px, hết ở 250 | 7 | .36 | .015 |
| cú trúng | 10 px ở 157 px, còn 2 ở 340 | 4 | .52 | .013 |
| vòng lửa bung | đọc bằng mắt | 3 | .40 | .019 |

## Lỗi đã gặp

| Thấy | Vì | Sửa |
|---|---|---|
| vành lửa sạch, thiếu mảng đen | coi nhiễu chỉ để cắt | thêm nhiễu màu, tốc độ riêng |
| viền lửa cứng như giấy cắt dù texture mềm | chỗ bán trong suốt của màu HDR bị cháy thành đặc | `params.softEdge` |
| tia lửa cong theo | méo đặt sau khi đã vẽ lửa | chỉ bẻ nền, người và lớp `under` |
| chấm sáng ở đầu tên bay lệch | chấm có đường bay riêng | dùng chung đường và giờ của tên |
| cú nổ phẳng dù màu đúng | thiếu gai đen đứng trước lửa, khói đỏ giữa các lưỡi, khói tối trên sàn | thêm ba lớp đó, đo lại bằng `bands.py` |
| cầu lửa nửa đen nửa kem | hai cầu lệch nhau hai khung bị cắt chung một ô | tách hai part, dùng chung ô, lệch giờ |
| khói mềm mà nhìn như giấy cắt | mép nhòe của màu HDR cháy thành đặc | `params.softEdge` cho khói |
| quầng quanh mũi tên màu cam, cụt sớm | lõi `hdr` quá cao, bloom lấy màu lõi | hạ `hdr` còn .3–.4, thêm dải quầng đỏ rộng gấp 4 |
| lớp quầng hiện thành tấm chữ nhật | họ `energy` đọc tông ở kênh xám, không ở alpha | vẽ quầng xám dần về đen |
| rìa vụ nổ vẫn kem | màu chỉ theo tuổi | `params.heat`, `hearts` |
