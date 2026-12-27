# Timing và chuyển động

**Loại:** Kiến thức. Số trong ba bảng đầu là Kinh nghiệm từ thư viện của một game đấu trường anime, số của vụ nổ là Kinh nghiệm từ một bản dựng mẫu.

Đọc khi đặt `delay`, `life`, curve, và khi motion hoặc feel bị chê là chưa giống, bật, nháy.

Chọn motion nào: [motions.md](motions.md). Nhịp riêng của từng tình huống: mục "Nhịp" trong [situations/](situations/). File này giữ số chung: tuổi thọ, curve, tốc độ, nhịp nổ, cách chữa giật hình.

**Phạm vi của số đo.** Các bảng ở ba mục đầu đo từ 409 effect của một game đấu trường anime: nhanh, gọn. Phong cách khác thì giữ dáng curve và thứ tự lớp chết, còn tuổi thọ chỉnh theo bảng này (kinh nghiệm chung, không đo):

| | Lóe | Thân | Khói, bụi | Cách ra |
|---|---|---|---|---|
| Stylized | theo bảng | theo bảng | theo bảng | tan, co, vỡ, nguội |
| Realistic | ngắn bằng nửa | theo bảng | dài gấp 2–3 | mờ kèm nở, nguội |
| Casual | theo bảng | dài hơn 20–30%, có nảy | gần như không có | co, vỡ |
| Pixel | tròn về 1–2 ô ở 8–15 fps | 3–6 ô | 4–8 ô | bớt pixel |

Curve chuẩn hóa: `assets/motion/curves.json` (11 điểm trung vị, dải 25–75%), hình: `assets/motion/curves.png`. Trục ngang là tuổi hạt chia life.

Mục: [Tuổi thọ theo hình](#tuổi-thọ-theo-hình) · [Curve](#curve) · [Tốc độ](#tốc-độ) · [Nhịp một vụ nổ](#nhịp-một-vụ-nổ) · [Không bật, không nháy](#không-bật-không-nháy) · [Từng khung đúng mà vẫn không giống](#từng-khung-đúng-mà-vẫn-không-giống) · [Khớp với gameplay](#khớp-với-gameplay)

## Tuổi thọ theo hình

Giá trị p25 / p50 / p75, giây.

| Hình | Life | Cách vào | Cách ra thường gặp |
|---|---|---|---|
| Sprite | .20 / .35 / .65 | hiện ngay 78% | alpha 58%, flipbook 38%, nguội 19%, tan 18%, cắt cứng 16% |
| Cung chém | .20 / .30 / .66 | hiện ngay 86%, giữ cỡ | cuộn UV 60%, tan 36%, alpha 35%; chỉ 23% có xoay |
| Tia kéo dài | .20 / .35 / .55 | hiện ngay | flipbook 51%, alpha 48%, nguội 25%, co 24% |
| Vòng phẳng | .30 / .50 / .93 | nở 46% | alpha 67%, tan 38%, cuộn UV 37% |
| Vòng đứng | .30 / .60 / 1.0 | nở 68% | alpha 71%, tan 38%, flipbook 37% |
| Dome, cầu | .30 / .50 / .93 | nở 72% | alpha 65%, cuộn UV 37%, tan 36% |
| Mặt phẳng | .20 / .30 / .50 | hiện ngay | alpha 65%, flipbook 49%, nguội 27%, co 24% |
| Mặt phẳng chéo | .20 / .37 / .42 | hiện ngay | alpha 91%, flipbook 75% |
| Dải đuôi | .28 / .35 / 1.0 | – | bề rộng về 0 và alpha, 84% |
| Mảnh vỡ | .41 / .76 / .81 | hiện ngay | co 95%; 8–35 mảnh |
| Dây | .36 / .44 / .88 | hiện ngay | cuộn UV 95% |

Độ dài effect không lặp: 0.53 / 1.1 / 2.8 s (p10/50/90).

## Curve

| Curve | Công thức gần đúng | Gắn vào |
|---|---|---|
| `grow-*` | `s0 + (1 − s0)(1 − (1 − u)^k)`; s0 .32–.47; k: dome 3.8, vòng 3, mặt phẳng 2.4, sprite 1.9 | Size over Lifetime |
| `shrink-piece` | gần `(1 − u)^1.2` | Size của mảnh, tia, giọt |
| `ribbon-width` | `1 − u` | bề rộng dải |
| `alpha-fade` | giữ đến u ≈ .1 rồi giảm, còn .5 ở u = .5 | alpha |
| `alpha-overdrive` | alpha đầu 3–55, shader kẹp về 0–1 | alpha HDR: hình giữ đặc lâu rồi mất nhanh |
| `erode` | giữ 1 đến u ≈ .2, giảm gần thẳng về 0 | dp.x |
| `slash-scroll` | gần tuyến tính, hai đầu hơi êm | dp.z |
| `cool-down` | giữ đến u ≈ .1, còn 14% ở u = .5, đuôi 5–10% | rgb HDR |
| `spin-ease` | nhanh ở đầu, êm về cuối | xoay |
| `burst-speed` | còn 63% ở u = .2, 22% ở u = .5, 8% khi chết | tốc độ hạt |

Curve chưa có trong bảng, hoặc cần dốc hơn, vọt, nảy: `python ../vfx-motion/scripts/curve.py ease list` rồi `ease out --k 4 --from .3 --to 1` ra mốc dán thẳng vào `effect.json`. Cỡ đi từ rất nhỏ tới rất lớn thì nội suy theo tỉ lệ, không theo hiệu.

Dữ liệu lấy mẫu 30 Hz, nên lớp sống dưới 0.15 s chỉ có 3–5 điểm; với chúng, tin con số life hơn là dáng curve.

## Tốc độ

Hạt bắn ra nhanh rồi **hãm mạnh**: đoạn đường ngắn, phần lớn đi hết trong một phần ba đời đầu. Tốc độ đầu và quãng đường, p25 / p50 / p75 (22–83 lớp mỗi loại):

| Loại | Tốc độ đầu (m/s) | Quãng đường (m) |
|---|---|---|
| Tia lá | 6.6 / 9.5 / 16 | 0.5 / 1.1 / 1.9 |
| Đốm glow | 4.3 / 7.8 / 12 | 1.4 / 2.2 / 4.4 |
| Khói | 2.6 / 4.0 / 5.1 | 0.8 / 1.2 / 1.8 |
| Mảnh vỡ | 4.7 / 11 / 28 | 2.3 / 6.2 / 13.5 |

Mảnh vỡ khác hẳn: tốc độ giảm đến giữa đời rồi tăng lại vì rơi, nên dùng trọng lực thay cho hãm.

Vệt chém: vận tốc cảm nhận đến từ cuộn UV. Cung 288° với dp.z đi 1.34 vòng u trong 0.2 s quét khoảng 1900°/s, trong khi mesh đứng yên. Khi có xoay thật: cung quay tổng 168°, khoảng 250°/s; vòng phẳng 123° ở 360°/s; vòng đứng 99° ở 172°/s. Kiếm dừng thì `dpz` chưa dừng: chậm dần theo hàm mũ và còn trôi tới lúc tan, xem [slash](situations/slash.md).

Flipbook: 12–25 fps với 5–8 ô (trung vị 17 fps) cho khói, vệt; sheet nổ và tia 19–40 fps (trung vị 27). Ô cuối vẽ gần trống để kết thúc gọn.

Pan nhiễu: 0.2–1 vòng/s. Lớp sống dưới 0.3 s gần như không kịp thấy pan, dùng dp.z.

## Nhịp một vụ nổ

Khối phồng đều một nhịp, tới cỡ rồi đứng yên thì đọc ra bong bóng. Vụ nổ là năm pha, mỗi pha một kiểu chuyển động. Thứ tự năm pha và việc của từng pha là kiến thức. Các số dưới đây là **kinh nghiệm**, lấy từ bản dựng mẫu stylized, bán kính 1,45 m, 30 fps. Realistic giữ nguyên ba pha đầu, kéo pha "Thành khói" và "Tan" dài gấp 1,5–2, bỏ gai:

| Pha | Khung | Khối làm gì | Phần khác |
|---|---|---|---|
| Chạm | 0 | gần như chưa có khối | lóe trắng vọt thêm một nhịp rồi rút vào lõi lửa trong 0,19 s; quầng sáng rộng gấp rưỡi; camera giật; ánh nổ hắt lên sân |
| Bung | 1–3 | nửa đường ở khung 1, trên 90% ở khung 3 | gai đâm ra trước khối một khung, dài hơn đích 20% rồi thu lại; vòng sóng phóng từ 36% tới 94%; tia đi 48% ở khung 1, 92% ở khung 3 |
| Cuộn | 4–14 | nở thêm khoảng 10%, từng cụm lăn ra ngoài, nguội từ rìa vào | gai rút, tia rơi, đá chạm đất, vòng sóng vẫn nới trong khi mờ |
| Thành khói | 12–20 | cùng một cụm lửa nguội thành màu khói rồi mới tan, lộ khói phía sau | than sáng dần trong lòng khói |
| Tan | 30–110 | khói lên và rộng dần, đỉnh nhanh hơn chân, khoét từ rìa vào và nhạt đi cùng nhau | dải khói tàn đậm dần trong lúc khối nhạt đi |

- **Lệch nhịp.** Cụm gần lõi đi trước, cụm rìa trễ tới 0,02 s; đời cụm rìa dài hơn tối đa 20%. Mọi cụm nở cùng lúc là lỗi dễ thấy nhất.
- **Lăn ra ngoài.** Cụm bên phải xoay theo kim đồng hồ, bên trái ngược lại; càng xa trục càng xoay nhiều (cả cụm 7–26°, ruột cụm 15–50°).
- **Khói nhận chỗ của lửa.** Lúc lửa tan, khói phải rộng ít nhất 85% khối lửa và đang nở, nếu không cả khối xẹp xuống.
- **Đường đi chạy theo giây, không theo đời hạt**, để cụm sống lâu và cụm chết sớm vẫn bung cùng tốc độ.
- **Lực chạm nằm ở hai khung đầu**: lóe, gai vượt đà, ánh sáng hắt lên sân, camera giật. Muốn nổ mạnh hơn thì tăng ở đây, đừng làm khối bung chậm lại hay to ra.
- **Giật camera** 0,5 s, biên độ 0,085 m ở khoảng cách 7–8 m, lệch hẳn ngay khung chạm rồi tắt theo hàm mũ, 8 Hz, kèm ép góc nhìn 3,5%. Trên 12 Hz thì ở 60 fps nhìn ra nhấp nháy.
- **Khói lạnh khác khói nổ.** Nặng, không bốc: rò ra khỏi mặt băng 0,3–0,8 m/s, hãm trong nửa giây, võng xuống rồi bò theo sàn dưới 0,3 m/s (KN: beam băng). Mép trên phẳng, ngọn cuộn ngược về phía sau.
- **Khói sinh theo cơn.** Hai ba cơn to nhỏ khác nhau, giữa các cơn chỉ rỉ. Đời, tốc độ, cỡ của các luồng chênh nhau từ 1,7 lần. Cả đám cùng đời, cùng tốc độ, cùng một dáng thì phẳng như giấy dán dù màu đúng.
- **Khói đổi đường bao**: `frame.run` với 8–16 khung mỗi dáng, hoặc `morph`. `flow` chỉ khuấy mép.
- **Khói tan chậm**: từ lúc còn 90% tới lúc còn 10% lượng khói mất 1–1,5 s. Dưới nửa giây là rách vội, mắt đọc thành khói bị tắt.

## Không bật, không nháy

Ảnh tĩnh ở 30 fps và ảnh so ref có thể đẹp cả trong khi phim chạy lại giật. Đo trên bản dựng mẫu: thay sprite dáng 1 bằng sprite dáng 2 ở một thời điểm làm đổi hẳn 71% khối trong 1/60 giây; biến hình liền thì nhịp mạnh nhất còn 13%.

| Thấy gì | Vì sao | Sửa |
|---|---|---|
| Cả khối đổi hình trong một nhịp | hai dáng vẽ nối bằng cắt cứng | một hạt, hai dáng, `morph` trong 0,15–0,2 s; dải màu nối liền qua lúc đổi |
| Lửa mất, khói lòi ra | lửa chết khi còn màu cam, hoặc khói phía sau khác màu | lửa nguội hẳn thành màu khói rồi mới tan |
| Cụm trước cụm sau đổi chỗ | xếp lại theo độ sâu từng khung | xếp theo chỗ đứng cuối (`sort` đã làm vậy) |
| Khói, vệt, vòng khói hiện cái bụp | sinh ở cỡ hoặc alpha cao, sau khung chạm | sinh dưới 30% cỡ nhân alpha, đủ trong 2–4 khung; cụm khói mới sinh trong lòng khối cũ |
| Lốm đốm vỡ vụn lúc tan | ngưỡng tan quét qua nhiễu mịn, mép quá cứng | `melt`: nhiễu to, khoét từ rìa vào, mép mềm dần |
| Lớp mờ hết hẳn mà khung cuối vẫn thấy tắt phụt | màu trộn ở không gian tuyến tính: alpha đi thẳng về 0 thì còn .03 mắt vẫn thấy 20% | đoạn cuối giảm theo mũ 2,4: .59, .29, .11, .02, 0 |
| Khói mờ thành bong bóng kính chồng nhau | từng sprite tự mờ | `fuse`: gộp khối đặc rồi mờ cả khối một lần |
| Chuyển động khựng từng đoạn | curve gãy ở mốc | curve số được nội suy trơn sẵn; đặt mốc theo giây, vận tốc hai bên mốc gần nhau |
| Flipbook, đốm sáng giật | đổi ô dưới 15 fps không trộn, `flicker` nhanh | `frame.blend`; `flicker` 4–7 rad/s, biên độ dưới 0,2 |
| Đá, vụn chớp sáng tối | mesh toon xoay quá 400°/lượt bay | 160–380° |

**Thứ kéo dài thì sống suốt.** Lóe nòng lúc giữ bắn, lõi trúng đòn, vết cháy: vài lớp sống từ đầu tới cuối và biến đổi (cỡ, vân, độ nóng). Sinh lại từng cái liên tục thì mắt đọc ra một đốm cháy chớp tắt tại chỗ.

Ảnh ref không ghi thời gian thì mốc của từng ảnh là lựa chọn: đặt sao cho khối bung đủ trong 3 khung, đừng chia đều.

## Từng khung đúng mà vẫn không giống

Người xem nói "motion, feel chưa giống" trong khi ảnh nào đặt cạnh ref cũng khớp. Ảnh đứng không cho thấy năm thứ sau, phải đo theo thời gian. Có ref là video thì chạy đủ, bằng `scripts/feel.py`:

| Hỏi | Lệnh | Lệch thì |
|---|---|---|
| Máy quay ref có lao vào, có rung không | `../vfx-bbox/scripts/steady.py` | thêm `view`. Mất nó là mất cú đấm, và mọi vật bị đọc nhầm thành "tự nở ra" |
| Mỗi khung bao nhiêu ánh sáng, bao nhiêu chỗ phủ | `feel.py power` | đường năng lượng phải cùng dáng: đỉnh cùng khung, tụt cùng tốc độ. Tổng sáng dưới 0,8 lần ref là hiệu ứng yếu, thường thiếu quầng |
| Quầng rộng bao nhiêu, nguội nhanh cỡ nào | `feel.py glow` | lượt đèn riêng, xem [shaders.md](shaders.md) mục quầng |
| Dải có nằm đúng chỗ ở **mọi** khung không | `feel.py slip` | lệch quá 1,5 cm thì `--write` nắn đường, rồi kéo thẳng ref lại vì texture cũ lấy theo đường sai |
| Giữa hai khung ref thì hình **đi** hay hai ảnh **trộn** | `feel.py between` | dưới 0,35 là trộn mờ: cho trôi theo vector rồi mới cắt mép |
| Mảnh văng có sinh sau khi lưỡi tới không | `feel.py cause` | dời giờ sinh. Mảnh có sẵn chờ lưỡi tới thì mất cảm giác bị hất |

- Trang quy trình phát chậm bốn lần, nên người xem nhìn đoạn **giữa** hai khung ref nhiều gấp ba nhìn chính khung ref. Soát đoạn giữa kỹ như soát khung ref.
- Nhịp sáng nhất của cú quét đổi rất nhiều điểm ảnh trong 1/60 giây, `jumps` sẽ báo. Chấp nhận khi ref cũng đạt đỉnh sáng ở đúng khung đó.

## Khớp với gameplay

- Lớp cast đầu tiên hiện trước cú chạm 0.02 / 0.17 / 0.41 s (p25/50/75). Hit bắt đầu đúng khung chạm.
- Khoảng cách giữa hai lần chạm trong combo: 0.10 / 0.20 / 0.37 / 0.68 / 0.83 s (p10…p90). Đòn nhiều hit thường cách 0.1–0.2 s, nên hit phải đọc xong trong 0.2 s; phần sau chỉ để lại tàn dư tối.
- Đạn: 20 / 30 / 35 / 40 / 50 m/s, bay 0.17–0.39 s qua 6–12 m. Ở 30 m/s đạn đi 1 m mỗi khung hình 30 fps, nên mắt đọc đuôi chứ không đọc thân: đuôi dài ít nhất 2–3 khung bay.
- Chiêu lớn chia pha: gom (co vào), nổ (bung), tàn. Mỗi pha là một effect riêng để lập lịch theo sự kiện.
