# Phong cách realistic

**Loại:** Kiến thức.

Đọc khi phong cách là realistic, hoặc khi không có dấu hiệu nào về phong cách.

Hiệu ứng trông như **máy quay ghi lại được**: chất khí, nhiệt, vật rắn, ánh sáng. Phần này là kiến thức chung về vật lý và cách làm quen dùng, không đo từ bộ dữ liệu nào.

Mẫu: `assets/templates/*-realistic.json`. Texture: nhóm `real-*`. Mẫu cũng là nền trung tính khi chưa biết phong cách.

## Luật

1. **Mép mềm, nhiều tầng xám.** Khói có vùng sáng phía đèn, vùng tối phía khuất. Hai ba tông phẳng là đã sang stylized.
2. **Lửa có nhiệt độ.** Màu đi theo nhiệt: trắng vàng → cam → đỏ sẫm → khói. Một dải màu theo tuổi trên cùng một cụm, không phải lớp lửa tắt rồi lớp khói hiện.
3. **Add chỉ cho thứ phát sáng** (lóe, tia, quầng, lửa mỏng). Khói, bụi, lửa dày là alpha hoặc premultiplied.
4. **Vật chất nhận ánh sáng cảnh.** Khói và bụi nhân ánh sáng môi trường; vụ nổ rọi đèn thật lên xung quanh 0,1–0,4 s.
5. **Ít hình tượng trưng.** Không sao, không vòng nét; sóng xung kích là bụi bị đẩy và không khí méo.
6. **Quy mô quyết định tốc độ.** To gấp bốn thì chậm gấp hai. Vụ nổ lớn mà nhanh là đọc ra mô hình.
7. **Chi tiết tới từ nhiều tầng cỡ**: khối lớn, cụm vừa, mảnh nhỏ, bụi li ti. Thiếu tầng nhỏ là trông rẻ tiền dù khối đẹp.

## Số để bắt đầu

| Thứ | Số |
|---|---|
| Lóe | 1–3 khung, chỉ khung đầu cháy trắng |
| Cầu lửa (bán kính 2 m) | sáng 0,3–0,5 s, thành khói xong lúc 0,8–1,2 s |
| Khói nổ | sống 2–5 s, nở thêm 30–60%, bốc 0,5–1,5 m/s |
| Bụi đất | bung xong 0,15 s, nằm lại 1–3 s |
| Tia kim loại | 8–20 m/s, rơi theo 9,8 m/s², sống 0,3–1 s, vệt dài theo tốc độ |
| Flipbook khói, lửa | 36–64 ô, có trộn ô; 6–12 cụm lệch pha và lật ngẫu nhiên |
| Bậc sáng HDR | khói theo ánh sáng cảnh; lửa 3–12; lóe 40–120 |

## Kỹ thuật làm nên chất thực

- **Trộn ô flipbook**: `frame.blend`, 36 ô trở lên.
- **Mép mềm khi chạm vật rắn** (`soft`) cho khói, bụi, quầng sát đất.
- **Sáng tối của khói**: nướng vào texture theo một hướng đèn như `real-smoke`, `real-dust`.
- **Méo không khí** quanh lửa, đầu nòng, sóng nổ: trang chưa có lớp khúc xạ; thay bằng quầng mỏng gợn (`params.flow`) 0,1–0,5 s.
- **Đèn điểm** (`lights`) ngắn cho lóe và nổ, tắt trước khi khói tan.
- **Lớp nằm sàn** cho vết cháy, vết nứt, ở lại vài giây sau effect.

## Từ mẫu stylized sang realistic

| Phần | Đổi thành |
|---|---|
| Sao nổ, gai, đĩa tối | bỏ; thay bằng tia, mảnh và bụi của vật liệu bị trúng |
| Cung chém đặc | vệt mờ mảnh `real-smear`, alpha dưới .8, hoặc chỉ méo không khí |
| Vòng nét | `real-shock` alpha .3–.6, hoặc vòng bụi `real-dust` |
| Khói 2 tông tan mép cứng | `real-smoke`, `real-dust` với `frame.blend`, ra bằng `fade` + nở |
| Màu bão hòa | hạ bão hòa thân, chỉ giữ ở lõi; phép thuật vẫn được có màu nhưng rọi sáng ra cảnh |

## Soát riêng
- Dừng ở một khung bất kỳ: không có mép răng cưa hay mảng phẳng to hơn một phần tư khối khói.
- Hai cụm khói cạnh nhau không cùng ô flipbook và cùng góc.
- Tắt lớp add: vẫn hiểu chuyện gì xảy ra nhờ khói, bụi, mảnh.
- Đặt trong cảnh tối và cảnh nắng: khói đổi sáng theo cảnh.
