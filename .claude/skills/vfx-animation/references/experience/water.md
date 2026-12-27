# Kinh nghiệm: một mảng bọt xé dần

**Loại:** Kinh nghiệm. **Nguồn:** một nhát chém nước hai vòng, stylized, đo trên video ref.

**Đọc khi** part là nước văng, bọt hoặc chất lỏng khác bị xé ra. Cách đo đời của **mọi** mảng rời nằm ở [read-life.md](../read-life.md). Số ở đây là của nhát chém đó: ref khác thì đo lại bằng `life.py`.

Ref nhìn mượt vì giữa hai khung vẫn là **một** mảng. Đo trên video chém nước: 62–67% số bước vẫn là hình cũ sau khi dời và uốn, mỗi khung dời 6–8 điểm ảnh gốc, mỗi khung mất chừng một nửa diện tích, mảng sống giữa 3 khung.

| Việc | Đúng | Sai hay gặp |
|---|---|---|
| nối hai khung | `vectors`: hình cũ trôi tới, hình mới trôi lui, gặp nhau rồi mới cắt mép | trộn mờ hai ô: hai hình chồng nhau, mép nhòe rồi béo |
| hiện ra | mọc từ lõi trong chưa đầy một khung, nhiễu khoét quanh | phóng to từ 0: ra con dấu nở |
| giữa đời | lỗ rộng ra, cổ thắt lại, ngọn đi trước gốc | xoay cả tấm |
| biến mất | cổ đứt trước, sợi mảnh dần, còn vụn rồi hết | mờ alpha cả mảng cùng lúc |
| trong lòng | khe mảnh dọc hướng bay, khe trôi cùng mảng | trắng đặc: đọc ra giấy; khe đứng yên: đọc ra lưới dán |
| so với ref | thu bản dựng về cỡ điểm ảnh gốc rồi mới so bề dày | so ở ảnh đã phóng: tưởng ref dày, vẽ béo |

Nhiễu tan (`dissolve`) chỉ giữ việc nhỏ ở đầu đời. Lỗ và chỗ đứt của ref có chỗ cố định, để nhiễu quyết định thì mảng nào cũng vỡ lốm đốm như nhau.
