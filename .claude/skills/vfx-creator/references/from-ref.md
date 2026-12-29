# Lấy hình thẳng từ ref: kéo thẳng dải, theo dõi từng mảng

**Loại:** Cách làm, dùng cho mọi chất.

Đọc khi có ảnh hoặc video ref rõ và hình bám một đường cong, hoặc ref là video có bọt, nước văng, mảnh vỡ.

Mục: [Kéo thẳng ref rồi suy ra texture](#kéo-thẳng-ref-rồi-suy-ra-texture) · [Theo dõi từng mảng của ref](#theo-dõi-từng-mảng-của-ref). Dựng xong thì đo lại: [measure.md](measure.md)

## Kéo thẳng ref rồi suy ra texture

Dùng khi có ảnh hoặc video ref và đã có đường 3D khớp trên ảnh. Trên ảnh, dải cong và bị phối cảnh nén nên không đọc được khe, lỗ, chỗ trắng. Kéo thẳng ra thì mọi dòng chảy nằm ngang, và ô nào của ảnh thẳng cũng là đúng ô đó của texture.

```sh
python scripts/closeup.py ride effect.json INPUT_DIR a.png --layer PA1 --at 5,7      # đường có nằm đúng đỉnh dải không
python scripts/trace.py   look effect.json INPUT_DIR b.png --layer PA1 --at 5,6,7,8  # ref kéo thẳng | độ phủ | tông (đỏ: không tin)
python scripts/trace.py   take effect.json INPUT_DIR trace-PA1.npz --layer PA1
python scripts/water.py   band bands.json OUT                                        # band.json có "trace": {"file": …, "skip": …}
python scripts/trace.py   split effect.json RA.html INPUT_DIR --layer PA1            # số dòng tách rời, ref cạnh bản dựng
```

1. **Khớp đường trước.** Lệch 5 px thì khe và viền dồn sang dòng bên cạnh. `ride` phải nằm đúng trên đỉnh ở mọi khung.
2. **Làm mượt chỉ theo hàng ngang.** Nhiễu nén ảnh mất, mép trên dưới của từng dòng còn nguyên. Làm mượt đều hai chiều là mất khe.
3. **Tách nền**: màu thấy = phủ × màu nước + (1 − phủ) × nền. Nền lấy điểm giữa của mọi khung. Dải màu `--ramp` phải có cả màu **tối nhất** nhìn thấy, thiếu nó thì khe lam đậm bị đọc thành lỗ.
4. **Tách phủ và tông.** Phủ quyết định dày hay mỏng (kênh A, B), tông chỉ quyết định màu (kênh G). Nhân hai thứ vào nhau thì chỗ lam đậm biến thành màng trong suốt.
5. **Chỗ không tin thì bỏ**: nhân vật hoặc dải khác đè lên, ghi vào `skip`: `[từ, tới, giây đầu, giây cuối]`. Ở đó dùng đường viền chấm tay. Đường chấm tay ở chỗ khác chỉ là hàng rào, thả rộng ra 3–15 hàng để không gọt mất bề dày thật.
6. **Ref là khuôn, không phải texture.** Ảnh ref vài trăm điểm ảnh, bị nén: lấy bố cục, khe, lỗ, chỗ trắng. Sợi mảnh hơn vẫn do lớp sợi chạy sinh ra. Dán thẳng ảnh ref lên dải thì nhòe và đứng hình.

7. **Cửa sổ làm mượt `--run` phải ngắn hơn chi tiết muốn giữ.** Mặc định 9 cột hợp với nước chảy dọc. Bọt cuộn **ngang** dòng bị cửa sổ dài lấy trung bình mất: chạy `take … --run 2` tới `4`, rồi trong `trace` hạ `along` còn .008–.015.
8. **Trộn hai khung ref thì phải trượt.** `params.trace: [độ gắt của tông, mét nước trượt giữa hai khung ref]`. Khung trước trượt tới, khung sau trượt lui, gặp nhau ở giữa. Trộn tại chỗ thì bọt trong lòng nháy chứ không chảy.

Khóa của `trace` trong `band.json`:

| Khóa | Nghĩa | Số thường dùng |
|---|---|---|
| `thick`, `film` | độ phủ từ đâu là nước dày, từ đâu là có nước | .46, .10–.16 |
| `along` | làm mượt mép dọc dòng (m) | .035; giữ bọt cuộn ngang thì .008–.015 |
| `grow` | nới hàng rào chấm tay vào phía trong (m) | .06 |
| `hand` | tông ở quãng ref bị che: nền, thêm ở đỉnh sóng | .34, .5 |

Mỗi khung trong `keys` có thể ghi đè `hand`, `film` (một số, hoặc `[[phần đường, ngưỡng]…]` khi chỉ một quãng cần gắt hơn) và `bold` ([nét cuối của nước](experience/water.md#nét-cuối-và-sợi-mảnh)).

**Khung cuối cũng lấy từ ref.** Đọc tới khung cuối cùng còn thấy nét, đừng để giờ rút tự cắt cho xong: nét mảnh lúc tan hay mất sớm hơn ref.

Cách này dùng cho mọi hình bám đường cong: vệt chém, đuôi lửa, dải khói, beam. Chỉ cần đổi `--ramp` sang màu của chất đó.

## Theo dõi từng mảng của ref

Dùng cho **vài mảng lớn mắt nhìn thẳng vào**, sau khi đã thử 4–6 hình vẽ sẵn mòn bằng `dissolve` ([layers.md](layers.md)) mà vẫn ra giấy vụn. Không dùng cho cả đám, không dùng cho lửa và khói. Là bọt hoặc nước thì đọc thêm [experience/water.md](experience/water.md).

Mắt nhận ra một đám mảng rời bằng **mảng lớn liền khối, hướng xếp và khoảng trống giữa các mảng**. Lấy ba thứ đó từ ref trước, thường đã đủ. Theo dõi từng mảng thì mỗi mảng là một vật: đường đi riêng, sinh và tan đúng lúc nó sinh và tan.

```sh
python scripts/foam.py mark effect.json INPUT_DIR SO.png --at 4,5,6,7            # mọi mảng sáng, để khoanh vùng
python scripts/foam.py take effect.json INPUT_DIR V.json OUT                      # flipbook khoảng cách tới mép + emit.points
python scripts/foam.py like effect.json RA.html INPUT_DIR V.json                  # diện tích dựng/ref và phần trùng, từng khung
```

1. **Khoanh vùng bằng mắt trên tờ `mark`** (`keep`). Áo, da, đá, tia phản chiếu cũng trắng: cắt bằng `cut`. Ranh vùng tự rách theo nhiễu, ô kề nhau gộp làm một, nên không lo mảng bị cắt thẳng.
2. **Mỗi khung ref đúng một bước flipbook**, giờ riêng từng mảng (`points[].film`). Chia bước đều theo đời hạt thì hai dáng lệch giờ trộn vào nhau, mảng teo lại.
3. **Lưu khoảng cách tới mép và hướng trôi**. A khoảng cách, R độ đặc và tông, G B điểm này sẽ trôi đi đâu ở bước sau. `params.drift: [tầm trôi (phần ô), κ]`: hình cũ trôi tới, hình mới trôi lui, trộn khoảng cách rồi mới cắt. Nhờ vậy giữa hai khung ref vẫn là một mảng đang uốn. `like` không đo được chỗ này: xem các giờ lẻ (4,3; 4,7; 5,1…) xếp cạnh nhau.
4. **Đặt lên mặt nào** (`planes`): mảng bứt khỏi dải thì nằm quanh mặt phẳng của vòng đó, rải sâu thêm theo tia nhìn (`deep`). Mảng quanh chân dùng mặt sàn với `"stand": true`: tấm đứng ở chỗ mép dưới chạm sàn, nên bọt nằm **trước** thân người chứ không chui vào trong.
5. **Giải ngược nét, không cắt ngưỡng, không nở.** Video nhỏ hơn tệp ảnh nên sợi chỉ còn là vệt mờ. `take` coi độ sáng là độ phủ của một điểm ảnh gốc rồi tìm hình trắng đen sắc nét mà thu nhỏ lại ra đúng độ phủ đó. Hình của khung trước trôi sang làm điểm xuất phát cho khung sau, nên lỗ và nhánh không nhảy chỗ.
   - Độ trắng khi đặc hẳn đo theo từng mảng (`planes.<tên>.white` để ép khi mảng quá nhỏ).
   - Chỗ đáng lẽ đặc mà ref kém sáng: mở khe mảnh dọc mảng đúng bằng phần thiếu, chừa mép ngoài.
   - `like` so ở cỡ điểm ảnh gốc và in cả bề dày. Diện tích đủ mà bề dày hơn ref là bọt béo.
6. Hai cỡ ô (`sheets`): mảnh nhỏ một tờ, mảng lớn một tờ. Mảng lớn nhất quyết định người xem thấy giống hay không, nên soi nó trước.
7. Xoay camera: mỗi mảng là tấm quay về mắt nhưng giữ trục dài 3D (`points[].up`), nên cả đám không lật theo camera.

Dùng y như vậy cho tàn lửa lớn, mảnh vỡ, cụm khói rời. Vòng làm: `take`, `build`, `like`, rồi `closeup.py zoom` ở khung lệch nhất.
