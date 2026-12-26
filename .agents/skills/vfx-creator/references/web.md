# Trang HTML 3D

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
- Curve lấy từ bước Motion chỉ là khung. `job`, `enter`, `leave`, cỡ cuối cùng, số lượng và nhịp vẫn là việc của người dựng.
- Thiếu bước 3D, Texture hay Animation thì nháp vẫn ra nhưng phần đó là đoán. Thiếu Motion hoặc Part thì dừng.

Khi không có trang phân tích:

1. **Camera.** `python scripts/camera.py solve …` lấy góc cúi từ hộp bao của vòng sóng trên sàn, tiêu cự từ điểm tụ của cạnh đứng, tỉ lệ mét từ chiều cao nhân vật. Vòng bị che thì khai cạnh dùng được (`x,y,w,h:TRB`). Sai số dưới 5 px là dùng được.
2. **Vị trí hạt.** Dải, tia, sét quanh một điểm thì sinh bằng `form3d.py make`, chỉ lấy tầm xa, bề rộng và vài dải chính từ ref. Một ảnh không cho biết độ sâu, ghi điều này vào `notes`.
3. **Thời gian.** Gán mốc theo dải tuổi thọ trong [timing-motion.md](timing-motion.md), ghi là giả định. Phần nào trong ảnh đứng yên trong khi phần khác đã chạy thì cho nó một `group` riêng và đặt `refs[].clocks`.

Cả hai trường hợp:

- **Nền.** `stage.plate` là ảnh nền đã xóa VFX. Trang chiếu ảnh này lên sàn và tường theo camera ref, nên xoay nhẹ vẫn đúng. Không có nền thì bỏ `stage`, trang dùng sàn lưới tối.
- **So từng cặp** trong mục "So với ảnh ref", sửa lớp lệch nhiều nhất trước. Thứ tự nên làm: dáng khối, rồi màu theo từng ảnh, rồi gai và tia, cuối cùng là vòng, vệt khói và vết cháy. Đo cả quãng đường hạt đã đi ở từng ảnh (vụ nổ mẫu: 48% ở 0,07 s, 92% ở 0,17 s so với 0,30 s) rồi chỉnh `speed` cho khớp.
- Lỗi vẽ của ảnh ref (hạt nhảy lùi, cỡ đổi đột ngột) thì sửa theo kế hoạch của `vfx-motion`, không chép lại, và ghi vào `notes`.

## effect.json

Đơn vị mét và giây. Trục y hướng lên, 0 là mặt sàn. Gốc thời gian 0 là lúc chạm.

| Khóa | Nghĩa |
|---|---|
| `title`, `recipe`, `fps`, `duration:[từ,đến]` | `recipe` là tên file trong `assets/recipes` để đối chiếu |
| `situation` | một trong 16 id ở bước 1; quyết định trang soát những gì |
| `style` | chữ tự do; `"stylized"` bật sáu luật stylized |
| `film:[8 số khung]` | khung lấy cho phim, mặc định 0,1,2,3,5,8,12,18. Effect dài hoặc lặp thì khai lại cho phủ hết |
| `brief` | sáu mục của bước 1 (`role, contact_s, visible_s, radius_m, direction, hue`) và `sources` cho từng mục |
| `groups:[{id,name,at}]` | mỗi nhóm một đồng hồ, `at` là giây bắt đầu |
| `cameras:{id:{name,pos,target,vfov}}` | camera đầu tiên là camera game, mọi phép đo dùng nó |
| `fire:{hdr,at,curve,life,stage}`, `bloom` | ánh lửa hắt lên vật rắn, `stage:[r,g,b]` hắt lên sàn, tường, nhân vật; độ mạnh bloom (.03–.06) |
| `shake:{at,amp,life,freq,punch}` | giật camera khi đang phát (mét, giây, Hz), `punch` ép góc nhìn (.035 = 3,5%); tắt khi dừng, khi so ref và khi máy bật giảm chuyển động |
| `msaa` | số mẫu khử răng cưa mép mesh và mép mảnh, mặc định 4; 0 là tắt. Tự tắt khi effect có `fuse` |
| `fuse:{tên:{alpha:[[giây,độ đặc],…]}}` | các lớp liền nhau có cùng `fuse` được vẽ đặc vào một ảnh riêng rồi phủ lên cảnh với một độ đặc chung |
| `stage:{plate,camera,walls,wallHeight,standee,fog}` | `walls` là đường gấp khúc [x,z] từ trái sang phải; `standee` là nhân vật cắt rời |
| `refs:[{file,t,clocks}]`, `refNote` | ảnh ref và thời điểm của nó |
| `review:[{line,ok,why}]` | mục ở bước ghép phải xem bằng mắt; `ok:null` là khác luật để theo ref |
| `notes:[…]` | giả định và điểm còn lệch, hiện cuối trang |
| `components:[{id,name,at,axis,radius,when,ref,long,flat}]` | component lớn, xem [components.md](components.md). Trang cho xem riêng từng cái và tự soát khi xoay |
| `components[].shape` | khối, tiết diện, bề ngang thật dọc trục, hai đầu; đọc khối từ ảnh theo `../vfx-3d/references/choose-form.md` |
| `details:[{id,comp,what,style,make,layers}]` hoặc `{id,comp,what,why}` | kiểm kê chi tiết của ref, `start` điền từ bước Part. Mỗi dòng có lớp dựng nó hoặc lý do bỏ; `make` là `painted` (hình vẽ), `ramp`, `noise`, `shader`, `mesh`. Hiện thành bảng |
| `changes:[{comp,ref,now,why}]` | chỗ cố ý khác ref, hiện thành bảng |
| `lights:[{at,hdr,curve,k}]` | tối đa bốn đèn hắt lên sân và nhân vật, `curve` theo giây, `k` càng nhỏ lan càng xa (.16) |
| `stage.actors` | có `shape` thì là khối đơn giản (`capsule, cylinder, sphere, box`), xem [build-3d.md](build-3d.md) mục 2. Không có thì là nhân vật cắt từ ảnh ref, có hai dáng và chuyển động theo giây; xem mã trong `runtime.js` |

### Một lớp

| Khóa | Nghĩa |
|---|---|
| `stick` | id một khối trong `stage.actors`: lớp đi theo khi khối lùi, nghiêng, nén. Không dùng cho hạt `velocity` và `ribbon` |
| `todo` | lớp nháp, ghi còn phải làm gì. Có mục này thì `build`, `publish` bỏ qua lớp |
| `comp`, `turnNote` | component chứa lớp này; `turnNote` là lý do khi lớp cố ý không qua phép soát xoay |
| `id, name, job, phase, tier, group, order` | `phase`: lóe, thân, tàn dư. `tier`: tối, thân, lõi. `order` nhỏ vẽ trước |
| `family` | `energy, erosion, simple, flipbook, gradient, trail, toon, solid`, xem [shaders.md](shaders.md) |
| `mesh`, `orient`, `blend` | `mesh`: `quad`, `ribbon`, `path`, id trong kho, hoặc id file `mesh/*.obj` cạnh `effect.json`. `orient`: billboard, velocity, radial, upright, ground, face (+`axis`, vuông góc với trục), fixed (+`euler`), along (+`axis`), stand (mesh mọc theo hướng `at` → `to`, dài theo `len` × `lenCurve`, ngang theo `wid` × `widCurve`, dùng cho trụ băng, gai đá, mảnh vỡ), random. `blend`: alpha, add, opaque |
| `tex:{main,erode,mask,warp}`, `wrap` | đủ bốn ô, không dùng thì ghi `"white"`; thêm `from` khi dùng `morph` |
| `morph:[từ,đến]` | hạt sinh ra với dáng vẽ trong `tex.from` rồi biến hình thành `tex.main` trong khoảng giây này (tính từ lúc sinh). Mỗi điểm khai `from:{frame,size,rot}` của dáng đầu; điểm không có `from` thì chỉ có một dáng. Hai atlas cùng lưới ô |
| `fuse` | tên nhóm gộp khối, xem trên |
| `delay, stagger, life, count` | số, hoặc `[nhỏ, lớn]` để lấy ngẫu nhiên có hạt giống; `seed` đổi cách xếp |
| `emit` | `{at, r, pitch:[thấp,cao], low, arc, points:[…]}`. `points[]` nhận `to, at, rest, size, len, wid, flat, rot, spin, roll, drift, frame, heat, delay, life, lifeScale`; `reach` là giây mà hạt phải tới đúng `to`. `track:[[giây từ lúc sinh,[x,y,z]],…]` cho hạt đi đúng một quỹ đạo 3D; `dir` là hướng trục khi đã có `track`, `tumble` số độ lộn nhào cả đời (`tumbleCurve`), `seed:0` để hoa văn không lệch ngẫu nhiên |
| `path` (trong `points[]`) | `[[x,y,z],…]` đường cong của một dải, dùng với `mesh:"path"`; `path2` là dáng thứ hai, trộn theo `morphCurve`; `wid` là bề rộng (m) |
| `head, tail, profile, segments, sharp, wave, nose` | cho `path`: đầu và đuôi dải chạy theo tuổi (0–1 chiều dài, đầu quá 1 là đã hết đường); bề rộng dọc dải; số đoạn (40); `sharp` giữ góc gãy cho sét; `wave:{amp,freq,speed,helix,env,ampCurve}` lượn sóng quanh đường; `nose` bo tròn đầu dải (m) |
| `uv` (cho `path`) | cách trải texture để không giãn. Bỏ trống: một ảnh trải theo `mainUV`. `"even"`: lặp đều theo tỉ lệ ô, dùng cho thân ghép liền. `"stroke"`: một ô ảnh là một nét trọn, dài = `wid` × tỉ lệ ô × `sizeCurve`, đầu nét nằm ở `head` (được quá 1 để đuôi chạy hết), chọn nét bằng `frame` + `pick` |
| `uv:"loop"`, `turns` | dải khép kín: `path` có điểm cuối trùng điểm đầu, ảnh lặp đúng `turns` lần (mặc định 1) quanh vòng nên không có chỗ nối. Ảnh phải tự khớp hai mép trái phải, wrap `RepeatU`; bề rộng dải = chu vi ÷ (tỉ lệ ô × `turns`) thì nét không giãn. Vòng quay bằng `panWarpMain[2]`, không cần quay tấm |
| `lay:[trục]`, `layAt` | cho `path`: dải nằm phẳng trong mặt vuông góc với trục, không quay về camera (vòng phép, cung quét, vòng xung kích). `points[].rot, spin` quay quanh trục đi qua `layAt`. Nhìn ngang vòng dẹt lại là đúng, ghi `turnNote` để trang không báo phẳng |
| `tube:N` | cho `path` họ `energy`: ống 3D N cạnh thay cho dải phẳng, nhìn dọc trục vẫn thấy lòng tròn. `around` số lần lặp quanh thân, `twist` số vòng xoắn dọc ống, `rough:[biên độ, gợn mỗi mét, tốc độ]` cho mép không trơn như nhựa, `rim:[từ, đến]` mép mờ theo góc nhìn, `cull` tách vách trước và vách sau thành hai lớp |
| `fold` | 0–1: bản dẹt của dải khi quành ở hai bên thân. Đoạn vắt trước và sau rộng đủ, đoạn quành chỉ còn thấy cạnh. Đi với `wave.helix`; `wave.wob` là độ lệch khỏi đường xoắn đều (mặc định .35), `points[].phase, wave` riêng cho từng dải |
| `params.half:[1 hoặc -1, độ mềm]`, `axis, axisAt` | chỉ vẽ nửa dải nằm trước (1) hoặc sau (-1) trục: hai lớp cùng đường, một lớp vẽ trước thân, một lớp vẽ sau thân, là dải quấn thật |
| `edgeOn:[từ, khoảng]` | dải chạy thẳng vào mắt thì mờ dần: bắt đầu từ sin góc nào, trong khoảng bao nhiêu (mặc định `[.03, .17]`). Tăng lên khi dải co lại thành một vệt đặc ở góc nào đó |
| `blurCurve` | nhân với `params.blur` theo tuổi: nét sắc lúc sinh, nhòe dần khi tan |
| `move` | `burst` (`speed, dist, stretch, gravity, rise, swirl, floor`), `fly` (`from, to, via, time`), `fall` (`time, apex`, nảy một lần), `orbit` (`at, axis, turn, turnCurve, radius` theo tuổi: xoắn quanh tâm, bán kính nhân theo curve). `out:{from:[x,y,z],curve}` kéo chỗ bám ra theo khối đang nở, để chân gai không lơ lửng. `over` tính đường bay theo số giây này thay cho đời hạt; `driftCurve` nhân với `points[].drift` (mét), dùng cho đoạn trôi sau cú bung |
| `size`, `sizeCurve, lenCurve, widCurve`, `rot`, `spin`, `pivot`, `lift`, `bias` | cỡ 1 = đường kính 1 m; `bias` kéo lớp về phía camera (m) |
| `rig:{at,sway,tilt,lift}` | cả khối xoay theo camera quanh trục đứng qua `at`; ở camera đầu tiên góc xoay bằng 0. `sway` độ lệch giữ lại, `tilt` 0–1 ngả theo camera cao thấp, `lift` nhấc khối khi camera thấp hơn góc chính |
| `spinCurve`, `rollCurve` | `spin` xoay cả cụm, `points[].roll` xoay riêng phần ruột (họ `gradient` có `ramp`); đặt curve bằng 0 ở thời điểm của ảnh ref thì nét vẽ lúc đó không bị xoay |
| `aim:[x,y,z]`, `mirror` | đỉnh ảnh chỉ ra xa điểm này ở mọi camera; lật ngẫu nhiên nửa số hạt |
| `show:[từ,đến]` | chỉ hiện trong khoảng giây này kể từ lúc hạt sinh. Đây là cắt cứng, nối hai dáng vẽ bằng nó sẽ giật hình: dùng `morph` |
| `hdr`, `alpha`, `alphaCurve`, `flicker` | `hdr` là một màu hoặc `[[tuổi,[r,g,b]],…]`; `flicker:[rad/giây, biên độ]` |
| `dpx, dpy, dpz, dpw` | bốn kênh dp trong shaders.md |
| `heat, heatAdd` | nhiệt của họ gradient và toon |
| `frame:{grid,frames,fps,start,hold,pick,run,blend,asp}` | ô flipbook; `run` là số khung của một dáng: sheet 4 dáng × 8 khung thì `frames:32, run:8`, mỗi hạt chọn dáng bằng `points[].frame` rồi chạy trọn 8 khung của dáng đó trong đời nó theo `curve`, `points[].early` cho vào sớm vài khung; đi cùng `blend` để khung tan vào nhau; `asp` là danh sách rộng ÷ cao thật của từng ô, khi hình đã bị nén cho vừa ô; `hold` giữ một ô, `pick` cho mỗi hạt một ô riêng suốt đời. **Bỏ trống cả `pick, hold, fps` thì hạt chạy hết các ô trong đời nó**: đúng cho flipbook, sai cho atlas nhiều dáng (hình nhảy dáng giữa chừng). `blend` trộn hai ô liền nhau (họ `gradient`) |
| `params` | thông số shader: `mainUV, erodeUV, maskUV, warpUV, panWarpMain, panErodeMask, scroll, warp, erosion, edge, glow, soft, dark, mid, core` |
| `params.blur` | nhòe do shader, tính theo bề cao ô: một số, hoặc `[mức, thêm ở đuôi, vệt nhòe dọc nét]`. .006–.02 là lấy nét mềm, .05–.1 là khói. Tấm và dải tự nới lề đủ cho phần nhòe. Họ `simple`, `energy` |
| `params.halo:[tầm, độ đậm]`, `haloColor` | quầng ôm theo dáng nét, tầm theo bề cao ô (.04–.2), màu tuyến tính |
| `params.fall` | loang tròn hoặc loang ngang dải với texture `"white"`: 2–5, càng lớn càng gọn |
| `params.cap:[đầu đường, cuối đường]` | dải tan mềm khi chạm hai đầu đường đi, tính theo phần chiều dài đường |
| `params.ramp` | dải màu cho texture xám, ba cách viết ở mục Tô màu |
| `params.paint` | đi cùng `ramp`: đẩy phần sáng của nét lên HDR, `0.5`–`0.8`, hoặc `[mức, loang màu theo vân chảy]` ở họ `energy` |
| `params.fres:[từ, tới, độ mạnh, vỡ theo tông]`, `fresColor` | vật trong dày lên ở viền khối theo góc nhìn: băng, kính, slime. Màu tuyến tính, nằm dưới nét vẽ. Chỉ có nghĩa trên mesh có pháp tuyến, không dùng cho tấm phẳng |
| `params.dusk:[r, g, b, độ mạnh]` | màng tối ở phía khuất sáng (phải và dưới khung hình), cho khối trong có hai mặt sáng tối mà không nướng bóng vào texture |
| `motion:[id,…]` | 1–3 id trong [motions.md](motions.md), hiện ở khung chi tiết; mục soát dựa vào đây để biết lớp cố ý bật, hút hay rơi |
| `loop` | chu kỳ giây: hạt sinh lại đúng chỗ sau mỗi chu kỳ nên điểm nối khít; `life` không dài hơn `loop` |
| `enter, leave, note` | cách vào, cách ra; `note` là lý do khi một lớp cố ý đi ngoài luật |

Curve viết theo bốn cách: `"grow-dome"`, `"grow-dome@p25"` hoặc `"@p75"` (mép của dải đo được), `[[tuổi,giá trị],…]`, hoặc `{"c":"burst-speed","to":.6}` để chạy hết curve trong 60% đời. Curve số được nội suy trơn, không vọt quá mốc. Với hạt sống lâu, viết mốc theo giây rồi chia cho `life` thì dễ khớp với ảnh ref hơn.

Riêng họ `gradient`: `cold:[tối,giữa,sáng]` là dải màu khi nguội, trộn theo nhiệt; `bands:[ngưỡng,độ mềm]` chia tông cứng; `coreLight:[x,y,z]` và `coreHeat:[cộng, tắt dần, mở ngưỡng, bán kính]`; `rim:[mức, từ, đến]`; `shade:[mềm mép, tăng sáng ở lõi]`; `opacity`.

`ramp:{pos:[…], hot:[[tuổi,[[r,g,b],…]],…], cool:[…]}` là dạng đầy đủ: `pos` là các mốc xám (với `puff-*` là mốc đã khai lúc đồ nét; `real-smoke`, `real-dust`, `real-wisp` dùng 0, .5, 1; `real-fireball` nửa dưới .5 là khói, nửa trên là lửa, chép 7 mốc từ `explosion-realistic`), mỗi mốc tuổi có một hàng màu HDR ứng với `pos`. `heat` của hạt trộn `cool` sang `hot`. Đi kèm: `fade:1` để alpha làm mờ thật (khói mỏng), `tone` 0–1 để lòng tối tan trước và mép sáng ở lại, `flow:[độ gợn, cỡ nhiễu, tốc độ]` cho mép sống (.03, 1.5, .1–.2; cần `tex.warp` là một nhiễu; số thứ tư là số lần đổi mỗi giây, bỏ trống để gợn liền), `melt:[độ mềm mép, cỡ nhiễu theo mét, phần nhiễu chung của khối, phần khoét từ rìa]` cho cách tan chậm (.2, .45, .55, .45) với `dpx` đi từ 1 về 0 và `meltRise` là tốc độ nhiễu trôi lên. Không có `melt` thì `dpx` phải xuống dưới 0 ở cuối đời mới tan hết. Màu đo được trên ảnh là màu sau tonemap: đổi về tuyến tính, phần trên 0,75 nới ngược theo đường cong tonemap trước khi điền.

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
