# Kỹ thuật shader cho hình: mask chồng, tan, méo, khúc xạ

**Loại:** Cách làm, dùng cho mọi chất.

Đọc file này khi hình đúng dáng mà vẫn **phẳng, đứng hình, như tấm dán**. Nguyên nhân gần như luôn là một texture làm hết mọi việc. Bản giàu chi tiết tách ra: một ảnh lo **dáng ngoài**, ảnh khác lo **vân chạy bên trong**, ảnh thứ ba quyết định **chỗ nào thủng, lúc nào**.

Ba tệp chia nhau: tệp này là cách chung cho mọi chất; [liquid.md](liquid.md) là nước, lửa dải, chất chảy thành dòng (họ `water`, `splash`); [from-ref.md](from-ref.md) là cách lấy thẳng dáng, khe, lỗ, bọt từ ảnh hoặc video ref. Bảng dưới chỉ đúng chỗ.

Mục: [Chọn theo cái đang thiếu](#chọn-theo-cái-đang-thiếu) · [Mask chồng: texture này cắt theo hình của texture kia](#mask-chồng-texture-này-cắt-theo-hình-của-texture-kia) · [Tan: cắt ngưỡng mềm theo nhiễu](#tan-cắt-ngưỡng-mềm-theo-nhiễu) · [Méo UV](#méo-uv) · [Trôi theo xoáy](#trôi-theo-xoáy) · [Đèn theo hướng màn hình](#đèn-theo-hướng-màn-hình) · [Phá lặp của ô tan](#phá-lặp-của-ô-tan) · [Vỡ từng mảnh](#vỡ-từng-mảnh) · [Nguồn](#nguồn)

## Chọn theo cái đang thiếu

| Nhìn thấy | Kỹ thuật | Mục |
|---|---|---|
| Vân bên trong đứng yên hoặc trôi cả tấm | mask theo hình, vân trượt bên trong | [Mask chồng](#mask-chồng-texture-này-cắt-theo-hình-của-texture-kia) |
| Vân đều như tóc chải, lặp thấy được | hai lớp vân lệch cỡ, lệch tốc, đặt chéo; thêm mask mảng lớn | [Mask chồng](#mask-chồng-texture-này-cắt-theo-hình-của-texture-kia) |
| Mép nhẵn như cắt giấy | cho vân ăn vào mép, méo nhẹ trước khi cắt | [Tan](#tan-cắt-ngưỡng-mềm-theo-nhiễu), [Méo UV](#méo-uv) |
| Tan bằng cách mờ đều | cắt ngưỡng mềm theo nhiễu, viền sáng ở mép cắt | [Tan](#tan-cắt-ngưỡng-mềm-theo-nhiễu) |
| Vệt hiện một lần rồi đứng, hoặc tắt cả tấm | giờ tới và giờ rút theo từng quãng | [Giờ tới và giờ rút](liquid.md#giờ-tới-và-giờ-rút) |
| Dáng ngoài đổi liên tục trên ref | tách thêm lớp, nhiều hạt lệch giờ, nhiễu khoét mép; dải chính của effect mà vẫn thiếu thì vài dáng bằng trường khoảng cách | [Đổi dáng mà không vẽ từng khung](layers.md#đổi-dáng-mà-không-vẽ-từng-khung), [Hình theo khung](liquid.md#hình-theo-khung-bằng-trường-khoảng-cách) |
| Nước, kính đục như sơn | khúc xạ nền, độ đặc theo tông | [Trong mờ và khúc xạ](liquid.md#trong-mờ-và-khúc-xạ) |
| Trắng chỗ nào cũng trắng | nén nửa trên của tông | [Tông và quầng](liquid.md#tông-và-quầng) |
| Quầng như ống neon, ngả kem trên nền vàng | quầng một phía, nửa phủ nửa cộng | [Tông và quầng](liquid.md#tông-và-quầng) |
| Mảnh văng như rễ cây, xương | mảnh gai lõm cạnh nối cổ hẹp, lấy dáng từ ref | [Nước văng](experience/water.md#nước-văng) |
| **Một tấm liền có vân**, ref là nhiều dòng tách nhau, có lỗ nhìn xuyên | mask cắt mở lỗ theo giờ | [Mask cắt](liquid.md#mask-cắt-từ-một-tấm-thành-nhiều-dòng) |
| Sợi như vạch kẻ trên giấy phẳng | bóng nổi lấy từ độ cao | [Bóng nổi](liquid.md#bóng-nổi) |
| Đúng ở góc ref, xoay ra thì phẳng | dòng riêng kéo về phía máy quay | [Dòng riêng lệch cao độ](liquid.md#dòng-riêng-lệch-cao-độ) |
| Không biết khe, lỗ, chỗ trắng nằm đâu; vẽ tay mãi không giống | kéo thẳng ref rồi suy ra texture | [Kéo thẳng ref rồi suy ra texture](from-ref.md#kéo-thẳng-ref-rồi-suy-ra-texture) |
| Bọt, mảnh văng đủ số lượng mà vẫn như giấy vụn, thưa hoặc sai chỗ | mảng lớn trước, hướng xếp và khoảng trống theo ref, hình có lỗ và cổ hẹp; vài mảng lớn nhất thì theo dõi riêng | [Theo dõi từng mảng của ref](from-ref.md#theo-dõi-từng-mảng-của-ref) |
| Khói, bụi nở xong thì đứng hình, hoặc chỉ to ra | trôi theo xoáy, viền cũng cuộn | [Trôi theo xoáy](#trôi-theo-xoáy) |
| Sprite xoay, lật, dùng lại ở phía kia thì mặt sáng sai chỗ | đèn tính theo hướng màn hình | [Đèn theo hướng màn hình](#đèn-theo-hướng-màn-hình) |
| Ô tan lát nhiều lần, thấy cùng một đốm xếp hàng | đọc ô ở chỗ lệch riêng từng vùng | [Phá lặp của ô tan](#phá-lặp-của-ô-tan) |
| Khiên, băng, kính tan như khói thay vì vỡ | mỗi mảnh một giờ biến mất | [Vỡ từng mảnh](#vỡ-từng-mảnh) |
| Nét cuối, sợi mảnh nhạt hoặc mất hẳn trước ref | nở nét trước khi mép mềm ăn, đặt tông trắng cho khung đó | [Nét cuối và sợi mảnh](experience/water.md#nét-cuối-và-sợi-mảnh) |

## Mask chồng: texture này cắt theo hình của texture kia

Công thức gốc của mọi vệt chém, lửa, nước, năng lượng:

```glsl
float n = a(uv*vec2(1.,1.) - t*v1).r * b(uv*vec2(1.9,.6) - t*v2 + .37).r * 2.;  // hai vân nhân nhau, ×2 để giữ độ sáng
float shape = main(uv).a;                                                        // hình đứng yên, hoặc đổi theo khung
alpha = smoothstep(0., soft, shape - (1. - n)*eat);                              // vân ăn vào mép của hình
```

- **Hình và vân không cùng một ảnh.** Hình bám dải, vân trượt qua. Kéo UV của ảnh hình thì cả dáng chạy mất.
- Hai lớp vân: cỡ lệch 1,6–2 lần, tốc lệch 1,3–1,7 lần, lớp hai **đặt chéo 3–5°**. Song song thì ra vân đĩa than.
- Lớp mask thứ ba, nhiễu to bằng một phần ba chiều dài vân, trôi cùng dòng: nhân vào cả sợi lẫn chỗ trắng. Nó tạo mảng đậm mảng nhạt, phá cảm giác lặp.
- Tốc độ tính bằng **mét mỗi giây dọc đường**, không phải UV: `u = quãng_đường / cỡ_ô`. Dải dài ra thì sợi không giãn.
- Mỗi hạt, mỗi dải lệch UV một số ngẫu nhiên (`seed`).
- Sợi dài thật dài sinh bằng tích phân đường trên trường hướng (LIC): `water.py tiles`. Nét thoi vẽ tay ra que, không ra dòng chảy.

## Tan: cắt ngưỡng mềm theo nhiễu

```glsl
float k = mix(-feather, 1. + feather, progress);
float a = smoothstep(k - feather, k + feather, noise);
float rim = a * (1. - smoothstep(k + feather, k + feather + rimW, noise));   // viền từ hai ngưỡng
```

- Quãng ngưỡng phải rộng hơn 0–1 một đoạn `feather`, nếu không khung đầu đã thủng và khung cuối còn sót.
- Nhiễu phải **trải đều độ xám** (cân bằng histogram). Nhiễu thường dồn quanh 0,5 nên nửa đời đầu đứng yên rồi tan ào một phát.
- Méo UV **trước** khi cắt ngưỡng thì mép tan uốn lượn; méo sau chỉ rung cả tấm.
- Nhiễu của vệt kéo dài theo chiều chạy 3–5 lần. Nhiễu tròn cho ra lỗ bọt biển.
- Ảnh thứ tự (gradient, ảnh cháy) thay cho nhiễu khi cần tan theo đường mong muốn: mép vào trong, đuôi lên đầu.

## Méo UV

- `uv += (noise(uv*s + t*v) - .5) * k`. Biên độ theo mét: gợn dọc 0,1–0,2 m, gợn ngang 0,01–0,02 m cho dải rộng 0,4 m. Gợn ngang quá 0,03 thì nét mảnh thành răng cưa.
- Chỗ mesh nhìn gần cạnh, một điểm ảnh ăn cả đoạn dài: giảm méo theo `fwidth(quãng đường)`.
- Ruột cuộn mà không trôi: flow map hai pha, mỗi pha chạy lệch nửa chu kỳ rồi trộn.

## Trôi theo xoáy

`params.curl: [biên độ, cỡ xoáy, giây một nhịp, dâng]`, họ `gradient`, `warp` là một ô nhiễu mềm (`real-fbm`, `nz-smoke`).

Hướng chảy lấy vuông góc với sườn dốc của nhiễu nên chỉ xoáy, không chỗ nào dồn hay rách. Hai bản của hình lệch nhau nửa nhịp, bản này giãn tới hạn thì bản kia vừa về 0, trộn qua lại: trôi mãi mà không thấy giật.

| Chất | biên độ | cỡ | nhịp | dâng |
|---|---|---|---|---|
| khói, bụi lưu lại | .12–.18 | 1–1,5 | 1,5–2,5 | .1 |
| lửa, hơi nóng | .1–.15 | 2 | .6–1 | .4 |
| sương, hơi lạnh bò sàn | .1 | .8 | 3–4 | 0 |

- **Khác `params.flow`**: `flow` méo ruột bằng nhiễu thẳng, viền gần như đứng. `curl` cuộn cả viền lẫn ruột. Thân cầu năng lượng giữ dáng thì `flow`, khói thì `curl`.
- Rìa ô tự đứng yên, nên hình chừa lề từ 8% là không lộ mép tấm.
- Biên độ trên .25 thì chi tiết nhỏ nhòe vì hai bản lệch nhau xa. Muốn đổi dáng lớn thì chồng nhiều cụm lệch giờ và khoét bằng `dpx`, đừng tăng `curl`.
- Đừng cho nét stylized mép cứng: trộn hai bản ra hai viền chồng nhau. Không chạy cùng `morph`.
- Hạt sống dưới .4 s thì không ai thấy, mà mỗi điểm tốn thêm sáu lần đọc ảnh.

## Đèn theo hướng màn hình

`params.lit: [độ mạnh, nét nhỏ, tầm, gỡ bóng cũ]`, `params.litDir: [x, y, z]` là hướng **tới** nguồn sáng, họ `gradient`.

Bóng vẽ sẵn trong ô chỉ đúng khi sprite đứng yên. Xoay 180° là khói sáng từ dưới lên. Ở đây lấy độ dày của hình (alpha làm nhòe) làm khối tròn, độ xám làm nét nhỏ, rồi so độ cao hai phía theo hướng đèn đã đổi về trục của ô.

| Số | Nghĩa | Khoảng |
|---|---|---|
| độ mạnh | chênh sáng tối | .8–1,3 |
| nét nhỏ | 0 chỉ khối lớn, 1 chỉ vân | .2–.35 |
| tầm | khoảng so, theo bề ngang ô | .04–.06 |
| gỡ bóng cũ | bớt bóng đã vẽ sẵn trong ô | .6–.9 với ô `real-*`, 0 với ô phẳng |

- Nổ, lửa: `litDir` chỉ về lõi, và tắt dần cùng lõi bằng cách để lớp nguội (`cool`) tối hơn. Khói đã rời lửa: `[-.4, .85, .35]`.
- Dùng khi hạt có `rot` ngẫu nhiên, `mirror`, `spin`, hoặc một sprite dùng lại ở hai phía của nguồn sáng.
- Đừng dùng cho nét stylized: mảng tông vẽ tay thành loang lổ. Ở đó hạn chế xoay ±20°, hoặc vẽ bóng riêng.
- Năm lần đọc ảnh thêm mỗi điểm: chỉ cho lớp chính, dưới khoảng 20 hạt lớn.

## Phá lặp của ô tan

`params.loose: true`, họ `gradient`, `erosion`. Mặt phẳng chia tam giác, mỗi đỉnh đọc ô `erode` ở một chỗ lệch riêng, trộn ba lần đọc rồi trả lại độ tương phản đã mất.

- Dùng khi `erodeUV` lát trên 3 lần: tấm sàn rộng, tường, vùng chiêu, vỏ vòm.
- Đừng dùng với ô có thớ một chiều, có ô đều, hoặc ảnh thứ tự: sợi bị cắt khúc, ô bị chồng. Lát dưới 2 lần thì thừa.

## Vỡ từng mảnh

`erode` là ô mà mỗi mảnh một độ xám phẳng: `python scripts/noise.py make shard TAM/tex`. `dpx` 1 → 0, `shade: [.02, 0]`. Mảnh mất trọn từng cái một thay vì mòn dần. Vạch nứt khớp mảnh, lan từ chỗ trúng, và lúc nào cần thêm hạt mảnh bay: mục "Vỡ từng mảnh" trong [noise.md](noise.md).

## Nguồn

Phần kỹ thuật chung tổng hợp từ các bài dưới, lời và số đo ở trên là của skill này.

- Mask cuộn nhân hai lớp: [realtimevfx, scrolling texture with mask](https://realtimevfx.com/t/vfx-basics-creating-the-scrolling-texture-with-mask-setup/1966), [các kỹ thuật shader hay dùng](https://realtimevfx.com/t/most-common-bread-butter-shaders-and-materials-techniques/19127)
- Alpha erosion: [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/shaders/alpha-erosion/), [cân bằng nhiễu](https://realtimevfx.com/t/what-is-your-alpha-opacity-mask-clip-erode-animation-workflow-like/7705), [viền từ hai ngưỡng](https://mirzabeig.substack.com/p/unity-tutorial-dissolve-shader-part-2)
- Ảnh thứ tự: [Sacred 2 burning map](https://simonschreibt.de/gat/sacred-2-burning-map/), [vfxdoc, textures](https://vfxdoc.readthedocs.io/en/latest/textures/overview/)
- Méo và flow map: [vfxdoc, texcoord](https://vfxdoc.readthedocs.io/en/latest/shaders/texcoord/), [Catlike Coding, texture distortion](https://catlikecoding.com/unity/tutorials/flow/texture-distortion/)
- Khúc xạ có so depth: [Catlike Coding, looking through water](https://catlikecoding.com/unity/tutorials/flow/looking-through-water/)
- Nước stylized: [thác nước kiểu RiME](https://www.therookies.co/blog/stylized-vfx-in-unity-a-rime-inspired-waterfall/), [80.lv, stylized waterfall](https://80.lv/articles/creating-a-stylized-waterfall-in-unity-part-1), [80.lv, vệt nước quanh gậy](https://80.lv/articles/wukong-s-spinning-staff-water-vfx-powered-by-ue5-s-niagara-liquigen)
- Slash: [đuôi đứt thành nét](https://zenn.dev/kurie/articles/62049e2d3808b4), [Zelda style combat VFX](https://80.lv/articles/creating-stylized-combat-vfx-in-the-zelda-style/), [godotshaders, slash](https://godotshaders.com/shader/slash-shader/)
- Nhiễu, hàm nắn, hình, sáng: [noise.md](noise.md), [shader-math.md](shader-math.md) ghi nguồn riêng. Các mục từ [Trôi theo xoáy](#trôi-theo-xoáy) tới [Vỡ từng mảnh](#vỡ-từng-mảnh) học ý từ [The Book of Shaders](https://thebookofshaders.com/), [tinyrenderer](https://github.com/ssloy/tinyrenderer), danh mục của [LYGIA](https://github.com/patriciogonzalezvivo/lygia); mã là của skill này. Giấy phép: [licenses.md](licenses.md)
- LIC: [Cabral và Leedom 1993](https://cs.brown.edu/courses/cs237/2000/1999/cabral.pdf)
