# Đòn điện, gồng rồi bắn

**Loại:** Kinh nghiệm.
**Nguồn:** một mũi tên năng lượng, video 1280 × 714, 30 khung mỗi giây, một góc máy đứng yên lúc gồng, giật ở cú bắn.
**Đọc khi:** hạt sáng của cú bắn trông dài và mềm hơn lúc trước đó, hoặc effect có pha gồng yên rồi bung.

- Lúc gồng 57 khung: khung hình sạch hẳn, không rung, không nhòe. Vệt lóe ngang qua lõi chỉ dính vào lõi nên là một lớp trong cảnh, không phải hậu kỳ.
- Lúc bắn, năm khung liền mỗi khung nhòe theo **một hướng riêng**. Vạch của mọi tia lửa trong khung song song nhau dù hạt bay khác hướng: 3° dài 15 px, 61° dài 17,5 px, 3° dài 12,5 px, 13° dài 10 px, −7° dài 10 px. Sang khung thứ sáu chỉ còn một phần ba số đốm kéo dài: hết nhòe cả khung. Đó là máy giật lúc phơi khung (`smear` đi cùng `shake`), không phải đuôi của từng hạt.
- `detail.py smear` của `vfx-texture` báo được bốn khung trong năm. Nó bỏ sót khung 61° vì thân tia và cánh hoa dài theo hướng khác lẫn vào phép đếm: khung nào 80% số đốm kéo dài mà không cùng hướng thì tự nhìn riêng các tia lửa ở xa.
- Hình lấy từ những khung đó **đã mang sẵn vết nhòe**. Dựng lại bằng chính hình đó thì đừng bật thêm `smear`, sẽ nhòe hai lần. Vẽ hình mới sắc nét thì mới bật.
- Chớp ở cú bắn không phủ khung: góc xa chỉ sáng thêm 1–2 mức trên 255. Nó nuốt màu xám của cảnh chứ không chỉ cộng sáng: kênh đỏ tụt xuống dưới mức nền. Dựng bằng một lớp `alpha` tối nằm **dưới** lớp cộng sáng, đặt trên thì nó ăn luôn ánh sáng.
