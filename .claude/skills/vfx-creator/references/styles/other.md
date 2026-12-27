# Phong cách khác

**Loại:** Kiến thức.

Đọc khi phong cách là pixel, hologram, sci-fi sạch hoặc casual.

Cùng cách làm: lấy mẫu của tình huống, giữ motion và nhịp, thay hình theo bảng. Đây là hướng dẫn chung, không đo từ dữ liệu.

## Semi-real, nửa thực nửa vẽ
Nền là mẫu `realistic`, thêm một lớp dáng rõ của `stylized` cho khoảnh khắc chạm.
- Khói mềm nhưng ít tầng xám hơn (4–5 tông), khối gọn hơn.
- Cung chém: `real-smear` cho thân, thêm một mép nét. Lóe: `flash-02`, `flash-09`, `flash-15`.
- Màu bão hòa ở lõi và thân, khói nghiêng về màu của chiêu.
- Tỉ lệ dễ dùng: hình tượng trưng ở 0–3 khung đầu, vật chất thật ở phần còn lại.

## Pixel, retro
- Vẽ ở lưới pixel của game, phóng bằng nearest; tắt lọc, tắt mip, tắt bloom hoặc bloom rất nhẹ.
- 8–15 fps, **không trộn ô**, không xoay tự do: xoay theo bước 45° hoặc vẽ sẵn từng hướng. Cỡ đổi theo bậc nguyên.
- Tan bằng dither hoặc bớt pixel, không alpha mờ. Bảng màu 3–5 màu mỗi effect.
- Motion giữ id, nhưng curve lượng tử: `expand` là 4–6 cỡ vẽ sẵn, `cool` là đổi bảng màu, `sweep` là flipbook 3–5 ô.
- Hạt lẻ bám lưới pixel khi vẽ, không khi tính.

## Hologram, sci-fi sạch
- Hình học được phép đều: vòng, lưới lục giác, vạch, góc vuông. Nét mảnh 1–2 px, khoảng trống nhiều.
- `scroll` vạch quét, `jitter` + `pop` để bật và lỗi hình, `sweep` quanh vòng, `fill` theo ô rời thay cho liền.
- Texture: `strip-12`, `mask-25`, `mask-28`, `mask-29`, `noise-25`…`27`, `flip-hit-14`.
- Một màu chính, một màu nhấn; add trên nền tối, alpha có viền trên nền sáng. Ra bằng thu về một đường ngang rồi tắt, hoặc vỡ thành ô vuông.

## Casual, mobile vui nhộn
- Ít lớp (2–5), hình to, bo tròn, nảy: `pop` với vượt đà 15–25% rồi về, `ballistic` cho xu, sao, giấy màu.
- Màu sáng, nền tối dưới lõi rất nhẹ; không khói bẩn, không máu.
- `real-glow` hoặc `glow-*` mờ phía sau, vòng `glow-14`, sao `flash-01`.
- Đọc được ở 80 px: soát trên màn hình điện thoại thật.

## Tối giản, chỉ gợi
- Một motion chính, một lớp, cùng lắm hai. Bỏ hết tàn dư.
- Dùng khi màn hình đông hoặc effect lặp hàng chục lần mỗi giây.

## Phong cách không có ở đây
Viết ra sáu ô rồi thay vào mẫu: **dáng** (hữu cơ, hình học, vẽ tay), **số tông**, **mép** (cứng, mềm, dither), **bão hòa và khoảng sáng**, **nhịp khung** (mượt, 12 fps, 8 fps), **lượng tàn dư** (0, ít, nhiều). Lấy giá trị từ nhân vật và cảnh của game, vì VFX phải thuộc về cùng một thế giới với chúng.
