# Bảng tra kỹ thuật hình học của VFX

**Loại:** Kiến thức. Cột engine tra trên tài liệu chính thức cuối năm 2026, bản khác có thể đổi tên.

Đọc khi chọn `form`, khi một part mất hình ở góc nào đó, khi cần nói tên kỹ thuật bằng tiếng của Unity, Niagara, Bevy hoặc engine tự viết.

Mục: [bảy kiểu](#bảy-kiểu) · [từng kỹ thuật](#từng-kỹ-thuật) · [nhìn từ năm phía](#nhìn-từ-năm-phía-và-cách-đỡ) · [ghép cho cả component](#ghép-cho-cả-component) · [biến dạng mesh](#biến-dạng-mesh) · [tên trong từng engine](#tên-trong-từng-engine) · [nguồn](#nguồn)

## Bảy kiểu

Mọi hình trong VFX thời gian thực thuộc một trong bảy kiểu. Khác nhau ở một câu: **khi camera đi vòng, cái gì đứng yên?**

| `face` | Kiểu | Đứng yên trong không gian | Quay theo mắt | Dạng |
|---|---|---|---|---|
| `cam` | Quad quay hẳn về camera | chỉ có tâm | cả tấm | `sprite` `card` `bulge` |
| `axis` | Quad khóa một trục | trục dài | bề ngang | `streak` `spike` `upright` `plume` `strip` `trail` |
| `flat` | Mesh phẳng, **không** quay về camera | cả mặt | không gì | `ring` `disc` `ground` `arc` |
| `cross` | Crossed Planes | mọi tấm | không gì | `cross` `flower` |
| `stretch` | Mesh 3D kéo theo trục, vỏ, dải uốn | cả mặt cong | không gì | `tube` `cone` `dome` `wall` `shell` `helix` `band` `vortex` |
| `solid` | Khối đặc, ghi depth | cả khối | không gì | `solid` `prop` |
| `none` | Không có hình riêng | | | `painted` `screen` |

Chọn theo thứ tự này, dừng ở dòng đầu tiên đúng:

1. Che được thứ phía sau và có mặt sáng mặt tối: `solid`.
2. Dính mặt sàn, mặt tường, hoặc là hoa văn phẳng, sóng phẳng, vết chém phẳng: `flat`.
3. Ôm quanh một trục hoặc một vật, thấy được mặt trong hoặc nửa sau: `stretch`.
4. Dài, có trục thật, **và** ngắm được từ dọc trục: `cross` nếu hình là gai, lửa có đường bao; `stretch` (`cone`, `tube`) nếu là luồng, tia.
5. Dài, có trục thật, không ai nhìn dọc trục: `axis`.
6. Còn lại, hình tròn đều hoặc cụm không có hướng: `cam`.

## Từng kỹ thuật

"Tham số" là những số phải ghi ở `size` và các mục đi kèm. `map` giải thích ở [uv.md](uv.md).

### Quay về mắt

| Dạng | Dùng khi | Tham số | `map` | Bẫy |
|---|---|---|---|---|
| `sprite` | quầng, lóe, múi khói tròn, đốm | cạnh | `card`, `grid` | một tấm to đứng một mình: đi vòng quanh vẫn đúng một hình. Chia ba tới năm tấm nhỏ lệch nhau |
| `card` | cụm có cấu trúc quanh một điểm: vỏ nổ rách, chùm sét | cạnh, 2–3 tấm cùng tâm, `bias` từng tấm | `card`, `grid` | vẽ sẵn phối cảnh hoặc đuôi vào ô |
| `bulge` | quả sáng, bong bóng cần viền dày | đường kính, độ khum | `card`, `polar` | ai đó đi được ra sau lưng thì lộ, lúc đó phải là `dome` |

### Khóa một trục

| Dạng | Dùng khi | Tham số | `map` | Bẫy |
|---|---|---|---|---|
| `streak` | mảnh bay, giọt, tia lửa: kéo dài theo vận tốc | dài, rộng | `card`, `along` | bay thẳng vào mắt thì co thành chấm |
| `spike` | gai, tia sét, lưỡi lửa mọc từ một điểm | dài, rộng gốc | `card`, `along` | pivot phải ở gốc, không ở giữa |
| `upright` | lửa đứng, cột sáng mảnh, hơi bốc | rộng, cao | `card`, `along` | từ trên thấy tấm dựng đứng: thêm một tấm sàn |
| `plume` | luồng khói, hơi có gốc dính nguồn | cao, rộng | `card`, `grid` | rời gốc là thành cục bông |
| `strip` | beam, dây điện, vệt mềm dọc đường cong | dài, rộng, `to`, `bend` | `along` | rộng quá 15% bán kính cong thì tòe gai, đổi `band` |
| `trail` | đuôi sau vật bay | dài, rộng | `along` | vật quay đầu gấp thì dải gập |

### Mesh phẳng, không quay

| Dạng | Dùng khi | Tham số | `map` | Bẫy |
|---|---|---|---|---|
| `ring` | sóng xung kích quanh trục, vòng phép | đường kính, bề dày vành, `axis` | `polar`, `spiral` | nhìn ngang còn một vạch: thêm vành đứng `wall`, hoặc hai ba vòng lệch dọc trục |
| `disc` | cổng, mặt trước của luồng, hoa văn vuông góc trục | đường kính, `axis` | `card`, `polar`, `spiral` | như `ring` |
| `ground` | vết cháy, nứt, vũng sáng, vòng chân | đường kính, `foot` | `polar`, `card`, `planar` | sát sàn dẹt là **đúng**, đừng thêm tấm đứng để bù |
| `arc` | vết chém phẳng | đường kính, bề rộng, `from`, `sweep`, `axis` | `along`, `polar` | nhìn đúng mép còn một nét: nghiêng cả mặt, hoặc cung thứ hai lệch 10–20° |

### Crossed Planes

| Dạng | Dùng khi | Tham số | `map` | Bẫy |
|---|---|---|---|---|
| `cross` | gai lửa, bụi cỏ sáng, tia dày nhìn được quanh trục | dài, rộng, hai tới ba tấm **chứa trục** | `card`, `along` | nhìn dọc trục lộ chữ X |
| `flower` | lửa đầu nòng, bông nổ có hướng bắn | dài, rộng, một tấm trước **vuông góc trục** cộng 3–6 tấm bên | `card`, `grid` | tấm trước và tấm bên phải là hai hình khác nhau: mặt trước tròn, mặt bên có gốc có ngọn |

Luật chung của tấm chéo: vẽ cộng sáng thì chỗ giao nhau sáng gấp đôi, nên trừ bớt ở trục. Mỗi tấm lệch `u` hoặc chọn ô khác để hai tấm không đối xứng gương. Mờ dần tấm nào gần song song với tia nhìn (nhân với |N·V|).

### Mesh 3D kéo theo trục

| Dạng | Dùng khi | Tham số | `map` | Bẫy |
|---|---|---|---|---|
| `tube` | thân beam dày, cột sáng, vòi | dài, đường kính, `to` | `wrap`, `along` | miệng hở thành vành cắt cụt: mờ hai đầu, hoặc đậy bằng `disc`, `sprite` |
| `cone` | nón lửa, phễu gió, tia đèn, bụi hất từ sàn | dài, đường kính miệng to | `wrap`, `along` | thấy mép thẳng: mờ dần theo dài, méo mép bằng nhiễu |
| `wall` | sóng đứng quanh chân, tường gió | đường kính, cao | `wrap` | từ trên còn một vòng mảnh: thêm `ground` |
| `dome` | khiên, vòm nổ thấy được nửa sau | đường kính, cao | `wrap`, `polar` | chụm vân ở đỉnh: đặt đỉnh ra chỗ khuất hoặc mờ đỉnh. Cần `proof` |
| `shell` | vỏ băng, giáp năng lượng ôm vật | theo vật | `wrap`, `atlas` | ống trơn dán vân trông như nhựa |
| `helix` | dải quấn quanh tia, quanh thân | dài, đường kính | `along` | nhìn dọc trục ra đúng một vòng tròn |
| `band` | cuộn bụi, gió có bản, vách nghiêng | dài, bản rộng, `lean`, `curl`, `around` | `along` | mọi dải cùng một `lean` thì tới một góc cả đám cùng dẹt |
| `vortex` | xoáy đếm được cánh, phễu tụ lực | đường kính, sâu, `arms` | `along` | sai số cánh là sai hình, dù góc nào cũng dày |

### Khối đặc

`solid` (đá, băng, mảnh vỡ) và `prop` (vật gọi được tên). `map` là `atlas` hoặc `planar`. Ghi depth, nhận đèn. Trên 30% số part là khối đặc thì gần như chắc đã chọn nhầm.

## Nhìn từ năm phía, và cách đỡ

`shape.py check` tính phần còn thấy của mỗi part ở 60 góc: 12 hướng × 5 độ cao mắt (sát sàn 3°, thấp 12°, vừa 30°, cao 55°, từ trên 85°). Cột dưới là điều luôn xảy ra, để biết trước chỗ phải đỡ.

| Kiểu | Ngang trục | Dọc trục | Từ trên | Sát sàn | Đỡ bằng |
|---|---|---|---|---|---|
| `cam` | đủ | đủ | đủ, nhưng tấm có đáy thì như đứng dậy | đủ | nhiều tấm nhỏ rải đều quanh tâm; đáy phẳng thì tách ra `ground` |
| `axis` | đủ | co thành chấm | trục đứng thì mỏng | đủ | một `disc` hoặc `sprite` ở gốc, hiện dần khi mắt gần thẳng trục |
| `flat`, trục đứng | | | đủ | **một vạch** | `wall` thấp cùng nhịp, bụi `sprite` trên vành; vết sàn thật thì ghi `thin` |
| `flat`, trục ngang | **một vạch** | đủ | một vạch | tùy | hai vòng lệch dọc trục, hoặc một `band` cùng đường |
| `cross` | đủ | **chữ X** | trục đứng thì chữ X | đủ | đổi sang `flower`, hoặc thêm `disc` vuông góc trục |
| `flower` | đủ | đủ nhờ tấm trước | đủ | đủ | |
| `tube`, `cone` | đủ | thấy lòng ống | trục đứng thì thấy lòng | đủ | mờ hai đầu, đậy lõi sáng bên trong |
| `dome` | đủ | đủ | đủ | đủ | mờ mép dưới bằng soft particle |
| `band`, `helix`, `vortex` | tùy đoạn | thấy vòng | thấy vòng | tùy | mỗi dải một `lean` |

Ba cách trả lời một góc bị mỏng, theo thứ tự nên thử:

1. **Đỡ** (`fill`): ID các part vẫn đầy ở đúng góc đó. Script kiểm lại, ghi bừa là bị chặn.
2. **Đổi dạng**: `cross` thành `flower`, `ring` thêm `wall`, `strip` thành `band`.
3. **Nhận** (`thin`): vật thật cũng mỏng, ví dụ vết cháy trên sàn nhìn sát đất. Viết vì sao.

Đỡ được bằng cả part của **component khác**, miễn là nó nằm ở một đầu của part này: nhìn dọc tia thì quầng ở đích che chữ X. Với part dài, `check` còn thử riêng góc nhìn thẳng dọc trục. Vệt lóe ngang của ống kính không có chỗ đứng trong không gian: dạng `screen`, không phải `strip`.

Điều phải giữ là **cả component**, không phải từng part. Vòng sóng mất ở sát sàn không sao, miễn là lúc đó bụi và vành đứng vẫn kể được là có sóng.

## Ghép cho cả component

Mẫu ghép đứng được ở mọi góc. Đây là khung để nghĩ, không phải danh sách phải có đủ: ref không có lớp nào thì đừng thêm.

| Component | Phần gánh từ ngang | Phần gánh dọc trục và từ trên | Phần nối hai bên |
|---|---|---|---|
| Beam | `strip` hoặc `tube` thân, thêm một lõi trong | `disc` ở đầu và cuối, `ring` quanh trục | `helix` quấn |
| Lửa đầu nòng | tấm bên của `flower`, `cone` | tấm trước của `flower` | `streak` tia lửa |
| Nổ | `card` hoặc cụm `sprite` rải quanh tâm | cùng cụm đó, vì không có trục | `ring` sóng, `solid` mảnh văng, `ground` vết cháy |
| Sóng chạm sàn | `wall` thấp, `sprite` bụi trên vành | `ground` | `streak` vụn hất lên |
| Vết chém | `arc` nghiêng, cung thứ hai lệch 10–20° | `arc` | `strip` sáng dọc mép, `streak` vụn |
| Khiên | `dome` có fresnel | `dome` | `ground` ở chân, `sprite` lóe chỗ bị đánh |
| Lốc, phễu | `cone` tối làm thân | `vortex` hoặc `ground` xoáy | `band` mỗi dải một `lean` |
| Cổng | `disc` vân xoáy, `ring` viền dày | `disc` | `dome` nông sau mặt cổng cho có chiều sâu |
| Tụ lực | `vortex` đúng số cánh | `vortex` | `streak` hút vào, `sprite` lõi |

## Biến dạng mesh

Cùng một mesh, các phép này đổi dáng mà không thêm part:

- **Vertex offset theo nhiễu**: đẩy đỉnh dọc pháp tuyến, làm mép nón, mép ống hết thẳng. Cần đủ đỉnh: từ 24 đoạn quanh trục, 6 đoạn dọc.
- **Twist, taper**: vặn quanh trục, thót một đầu. Ống thành phễu, thành mũi khoan.
- **Vertex color**: alpha 0 ở hai đầu hở, 1 ở giữa. Rẻ nhất để giấu vết cắt, và dùng lại được cho mọi texture.
- **Fresnel hoặc N·V**: vỏ sáng ở rìa, trong ở giữa. Với tấm phẳng thì ngược lại: mờ khi nhìn đúng mép, để không thấy một vạch gắt.
- **Soft particle**: mờ chỗ cắt vào sàn và vật cứng.

## Tên trong từng engine

| Kiểu | Unity Particle System | Unity VFX Graph | Unreal Niagara | Bevy (`bevy_hanabi`) | Engine tự viết |
|---|---|---|---|---|---|
| `cam` | Render Mode **Billboard**, Render Alignment **View** hoặc **Facing** | Output Particle Quad + Orient **Face Camera Plane** hoặc **Face Camera Position** | Sprite Renderer, Facing Mode **Face Camera** hoặc **Face Camera Plane** | `OrientModifier` với `ParallelCameraDepthPlane` hoặc `FaceCameraPosition` | đỉnh = tâm + phải·x + lên·y, hai trục lấy từ ma trận view |
| `axis` | **Stretched Billboard** (theo vận tốc), **Vertical Billboard** (theo trục đứng) | Orient **Along Velocity** hoặc **Fixed Axis** | Sprite Renderer, Alignment **Velocity Aligned** hoặc **Custom Alignment** | `AlongVelocity` | dài = trục, ngang = normalize(cross(trục, mắt − tâm)) |
| `strip`, `trail` | module **Trails**, Trail Renderer, Line Renderer | Output **ParticleStrip** Quad | Ribbon Renderer, Facing Mode **Screen** | hạt cùng ribbon id | dải tam giác, ngang tính lại ở mỗi điểm |
| `flat` | **Horizontal Billboard** cho mặt sàn; còn lại Render Mode **Mesh**, Alignment **World** hoặc **Local** | Output Particle Mesh, hoặc Quad + Orient **Advanced** | Mesh Renderer, hoặc Sprite với **Custom Facing Vector** | `EffectAsset::mesh`, không gắn `OrientModifier` | ma trận model, tắt cull |
| vết sàn chiếu lên địa hình | Decal Projector | Output Particle Decal | Decal Renderer | `ForwardDecal` | chiếu hộp, đọc depth |
| `cross` | Mesh: `cross-planes` | Output Particle Mesh | Mesh Renderer; dải thì Ribbon Shape **Multi-Plane** | mesh tự ghép | hai tới ba quad chung một trục trong một mesh |
| `stretch` | Render Mode **Mesh** | Output Particle Mesh, Output Mesh | Mesh Renderer; ống theo đường thì Ribbon Shape **Tube** | mesh từ `Cylinder` bỏ nắp, `ConicalFrustum`, `Sphere` | mesh có UV và vertex color riêng |
| `band` | Mesh, hoặc Line Renderer Alignment **Transform Z** | ParticleStrip + Orient tùy chỉnh | Ribbon, Facing Mode **Custom** hoặc **Custom Side Vector** | mesh dựng theo đường | dải tam giác, ngang lấy từ khung của đường, không lấy từ mắt |
| `solid` | Mesh + vật liệu đục | Output Particle Lit Mesh | Mesh Renderer | mesh + `StandardMaterial` | vẽ ở pass đục |

Ba điều engine nào cũng cần khai rõ khi chuyển từ trang sang:

- **Face Camera Plane** và **Face Camera Position** chỉ khác nhau ở rìa khung hình và khi tấm to sát mắt.
- **Pivot**: mặc định ở giữa. `spike`, `upright`, `plume` cần pivot ở gốc.
- **Thứ tự vẽ**: khối đặc trước, tấm trong suốt sau. Hai vỏ lồng nhau thì vẽ mặt sau trước.

## Nguồn

Không tìm thấy tài liệu nào mang đúng tên "VFX Geometry Encyclopedia". Bảng này tổng hợp từ:

- [Unity: Renderer module](https://docs.unity3d.com/Manual/PartSysRendererModule.html), [VFX Graph: Orient](https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@17.2/manual/Block-Orient.html), [VFX Graph: Output Primitive](https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@17.2/manual/Context-OutputPrimitive.html), [Output Particle Mesh](https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@17.2/manual/Context-OutputParticleMesh.html)
- [Niagara: render modules](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-module-reference-for-niagara-effects-in-unreal-engine), [Niagara: ribbon properties](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/NiagaraRibbonRendererProperties)
- [bevy_hanabi: OrientMode](https://docs.rs/bevy_hanabi/latest/bevy_hanabi/modifier/output/enum.OrientMode.html), [EffectAsset](https://docs.rs/bevy_hanabi/latest/bevy_hanabi/struct.EffectAsset.html), [Bevy: ForwardDecal](https://docs.rs/bevy/latest/bevy/pbr/decal/struct.ForwardDecal.html), [CylinderMeshBuilder](https://docs.rs/bevy/latest/bevy/mesh/struct.CylinderMeshBuilder.html)
- [VFX Apprentice: textures, meshes, shaders](https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics), [Fab: VFX Meshes Pack](https://www.fab.com/listings/0e04a064-d656-4886-b03b-92bb5404b3bf), [VFX Mesh Generator Pro](https://superhivemarket.com/products/vfx-mesh-generator-pro)
- Realtime VFX: [lửa đầu nòng bốn tấm bên](https://realtimevfx.com/t/wondering-how-good-muzzle-flashes-are-made/13540), [nón lửa](https://realtimevfx.com/t/fiery-beam-effect-looking-for-advice/8683), [phóng điện hai dải chéo](https://realtimevfx.com/t/discharge-strike-vfx-breakdown/10878), [beam trụ hai lớp](https://realtimevfx.com/t/breakdown-stylized-energy-beam/21866), [cổng](https://realtimevfx.com/t/rodymuijrers-sketch-22/8663). Danh sách đủ và điều rút ra: [one-part.md](../../vfx-parts/references/one-part.md)

Tên trong cột engine không có ở các trang trên (Sprite Alignment của Niagara, module Trails và Line Renderer của Unity, Decal Projector, mesh dựng sẵn của Bevy) là kiến thức chung, chưa tra lại từng bản.
