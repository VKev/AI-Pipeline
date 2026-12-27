# An toàn, dễ chịu, chi phí

**Loại:** Kiến thức.

Đọc khi effect có chớp, âm bản, rung, hoặc khi chuyển sang engine cho máy yếu.

## Chớp nháy

- **Không quá ba lần chớp trong một giây.** Đây là ngưỡng của [WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) cho người nhạy cảm ánh sáng. Một lần chớp là một cặp sáng lên rồi tối lại, chênh từ 10% độ sáng tối đa, phủ một vùng lớn của tầm nhìn. Chớp đỏ đậm nguy hiểm hơn chớp trắng. `check` đếm số hiệu ứng chớp, không thay được một phép thử chuyên dụng trước khi phát hành.
- Chiêu bấm liên tục được thì tính cả các lần bấm chồng nhau, không chỉ một lần.
- Đổi chớp trắng thành **nâng sáng 30–50%** thì vẫn giữ được nhịp mà nhẹ mắt hơn nhiều.
- Game phải có nút giảm chớp và giảm rung. Trang web theo `prefers-reduced-motion`: runtime tự bỏ âm bản, hai tông, chớp, vạch và rung.

## Dễ chịu

- Tách màu trên 1% chiều cao khung thì chữ bắt đầu khó đọc. Giao diện phải vẽ **sau** hậu kỳ.
- Rung bằng cách dời camera thấy êm hơn xoay camera. Xoay thì dưới một độ.
- Người chơi đang ngắm thì đừng ép khung, đừng nhòe giữa khung.

## Chi phí

| Loại | Giá | Máy yếu |
|---|---|---|
| âm bản, chớp, hai tông, tối góc, tông cảnh, hạt nhiễu | gần như không | dùng được |
| tách màu | ba lần đọc ảnh | dùng được |
| nhiễu rìa, vạch | vài lần tính nhiễu mỗi điểm ảnh | thay bằng một texture nhiễu |
| sóng méo | một lần đọc ảnh, thêm bước chép khung hình | hạn chế số vòng cùng lúc |
| nhòe tỏa tâm, nhòe cả khung | mười sáu lần đọc ảnh | giảm còn tám, chạy ở nửa cỡ |
| bloom | nhiều lượt thu nhỏ và phóng to | giảm số bậc |

Trên GPU di động, mỗi lượt hậu kỳ riêng là một lần chép cả khung hình. Gộp mọi loại vào **một** lượt như runtime đang làm, và tắt hẳn lượt đó khi không có hiệu ứng nào đang chạy.

## Sang engine

| Loại | Unity URP | Unreal |
|---|---|---|
| tách màu, tối góc, tông cảnh, hạt nhiễu, bloom | Volume override có sẵn, script kéo `weight` theo curve | Post Process Volume, kéo `Blend Weight` theo curve |
| âm bản, hai tông, nhiễu rìa, sóng méo, vạch, nhòe tỏa tâm | Full Screen Pass Renderer Feature với một material | Post Process Material trong Blendables |
| rung, ép khung | Cinemachine Impulse hoặc script | Camera Shake |
| khựng, chậm nhịp | đổi tốc độ của người đánh và người bị đánh, hoặc `Time.timeScale` | Custom Time Dilation hoặc Global Time Dilation |

Tên tính năng đổi theo phiên bản, kiểm lại trong tài liệu của đúng bản engine đang dùng.
