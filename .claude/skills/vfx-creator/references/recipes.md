# Recipe và giải phẫu từng vai

**Loại:** Kinh nghiệm từ thư viện của một game đấu trường anime.

Đọc khi muốn biết effect cùng loại của một game thật gồm những lớp nào, thứ tự và nhịp ra sao.

55 effect trích từng lớp từ **một game đấu trường anime**, tất cả là stylized. Phong cách khác thì đọc recipe để học bộ lớp, thứ tự và nhịp; hình, màu và cách tan lấy ở mẫu `realistic` và [styles/](styles/).

Mục: [Chọn recipe](#chọn-recipe) · [Quy mô theo vai](#quy-mô-theo-vai) · [Giải phẫu](#giải-phẫu) · [Thứ tự vẽ](#thứ-tự-vẽ)

## Chọn recipe

Lọc nhanh bằng `assets/recipes/index.csv` (cột `situation`, `motions`, `shapes`). Tình huống `ambient` không có recipe: dùng mẫu trong `assets/templates/`.

| Tình huống | Recipe | Lớp · nhìn thấy | Điểm cần học |
|---|---|---|---|
| slash | `slash-claw` | 11 · 0.6 s | một lớp nhân ba, lệch góc; lõi vàng 0.1 s, đỏ 0.2 s, xám 0.5 s |
|  | `slash-fire` | 8 · 0.3 s | lửa bám cung bằng flipbook và vòng phẳng |
|  | `slash-heavy` | 6 · 1.1 s | hai cung chồng, nền tối ở lại hơn 1 s |
|  | `slash-light` | 4 · 0.8 s | nền tối dài, thân hai tông, viền mảnh trễ 0.05 s, lóe ở đầu lưỡi |
|  | `spin` | 10 · 2.2 s | mesh quay thật kèm vòng đứng nở |
|  | `spin-wind` | 2 · 0.3 s | hai lớp là đủ cho một cú xoay nhẹ |
|  | `thrust` | 11 · 0.7 s | vòng nén xuyên dọc đường đâm, tia flipbook |
| hit | `hit-burst` | 7 · 0.3 s | gọn trong 0.3 s, dùng cho đòn liên tiếp |
|  | `hit-cut` | 13 · 0.6 s | tấm chéo và tia dài theo đường cắt |
|  | `hit-electric` | 3 · 0.6 s | ba lớp flipbook, tia điện ở lại 0.6 s |
|  | `hit-energy` | 8 · 0.9 s | vỏ dome cho đòn năng lượng |
|  | `hit-heavy` | 8 · 0.5 s | vệt kim xuyên theo hướng đòn, một vệt đen dài 18 m trong 0.1 s nằm dưới cùng |
|  | `hit-light` | 6 · 1.3 s | sao nổ, đĩa glow, vỏ dome nở, tia lá |
|  | `knockback` | 12 · 1.0 s | tấm nằm ngang dọc đường văng |
| explosion | `explosion` | 11 · 1.6 s | khối toon đặc nguội từ vàng sang xám, khói trễ 0.1 s |
|  | `explosion-energy` | 11 · 0.7 s | vòng đứng và dome, gần như không khói |
|  | `explosion-fire` | 13 · 1.3 s | dải đuôi mảnh vỡ mang lửa |
|  | `explosion-gas` | 17 · 2.5 s | 17 lớp mây, mờ chậm tới 2.5 s |
|  | `explosion-smoke` | 15 · 2.6 s | 10 lớp khói cuộn |
| muzzle | `muzzle` | 5 · 0.5 s | hit-flipbook 0.1 s, cung cuộn, tia phóng về trước |
|  | `muzzle-heavy` | 16 · 0.5 s | vòng đứng nở và dome cho súng lớn |
| projectile | `projectile` | 5 · 2.0 s | thân đặc, đuôi dải màu, vệt gió, lấp lánh thưa |
|  | `projectile-energy` | 2 · 1.1 s lặp | hai lớp sprite đứng yên so với thân |
|  | `projectile-rocket` | 3 · 2.0 s lặp | thân mesh và lửa đẩy |
| beam | `beam` | 3 · 1.5 s | sao ở gốc đổi góc liên tục mỗi 0.09 s, thân là mesh dây cuộn |
|  | `beam-body` | 6 · 2.0 s lặp | phần thân lặp, sáu lớp lồng nhau |
| slam | `ground-slam` | 25 · 2.0 s | vết nứt sống 1–2 s, vòng khói mặt đất, cột sáng, đá văng |
|  | `slam-fire` | 20 · 3.1 s | nứt nóng nguội dần, lửa quanh vòng |
|  | `slam-spikes` | 6 · 1.0 s | gai bằng tấm phẳng pivot chân |
| dust | `dust-land` | 3 · 0.8 s | khói, vòng gai bụi, cột bụi flipbook |
|  | `footstep` | 2 · 0.6 s | hai lớp là đủ |
|  | `leap` | 8 · 1.5 s | bụi vòng và cột bật lên |
| dash | `air-jump` | 2 · 0.8 s | vòng nằm ngang dưới chân |
|  | `dash-dust` | 3 · 0.6 s | bụi đạp ở điểm đi |
|  | `dash-rocket` | 5 · 0.7 s | bốn lớp tia ngược hướng đi |
|  | `dash-wind` | 2 · 1.5 s | vòng cuộn bao người |
| telegraph | `telegraph-aim` | 5 · 0.7 s | năm lớp co về đích |
|  | `telegraph-circle` | 8 · 2.0 s lặp | viền quay, nền lặp |
|  | `telegraph-pulse` | 5 · 0.5 s | nhịp nhấn 0.5 s |
| charge | `cast-flash` | 4 · 0.7 s | lóe ra chiêu, bốn lớp |
|  | `charge` | 16 · 1.8 s | xoắn và vòng co vào trước khi bung |
| zone | `zone-end` | 12 · 1.0 s | khối sáng sập vào tâm trong 0.1 s, vòng bật ra ở 0.1–0.17 s, quầng tối tắt tới 1 s |
|  | `zone-flame-ring` | 21 · 1.5 s | lửa dọc biên |
|  | `zone-loop` | 26 · 2.7 s lặp | chín dải đuôi chạy trong vùng |
|  | `zone-seal` | 16 · 1.1 s lặp | mười lớp cuộn, vân ấn |
|  | `zone-spawn` | 8 · 1.5 s | đĩa đặc co lại, dome nhiễu bung ở 0.12 s, khói rải tới 1.5 s |
|  | `zone-storm` | 8 · 2.1 s | vòng đứng quay |
| aura | `aura-body` | 4 · 1.2 s lặp | ba lớp cuộn, một lớp khói |
|  | `aura-electric` | 6 · 1.2 s lặp | dải và flipbook điện |
|  | `aura-weapon` | 3 · 1.0 s | đốm và tấm theo lưỡi |
| shield | `shield-bubble` | 11 · 1.1 s lặp | vỏ dome lặp, có pha vỡ |
|  | `shield-flash` | 10 · 0.6 s | dome lóe một lần |
| appear | `appear` | 5 · 0.6 s | năm lớp, vết sáng trên đất |
|  | `blink` | 8 · 1.1 s | tấm co dọc trục, có cả pha đi và đến |
|  | `destroy` | 14 · 3.1 s | dome và khói tan bằng nhiễu, 3 s |

Mỗi recipe có hai file trong `assets/recipes/`:
- `<tên>.jpg`: hàng đầu là tổng hợp, mỗi hàng sau là một lớp riêng ở cùng khung hình. Ảnh lớp chụp cách 2 khung, nên khung lẻ lặp ảnh trước.
- `<tên>.json`: `stack[]` theo thứ tự vẽ. `tex` dùng ID trong `assets/textures`, `mesh` dùng ID trong `assets/meshes`, hoặc `billboard`, `stretched-billboard`, `ribbon`, `quad` (tấm có hướng cố định; `pivot_uv` khi pivot lệch tâm). `motion` là id trong [motions.md](motions.md), suy ra từ curve. Curve ghi dạng `[tuổi 0..1, giá trị]`; `speed_mps` đo từ quãng đường hạt đi. `"other"` là texture hoặc mesh riêng của một nhân vật, chọn thứ cùng vai để thay. `"custom"` là shader riêng; `tex.main` cho biết hình chính.

Đọc một lớp trong JSON: `slash-light` lớp `order 1` là cung `arc-flat`, main `slash-04`, mask rách hai đầu `mask-03`, sống 0.15 s, `dp_z` chạy từ −0.46 về 0 nên vệt lao theo cung rồi dừng.

## Quy mô theo vai

| Vai | Mẫu | Số lớp (trung vị) | Nhìn thấy (s) | Lệch sinh (s) | Hình hay có |
|---|---|---|---|---|---|
| cast | 256 | 5 | 0.97 | 0.08 | cung, vòng phẳng, sprite |
| hit | 46 | 7 | 0.57 | 0.08 | sprite 98%, tia 44%, dome 21% |
| muzzle | 9 | 5 | 0.37 | <0.05 | sprite, tia, cung |
| flight | 42 | 3 | lặp | – | mesh thân, dải đuôi, sprite |
| end (nổ) | 23 | 11 | 1.07 | 0.12 | sprite 96%, dome 65%, vòng phẳng 43%, vòng đứng 35% |
| zone | 6 | 9 | 3.7 | theo pha | vòng, dome, sprite khói |
| beam | 3 | 6 | ~2 | theo pha | mesh dây, sprite gốc |

Muzzle, zone và beam ít mẫu: coi là ví dụ, không phải chuẩn.

Cả effect: 2 / 5 / 14 lớp (p10/50/90). Cả một chiêu, tính luôn phần trúng đòn: đòn thường 20–25 lớp, lướt 7, chiêu cuối 52 (p90 163).

## Giải phẫu

Phần trăm là tỉ lệ effect của vai đó có lớp ấy. Kích thước là đường kính.

**HIT**

| Lớp | Có ở | Sinh | Life | Ghi chú |
|---|---|---|---|---|
| Sao nổ flipbook (`flip-hit-01`…`04`) | 65% | 0 | 0.2 | 2.2 m, 4 ô |
| Sao lóe (`flash-*`) | 51% | 0 | 0.25 | 2.5 m, co hoặc tan |
| Glow (`glow-01`) | 46% | 0 | 0.23 | 3.7 m, 70% add-alpha |
| Tia lá (`spark-01`…`05`) | 39% | 0–0.1 | 0.2–0.5 | 5–11 hạt, kéo dài theo hướng bay |
| Gai flipbook (`flip-hit-05`…`08`) | 30% | 0.07 | 0.3 | quad pivot ở chân, mọc ra từ điểm chạm |
| Vòng hoặc đĩa (`glow-12`…`15`) | 27% | 0.02 | 0.13 | nở nhanh, mảnh dần |
| Giọt bắn (`flip-misc-11`, `12`) | 23% | 0 | 0.5 | |
| Khói (`smoke-*`) | 13% | 0 | 0.3 | |

**VUNG CHÉM**

| Lớp | Sinh | Life | Ghi chú |
|---|---|---|---|
| Vệt nền tối, dài | 0 | 0.5–0.8 | vẽ trước, alpha thấp, tan chậm |
| Thân cung (`slash-*`) | 0 | 0.15–0.3 | có ở 82%; thường 2 cung chồng, khác cỡ và khác góc |
| Viền sáng mảnh | 0.03–0.05 | 0.1–0.15 | sáng nhất, hẹp nhất, trễ hơn thân |
| Khói hoặc lửa theo cung (`slash-13`) | 0–0.05 | 0.5 | trên vòng phẳng, lực méo khoảng 0.15 |
| Lóe đầu lưỡi (`flash-*`) | 0 | 0.15 | đặt ở đầu cung, không đặt ở tâm |
| Tia lá | 0 | 0.29 | 14–35 mảnh, bay tiếp tuyến |

**NỔ**

| Lớp | Có ở | Life | Ghi chú |
|---|---|---|---|
| Glow | 77% | 0.35 | |
| Sao lóe | 68% | 0.27 | |
| Khói | 63% | 0.7–1.7 | trễ 0.1 s, tan bằng nhiễu |
| Vòng | 40% | 0.2 | |
| Vỏ dome | 36% | 0.4 | sinh ở 16–32% cỡ cuối |
| Khối toon đặc | tùy kiểu | 0.3–0.4 | xem "Khối nổ toon" trong [shaders.md](shaders.md) |
| Dải đuôi mảnh vỡ | tùy kiểu | 0.34 | |

**MUZZLE** hit-flipbook 0.1 s (77%), tia lá 0.16 s (77%), cung cuộn 0.4 s (66%), tia tròn 0.4 s (55%). Mọi thứ hướng về trước; không có khói dài che nòng.

**ĐẠN** thân đặc hoặc glow, đuôi dải (rộng giảm tuyến tính về 0), vệt gió, lấp lánh sinh thưa. Tàn dư của đuôi sống tiếp sau khi thân mất.

**DẬM ĐẤT** xếp theo cao độ: vết nứt và glow sát đất; vòng khói phẳng; vòng đứng; dome; cột sáng; đá văng theo cung rơi. Nứt vẽ trước, đá vẽ sau cùng.

## Thứ tự vẽ

Nhỏ vẽ trước. Trung bình đo được, từ dưới lên: mặt phẳng chéo và dome, beam và dải, cung, mặt phẳng, vòng phẳng, vòng đứng và tia, sprite, dây, mảnh vỡ. Độ sáng gần như không quyết định thứ tự; việc của lớp quyết định.
