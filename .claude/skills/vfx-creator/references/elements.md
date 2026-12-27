# Nguyên tố

**Loại:** Kiến thức.

Đọc khi effect mang một nguyên tố (lửa, băng, sét, nước…) hoặc khi đổi nguyên tố.

Nguyên tố đổi màu, texture và thêm một hai motion phụ; tình huống vẫn giữ motion chính. Chém lửa là `sweep` của [slash](situations/slash.md) cộng phần cháy của dòng "Lửa" bên dưới.

Dải màu ghi tối → thân → lõi, RGB tuyến tính, HDR. Đây là tỉ lệ để bắt đầu; nhân lại theo tonemap của game và lấy màu ref nếu có.

| Nguyên tố | Dải màu | Motion phụ | Hình nói lên chất | Realistic | Stylized |
|---|---|---|---|---|---|
| **Lửa** | (.07,.06,.05) → (3.6,.7,.06) → (26,17,7) | `rise`, `billow`, `cool` | ngọn nhọn hướng lên, chân đặc; than bay | `real-fire`, `real-fireball`, `real-ember` | `puff-fire`, `flip-misc-06`, `slash-13`…`15`, `strip-05` |
| **Băng** | (.03,.10,.16) → (.6,2.4,4.5) → (14,20,26) | `stab` gai, `shatter`, `drift` sương chìm | góc cạnh, thẳng, gãy; sương bò sát đất | `real-shard`, `real-wisp`, mesh `ice` | `shape-04`, `flip-hit-05`, mesh `ice`, `diamond` |
| **Sét, điện** | (.02,.04,.14) → (1.5,4,14) → (60,80,130) | **`jitter`**, `pop` hai lần | gấp khúc, nhánh, không đường cong mượt | `real-bolt`, `real-flare` | `flip-misc-04`, `flip-misc-05`, `strip-07` |
| **Nước** | (.02,.07,.10) → (.25,.7,.9) → (3,4.5,5) | `ballistic`, `scroll` | giọt, vòng gợn, mép trắng bọt; sáng ở mép, không ở lõi | `real-drop`, `real-caustic`, `real-flow` | `flip-misc-11`, `flip-misc-12`, `strip-04`, `strip-08` |
| **Gió** | gần trong suốt → (.6,.7,.7) → (3,3.4,3.6) | `swirl`, `scroll`, `trail` | dải dài mảnh; thấy gió nhờ thứ nó cuốn: bụi, lá | `real-fbm`, `real-wisp`, `real-dust` | `strip-09`, `slash-17`, `flip-smoke-07`, mesh `helix`, `wall-ring-sweep` |
| **Đất, đá** | (.05,.04,.03) → (.25,.2,.15) → không có lõi | `ballistic`, `billow` thấp | mảnh góc cạnh có mặt sáng mặt tối, bụi nâu | `real-dust`, `real-crack`, mesh `rock` | `smoke-05`, `shape-09`, `flip-misc-10`, mesh `rock` |
| **Độc, axit** | (.02,.05,.01) → (.5,1.8,.15) → (5,11,1) | `drift`, `pop` bong bóng, `erode` chậm | mây nặng chìm thấp, bong bóng, nhỏ giọt | `real-smoke`, `real-wisp`, `real-drop` | `smoke-02`, `strip-04`, `glow-07` |
| **Thánh, hồi phục** | (.5,.4,.15) → (4,3,1) → (40,34,20) | `rise`, `breathe`, `stab` cột | đối xứng, tia thẳng đứng, đốm chậm | `real-glow`, `real-ember`, `mask-02` | `flash-01`…`04`, `flash-12`, `mask-18` |
| **Bóng tối, hư không** | (.004,.002,.01) → (.25,.05,.6) → (6,1.5,14) ở viền | `converge`, `implode`, `drift` | **lõi đen, viền sáng**; khói chảy ngược vào | `real-smoke` nhuộm tím, `glow-08` | `slash-02`, `glow-08`, `glow-13`, `puff-smoke` |
| **Máu** | (.02,0,0) → (.18,.004,.004) → (.5,.03,.02) | `ballistic`, decal `expand` rất ngắn | giọt kéo dài; không phát sáng | `real-drop` | `flip-misc-12`; nhiều thị trường yêu cầu đổi màu hoặc tắt được |
| **Phép thuần, arcane** | (.03,.02,.12) → (1.2,.9,6) → (30,26,70) | `scroll`, `spin`, `pop` | vòng, chữ, đốm bốn cánh | `real-caustic`, `real-flow`, `real-flare` | `flash-06`, `glow-14`, `mask-29`, `strip-12` |

## Ghép hai nguyên tố
Một nguyên tố giữ thân, nguyên tố kia chỉ lấy tàn dư hoặc đốm. Hai dải màu đều sáng ở lõi thì lẫn vào nhau.

## Đổi màu nhanh
Texture xám nên đổi nguyên tố trong cùng một hệ thường chỉ cần đổi dải màu, trừ ba cặp phải đổi cả hình: lửa ↔ băng (mềm ↔ góc cạnh), sét ↔ nước (gấp khúc ↔ cong), thánh ↔ bóng tối (lõi sáng ↔ lõi đen).

Tấm nước liền khối và nước bắn không có sẵn trong kho. Bản nhỏ dùng `flip-misc-11`, `flip-misc-12`. Bản lớn sinh bằng `scripts/water.py` rồi dựng bằng họ `water` và `splash`.

## Nước trông thật ở đâu

- **Trong mờ.** Thấy được cảnh phía sau, hơi cong đi. Đục đều là sơn, là nhựa.
- **Sợi rất dài chạy dọc dòng**, dày mỏng lẫn lộn, bắt chéo nhau vài độ, chỗ đậm chỗ nhạt theo mảng lớn.
- **Trắng ở viền và chỗ xé**, dưới một phần mười lòng nước, trừ lúc vừa chạm.
- **Nhiều dòng bện nhau, không phải một tấm.** Giữa các dòng là lỗ dài hình hạt thóc nhìn xuyên ra nền, mỗi dòng có viền trắng riêng.
- **Mép ngoài gọn, mép trong rách**, thủng lỗ dài theo dòng.
- **Văng theo ba bước**: màng mỏng, dây có cổ hẹp, giọt. Mảnh văng trắng, có gai, cạnh lõm.
- **Bọt là vài mảng lớn liền khối cộng nhiều vụn**, không phải nhiều mảnh bằng nhau. Mảng nằm ở chỗ nước đổi hướng: đầu lưỡi lúc hãm, chỗ dải chạm sàn, dưới chân, quanh tay cầm. Có video thì lấy đúng mảng đó bằng `foam.py`. Mỗi mảng là nhiều tia mảnh có khe hở, không phải một miếng trắng; sợi giữa chỉ chừng 1,5 điểm ảnh của video gốc (KN: chém nước).
- **Hết lực thì mỏng đi rồi đứt**, đuôi rút trước, còn một nét trắng sau cùng. Không mờ đều cả tấm.

Công thức và thông số: [liquid.md](liquid.md). Có ảnh hoặc video ref: [from-ref.md](from-ref.md). Số và lỗi của lần dựng nước trước: [experience/water.md](experience/water.md).
