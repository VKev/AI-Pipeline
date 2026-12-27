# zone: vùng chiêu, bão, vòng lửa

**Loại:** Kiến thức về tình huống này. Giây và số lớp trong bảng là Kinh nghiệm từ mẫu và thư viện: điểm xuất phát, chỉnh theo ref.

Một nơi **đang có hiệu lực**: thấy biên, thấy bên trong đang chạy, vẫn thấy người. Ba pha riêng: mở `expand`, giữ `scroll` + `rise`, đóng `implode`.
Mẫu: `zone-realistic`, `zone-stylized`.

## Biến thể

| Biến thể | Motion lúc giữ | Khác gì | Recipe |
|---|---|---|---|
| Vùng phép, sân chiêu | `scroll` nền, `rise` đốm | – | `zone-spawn` → `zone-loop` → `zone-end` |
| Ấn, dấu trên đất | `spin` chậm hai vòng ngược chiều | vân rõ, ít hạt | `zone-seal` |
| Bão, lốc | `swirl` nhiều tầng, trong nhanh hơn ngoài | `helix`, `wall-ring-sweep`; mảnh cuốn theo | `zone-storm` |
| Vòng lửa, đất cháy | `billow` + `rise` lửa dọc biên | ánh hắt chập chờn; xem [ambient.md](ambient.md) | `zone-flame-ring` |
| Đầm độc, axit | `drift` hơi, bong bóng `pop` thưa | nền `scroll` rất chậm, mép `erode` | – |
| Vùng hồi máu | `rise` đốm, `breathe` viền | dịu, không tường | – |
| Mưa tên, mưa đá | `stab` từ trên xuống, lệch nhịp | mỗi phát kèm một [hit.md](hit.md) nhỏ | – |
| Hố hút | `converge` + `swirl` | `scroll` vân hướng vào tâm | – |
| Lốc xoáy, vòi rồng | cả khối theo một `winds` | mặt phễu có gờ, **thân chồng ba bốn tầng lọn cùng chiều, tầng trong chậm, sợi ngoài nhanh**; dải gió và dòng bụi quanh chân dùng `band`, không dùng tấm quay về camera có vẽ sẵn chỗ cong; siết rồi nổ thì đổi `keys`. Xem [wind.md](../wind.md) | – |

## Nhịp
Lốc xoáy không theo nhịp dưới đây: dựng, xoáy đủ cỡ, nổ, tan, mốc giây ở [experience/tornado.md](../experience/tornado.md#nhịp-khi-ref-chỉ-có-ảnh-tĩnh). Mở xong trong 0,2 s để người chơi biết biên thật. Lúc giữ, đổi nhẹ và chậm: mắt cần quay lại nhìn nhân vật. Đóng nhanh 0,2 s kèm một lóe nhỏ; có thể báo sắp hết bằng cách viền nhấp nháy ở giây cuối.

## Lớp

| Lớp | Motion | Hình · shader | Texture realistic / stylized | Sống |
|---|---|---|---|---|
| Nền, tối | `expand` `scroll` `implode` | `plane` ground · erosion | `glow-02` + `real-flow` / `glow-12` + `noise-05` | cả vùng |
| Hoa văn chảy | `scroll` | `plane` ground | `real-caustic` / `noise-01` | cả vùng |
| Viền | `expand` `breathe` | `flat-ring-thin` | `real-shock` / `mask-22` | cả vùng |
| Tường thấp, ẩn mặt trước | `expand` `scroll` | `wall-ring-straight` | `mask-15` + `real-flow` / `strip-01` | cả vùng |
| Đốm | `rise` `drift` | quad billboard, sinh đều | `real-ember` / `flash-06` | .8–1.3 s |
| Sóng mở, lóe đóng | `expand`; `pop` | như [slam.md](slam.md) | | .2–.35 s |

## Đổi theo phong cách
Realistic: nền gần như trong suốt, biên bằng bụi, sương hoặc ánh sáng. Stylized: nền mảng đặc hai tông, viền sáng nét.

## Lỗi hay gặp
- Ba pha gộp một effect dài cố định: gameplay đổi thời lượng là hỏng. Tách ba effect, pha giữ lặp được.
- Giữ mà vẫn `burst`, lóe liên tục: mỏi mắt, che đòn đánh.
- Lốc, vòi rồng: soát thêm các lỗi ở [experience/tornado.md](../experience/tornado.md#lỗi-đã-gặp).
- Tường cao kín: không thấy ai bên trong. Tường dưới 1 m hoặc alpha dưới .5.
