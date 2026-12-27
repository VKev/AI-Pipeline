# Kinh nghiệm: lốc xoáy

**Loại:** Kinh nghiệm. **Nguồn:** một lốc xoáy stylized dựng rồi nổ tan, theo ảnh ref tĩnh.

**Đọc khi** dựng lốc, vòi rồng, cột gió. Khóa `winds`, `shell` và cách dựng ở [wind.md](../wind.md), vì sao thân phải chạy nhiều tầng ở `../vfx-motion/references/whirl.md`.

## Nhịp khi ref chỉ có ảnh tĩnh

Người dùng nói giây nào thì theo giây đó. Chưa nói thì bắt đầu từ thứ tự đã được chọn trước đây: bắt đầu xoáy, xoáy đủ cỡ 3 giây, nổ, tan. Mốc đã dùng: 0–1 s dựng từ chân lên, 1–4 s xoáy đủ cỡ và siết lại từ 3,4 s, nổ ở giây 4, tan hết ở giây 7. Chỉ con số 3 giây là do người dùng nêu, các mốc còn lại là đề xuất: báo là giả định.

## Lỗi đã gặp

- Lốc quay cả tấm một tốc độ: nhìn ra nón sơn trên bàn xoay. Tách tầng, xem `shell.flow` ở [wind.md](../wind.md).
- Cuộn bụi quanh chân vẽ sẵn liềm cong rồi cho quay về camera: góc ref đẹp, xoay 60° là mỗi cụm một ngả. Cụm tròn cộng dải `band`.
- Nổ xong bụi chạy tỏa tia thẳng: mất chiều xoáy. Cho luồng bụi quét vòng theo gió cũ rồi mới rách.
