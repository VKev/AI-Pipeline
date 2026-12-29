# Cách làm theo chất: thân nhiều tầng, dải chảy, chém, khói

**Loại:** Cách làm, cho từng chất.

Đọc đúng mục của part đang làm, trước khi viết `tech` cho nó.

| Part là | Mục |
|---|---|
| thân lốc, miệng xoáy, ống, vòm, khiên, thân beam | [Nhiều tầng lệch tốc](#nhiều-tầng-lệch-tốc-strata) |
| dải nước, dải lửa, dải năng lượng: dáng giữ chỗ, lòng chảy | [Vân trượt trong mask](#vân-trượt-trong-mask-masked) |
| cung chém và vệt trúng đòn | [Chém](#chém-hiện-xong-chưa-phải-là-hết) |
| nước văng, bọt | [experience/water.md](experience/water.md) |
| khói, hơi, bụi, xoáy khói | [Khói](#khói-đổi-dáng-không-chỉ-trôi) |

## Nhiều tầng lệch tốc (`strata`)

Một thân xoáy quay cả tấm là nón sơn trên bàn xoay. Muốn có chiều sâu thì **tách lọn trong thân ra thành tầng**: cùng mesh, cùng chiều, mỗi tầng một texture và một tốc độ. Lọn sáng trượt qua lọn tối, khe hở mở ra rồi khép lại, mắt tự hiểu cái nào nằm trong cái nào nằm ngoài.

Số trong bảng là kinh nghiệm từ một lốc xoáy: giữ thứ tự chậm trong, nhanh ngoài, còn con số chỉnh theo effect.

| Tầng | Tốc độ so với gió | Vẽ | Phủ |
|---|---|---|---|
| nền, trong cùng | 0,5–0,6 | mảng to, tối, đặc | kín |
| lọn lớn | 0,75–0,9 | bản rộng, tông giữa, mép một bên sắc | 35–50% |
| lọn sáng | 1,0–1,15 | rộng bằng nửa lọn lớn, bão hòa hoặc sáng | 20–30% |
| sợi, ngoài cùng | 1,35–1,6 | mảnh bằng một phần mười, gần trắng, thưa | 5–10% |

- **To thì chậm và tối, mảnh thì nhanh và sáng.** Đảo lại là chiều sâu lộn ngược.
- Hai tầng kề nhau chênh 1,2–1,6 lần. Dưới 1,2 không thấy trượt, đúng 2 hoặc 3 lần thì cứ vài nhịp lại trùng hình.
- Mỗi tầng **một texture riêng có khoảng hở**. Lấy một ảnh chạy hai tốc độ thì ra bóng ma của chính nó.
- Góc xoắn của các tầng lệch nhau 5–15°, và tầng nhanh leo nhanh hơn: các lọn cắt chéo nhau chứ không song song.
- Tầng ngoài nhô ra 1–1,5% bán kính. Bằng nhau thì chớp, nhô nhiều thì rời ra như áo khoác.
- Số lọn một vòng của tầng nhanh ít thôi: mỗi khung hình đi quá một phần ba khoảng cách hai lọn là mắt thấy quay ngược.
- Sinh lệch: nền có trước, sợi có sau cùng. Lúc vỡ sợi rách trước, nền giữ lại vài khung.
- Chừa mảng tối rộng không lọn sáng nào đi qua trong chốc lát. Chỗ nào cũng có lọn thì lại phẳng.
- Dải gió, bụi, lá **bay ngoài** thân không phải tầng. Chúng có đường bay riêng ở bước 3D.

Tốc độ lấy từ `layers` của gió ở bước 3D, đừng tự đặt con số khác. Trong `effect.json`: mỗi tầng một lớp cùng `mesh: "wind"`, `shell` giống hệt nhau trừ `flow`, `climb`, `lift`, `uv`; ống và vòm thì khác `params.panWarpMain`.

## Vân trượt trong mask (`masked`)

Một ảnh không thể vừa giữ dáng vừa chảy. Tách làm hai: **ảnh hình** đứng yên hoặc đổi theo khung, **ảnh vân** trượt bên trong và bị hình cắt.

| Lớp | Tốc độ | Việc |
|---|---|---|
| sợi lớn | bằng dòng chảy đọc từ ref (m/s) | tông chính |
| sợi nhỏ, chéo 3–5° | nhanh hơn 1,3–1,7 lần | nhân với sợi lớn, làm sợi đứt nối |
| mảng loang to | gần bằng sợi lớn | chỗ đậm chỗ nhạt, phá lặp |
| mask cắt (`clip`) | chậm hơn sợi lớn một chút, 0,9 lần | khoét lỗ dài, mỗi lỗ mở một giờ: tấm thành nhiều dòng, dòng thành dây, dây đứt |

- Vân phải **ăn vào mép** của hình. Vân dừng ngay mép thẳng thì ra cửa sổ có tranh trôi phía sau.
- Ref có lỗ nhìn xuyên ra nền giữa các dòng thì bắt buộc có mask cắt. Ghi giây lỗ đầu mở và lỗ cuối mở, đọc từ ref.
- Ghi `layers: [{"name", "speed", "look"}]`, `speed` là mét mỗi giây dọc đường. Đọc từ ref bằng `python ../vfx-creator/scripts/closeup.py flow` khi đã có đường đi.
- Đi kèm `drain` với `curve` từ 1 (còn đủ) về 0 (rút hết), `dir` là chiều đuôi rút. Ghi trong `how` chỗ nào còn lại sau cùng.

## Chém: hiện xong chưa phải là hết

Một `wipe` chạy theo mũi kiếm rồi thôi thì dải thành tấm dán trong suốt phần đời còn lại. Mỗi lớp trên dải ghi **hai** kỹ thuật chạy cùng lúc: `wipe` hoặc `dissolve` cho hình, và `sweep` cho nét. Trong `how` của `sweep` ghi đủ ba chặng: cùng tốc độ kiếm, chậm dần sau khi kiếm dừng, trôi nốt lúc tan. Các lớp khác tốc độ nhau 1,2–1,6 lần, bằng nhau thì cả dải trượt như một tấm.

Cỡ, xoay, độ đặc không tính là đổi dáng. Vệt trúng đòn lớn nào chỉ có ba thứ đó thì thêm `dissolve` ăn từ gốc hoặc từ hai mép với nhiễu to, và chia thành vài vệt lệch giờ. Ghi `stages`.

## Khói: đổi dáng, không chỉ trôi

`flow` thường, `warp` nhẹ chỉ khuấy bên trong. **Đường bao vẫn là một.** Một dáng sống hai giây mà chỉ trôi đi thì mắt đọc ra con dấu, dù bên trong có cuộn. Khói cần ba thứ cùng lúc:

1. **Đổi đường bao theo tuổi**, ghi vào `stages`, ít nhất ba mốc: `[[0, "gốc dày, ngọn tù"], [0.35, "ngọn cuộn chữ S, màng hai trượt ra"], [0.7, "thủng hai lỗ, ngọn xé ba ngón"], [1, "đứt khỏi gốc, còn vài sợi"]]`. Dựng bằng `flow` có `swirl` (viền cuộn theo xoáy), `dissolve` nhiễu to với ngưỡng cao dần về ngọn, kéo dài theo tuổi, và hai ba luồng chồng nhau lệch giờ. Vẽ theo khung chỉ khi đủ [bốn điều kiện](choose-technique.md#khi-nào-được-vẽ-theo-khung).
2. **Mỗi bản một đời riêng**, ghi vào `vary`: `{"life": [1.4, 3.2], "speed": [0.5, 1.5], "size": [0.6, 1.5], "shape": "4 luồng gốc, lật ngẫu nhiên, vào ở khung 0–3, cuộn trái phải xen nhau"}`. `speed` và `size` là hệ số. Dưới 1,7 lần là cả đám đi như một.
3. **Sinh theo cơn**: hai ba cơn to nhỏ khác nhau, giữa các cơn gần như trống. Sinh đều tăm tắp là băng chuyền.

| Mốc | Tốc độ | Dáng | Độ đặc |
|---|---|---|---|
| 0–15% | nhanh nhất | gốc dày, một mép sắc | lên nhanh, chưa đầy |
| 15–45% | hãm còn một nửa | ngọn cuộn, thân thắt lại, màng hai trượt lệch | đầy nhất |
| 45–75% | trôi | thủng lỗ, ngọn xé | bắt đầu loãng từ ngọn |
| 75–100% | gần đứng | rời gốc, vài sợi | tan từ mép vào, không tắt đều |

Đứng cạnh nhau thì hai lớp khói không dùng chung curve, chung nhiễu, chung tốc độ. `check` so từng cặp trong một nhóm.

**Biên độ phải thấy được.** Méo hoặc cuộn dưới 5% bề rộng ô thì tắt đi cũng không ai biết. `flow` từ 0,12, `warp` từ 0,05. Bước dựng lấy đúng số này, muốn giảm thì sửa lại ở đây.
