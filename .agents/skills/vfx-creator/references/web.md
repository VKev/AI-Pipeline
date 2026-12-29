# Trang HTML 3D

**Loại:** Cách làm.

Đọc khi dựng, chụp, soát trang bằng `scripts/page.py`, hoặc khi `page.py check` báo HỎNG. Từng khóa của tệp nguồn: [effect-json.md](effect-json.md). Lốc, vòi rồng: [wind.md](wind.md).

Một effect là một tệp `effect.json`. `scripts/page.py` gom nó với texture, mesh, curve của skill thành **một tệp HTML chạy offline**: khung 3D xoay được, trục thời gian từng lớp, so ảnh ref, phim từng khung, bảng đo luật và phép tắt từng lớp. Runtime là WebGL2 thuần (`assets/web/runtime.js`), mọi công thức shader viết bằng GLSL ngay trong tệp đó. Đây là đích mặc định của skill và là bản chạy thật.

```sh
python scripts/page.py start INPUT_DIR effect.json   # nháp mọi lớp từ các bước phân tích của trang chung
python scripts/page.py brief INPUT_DIR HIT           # in lại quyết định của một nhóm hoặc một part
python scripts/page.py build effect.json RA.html     # trang nháp, để ngoài .output
python scripts/page.py check RA.html              # in ĐẠT/HỎNG, thoát mã 1 nếu còn mục hỏng
python scripts/page.py film RA.html phim.png      # 8 khung trên sân, tối, sáng, ảnh xám; --row dark lấy một hàng
python scripts/page.py shot RA.html a.png --t 0.3 --cam near --bg dark --solo V07
python scripts/page.py comp RA.html HIT hit.png   # tờ duyệt một component: 8 nhịp, 7 góc xoay, nền sáng, ảnh ref cùng vùng
python scripts/page.py shot RA.html a.png --t 0.3 --comp HIT --yaw 90 --pitch 10
python scripts/page.py jumps RA.html --cam game,near   # đi từng nhịp 1/60 giây, báo chỗ bật ra hay tắt phụt
python scripts/page.py publish effect.json INPUT_DIR  # ghi vào trang chung, người dùng tải lại là thấy
python scripts/page.py spec INPUT_DIR MOI/effect.json # lấy lại tệp nguồn, ảnh và texture vẽ riêng để sửa
```

`check, film, shot, comp, jumps, spec` nhận trang nháp hoặc `INPUT_DIR` (khi đó lấy bản dựng đang nằm trong trang chung). Sản phẩm giao cho người dùng chỉ có trang chung `INPUT_DIR/.output/vfx-pipeline-visualization.html`; `build` không chịu ghi vào `.output`.

Có ảnh ref đã phân tích thì bắt đầu bằng `start`. Không có thì bắt đầu từ mẫu cùng tình huống và phong cách trong `assets/templates/`, đổi dần thành effect cần dựng. Mọi mẫu đã đạt hết mục đo. Nổ stylized thì dùng `assets/web/example.json` (23 lớp, lửa và khói vẽ tay).

## Tấm, dải, mesh trên trang

Dạng của từng lớp đã chốt ở bước 3D, bảng cặp `mesh` · `orient` ở [build-3d.md](build-3d.md). Lửa bén trên sàn là `quad` · `upright`, tia mọc từ điểm chạm là `quad` · `radial` + `pivot:[.5,0]`.

Khối vẽ tay ghép từ nhiều cụm chỉ đúng dáng ở góc đã vẽ. Cụm trên lùi, cụm dưới nhô ra trước, nên nhìn ngang thành một dải nghiêng. Gắn `rig` cho mọi lớp thuộc khối (lửa, khói, gai, vệt khói, vòng khói): cả khối xoay theo camera quanh điểm chạm, góc nào cũng thấy đúng mặt vẽ. `sway` 10–15° giữ lại chút lệch chiều sâu khi xoay. Tia, đá, vòng sóng và vết cháy ở nguyên trong 3D, nhờ vậy cảnh vẫn có khối.

Trong khối: mỗi tấm một độ sâu `z` khác nhau (cụm trước +0,6 m, cụm sau −0,4 m); `sort: true`; `soft` 3–6 để chân sprite không bị sàn cắt ngang; `aim` để đỉnh từng cụm luôn chỉ ra xa tâm nổ, xoay camera tới đâu cũng thế. Khói phía sau (to, sống lâu), lửa phía trước (nhỏ, chết sớm).

**Tô màu.** Texture luôn xám, màu nằm ở `params.ramp`, dùng được cho mọi họ có hình. Ba cách viết:

| Viết | Khi nào |
|---|---|
| `"ramp": "hit-spike"` | dải màu mà `paint.py make` đã ghi vào `tex/ramps.json` cho texture đó |
| `"ramp": [[0,"#12355c"],[0.4,"#3f86c4"],[1,"#f4feff"]]` | dải của bước Texture, `start` điền sẵn |
| `"ramp": {pos, hot, cool}` | màu đổi theo tuổi hoặc theo `heat`. `page.py ramp effect.json LỚP ramp.png` in dạng này từ hai dạng trên để sửa tiếp |

Kèm theo: `params.paint` là mức đẩy phần sáng của nét lên HDR, `hdr` của lớp nhân thêm vào sau. Khói xám không cần dải có thể dùng `dark, mid, core` với `coreLight`, `coreHeat` để tấm gần lõi nóng hơn, `rim` cho mép nguội trước: nhanh, nhưng cụm tròn và đều.

Khối `toon` trên dome hay cầu hợp khi camera đi xuyên qua hoặc sát vào khói; còn lại nó dễ lộ ra những quả cầu tròn.

## Dựng lại từ ảnh ref

Đủ các bước BBox, Motion, Part, 3D, Texture, Animation thì `page.py start INPUT_DIR effect.json` lo ba việc hay sai nhất: camera, vị trí hạt, thời gian. Mỗi part thành một lớp cùng ID, ảnh ref xuất ra `ref/`, vật cứng thành khối trên sân, kỹ thuật động thành `params` và curve.

- Lớp nháp có `"todo"` ghi còn thiếu gì. `build` và `publish` bỏ qua lớp còn mục này, nên xóa nó khi lớp đã xong.
- Curve lấy từ mô phỏng của bước 3D chỉ là khung. `job`, `enter`, `leave`, cỡ cuối cùng, số lượng và nhịp vẫn là việc của người dựng.
- Thiếu bước 3D, Texture hay Animation thì nháp vẫn ra nhưng phần đó là đoán. Thiếu Motion hoặc Part thì dừng.

Khi không có trang phân tích:

1. **Camera.** `python scripts/camera.py solve …` lấy góc cúi từ hộp bao của vòng sóng trên sàn, tiêu cự từ điểm tụ của cạnh đứng, tỉ lệ mét từ chiều cao nhân vật. Vòng bị che thì khai cạnh dùng được (`x,y,w,h:TRB`). Sai số dưới 5 px là dùng được.
2. **Vị trí hạt.** Dải, tia, sét quanh một điểm thì sinh bằng `form3d.py make`, chỉ lấy tầm xa, bề rộng và vài dải chính từ ref. Một ảnh không cho biết độ sâu, ghi điều này vào `notes`.
3. **Thời gian.** Gán mốc theo dải tuổi thọ trong [timing-motion.md](timing-motion.md), ghi là giả định. Phần nào trong ảnh đứng yên trong khi phần khác đã chạy thì cho nó một `group` riêng và đặt `refs[].clocks`.

Cả hai trường hợp:

- **Nền.** `stage.plate` là ảnh nền đã xóa VFX. Trang chiếu ảnh này lên sàn và tường theo camera ref, nên xoay nhẹ vẫn đúng. Không có nền thì bỏ `stage`, trang dùng sàn lưới tối.
- **So từng cặp** trong mục "So với ảnh ref", sửa lớp lệch nhiều nhất trước. Thứ tự nên làm: dáng khối, rồi màu theo từng ảnh, rồi gai và tia, cuối cùng là vòng, vệt khói và vết cháy. Đo cả quãng đường hạt đã đi ở từng ảnh (vụ nổ mẫu: 48% ở 0,07 s, 92% ở 0,17 s so với 0,30 s) rồi chỉnh `speed` cho khớp.
- Lỗi vẽ của ảnh ref (hạt nhảy lùi, cỡ đổi đột ngột) thì sửa theo mô phỏng của `vfx-3d`, không chép lại, và ghi vào `notes`.

## Trang tự đo gì

Ở mọi effect:
- Luật chung: bậc sáng tách nhau, lớp nào cũng có cách ra, hạt bay có hãm (trừ lớp mang motion rơi, hút, bốc, trôi), bảng lớp đầy đủ.
- Từng component trong `components` khi xoay bảy góc: còn từ 40% diện tích, không lớp nào phẳng, mất hình hay lệch tâm.
- Hình chính dùng texture vẽ riêng: lớp còn mượn hình trong kho mà không có `note` thì hỏng.
- Tắt từng lớp ở camera game: đổi dưới 12 px trên khung 480×270 thì coi như không thấy, nên bỏ hoặc làm rõ hơn. Lớp `tối` được thử thêm trên nền sáng.
- Lớp sinh sau khung chạm: nhịp đầu và nhịp cuối chỉ thấy dưới 30% (cỡ nhân alpha nhân phần chưa tan), trừ lớp lóe, vật rắn và lớp có motion vào nhanh hoặc `note`.

Theo `situation`:

| Mục | Áp cho |
|---|---|
| Khoảnh khắc trắng nhất sớm: khung 0–1 | muzzle |
| … khung 0–2 | hit, explosion, slam |
| … khung 0–3 | slash, dash |
| Khung 18 còn dưới 5% điểm sáng | slash, hit, muzzle; explosion và slam khi `style` là stylized |
| Khối bung: khung 3 đạt từ 60%, khung 8–24 không tụt dưới 80% khung 8, khói đi từ 90% xuống 10% trong ít nhất 0,95 s | explosion |
| Khối nhiều cụm (`sort: true`) xoay 45–270° vẫn còn từ 75% diện tích | explosion, slam, dust, zone, aura, shield, ambient |
| Liền mạch ở 60 khung mỗi giây: không nhịp nào đổi hẳn quá 20% khối | explosion, slam, dust, zone, ambient |

Theo `style`: `"stylized"` ở slash, hit, explosion, muzzle, slam thì thay luật chung bằng sáu luật trong [styles/stylized.md](styles/stylized.md). Lớp ra ngoài dải mà không có `note` thì tính là hỏng.

Dáng bóng, cạnh quad, cảm giác nặng nhẹ thì trang không đo được: xem `film` và các camera rồi ghi vào `review`.
