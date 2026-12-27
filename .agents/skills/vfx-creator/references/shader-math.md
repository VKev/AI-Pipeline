# Công thức shader: nắn, hình, lặp, màu, sáng

**Loại:** Cách làm.

Tra khi phải viết hoặc sửa GLSL, hoặc khi muốn biết hiệu ứng nhìn thấy làm bằng phép tính nào. Tham số có sẵn của runtime ở [effect-json.md](effect-json.md), kỹ thuật ghép nhiều ảnh ở [techniques.md](techniques.md), nhiễu ở [noise.md](noise.md).

Mỗi mục ghi **dùng khi** và **đừng**. Trước khi viết công thức mới, xem runtime đã có tham số chưa.

Mục: [Nắn một số 0–1](#nắn-một-số-01) · [Hình từ khoảng cách](#hình-từ-khoảng-cách) · [Lặp, xoay, tọa độ cực](#lặp-xoay-tọa-độ-cực) · [Phá lặp](#phá-lặp) · [Màu](#màu) · [Sáng trên hình 2D](#sáng-trên-hình-2d) · [Lỗi hiện hình](#lỗi-hiện-hình) · [Kỹ thuật lớn, chưa có trong runtime](#kỹ-thuật-lớn-chưa-có-trong-runtime) · [Nguồn](#nguồn)

## Nắn một số 0–1

| Muốn | Công thức | Dùng khi |
|---|---|---|
| Cắt cứng mà không răng cưa | `smoothstep(-w, w, x-c)` với `w = .7*length(vec2(dFdx(x), dFdy(x)))` | mép toon, viền, vạch. Bề mép luôn một điểm ảnh dù phóng to |
| Một gờ sáng | `smoothstep(a,b,x) - smoothstep(b,c,x)` | viền cháy ở mép tan, vòng sóng, vân chạy |
| Nhọn dần về hai đầu | `pow(4.*x*(1.-x), k)` | bề rộng dải, độ sáng một nhịp. k 1 tròn, 3 nhọn |
| Gắt ở giữa, giữ hai đầu | `x<.5 ? .5*pow(2.*x,k) : 1.-.5*pow(2.-2.*x,k)` | tăng tương phản của vân mà không cháy, không bệt |
| Giữ lâu rồi rơi | `1. - pow(x, k)` | alpha của mảnh cứng |
| Tắt kiểu nguội | `exp(-k*x)` | nhiệt, lóe. Đừng dùng cho khói: khói tan theo diện tích |
| Dời dải số | `clamp((x-a)/(b-a), 0., 1.)` | dùng riêng khoảng xám có việc |

- `step` trần luôn răng cưa. Mép cứng nhất là một điểm ảnh, bằng đạo hàm như dòng đầu.
- Đạo hàm sai ở chỗ UV nhảy (`fract`, atan quanh vòng): có một vạch chạy dọc mối nối. Lấy đạo hàm **trước** khi `fract`, rồi đọc ảnh bằng `textureGrad`.
- Curve theo tuổi thì không viết ở đây: `python ../vfx-motion/scripts/curve.py ease out --k 4` ra ngay mốc cho `effect.json`.

## Hình từ khoảng cách

Một hàm trả về khoảng cách tới viền (âm ở trong) thì cho luôn mép, viền, quầng, bóng, chữ nổi, và phóng to không vỡ.

| Muốn | Phép tính |
|---|---|
| Thân mép mềm | `smoothstep(w, -w, d)` |
| Chỉ viền | `abs(d) - độ_dày` rồi cắt như trên |
| Nhiều vòng lan | `abs(fract(d*n - t) - .5)` |
| Quầng | `exp(-k*max(d, 0.))` |
| Gộp hai hình, phần chung, khoét | `min(a,b)`, `max(a,b)`, `max(a,-b)` |
| Gộp mềm như giọt nước dính nhau | `h = clamp(.5+.5*(b-a)/k,0.,1.); mix(b,a,h) - k*h*(1.-h)` |
| Hạt, lá, mắt | giao của hai hình tròn lệch tâm |
| Sao, bánh răng, hoa | bán kính đổi theo góc: `length(p) - r*(1.+a*cos(n*atan(p.y,p.x)))` |
| Vòng phép nhiều cạnh | cắt góc thành n phần rồi lấy `cos` để ra khoảng cách tới cạnh |

- **Dùng khi** hình có quy tắc và phải sắc ở mọi cỡ: vòng cảnh báo, vòng phép, khiên lục giác, thanh gồng, viền vùng chiêu.
- **Đừng** cho nét stylized chính. Hình tính ra luôn đều, không có chỗ dày mỏng của tay; ref vẽ tay thì vẽ texture. Cần dáng tay mà phóng to vẫn sắc thì lưu **khoảng cách tới mép** của nét vẽ vào ảnh, như họ `splash`.
- Muốn hình tính ra bớt nhựa: méo UV bằng nhiễu mềm 2–4% trước khi đo, và cho độ dày viền đổi theo góc.

## Lặp, xoay, tọa độ cực

- Xoay một ô: dời tâm về 0, xoay, dời lại. Quên dời thì hình văng khỏi ô.
- Lát ô: `fract(uv*n)` là chỗ trong ô, `floor(uv*n)` là số của ô. Từ số của ô băm ra góc, cỡ, giờ, độ sáng: một ảnh thành trăm mảnh khác nhau.
- Gạch so le: hàng lẻ dời nửa ô. Lục giác là hai lưới so le, lấy lưới gần hơn.
- Một họa tiết, bốn hướng: mỗi ô xoay ngẫu nhiên 0, 90, 180, 270°. Nét chạm giữa cạnh thì các ô tự nối thành mạng: mạch điện, rễ, gân năng lượng.
- Cực: `u = atan(y,x)/6.2832 + .5`, `v = length(p)`. Biến thớ thẳng thành tia tỏa hoặc vòng. Gần tâm vân bị bóp nhọn: giấu tâm bằng lõi sáng hoặc giảm vân theo `v`.
- Xoắn: cộng `k*v` hay `k/v` vào góc. Vòng xoáy hút thì `k` tăng theo giờ.
- Đường bay hoặc bề mặt cong trong không gian thì **không** làm bằng tọa độ cực trên tấm phẳng: xoay camera là dẹt. Dùng `path`, `wind`, mesh vòng.

## Phá lặp

| Cách | Khi nào |
|---|---|
| Hai lớp vân cỡ lệch 1,6–2 lần nhân nhau | mặc định, rẻ nhất |
| Nhân thêm mảng to `blotch` | mảng sàn, tường, vùng chiêu |
| `params.loose` (họ `gradient`, `erosion`) | ô `erode` lát trên 3 lần: mỗi vùng loang đọc ô ở chỗ lệch riêng |
| Xoay ngẫu nhiên từng ô | ô không có thớ |

Vân có thớ một chiều thì chỉ dùng hai cách đầu; đọc lệch chỗ làm đứt sợi.

## Màu

- **Pha trong không gian nào.** Pha thẳng trên hex thì giữa hai sắc xa nhau ra xám bùn. `python ../vfx-texture/scripts/ramp.py mix` chèn bậc giữa trong OKLab, độ sáng đi đều như mắt thấy. Hai sắc lệch trên 75° thì cách thẳng nào cũng qua xám: `--arc` đi vòng quanh bánh màu, hoặc tự chọn một màu giữa.
- **Lửa.** `ramp.py heat` ra dải theo nhiệt độ. Lõi vàng trắng vì sáng quá trần, không vì nóng hơn: đỏ chạm trần trước, rồi lục, rồi lam. Nên lửa nguội là **lam tắt trước, lục sau, đỏ cuối**; chỉ hạ độ sáng cả ba cùng lúc thì ra lửa giấy.
- **Dải nhiều sắc chạy** (cầu vồng, phép): `a + b*cos(6.2832*(c*t + d))` với d lệch nhau giữa ba kênh. Bốn bộ số là một bảng màu vô tận, khép kín khi `c` nguyên.
- **Màng dầu, bong bóng**: cho `t` ở dòng trên theo góc nhìn `1.-abs(dot(N,V))` cộng nhiễu to.
- **Soát**: `ramp.py check effect.json` báo độ sáng đảo bậc, chỗ xỉn, nhảy sắc, dải quá hẹp.
- **Sọc trên nền tối**: chuyển tông rất rộng thì 256 bậc không đủ. Runtime đã rắc nhiễu nửa bậc ở bước cuối; texture xám tự vẽ cũng phải rắc trước khi làm tròn 8 bit.

## Sáng trên hình 2D

| Muốn | Cách | Đừng |
|---|---|---|
| Khối tròn từ sprite phẳng | bóng vẽ sẵn trong độ xám | dùng khi sprite xoay hoặc lật: mặt sáng chạy theo, sai phía |
| Mặt sáng luôn quay về nguồn | `params.lit` ([techniques.md](techniques.md#đèn-theo-hướng-màn-hình)) | nét stylized có mảng tông vẽ tay: đèn làm bẩn mảng phẳng |
| Sợi nổi trên dải | [liquid.md](liquid.md#bóng-nổi) | |
| Bậc toon | cắt 2–3 bậc bằng mép một điểm ảnh, mỗi bậc một màu, không nhân đen | hơn 4 bậc: nhìn như ảnh nén hỏng |
| Viền sáng quanh khối | `pow(1.-abs(dot(N,V)), 3.)` · `params.fres` | tấm phẳng: không có viền để tính |
| Khói sáng rực khi ngược sáng | tăng sáng theo `pow(max(dot(hướng_nhìn, hướng_đèn),0.), 6.)`, mạnh ở chỗ **mỏng** | khói đặc: ánh sáng không lọt qua |
| Khe tối giữa đá, băng | nướng vào độ xám của texture: khe hẹp tối hơn mặt thoáng 25–40% | để đèn lo: khe nhỏ hơn bóng đèn tính được |
| Vật đứng thật trên sàn | bóng tiếp xúc: tấm nằm sàn, sẫm và nhỏ, sát chân | bóng to nhạt: vật như lơ lửng |

Nguyên tắc chung: nguồn sáng của effect nằm **trong** effect. Mặt khói quay về lõi nổ sáng, mặt kia tối. Đèn từ trên trời xuống chỉ hợp với khói đã rời khỏi lửa.

## Lỗi hiện hình

| Thấy | Nguyên nhân | Sửa |
|---|---|---|
| Hai mặt nhấp nháy sọc vằn | cùng độ sâu | tấm nằm sàn nhấc 1–2 cm, hoặc `bias` kéo về camera. Không đặt hai tấm trùng cao độ |
| Texture gãy theo đường chéo trên dải thon | tấm hình thang chia hai tam giác, UV nội suy từng tam giác | thêm cột và hàng đỉnh, đừng một ô một đoạn; hoặc giữ mesh bề rộng đều và cho **texture** thon |
| Mặt mesh lộ từng miếng phẳng | pháp tuyến theo mặt | pháp tuyến theo đỉnh cho vật mềm. Băng, đá, pha lê thì để theo mặt |
| Tối sáng ngược khi lật mesh | scale âm làm pháp tuyến quay vào | lật lại thứ tự đỉnh, hoặc lật UV thay vì lật mesh |
| Đốm trắng nhấp nháy ở xa | vân nhỏ hơn điểm ảnh, HDR cao | bật mip, hạ HDR của vân, để bề mép theo đạo hàm |
| Viền đen quanh sprite | màu của điểm trong suốt là đen, lọc kéo vào | đổ màu mép ra vùng trong suốt trước khi lưu |

## Kỹ thuật lớn, chưa có trong runtime

Biết để không hứa nhầm, và để biết khi nào đáng làm.

| Kỹ thuật | Cho gì | Khi đáng |
|---|---|---|
| Trường khoảng cách bằng lan nhảy (jump flood) | quầng, viền đều bề dày quanh hình bất kỳ, tính trong vài lượt | viền đổi hình liên tục, quầng rất rộng |
| Mô phỏng chất lỏng một lượt trên ảnh | khói, mực phản ứng với vật đi qua | effect tương tác. Effect phát một lần thì flipbook rẻ hơn và kiểm soát được |
| Gợn nước bằng hai ảnh cao độ | vòng sóng chồng nhau, dội tường | mặt nước chơi được. Một vòng sóng thì dùng mesh vòng |
| Hoa văn phản ứng khuếch tán | đốm da, san hô, gỉ lan | nướng ra ảnh thứ tự, không chạy lúc chơi |
| Lọc chất tranh (Kuwahara) | mảng cọ từ ảnh realistic | nướng vào texture, không làm hậu kỳ |
| Đổi hướng theo ba trục (triplanar) | vân phủ khối không cần UV | đá, vỏ băng mesh riêng |

## Nguồn

Lời và công thức viết lại cho skill này. Ý học từ [The Book of Shaders](https://thebookofshaders.com/) (hàm nắn, hình, lưới, nhiễu), [tinyrenderer](https://github.com/ssloy/tinyrenderer) (tọa độ, pháp tuyến, bóng, khe tối), [LYGIA](https://github.com/patriciogonzalezvivo/lygia) (danh mục kỹ thuật; giấy phép chỉ phi thương mại, không chép mã), [OKLab](https://bottosson.github.io/posts/oklab/). Giấy phép: [licenses.md](licenses.md).
