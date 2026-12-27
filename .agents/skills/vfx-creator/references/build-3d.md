# Dựng 3D trên trang

**Loại:** Cách làm.

Đọc khi cần mesh riêng, khi đặt `mesh` · `orient` cho một lớp, hoặc khi nhân vật chỉ là capsule, khối đơn giản.

Lớp nào là khối, mesh hay tấm quay về camera đã chốt ở bước 3D của trang chung, cách chọn nằm ở `../vfx-3d/references/choose-form.md`. File này nói mỗi loại được trang dựng thế nào, và cách làm khi nhân vật chỉ là capsule hoặc khối đơn giản. Mang sang engine là việc khác, chỉ làm khi được yêu cầu: [engine-export.md](engine-export.md).

## 1. Loại nào được dựng thế nào

| Loại | `mesh` · `orient` | Trang dựng thế nào | Giá phải trả |
|---|---|---|---|
| sprite | `quad` · `billboard` | tấm phẳng, runtime xoay về camera mỗi khung | rẻ nhất; tốn ở diện tích phủ màn hình |
| sprite theo hướng bay | `quad` · `velocity` | tấm, trục dài theo vận tốc trên màn hình | như trên |
| sprite có chân | `quad` · `radial` + `pivot` | tấm, chân giữ nguyên ở gốc 3D | như trên |
| dải 3D | `path` | lưới dải bốn cột đỉnh dựng lại mỗi khung, mặt quay về camera | dựng lại đỉnh mỗi khung: mặc định 40 đoạn một dải (`segments`) |
| vệt đuôi | `ribbon` | lưới dải theo đường hạt đã đi | rẻ |
| tấm theo trục | `quad` · `face` | tấm vuông góc với `axis`, không quay | rẻ; mờ dần khi nhìn sát cạnh |
| nằm sàn | `plane`, `flat-ring*` · `ground` | lưới phẳng ở cao độ sàn | rẻ |
| mesh vỏ | `tube`, `dome`, `wall-ring-*` · `fixed` | mesh trong kho, vẽ một mặt theo `cull` | vẽ cả mặt trong lẫn mặt ngoài |
| mesh riêng | id file trong `mesh/` · `fixed` | mesh nhúng vào trang | như mesh vỏ |
| khối đặc | `rock`, `ice` · `random` | mesh có đèn, ghi depth | số đỉnh nhân số mảnh |

Mesh trong kho, chiều UV, mặt `cull` và cách sinh mesh riêng cho effect: `../vfx-3d/references/meshes.md`.

Ba việc phải lo ngay trong `effect.json`:

1. **Bám vào đâu.** Mỗi component ghi rõ một trong bốn: bám nòng, bám điểm trúng (đi theo thân, dùng `stick`), nằm giữa hai điểm, hoặc ở lại thế giới. Lóe và tụ lực thì bám. Spark, khói, đá sinh ra rồi thì ở lại thế giới.
2. **Khoảng cách khác đi.** Lớp nằm giữa hai người lưu điểm theo *phần của trục* (0 ở nòng, 1 ở điểm trúng) và *mét quanh trục* trong tệp sinh số của effect. Kéo dài thì bán kính, cỡ nét vẽ và tốc độ cuộn vân giữ nguyên, số nét tăng theo mét.
3. **Nặng máy.** Đo thời gian mỗi khung trong trang, giữ dưới 16 ms ở máy yếu nhất cần chạy. Bớt theo thứ tự ít ai nhận ra trước: hạt bụi và spark xa, sợi mảnh đi kèm dải lớn, vòng thứ hai trở đi, khói đệm. Giữ tới cùng: lóe lúc bắn, thân beam và lõi, lóe trúng đòn, vết để lại.

## 2. Nhân vật là capsule hoặc khối đơn giản

Prototype, game casual, hoặc nhân vật chưa làm xong. Effect vẫn phải đẹp và đúng, nhưng bốn thứ trước đây nhân vật lo thì giờ effect phải lo:

| Nhân vật thật cho sẵn | Khối thì không có, nên |
|---|---|
| tay, súng, gậy chỉ ra chỗ bắn | đặt một điểm nòng cách mặt khối 0,2–0,5 m, có vật nhìn thấy được ở đó: quả cầu, vòng phép, hoặc một que |
| tư thế gồng, giật, trúng đòn | cho khối `lean`, `squash`, `move` theo đúng nhịp của lực: nghiêng tới lúc gồng, ngả ra khi bắn, nén rồi bật khi trúng |
| chi tiết giáp để điện, lửa bám | rải đều quanh thân theo dải chiều cao; không đặt ở "khuỷu tay", "vai" không tồn tại |
| hình đẹp để mắt nhìn | giữ khối một màu trầm, tách tông với effect; đừng dán ảnh nhân vật cắt từ ref lên |

`page.py start` khai sẵn khối từ các vật cứng ở bước Motion, kèm cú bị xô (`move`). Còn `lean`, `squash` thì tự thêm theo nhịp của lực. Khai tay trong `effect.json`:

```json
"stage": {"actors": [
  {"id": "caster", "shape": "capsule", "foot": [-2.6, 0, 0], "height": 1.75, "radius": 0.3, "face": [1, 0, 0], "color": [0.38, 0.42, 0.58],
   "parts": [{"from": [0.35, 0.4, 0.3], "to": [0.35, 1.4, 0.5], "radius": 0.03, "color": [0.7, 0.6, 0.4]}],
   "lean": [[-1, 0], [-0.1, -4], [0, 7], [0.4, 0], [2, 0]]},
  {"id": "target", "shape": "capsule", "foot": [2.4, 0, 0], "height": 1.9, "radius": 0.45, "face": [-1, 0, 0], "color": [0.55, 0.38, 0.34],
   "lean": [[-1, 0], [0, 0], [0.06, 12], [0.5, 0], [2, 0]], "squash": [[-1, 1], [0, 1], [0.05, 0.9], [0.2, 1.03], [0.4, 1], [2, 1]]}
]}
```

`shape`: `capsule`, `cylinder`, `sphere`, `box` (`radius` là nửa bề ngang, thêm `depth`). `foot` là chân. `parts` là que gắn vào khối, tọa độ `[phải, lên, trước mặt]` mét tính từ chân. `lean` độ, dương là ngả ra sau. `squash` dưới 1 là lùn và phình ra. `move` mét. Curve đều theo giây của effect. Khối là vật rắn: che effect ở sau lưng, nhận ánh từ `lights` và `fire`.

### Đặt effect lên khối

```sh
python scripts/blocks.py anchors effect.json --from caster --to target   # nòng, điểm trúng trên mặt khối, hướng, bán kính gợi ý
python scripts/blocks.py cling effect.json target --at 0,1.2,0 --count 24 --reach .8 --time 0,.1 --life 3,3.5     # vết nứt men thân
python scripts/blocks.py cling effect.json target --at 0,1.2,0 --count 12 --reach .7 --kink .16 --wid .24 --lift .03   # dòng năng lượng tỏe trên mặt
python scripts/blocks.py arcs effect.json caster --count 20 --len .5 --time -.1,2.5                              # sét bám thân
python scripts/blocks.py check effect.json                               # lớp chìm trong thân, tâm trúng đòn lệch mặt
```

1. **Điểm trúng nằm trên mặt khối, không ở tâm.** Lấy từ `anchors`. Lóe quay về camera mà tâm ở trong thân thì bị cắt nửa: đặt tâm đúng mặt, `bias` khoảng nửa bán kính thân.
2. **Cỡ theo thân.** Trúng đòn có bán kính từ 1,5 tới 2,5 lần bán kính thân, nếu không thì nhìn từ sau lưng mất hẳn. Vòng ôm người sinh ra đã phải to hơn thân.
3. **Thứ dính trên thân có `"stick": "target"`.** Khối nghiêng, nén, bị đẩy thì vết nứt, sét, vết cháy đi theo. Hạt bay và vệt đuôi thì không bám.
4. **Tụ lực chừa chỗ cho thân.** Dải tới từ mọi phía nhưng không xuyên qua khối. Dải giật thì tách qua hai bên.
5. **Thân là vật mốc cỡ.** Đổi capsule 1,8 m sang quái 3 m thì nhân bán kính, giữ nguyên bề rộng nét vẽ và số giây.
6. Xem ở góc sau lưng người bắn và sau lưng mục tiêu: hai góc này khối che nhiều nhất.

Nhân vật thật về sau thay vào thì chỉ đổi điểm gắn và chạy lại `cling`, `arcs` cho phần ôm thân.

Ref có nhân vật chi tiết mà game dùng khối: giữ hình, màu, thứ tự lớp của effect; chi tiết bám trang phục thì chuyển thành bám mặt khối; ghi vào `changes`.

**Xong khi** `blocks.py check` không báo lớp chìm, và chụp sau lưng cả hai khối vẫn hiểu ai bắn ai.
