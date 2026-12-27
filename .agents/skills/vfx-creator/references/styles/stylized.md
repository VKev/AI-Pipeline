# Phong cách stylized, anime, vẽ tay

**Loại:** Kiến thức. Số trong bảng là Kinh nghiệm từ thư viện của một game đấu trường anime.

Chỉ đọc file này khi bước 1 ra stylized. Số ở đây đo từ 409 effect (2767 lớp) của một game đấu trường anime; dùng làm điểm xuất phát, không phải chuẩn cho mọi game stylized.

Mẫu: `assets/templates/*-stylized.json`; vụ nổ vẽ tay 23 lớp: `assets/web/example.json`. Toàn bộ 55 recipe trong `assets/recipes/` là stylized.

## Luật gốc: nét tay làm nên stylized

Đứng trước mọi con số bên dưới. Timing, HDR, shader đúng hết mà hình là hình học thì vẫn ra đồ họa vector, chưa ra stylized.

- **Hình méo và lệch.** Mỗi khối phình một bên, thắt một bên, đường bao gợn như tay kéo. Không ghép khối từ hình tròn, tam giác, hạt thoi đều.
- **Viền dày mỏng khác nhau.** Chỗ dày, chỗ mảnh, có chỗ mất hẳn. Viền đều quanh hình đọc ngay ra là máy vẽ.
- **Mảng bên trong có dáng riêng.** Lưỡi liềm, giọt, ngọn có mũi; không phải các vòng đồng tâm hay gradient tròn.
- **Mỗi loại có nét của nó.** Gai: chân xòe, thân cong, mũi kéo dài. Tia: kim lệch, một đầu tù. Vệt khói: uốn lượn. Vòng: có chỗ hở và đuôi chồng. Khói tàn: dải móc câu.
- **Không lặp một hình.** Vẽ nhiều nét khác nhau vào một lưới ô rồi chia cho từng hạt.
- **Tan cũng theo nét.** Lòng tối tan trước, để lại các mảng trăng khuyết; không thủng lỗ li ti đều khắp.
- **Màu đo từ ref.** Lấy số ở lõi, thân, viền của từng ảnh, vì viền đổi màu theo tuổi (mận lúc nóng, nâu đen lúc nguội).

Có ảnh ref thì đồ nét từ ref, đừng đoán: mục "Đồ nét từ ảnh ref" trong [../textures.md](../textures.md).
**Đạt khi** tô đặc bóng từng hình bằng một màu, đặt cạnh ref, không chỉ ra được hình nào là hình tròn, tam giác hay hạt thoi.

## Sáu luật

Áp cho tình huống có cú chạm: slash, hit, explosion, muzzle, slam. `page.py check` tự chấm sáu luật khi effect ghi `"style": "stylized"` và thuộc nhóm này.

1. **Khung đầu đã đủ sáng, đủ hình.** 78% sprite và 86% cung chém hiện nguyên ngay khung 0. Lớp cần nở (vòng, dome) sinh ra ở 30–50% kích thước rồi bung nhanh, chậm dần.
2. **Vào nhanh, ra bằng cách khác.** Lớp rời màn hình bằng tan theo nhiễu, flipbook vỡ mảnh, co lại, hoặc nguội màu; alpha giảm đi kèm chứ không đứng một mình.
3. **So le tuổi thọ.** Lóe 0.1–0.2 s, thân 0.2–0.5 s, tàn dư 0.6–1.5 s. Sinh gần như cùng lúc (lệch 0–0.12 s), chết lần lượt.
4. **Texture xám, 2–3 tông. Mép cứng khi không có ref; có ref thì theo số đo.** Bước Texture ghi `soft` cho từng part: mép 1–2 px thì cắt cứng, từ 3,5 px thì phải mềm, dù cả game là stylized. Trong một video hai loại thường nằm cạnh nhau, và áp mép cứng cho tất cả làm khung hình gắt gấp rưỡi ref. Màu nằm ở HDR của hạt, nên một texture dùng được cho mọi nhân vật. Đó là lối anime mảng phẳng. Ref vẽ tay kiểu tranh (nhiều sắc trong một nét, mép sắc mép mất) thì vẫn xám nhưng nhiều bậc hơn, mỗi bậc là một sắc trên dải màu, xem [../stylized-painting.md](../stylized-painting.md).
5. **Alpha blend là mặc định** (79% lớp). Add-alpha dành cho glow. Lớp tối cũng là một lớp: 35% effect có lớp gần đen để tôn lõi sáng.
6. **Một họ màu, ba bậc sáng (HDR):** nền tối dưới 1, thân 1–30, lõi từ 55 trở lên (trung vị 165). Đây là tỉ lệ giữa các lớp, chỉnh lại theo tonemap của game.

## Từ mẫu trung tính sang stylized

| Phần | Đổi thành |
|---|---|
| Cung | hai tông, đuôi rách: `slash-*`, erosion số mũ 0 |
| Lóe | sao, thoi: `flash-*`, co và tan thay cho mờ |
| Khói | ít cụm, to, hai ba mảng: `puff-smoke`, `smoke-05`, `smoke-06`; mép cứng |
| Lửa | mảng đặc theo dải: `puff-fire`, `flip-misc-06` |
| Tia | lá, kim lệch, alpha: `spark-*`, `puff-needle` |
| Thêm | đĩa tối sau lõi, gai flipbook `flip-hit-*`, vành gai `strip-01`, sao lấp lánh |

## Có ảnh ref

Theo [../match-ref.md](../match-ref.md): khai từng vùng, vẽ hoặc nhấc nét, chấm bằng `style.py match`. Nét vẽ giữ sạch, mọi độ mờ để shader.

## Soát riêng
- Không có quầng, nhòe nào nằm trong texture. Tắt `halo`, `blur` đi thì còn lại nét sạch.
- Phóng 300%: lòng nét sạch, nét to nhỏ rõ, bậc sáng hơn có đổi sắc. Thấy sợi đều như vải thì vẽ lại.
- Có mảng lớn và khe tối, không chỉ có nét nhỏ. Đo bằng `look.py detail`.
- Hình nào còn tròn đều, thẳng đơ, lặp lại thì vẽ lại trước khi chỉnh số.
- Khung 5–8: thân đang vỡ thành mảnh, không mờ đều.
- Khung 12–18 của slash, hit, muzzle: chỉ còn tàn dư tối.
- Thu ảnh về 64 px: bóng dáng vẫn nhận ra.
