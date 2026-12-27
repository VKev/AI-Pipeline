# Motion

**Loại:** Kiến thức. Mục "Đo được trên bộ stylized" là Kinh nghiệm.

Đọc khi một lớp chưa có motion, hoặc cần số của một motion có tên.

Ảnh từng khung của cả 23 motion: `assets/motion/motions.jpg`. Số và đoạn `effect.json`: tra theo id trong `assets/motion/motions.json`.

```sh
python -c "import json;print(json.dumps(json.load(open('assets/motion/motions.json',encoding='utf-8'))['sweep'],ensure_ascii=False,indent=1))"
```

## Tình huống nào dùng motion nào

In đậm là motion chính: sai nó là đọc sai tình huống.

| Tình huống | Vào | Đi, giữ | Ra | Không hợp |
|---|---|---|---|---|
| slash, chém | **`sweep`** | `burst` tia tiếp tuyến | `erode`, `cool` | `expand` cung, `billow` thân, `jitter` |
| slash, chém xoay | `pop` | **`spin`**, `swirl` gió | `erode`, `fade` | `sweep` làm chính |
| slash, đâm | **`stab`** | `expand` vòng nén, `burst` | `shrink` ngang | `sweep`, `billow` |
| hit | **`pop`** | **`burst`** theo hướng đòn, `ballistic` | `shrink`, `shatter`, `fade` | `rise` dày, `breathe`, `scroll` |
| explosion | `pop` lóe, `expand` sóng | **`billow`** khối, `ballistic` mảnh, `rise` khói | `cool` → `erode` | `sweep`, `spin` cả khối, `breathe` |
| muzzle | **`stab`**, `pop` | `burst` nón hẹp | `shrink`, `shatter` | `expand` tròn, `rise`, `swirl` |
| projectile | `pop` | **`trail`**, `drift` đốm rơi lại | `shrink` đuôi | `expand`, `billow` trên thân |
| beam, dòng | **`stab`** | **`scroll`**, `jitter` hai đầu | `shrink` ngang | `fade` một mình, `billow` thân |
| beam, tia sét | `pop` | **`jitter`** | `fade` nhanh | `scroll` mượt, `billow` |
| slam | `pop`, **`expand`** sát đất | **`ballistic`** đá, `billow` bụi | `erode`, `fade` | `converge`, `rise` sớm |
| slam, gai trồi | **`stab`** lần lượt | – | `shrink` trục đứng, `shatter` | `expand` cả cụm |
| dust | – | **`billow`** dẹt, `burst` ngang | `fade` | `pop` sáng, `scroll`, `jitter` |
| dash | `pop` vệt | **`trail`**, `billow` bụi đạp | `shrink` đuôi, `fade` | `expand` tròn, `breathe` |
| telegraph | hiện dần | **`fill`** tuyến tính, `breathe`, `spin` chậm | `pop` khung nổ rồi `fade` | `burst`, `billow`, mọi easing trên `fill` |
| charge | hiện dần | **`converge`**, `implode` lặp, `fill` lõi, `jitter` | `pop` + `expand` khi bung | `burst`, `expand` trước khi bung |
| zone | `expand` | **`scroll`**, `rise`, `breathe` | `implode` | `burst`, `pop` lặp lúc giữ |
| zone, bão | `expand` | **`swirl`**, `spin` | `fade`, `drift` | `stab` |
| aura | hiện dần | **`rise`**, `breathe`, `scroll` | `fade` | `pop`, `burst` lặp |
| shield | `expand` quá cỡ | `scroll`, `breathe`; `expand` từ điểm trúng | **`shatter`** khi vỡ, `erode` khi hết giờ | `billow`, `rise` |
| appear, vào | `stab` cột, `swirl` | `rise` đốm | `erode`, `fade` | `implode` |
| appear, ra | – | `converge`, `swirl` | **`implode`**, `erode` | `expand` |
| ambient | hiện dần | **`billow`**, `rise`, `drift`, `breathe` | `fade` | `pop`, `burst`, `shatter` |

## Tình huống không có trong bảng

1. **Lực đi đâu?** Từ một điểm ra: `burst`, `expand`. Theo một trục: `stab`, `trail`. Theo đường vung: `sweep`. Vào tâm: `converge`, `implode`. Quanh trục: `swirl`, `spin`. Không có lực: `drift`, `breathe`.
2. **Vật nặng cỡ nào?** Đặc và nặng: `ballistic`. Nhẹ, nhỏ: `burst` có hãm. Khí nóng: `billow` + `rise`. Khí lạnh, độc: `billow` + `drift`, chìm xuống. Năng lượng thuần: `pop`, `scroll`, `jitter`.
3. **Kết thúc nghĩa là gì?** Hết năng lượng: `shrink`, `cool`. Chất rã ra: `erode`. Vật cứng hỏng: `shatter`. Bị hút mất: `implode`. Rút lui êm: `fade`.

Ghép 1–3 motion mỗi lớp: một cách vào hoặc đi, một cách ra. Hai cách đi chống nhau trên một lớp (`burst` với `converge`, `ballistic` với `rise`) thì tách thành hai lớp.

## Danh mục

| Id | Nói lên điều gì | Hợp với | Tránh |
|---|---|---|---|
| `pop` hiện nguyên | Chuyện đã xảy ra rồi: chạm, bắn, nổ | lóe trúng đòn, lóe đầu nòng, thân cung chém, glow lúc chạm | khói, aura, vùng cảnh báo: hiện cái bụp là giật mắt |
| `expand` nở vòng | Năng lượng tỏa đều từ một điểm | vòng sóng, vỏ dome, sóng mặt đất, khối nổ | cung chém, tia, đạn: nở là mất hướng |
| `stab` đâm dài | Lực đi theo một trục, xuyên qua | đâm, gai nổ, cột sáng, lửa đầu nòng, tia laser vừa bắn | khói, vòng |
| `sweep` quét dọc cung | Lưỡi vũ khí vừa đi qua đây, từ đầu này sang đầu kia | thân cung chém, vuốt, vệt sáng chạy quanh vòng | nổ, hit, khói |
| `fill` lấp đầy | Còn bao lâu nữa thì nổ | vùng cảnh báo, niệm chiêu, thanh gồng | mọi thứ sau cú chạm |
| `burst` bắn ra rồi hãm | Mảnh nhẹ bị hất văng rồi không khí giữ lại | tia lửa, lá sáng, mảnh khói, giọt nhỏ | đá nặng, aura |
| `ballistic` văng cung rồi rơi | Vật có khối lượng | đá, gạch, vỏ đạn, giọt nước, máu, tia hàn | khói, glow, mảnh năng lượng |
| `converge` hút vào tâm | Đang gom lực, sắp có chuyện | gồng chiêu, trước vụ nổ lớn, dịch chuyển đi, hút máu, nhặt đồ | sau cú chạm |
| `rise` bốc lên | Nóng, nhẹ, hoặc linh thiêng | lửa cháy, khói tàn, hồi máu, aura, than hồng | bụi đất, băng |
| `swirl` xoáy quanh trục | Bị một lực giữ lại và cuốn | gió, lốc, cổng dịch chuyển, aura mạnh, nước xoáy | hit, muzzle |
| `spin` mesh tự quay | Vũ khí hoặc cơ thể xoay trọn vòng | chém xoay, lốc quanh người, vòng chiêu | cung chém một nhát: dùng quét dọc cung |
| `trail` dải đuôi | Đường vật đã đi | đạn, lưỡi vũ khí, lướt, mảnh vỡ lớn | vật đứng yên |
| `drift` trôi lững lờ | Không khí còn động, chuyện đã xong | tàn dư sau nổ, bụi trong nắng, tro, tuyết | khoảnh khắc chạm |
| `billow` cuộn khối | Khối khí dày đang nở và lăn | khói nổ, bụi đáp đất, lửa lớn | năng lượng sạch, điện |
| `scroll` cuộn uv liên tục | Năng lượng đang chảy | thân beam, khiên, tường vùng chiêu, lửa bọc vũ khí | lớp sống dưới 0,3 s: mắt không kịp thấy |
| `jitter` giật đổi dáng | Điện, lỗi hình, không ổn định | tia điện, gốc beam, khiên sắp vỡ, glitch | khói, nước, hồi máu |
| `breathe` nhịp thở | Đang sống, đang bật, chờ | aura, vùng đứng yên, vật nhặt được, khiên | đòn đánh |
| `erode` tan theo nhiễu | Chất đang rã ra | khói, cung chém, vỏ dome, lửa | glow, tia: mờ hoặc co là đủ |
| `shrink` co lại | Hết năng lượng | tia, đốm, sao lóe, đuôi đạn | khói: khói tan phải rộng ra |
| `cool` nguội màu | Nóng đỏ rồi tắt | lõi nổ, tia kim loại, vết nứt nóng, than | băng, thánh: giữ nhiệt màu, chỉ hạ sáng |
| `fade` mờ dần | Rút lui êm | glow, vòng sóng, khói ở đoạn cuối, cảnh báo bị hủy | là cách ra duy nhất của lớp mang hình dạng |
| `shatter` vỡ mảnh | Vật cứng vỡ, khiên bể | băng, kính, khiên hết máu, đá | lửa, khói |
| `implode` sập vào tâm | Bị hút mất, đóng lại | đóng vùng chiêu, dịch chuyển đi, hố đen, lóe trước nổ lớn | tàn dư |

## Đo được trên bộ stylized

Tỉ lệ lớp có motion đó, đo tự động từ 409 effect của một game đấu trường anime. Dùng để biết thứ nào hay gặp; phong cách khác thì thứ hạng motion chính vẫn vậy, tỉ lệ cách ra khác đi (realistic dùng `fade`, `billow` nhiều hơn `erode`, `shatter`).

| Tình huống | Effect / lớp | Motion hay gặp (% lớp) | Theo hình |
|---|---|---|---|
| chém | 53 / 264 | `sweep` 46, `fade` 41, `erode` 26, `expand` 18, `cool` 17 | cung: `sweep` 69; vòng đứng: `sweep` 56, `expand` 48 |
| vuốt | 7 / 51 | `erode` 49, `sweep` 47 | cung: `sweep` 100, `erode` 100 |
| chém xoay | 16 / 87 | `spin` 53, `fade` 52, `erode` 32, `expand` 32, `sweep` 13 | cung: `spin` 83 |
| đâm | 11 / 82 | `fade` 73, flipbook 32, `expand` 26 | vòng đứng: `expand` 72, `burst` 45 |
| trúng đòn | 47 / 320 | `fade` 52, flipbook 48, `burst` 21, `cool` 18 | tia: flipbook 70, `burst` 37; dome: `expand` 85, `erode` 78 |
| nổ | 30 / 471 | `fade` 59, `expand` 37, `cool` 21, `erode` 20, flipbook 19 | dome: `expand` 77; vòng đứng: `spin` 71, `expand` 64 |
| đầu nòng | 27 / 211 | `fade` 55, `expand` 27, flipbook 24, `erode` 20 | tia: `shrink` 66; mặt phẳng: flipbook 91 |
| đạn | 54 / 202 | `fade` 30, `trail` 16, `spin` 11 | dải đuôi có ở 42% effect |
| beam | 4 / 35 | `expand` 54, `erode` 46, flipbook 20 | ít mẫu |
| dậm đất | 16 / 154 | `fade` 49, `expand` 33, flipbook 29, `erode` 24 | vòng phẳng: `expand` 87, `erode` 75, `sweep` 50 |
| bụi | 7 / 24 | `fade` 88, `expand` 38, `burst` 25 | ít mẫu |
| lướt | 40 / 138 | `fade` 49, flipbook 27, `cool` 22, `expand` 22 | tia: `shrink` 68; vòng phẳng: `sweep` 77 |
| cảnh báo | 10 / 58 | `fade` 38, `sweep` 19, `expand` 17, `spin` 16 | vòng phẳng có ở 80% effect |
| vùng chiêu | 22 / 309 | `fade` 52, `expand` 39, `erode` 19 | vòng đứng: `expand` 92 |
| aura | 17 / 98 | `fade` 45, `expand` 23, `sweep` 21, flipbook 19 | dome: `sweep` 75 |
| khiên | 4 / 30 | `fade` 40, đứng yên 37 | ít mẫu |
| xuất hiện, vỡ | 13 / 89 | `fade` 69, `erode` 29, `expand` 21 | vòng phẳng: `erode` 83, `cool` 66 |

"Flipbook" là chuyển động nằm trong texture: tùy sheet mà nó là `shatter`, `billow` hay `jitter`.
