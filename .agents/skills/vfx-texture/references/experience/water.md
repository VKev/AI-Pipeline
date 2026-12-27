# Kinh nghiệm: vẽ bọt và nước văng

**Loại:** Kinh nghiệm. **Nguồn:** một nhát chém nước hai vòng, stylized, dựng theo video ref.

**Đọc khi** part là bọt, nước văng hoặc chất lỏng khác bị xé ra (`shape: splash`). Cách đọc nét mảnh và cách chia tờ dùng cho mọi mảng rời nằm ở [shapes.md](../shapes.md#mảng-rời-và-nét-mảnh-lấy-từ-video).

Mảnh nước văng: chuỗi mảnh gai cạnh lõm, nối nhau bằng cổ hẹp, 6 bước từ liền tới rời. Nút tròn nối dây đọc thành xương, rễ cây. Mảnh cạnh lồi đọc thành giấy vụn. Ref rõ thì lấy dáng thẳng từ ref: `../vfx-creator/scripts/trace.py bits`. Các ảnh lát và ảnh hình sinh bằng `../vfx-creator/scripts/water.py`. Ref là chuỗi ảnh thì đọc trước mục [Mảng rời và nét mảnh lấy từ video](../shapes.md#mảng-rời-và-nét-mảnh-lấy-từ-video). Ref là video thì ghi vào kế hoạch: mỗi mảng lớn một dáng riêng theo dõi qua các khung (`foam.py` của vfx-creator), đếm mảng lớn và mảnh nhỏ riêng nhau, kể cả bọt dưới chân và quanh tay cầm.

- **Lòng mảng kém sáng là khe hở**, không phải màu xám. Thiếu 20% sáng thì mở khe mảnh chiếm 20% diện tích, kéo dọc hướng bay, đúng chỗ ref tối hơn. Tô xám đều thì ra giấy mờ, tô trắng đặc thì ra giấy bìa.
- `outline` nói: mấy mảng đặc, mấy lỗ, cổ thắt ở đâu, sợi mảnh nhất mấy điểm ảnh gốc, vụn cách mép bao xa.
