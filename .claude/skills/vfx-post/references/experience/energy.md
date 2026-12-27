# Nổ năng lượng, laser khóa mục tiêu

**Loại:** Kinh nghiệm.
**Nguồn:** một video tham khảo 1280 × 678, 30 khung mỗi giây: laser đỏ khóa mục tiêu trên sàn, một vật phóng tím lao xuống, nổ tím hồng. Phong cách vẽ tay pha phát sáng, nền tím đen gần như trống.
**Đọc khi:** effect là năng lượng, laser, phép thuật nổ trên nền tối.

Phần chung: [choose-effect.md](../choose-effect.md), [measure.md](../measure.md).

- Hai lực được dùng hiệu ứng màn hình: **khóa mục tiêu** và **chạm**. Lúc vật phóng đang bay thì khung hình sạch hẳn, nên cú chạm mới bất ngờ.
- Lúc khóa: vân tròn đỏ lam chỉ ở vòng ngoài của khung, đỏ nằm trong, lam nằm ngoài, cách nhau 2,9% chiều cao khung. Bật trong ba khung, rút trong khoảng 1,3 s. Giữa khung không có gì, nên vòng khóa vẫn đọc rõ. Góc khung chìm về đen cùng lúc.
- Lúc chạm: đúng **một** khung âm bản, một khung sau khi vật phóng chạm sàn. Nền đen thành vàng ở gần tâm, hồng ở rìa; lõi trắng và tia tím **không** bị đảo.
- Sau nổ: tách màu rất nhẹ, lam nằm ngoài đỏ 0,3–0,9% chiều cao khung, rút theo lửa trong khoảng 1,5 s. Mắt đọc ra "không gian còn bị bẻ" mà không gọi tên được.
- Camera đứng yên suốt. Độ nặng đến từ khung âm bản và vòm trắng, không cần rung.
- Bộ ảnh ref chọn lọc có đúng một ảnh trúng khung âm bản. Không đo trên video thì rất dễ tưởng đó là chớp trắng.
- **Lúc dựng, đừng làm khung âm bản này bằng `invert`.** Đã thử: đảo màu cảnh dựng thì sọc và mảng rơi vào chỗ khác hẳn video, vì hình bên dưới của video không hiện ra ở khung nào để dựng cho đúng. Bản đạt vẽ khung đó như một hình riêng trong cảnh. `invert` vẫn hợp khi không cần khớp từng khung với ref.
- Vân ở rìa cần khớp vị trí thì cho `edge` chạy phim (`tex`, `grid`, `t0`, `fps`); nhiễu chỉ cho đúng chất, không cho đúng chỗ.
