# Định dạng `effect.json`

**Loại:** Cách làm (tra khóa của tệp).

Tra khi viết hoặc sửa `effect.json`: tìm nhóm khóa cần dùng, đừng đọc hết. Dựng, chụp, soát trang: [web.md](web.md). Lốc, vòi rồng: [wind.md](wind.md).

Mục: [cả effect](#cả-effect) · [một lớp](#một-lớp) · [cách viết curve](#cách-viết-curve) · [riêng họ `gradient`](#riêng-họ-gradient) · [dạng đầy đủ của `ramp`](#dạng-đầy-đủ-của-ramp)

## Cả effect

Đơn vị mét và giây. Trục y hướng lên, 0 là mặt sàn. Gốc thời gian 0 là lúc chạm.

| Khóa | Nghĩa |
|---|---|
| `title`, `recipe`, `fps`, `duration:[từ,đến]` | `recipe` là tên file trong `assets/recipes` để đối chiếu |
| `situation` | một trong 16 id ở bảng tình huống của SKILL.md; quyết định trang soát những gì |
| `impact` | giây chạm, khi effect có đoạn báo trước (khóa mục tiêu, gồng). Các mục đo cú nổ trong `check` đếm khung từ đây. Không ghi là 0 |
| `style` | chữ tự do; `"stylized"` bật sáu luật stylized |
| `film:[8 số khung]` | khung lấy cho phim, mặc định 0,1,2,3,5,8,12,18. Effect dài hoặc lặp thì khai lại cho phủ hết |
| `brief` | sáu mục của đề bài (`role, contact_s, visible_s, radius_m, direction, hue`) và `sources` cho từng mục |
| `groups:[{id,name,at}]` | mỗi nhóm một đồng hồ, `at` là giây bắt đầu |
| `cameras:{id:{name,pos,target,vfov}}` | camera đầu tiên là camera game, mọi phép đo dùng nó |
| `fire:{hdr,at,curve,life,stage}`, `bloom` | ánh lửa hắt lên vật rắn, `stage:[r,g,b]` hắt lên sàn, tường, nhân vật; độ mạnh bloom: thường .03–.11, lửa sáng trên nền tối tới .25. Dò trên cả đoạn: [`vfx-parts`](../../vfx-parts/references/measure-screen.md#from-numbers-to-parameters) |
| `view:[[giây,[lùi m, quay ngang °, quay dọc °]],…]` | đường đi của máy quay so với camera đầu tiên. Lấy từ `../vfx-bbox/scripts/steady.py --effect`, không tự bịa. Trang phát theo nó, còn `closeup.py`, `foam.py`, `trace.py`, `feel.py` đo bằng đúng máy quay của từng khung. Người xem tự xoay thì thôi không áp |
| `lamp:{k,keep,top,keepOff}` | lượt đèn: quầng loang của lớp `water` có `params.lamp`. `k` độ mạnh, `keep` tầm xa (.95 gần, 1.7 xa), `top` trần sáng, `keepOff` chừa thân và khe giữa các dòng bao nhiêu (0–1) |
| `shake:{at,amp,life,freq,punch}`, hoặc danh sách `[{…}, …]` khi có nhiều cú | giật camera khi đang phát (mét, giây, Hz), mỗi cú một giờ, `punch` ép góc nhìn (.035 = 3,5%); tắt khi dừng, khi so ref và khi máy bật giảm chuyển động |
| `post:[{id,kind,name,curve,hold,at,center,…}]` | hiệu ứng trên cả khung hình (`chroma`, `invert`, `flash`, `smear` nhòe một hướng, `edge`, `vignette`, `warp` bẻ nền quanh một điểm…), `start` điền từ bước Màn hình. `curve` là `[[giây, 0–1],…]`; `at` là mét, xoay camera vẫn đúng chỗ, không thì `center` là `[ngang, dọc]` 0–1; thông số của từng loại ở [effects.json](../../vfx-parts/assets/effects.json). Chỉ chạy trên sân, đủ màu; soi riêng lớp hay nền phẳng thì tắt. Xem [screen-and-warp.md](../../vfx-parts/references/screen-and-warp.md) |
| `msaa` | số mẫu khử răng cưa mép mesh và mép mảnh, mặc định 4; 0 là tắt. Tự tắt khi effect có `fuse` |
| `fuse:{tên:{alpha:[[giây,độ đặc],…]}}` | các lớp liền nhau có cùng `fuse` được vẽ đặc vào một ảnh riêng rồi phủ lên cảnh với một độ đặc chung |
| `stage:{plate,camera,walls,wallHeight,standee,fog}` | `walls` là đường gấp khúc [x,z] từ trái sang phải; `standee` là nhân vật cắt rời |
| `refs:[{file,t,clocks}]`, `refNote` | ảnh ref và thời điểm của nó |
| `empty` | số thứ tự ảnh trong `refs` chưa có effect (đếm từ 0). Có thì `likeness.py` lấy đúng ảnh đó làm nền sạch, không thì lấy trung vị của mọi ảnh ref, và quầng nào có mặt ở quá nửa số ảnh sẽ bị trừ mất khỏi phép đo |
| `post[]` loại `edge` có phim | thêm `tex` (tên tờ xám), `grid:[cột,hàng]`, `t0`, `fps`: vân ở rìa chạy theo phim thay cho nhiễu. Tờ phim gồm hai nửa bằng nhau: nửa đầu tô `colorA`, nửa sau tô `colorB`. `ink` vẫn là độ mạnh, `curve` vẫn là lúc bật tắt |
| `review:[{line,ok,why}]` | mục ở bước ghép phải xem bằng mắt; `ok:null` là khác luật để theo ref |
| `solo:{ok,off,seal}` | đã xem từng lớp đứng một mình chưa ([angles.md](angles.md#từng-lớp-đứng-một-mình)). `angles.py measure` ghi `seal`, bạn ghi `ok` và `off` sau khi nhìn tờ `*-lop.jpg`. Dựng lại thì phải xem lại |
| `sizes` | `likeness.py sizes` ghi: part nào lệch cỡ, chỗ, giờ so với hộp của bước Part. Trang hiện danh sách này, `publish` đòi phải có |
| `notes:[…]` | giả định và điểm còn lệch, hiện cuối trang |
| `components:[{id,name,at,axis,radius,when,ref,long,flat}]` | component lớn, xem [components.md](components.md). Trang cho xem riêng từng cái và tự soát khi xoay |
| `components[].shape` | khối, tiết diện, bề ngang thật dọc trục, hai đầu; đọc khối từ ảnh theo `../vfx-3d/references/choose-form.md` |
| `details:[{id,comp,what,style,make,layers}]` hoặc `{id,comp,what,why}` | kiểm kê chi tiết của ref, `start` điền từ bước Part. Mỗi dòng có lớp dựng nó hoặc lý do bỏ; `make` là `painted` (hình vẽ), `ramp`, `noise`, `shader`, `mesh`. Hiện thành bảng |
| `regions:[{id,name,ref,box,at,scatter,parts,same,off,ok}]` | vùng so với ref. `at` là các ảnh để đo (bỏ trống thì tự chọn lúc sinh, đỉnh, tan), `scatter:true` cho hạt rải. `machine`, `frames_vs_ref`, `power` do máy ghi, đừng sửa tay |
| `carry:{part:{điều đã phân tích: "lớp nào làm"}}` | bước dựng trả lời từng điều bước trước nói về hình chính (nối, lúc, lớp, mềm), hoặc `"bỏ: lý do"`. `pipeline.py trace` liệt kê chỗ hở |
| `changes:[{comp,ref,now,why}]` | chỗ cố ý khác ref, hiện thành bảng |
| `lights:[{at,hdr,curve,k}]` | tối đa bốn đèn hắt lên sân và nhân vật, `curve` theo giây, `k` càng nhỏ lan càng xa (.16). `start` điền sẵn từ `space.lights` của bước 3D: ánh hắt (`cast`) và phản chiếu (`mirror`) là việc của đèn và độ bóng của mặt đó, không vẽ thành texture |
| `stage.actors` | có `shape` thì là khối đơn giản (`capsule, cylinder, sphere, box`), xem [build-3d.md](build-3d.md#2-nhân-vật-là-capsule-hoặc-khối-đơn-giản). Không có thì là nhân vật cắt từ ảnh ref, có hai dáng và chuyển động theo giây; xem mã trong `runtime.js` |

## Một lớp

### Nhận dạng, chỗ thuộc về, ghi chú

| Khóa | Nghĩa |
|---|---|
| `id, name, job, phase, tier, group, order` | `phase`: lóe, thân, tàn dư. `tier`: tối, thân, lõi. `order` nhỏ vẽ trước |
| `todo` | lớp nháp, ghi còn phải làm gì. Có mục này thì `build`, `publish` bỏ qua lớp |
| `comp`, `turnNote` | component chứa lớp này; `turnNote` là lý do khi lớp cố ý không qua phép soát xoay |
| `motion:[id,…]` | 1–3 id trong [motions.md](motions.md), hiện ở khung chi tiết; mục soát dựa vào đây để biết lớp cố ý bật, hút hay rơi |
| `enter, leave, note` | cách vào, cách ra; `note` là lý do khi một lớp cố ý đi ngoài luật |
| `faceNote` | lý do giữ một tấm quay về camera dù `form3d.py check` in `XOAY SAI`. Chỉ khi game khóa hẳn góc camera |

### Họ shader, hình, texture

| Khóa | Nghĩa |
|---|---|
| `family` | `energy, erosion, simple, flipbook, gradient, trail, toon, solid, wind, water, splash`, xem [shaders.md](shaders.md), riêng `water` và `splash` ở [liquid.md](liquid.md#họ-water) |
| `mesh`, `orient`, `blend` | `mesh`: `quad`, `ribbon`, `path`, id trong kho, hoặc id file `mesh/*.obj` cạnh `effect.json`. `orient`: held (theo `pose`), billboard, velocity, radial, upright, ground, face (+`axis`, vuông góc với trục), fixed (+`euler`), along (+`axis`), stand (mesh mọc theo hướng `at` → `to`, dài theo `len` × `lenCurve`, ngang theo `wid` × `widCurve`, dùng cho trụ băng, gai đá, mảnh vỡ), random. `ground` cần mesh nằm sẵn trên mặt XZ, dùng `quad` là tấm dựng đứng. `blend`: alpha, add, opaque |
| `tex:{main,erode,mask,warp}`, `wrap` | đủ bốn ô, không dùng thì ghi `"white"`; thêm `from` khi dùng `morph` |
| `fuse` | tên nhóm gộp khối, xem `fuse` ở [Cả effect](#cả-effect) |
| `scale3:[x,y,z]` | hệ số ba chiều cho mesh khối, để đá không cùng một dáng hộp |
| `ztest:false` | bỏ kiểm độ sâu: quầng nằm sau vẫn không bị sàn hay thân xén |

### Thời gian và số lượng

| Khóa | Nghĩa |
|---|---|
| `delay, stagger, life, count` | số, hoặc `[nhỏ, lớn]` để lấy ngẫu nhiên có hạt giống; `seed` đổi cách xếp. Mỗi hạt lệch `erodeUV` một số ngẫu nhiên: ảnh thứ tự phải khớp đúng hình (thủng từ đỉnh xuống, tắt từ ngoài vào) thì ghi `seed: 0` ở điểm đó, không thì chỗ thủng sai và mất cả mảng cùng lúc |
| `loop` | chu kỳ giây: hạt sinh lại đúng chỗ sau mỗi chu kỳ nên điểm nối khít; `life` không dài hơn `loop` |
| `show:[từ,đến]` | chỉ hiện trong khoảng giây này kể từ lúc hạt sinh. Đây là cắt cứng, nối hai dáng vẽ bằng nó sẽ giật hình: dùng `morph` |

### Hạt sinh ở đâu, bay thế nào

| Khóa | Nghĩa |
|---|---|
| `emit` | `{at, r, pitch:[thấp,cao], low, arc, points:[…]}`. `points[]` nhận `to, at, rest, size, len, wid, flat, rot, spin, roll, drift, frame, heat, delay, life, lifeScale`; `reach` là giây mà hạt phải tới đúng `to`. `track:[[giây từ lúc sinh,[x,y,z]],…]` cho hạt đi đúng một quỹ đạo 3D; `dir` là hướng trục khi đã có `track`, `tumble` số độ lộn nhào cả đời (`tumbleCurve`), `seed:0` để hoa văn không lệch ngẫu nhiên |
| `move` | `burst` (`speed, dist, stretch, gravity, rise, swirl, floor`), `fly` (`from, to, via, time`), `fall` (`time, apex`, nảy một lần), `orbit` (`at, axis, turn, turnCurve, radius` theo tuổi: xoắn quanh tâm, bán kính nhân theo curve). `out:{from:[x,y,z],curve}` kéo chỗ bám ra theo khối đang nở, để chân gai không lơ lửng. `over` tính đường bay theo số giây này thay cho đời hạt; `driftCurve` nhân với `points[].drift` (mét), dùng cho đoạn trôi sau cú bung. Điểm có `to` và `reach` thì `speed` phải là tên curve, viết mảng số ra NaN và lớp biến mất |
| `points[].pose` | vật cầm tay vừa đi vừa quay (kiếm, gậy): `[[giây từ lúc sinh, [gốc x,y,z, hướng dọc x,y,z, hướng lưỡi x,y,z]], …]`. Mesh dùng `orient: "held"` (trục y của mesh theo hướng dọc, trục x theo hướng lưỡi); quad `radial` lấy hướng dọc. Đặt khóa dày ở đoạn vung vì hai khóa nối thẳng |
| `points[].up` | trục dài 3D của tấm quay về mắt: tấm xoay mặt theo camera nhưng không lăn. Dùng cho mảng bọt, mảnh vỡ có dáng riêng |
| `points[].nrm` | pháp tuyến 3D của tấm, dùng cùng `up` với `orient: "velocity"`: tấm nằm yên trong mặt đó, không quay về mắt. Bỏ trống: bề ngang quay về mắt. Chọn bằng `angles.py turn` |
| `points[].film` | giờ flipbook riêng của hạt: `[[phần đời, bước thứ mấy]…]`, thay cho `frame.curve`. `foam.py take` tự ghi |
| `stick` | id một khối trong `stage.actors`: lớp đi theo khi khối lùi, nghiêng, nén. Không dùng cho hạt `velocity` và `ribbon` |

### Cỡ, xoay, hướng

| Khóa | Nghĩa |
|---|---|
| `size`, `sizeCurve, lenCurve, widCurve`, `rot`, `spin`, `pivot`, `lift`, `bias` | cỡ 1 = đường kính 1 m; `bias` kéo lớp về phía camera (m) |
| `spinCurve`, `rollCurve` | `spin` xoay cả cụm, `points[].roll` xoay riêng phần ruột (họ `gradient` có `ramp`); đặt curve bằng 0 ở thời điểm của ảnh ref thì nét vẽ lúc đó không bị xoay |
| `aim:[x,y,z]`, `mirror` | đỉnh ảnh chỉ ra xa điểm này ở mọi camera; lật ngẫu nhiên nửa số hạt |
| `rig:{at,sway,tilt,lift}` | cả khối xoay theo camera quanh trục đứng qua `at`; ở camera đầu tiên góc xoay bằng 0. `sway` độ lệch giữ lại, `tilt` 0–1 ngả theo camera cao thấp (hai số `[lên cao, xuống thấp]` khi hai chiều ngả khác nhau), `lift` nhấc khối khi camera thấp hơn góc chính |
| `sight:{at,near,away,up,flat}` | đậm nhạt theo góc nhìn, mỗi khóa là `[từ, tới]` độ. `near` đủ khi camera còn gần góc ref, `away` ngược lại, `up` chỉ hiện khi camera cao, `flat` chỉ hiện khi camera thấp. Dùng để đổi êm giữa hai bản của cùng một hình |

### Dải theo đường cong (`mesh: "path"`)

| Khóa | Nghĩa |
|---|---|
| `path` (trong `points[]`) | `[[x,y,z],…]` đường cong của một dải, dùng với `mesh:"path"`; `path2` là dáng thứ hai, trộn theo `morphCurve`; `wid` là bề rộng (m) |
| `head, tail, profile, segments, sharp, wave, nose` | cho `path`: đầu và đuôi dải chạy theo tuổi (0–1 chiều dài, đầu quá 1 là đã hết đường); bề rộng dọc dải; số đoạn (40); `sharp` giữ góc gãy cho sét; `wave:{amp,freq,speed,helix,env,ampCurve}` lượn sóng quanh đường; `nose` bo tròn đầu dải (m) |
| `knot` | cho `path`: `0.5` khi các điểm thưa dày lệch nhau, đường bám điểm, không vọt, không thắt nút. Bỏ trống là cách cũ. `python ../vfx-3d/scripts/curve.py even` báo khi nào cần |
| `uv` (cho `path`) | cách trải texture để không giãn. Bỏ trống: một ảnh trải theo `mainUV`. `"even"`: lặp đều theo tỉ lệ ô, dùng cho thân ghép liền. `"stroke"`: một ô ảnh là một nét trọn, dài = `wid` × tỉ lệ ô × `sizeCurve`, đầu nét nằm ở `head` (được quá 1 để đuôi chạy hết), chọn nét bằng `frame` + `pick` |
| `uv:"loop"`, `turns` | dải khép kín: `path` có điểm cuối trùng điểm đầu, ảnh lặp đúng `turns` lần (mặc định 1) quanh vòng nên không có chỗ nối. Ảnh phải tự khớp hai mép trái phải, wrap `RepeatU`; bề rộng dải = chu vi ÷ (tỉ lệ ô × `turns`) thì nét không giãn. Vòng quay bằng `panWarpMain[2]`, không cần quay tấm |
| `lay:[trục]`, `layAt` | cho `path`: dải nằm phẳng trong mặt vuông góc với trục, không quay về camera (vòng phép, cung quét, vòng xung kích). `points[].rot, spin` quay quanh trục đi qua `layAt`. Nhìn ngang vòng dẹt lại là đúng, ghi `turnNote` để trang không báo phẳng |
| `tube:N` | cho `path` họ `energy`: ống 3D N cạnh thay cho dải phẳng, nhìn dọc trục vẫn thấy lòng tròn. `around` số lần lặp quanh thân, `twist` số vòng xoắn dọc ống, `rough:[biên độ, gợn mỗi mét, tốc độ]` cho mép không trơn như nhựa, `rim:[từ, đến]` mép mờ theo góc nhìn, `cull` tách vách trước và vách sau thành hai lớp |
| `band:{lean, curl, cols, shade, graze}` | cho `path` họ `energy`, `uv:"stroke"`: dải có bản nằm thật trong không gian, **không** quay về camera. `lean` độ nghiêng của bản dải (0 nằm theo sàn, 90 dựng theo trục), `curl` độ khum như máng (60 là dải lụa, 150–165 là cuộn bụi, cuộn khói), `shade` độ tối mặt trong, `graze:[từ, tới]` mờ dần khi nhìn đúng cạnh, `axis, at` trục mà dải ôm (bỏ trống thì trục đứng qua chân gió). `points[].lean, curl` riêng cho từng dải. Dùng cho mọi dải rộng hơn 15% bán kính nó quấn |
| `fold` | 0–1: bản dẹt của dải khi quành ở hai bên thân. Đoạn vắt trước và sau rộng đủ, đoạn quành chỉ còn thấy cạnh. Đi với `wave.helix`; `wave.wob` là độ lệch khỏi đường xoắn đều (mặc định .35), `points[].phase, wave` riêng cho từng dải |
| `params.half:[1 hoặc -1, độ mềm]`, `axis, axisAt` | chỉ vẽ nửa dải nằm trước (1) hoặc sau (-1) trục: hai lớp cùng đường, một lớp vẽ trước thân, một lớp vẽ sau thân, là dải quấn thật |
| `edgeOn:[từ, khoảng]` | dải chạy thẳng vào mắt thì mờ dần: bắt đầu từ sin góc nào, trong khoảng bao nhiêu (mặc định `[.03, .17]`). Tăng lên khi dải co lại thành một vệt đặc ở góc nào đó |
| `params.cap:[đầu đường, cuối đường]` | dải tan mềm khi chạm hai đầu đường đi, tính theo phần chiều dài đường |
| `born, gone, flowCurve` | chỉ họ `water`. `born`, `gone`: `[[phần đường 0–1, giây sau delay],…]`, lúc nước tới và lúc đuôi rút qua. `flowCurve`: `[[tuổi, mét nước đã trượt],…]`, phải tăng dần |

### Sáng, độ đặc, bốn kênh dp

| Khóa | Nghĩa |
|---|---|
| `hdr`, `alpha`, `alphaCurve`, `flicker` | `hdr` là một màu hoặc `[[tuổi,[r,g,b]],…]`; `flicker:[rad/giây, biên độ]`. Họ `gradient` chỉ mờ dần theo `alphaCurve` khi có `params.fade:true`; thiếu nó thì lớp đứng nguyên rồi biến mất trong một khung. `page.py jumps` sẽ báo chỗ này |
| `dpx, dpy, dpz, dpw` | bốn kênh dp trong shaders.md. Với họ `gradient`, kể cả khi có `ramp`: `dpz` nhân với `params.scroll: [x, y, zx, zy]`, xy kéo `main`, zw kéo `erode`. `[1,0,0,0]` là nét chạy còn ảnh thứ tự đứng yên, `[1,0,1,0]` là lỗ tan trôi cùng nét. dpz âm thì nét chạy về phía u lớn |
| `heat, heatAdd` | nhiệt của họ gradient và toon |
| `blurCurve` | nhân với `params.blur` theo tuổi: nét sắc lúc sinh, nhòe dần khi tan |

### Flipbook và đổi dáng

| Khóa | Nghĩa |
|---|---|
| `frame:{grid,frames,fps,start,hold,pick,run,blend,asp}` | ô flipbook; `run` là số khung của một dáng: sheet 4 dáng × 8 khung thì `frames:32, run:8`, mỗi hạt chọn dáng bằng `points[].frame` rồi chạy trọn 8 khung của dáng đó trong đời nó theo `curve`, `points[].early` cho vào sớm vài khung; đi cùng `blend` để khung tan vào nhau; `asp` là danh sách rộng ÷ cao thật của từng ô, khi hình đã bị nén cho vừa ô; `hold` giữ một ô, `pick` cho mỗi hạt một ô riêng suốt đời. **Bỏ trống cả `pick, hold, fps` thì hạt chạy hết các ô trong đời nó**: đúng cho flipbook, sai cho atlas nhiều dáng (hình nhảy dáng giữa chừng). `blend` trộn hai ô liền nhau (họ `gradient`) |
| `frame.asp` | `[rộng : cao thật của từng ô]` khi dải dài được ép vào ô ngắn. Runtime trải lại đúng tỉ lệ, phép đo giãn nét cũng dùng số này |
| `morph:[từ,đến]` | hạt sinh ra với dáng vẽ trong `tex.from` rồi biến hình thành `tex.main` trong khoảng giây này (tính từ lúc sinh). Mỗi điểm khai `from:{frame,size,rot}` của dáng đầu; điểm không có `from` thì chỉ có một dáng. Hai atlas cùng lưới ô |

### `params`: màu, quầng, nhòe, ánh, xoáy

| Khóa | Nghĩa |
|---|---|
| `params` | thông số shader: `mainUV, erodeUV, maskUV, warpUV, panWarpMain, panErodeMask, scroll, warp, erosion, edge, glow, soft, dark, mid, core` |
| `params.ramp` | dải màu cho texture xám, ba cách viết ở mục Tô màu của [web.md](web.md#tấm-dải-mesh-trên-trang) |
| `params.paint` | đi cùng `ramp`: đẩy phần sáng của nét lên HDR, `0.5`–`0.8`, hoặc `[mức, loang màu theo vân chảy]` ở họ `energy`. Họ `gradient` thì không đi cùng: có `paint` là lấy màu của chính texture, bỏ qua `ramp` |
| `params.halo:[tầm, độ đậm]`, `haloColor` | quầng ôm theo dáng nét, tầm theo bề cao ô (.04–.2), màu tuyến tính. Có ở họ `simple`, `energy`, `gradient`; tấm tự nới ra cho đủ quầng, hình giữ nguyên cỡ |
| `params.blur` | nhòe do shader, tính theo bề cao ô: một số, hoặc `[mức, thêm ở đuôi, vệt nhòe dọc nét]`. .006–.02 là lấy nét mềm, .05–.1 là khói. Tấm và dải tự nới lề đủ cho phần nhòe. Họ `simple`, `energy` |
| `params.fall` | loang tròn hoặc loang ngang dải với texture `"white"`: 2–5, càng lớn càng gọn |
| `params.fres:[từ, tới, độ mạnh, vỡ theo tông]`, `fresColor` | vật trong dày lên ở viền khối theo góc nhìn: băng, kính, slime. Màu tuyến tính, nằm dưới nét vẽ. `fresColor` nhận một màu, hoặc `[[u, màu], …]` để đổi theo tuổi lớp; màu tối cho viền tối của đá. Chỉ có nghĩa trên mesh có pháp tuyến, không dùng cho tấm phẳng |
| `params.dusk:[r, g, b, độ mạnh]` | màng tối ở phía khuất sáng (phải và dưới khung hình), cho khối trong có hai mặt sáng tối mà không nướng bóng vào texture |
| `params.curl:[biên độ, cỡ, giây một nhịp, dâng]` | họ `gradient`: hình trôi theo xoáy, cả viền, lặp không giật. Cần `tex.warp` mềm. Cách đặt số: [techniques.md](techniques.md#trôi-theo-xoáy) |
| `params.lit:[mạnh, nét nhỏ, tầm, gỡ bóng cũ]`, `litDir` | họ `gradient`: mặt sáng luôn quay về nguồn dù sprite xoay, lật. Cách đặt số: [techniques.md](techniques.md#đèn-theo-hướng-màn-hình) |
| `params.noise` | họ `gradient`, `energy`: **hình là nhiễu cắt trong mask**. `tex.main` là mask, `tex.erode` ô nhiễu của part, `tex.warp` ô uốn. `{scale:[u,v], pan:[u/s,v/s], bend, bendScale, bendPan, soft:.05, clock:"world" hoặc "each", deep:.35}`. Có hình ở chỗ nhiễu > 1 − mask × mức; mức là `dpx` (`gradient`) hoặc `alphaCurve` (`energy`), cho về 0 để tắt. `each` là mỗi hạt lấy một chỗ khác của ô nhiễu. Số lấy từ `noisefit.py fit`. Họ `energy` phải kèm `params.paint` (khoảng .6): không có thì màu lấy theo độ phủ, luôn bằng 1, cả dải sáng đều một màu |
| `params.burn` | họ `gradient`: `tex.erode` là **bản đồ cháy** cùng lưới với `tex.main`, chỗ sáng mất sau cùng. `dpx` là 1 − ngưỡng theo tuổi (curve `warp.py` in ra). Giá trị là bề rộng mép cháy, .04–.1 |
| `params.loose` | họ `gradient`, `erosion`: ô `erode` lát nhiều lần mà không thấy lặp. Khi nào dùng: [techniques.md](techniques.md#phá-lặp-của-ô-tan) |
| `params.noise` có `colour` | nhiễu làm ba việc trên một tấm: `tex.erode` cắt lỗ, `tex.mask` tô màu, `tex.warp` bẻ mặt nạ. Thêm vào `noise`: `cut` ngưỡng lỗ, `dist` khi ô cắt là trường khoảng cách, `line`, `lineTone` nét sáng quanh lỗ, `maskSoft`, `maskBend`, `maskMove:{scale,pan}`, `colour:{scale,pan,gain,mid}`, `edge:{tone,rise,soft,hot}` để chỗ nóng nguội dần khi ra mép. Tốc độ là số ô mỗi giây, mỗi việc một số |
| `params.rings` | họ `gradient`: vài đường khép kín bằng tổng `sin`, `cos` theo góc, trên một tấm, không texture. `{lines:[{r:[bán kính, cos1, sin1, cos2, sin2, cos3, sin3], light:[mức, cos1, sin1, cos2, sin2], width}], sharp, glow:[tầm, đậm], room, wobble:[biên độ, tần số, tốc độ]}`, tối đa 4 đường. `dpx` độ sáng, `dpy` ngưỡng làm nét yếu tắt trước, `dpz` độ đứt đoạn |
| `params.rays:{base,gain,fall,width,room,turn}` | họ `gradient`: vầng sáng ngoài một vòng, chia thành tia vót nhọn, đổi chỗ chậm. `room` tấm rộng mấy lần bán kính vòng |
| `params.softEdge` | `true`: mép bán trong suốt lên màn hình đúng độ đậm đã vẽ. Bật cho lớp lửa, lớp sáng mạnh có mép mềm; không bật thì mép cháy thành mảng đặc |
| `params.fallCore` | đi cùng `fall`: bán kính lõi phẳng, ngoài lõi giảm theo hàm mũ như quầng của game |
| `params.heat:{from,up,down}`, `hearts` | màu theo khoảng cách tới tâm nổ. Ở gốc `effect.json`: `hearts:[{at,from,to,r}]`, giây và mét, tối đa 8 tâm cùng lúc. Gần tâm dịch lên đầu nóng `up`, xa hơn `from` dịch về đầu nguội `down`; hình và alpha không đổi |
| `under` (ngay trong lớp) | `true`: lớp nằm dưới méo cục bộ, bị bẻ cùng nền. Chỉ cho vầng mờ, đĩa trên sàn |

## Cách viết curve

Curve viết theo bốn cách: `"grow-dome"`, `"grow-dome@p25"` hoặc `"@p75"` (mép của dải đo được), `[[tuổi,giá trị],…]`, hoặc `{"c":"burst-speed","to":.6}` để chạy hết curve trong 60% đời. Curve số được nội suy trơn, không vọt quá mốc. Với hạt sống lâu, viết mốc theo giây rồi chia cho `life` thì dễ khớp với ảnh ref hơn.

## Riêng họ `gradient`

Riêng họ `gradient`: `cold:[tối,giữa,sáng]` là dải màu khi nguội, trộn theo nhiệt; `bands:[ngưỡng,độ mềm]` chia tông cứng; `coreLight:[x,y,z]` và `coreHeat:[cộng, tắt dần, mở ngưỡng, bán kính]`; `rim:[mức, từ, đến]`; `shade:[mềm mép, tăng sáng ở lõi]`; `opacity`.

## Dạng đầy đủ của `ramp`

`ramp:{pos:[…], hot:[[tuổi,[[r,g,b],…]],…], cool:[…]}` là dạng đầy đủ: `pos` là các mốc xám (với `puff-*` là mốc đã khai lúc đồ nét; `real-smoke`, `real-dust`, `real-wisp` dùng 0, .5, 1; `real-fireball` nửa dưới .5 là khói, nửa trên là lửa, chép 7 mốc từ `explosion-realistic`), mỗi mốc tuổi có một hàng màu HDR ứng với `pos`. `heat` của hạt trộn `cool` sang `hot`. Đi kèm: `fade:1` để alpha làm mờ thật (khói mỏng), `tone` 0–1 để lòng tối tan trước và mép sáng ở lại, `flow:[độ gợn, cỡ nhiễu, tốc độ]` cho mép sống (.03, 1.5, .1–.2; cần `tex.warp` là một nhiễu; số thứ tư là số lần đổi mỗi giây, bỏ trống để gợn liền), `melt:[độ mềm mép, cỡ nhiễu theo mét, phần nhiễu chung của khối, phần khoét từ rìa]` cho cách tan chậm (.2, .45, .55, .45) với `dpx` đi từ 1 về 0 và `meltRise` là tốc độ nhiễu trôi lên. Không có `melt` thì `dpx` phải xuống dưới 0 ở cuối đời mới tan hết. Màu đo được trên ảnh là màu sau tonemap: đổi về tuyến tính, phần trên 0,75 nới ngược theo đường cong tonemap trước khi điền.
