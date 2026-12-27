# Kiểu nét

**Loại:** Kiến thức.

Đọc khi chọn `style` và viết `stroke`.

Chọn theo **từng part**, không theo cả effect. Một effect stylized vẫn có khói mềm, một effect realistic vẫn có tia nét sắc. Mọi texture cùng một kiểu là dấu hiệu chưa nhìn kỹ.

## Đọc nét từ ref

Phóng 6 lần, bỏ màu (tờ soi của `look`), rồi trả lời bốn câu:

1. **Mép**: sắc cả hai bên, một sắc một mất, hay không có mép?
2. **Bậc xám**: đếm được mấy bậc? Ranh giới giữa các bậc sắc hay chuyển dần?
3. **Bề ngang** trong cùng một nét: đều, hay dày mỏng mấy lần?
4. **Lòng nét**: sạch, có khe tối, có thớ, hay nhiều tầng xám?

| Trả lời | `style` | Trong thư viện |
|---|---|---|
| một mép sắc một mép mất, 3–5 bậc, dày mỏng 3–6 lần, lòng sạch có khe tối | `brush` nét tay stylized | `Ribbon_*`, `FireMask_SM` |
| 2–3 bậc tách nhau bằng đường sắc: lõi trắng, thân xám, khe | `cel` mảng cứng | `HitCore`, `Hit_GE_000`, `FireEmber_000`, `Smoke_GE_009` |
| chỉ có dáng ngoài, lòng phẳng | `flat` bóng một tông | `Hit_GE_007`, `Smoke_GE_003`, `Ribbon_GE_003` |
| sợi mảnh, bẻ góc, lõi trắng, thân xám ôm sát | `line` nét sắc lõi sáng | `Lightning`, `Line_GE_004`, `Crack_*` |
| không mép, chuyển xám liên tục | `soft` mềm nhiều tầng | `Smoke_GE_001`, `FireMask_SM_010`, `Glow_GE` |
| hình học có chủ ý, độ dày nét đều | `ornament` hoa văn | `Mandala`, dải chữ phép, dây xích |
| lặp hai chiều, không có chỗ nổi bật | `tile` nhiễu ghép liền | `Noise_GE_*` |
| đen sang trắng theo một hướng | `gradient` mask | `Mask_*` |

**Đo trước khi chọn.** `init` đo bề rộng mép từng part: 1–2 px là nét sắc, từ 3,5 px là nét mềm. Mép mềm thì không chọn `cel`, `flat`, `line`, dù cả game là stylized. Muốn giữ nét sắc trong texture thì ghi `soft.by` là `blur`, `layer` hoặc `motion` để bước dựng biết phải làm mềm.

Phân vân giữa `brush` và `cel`: `cel` tách bậc như cắt giấy, hai mép cùng sắc; `brush` có một mép tan. Phân vân giữa `soft` và `shader`: che màu đi mà còn thấy múi, thấy thớ thì `soft`, chỉ thấy một vết loang thì `shader`.

## Nét tay stylized trông thế nào

Đo trên tranh hiệu ứng vẽ tay, phóng 8 lần. Đây là phần quyết định "có ra stylized không".

1. **Lòng nét sạch.** Độ sáng ngang bụng nét gần như một mức. Không lông cọ, không sợi. Tranh giàu là nhờ nhiều mảng sạch chồng nhau.
2. **Dày mỏng trong cùng một nét, 3–6 lần.** Phình ở chỗ gập và chỗ rẽ, thắt ở giữa, nhọn ở hai đầu. Bụng lệch hẳn về một phía.
3. **Bốn, năm bậc xám.** Mỗi bậc là một sắc khác trên dải màu, sáng lên thì sắc xoay và nhạt đi.
4. **Một mép sắc, một mép mất.** Mép ngoài nhảy 13–23 mức mỗi px, mép trong 4–5 rồi chìm vào mảng bên cạnh. Hai mép cùng sắc ra hình dán, cùng mềm ra sương.
5. **Trắng dưới 5% diện tích**, chỉ ở chỗ bắt chéo và lõi.
6. **Khoảng tối cũng có hình**: khe hạnh nhân, tam giác cong. Vẽ khe như vẽ một nét.
7. **Chỗ hai nét gặp nhau có màng**, tam giác lõm như mực kéo dính.
8. **Không phải tóc.** Ref nhìn nhỏ tưởng là bó sợi, phóng lên là một mảng có hai ba khe tối. Đọc ra "nhiều sợi mảnh" thì nhìn lại.
9. **Không đều.** Không đối xứng, không tròn xoe, các ô trong lưới không chỉ khác nhau độ cong. Vòng có một bản dày, hai sườn đậm, hai tới bốn sợi rời có khe hở.

Thứ tự vẽ: nền hai, ba bậc tối → khe tối → mảng lớn (3–9 nét, chiếm phần lớn diện tích) → mảng vừa chéo lên mảng lớn → vệt sáng ở mép → màng ở chỗ giao → 10–20 nét nhấn nhỏ, thưa.

## Các kiểu khác

- **`cel`**: chỉ 2–3 mức xám, ranh giới giữa các mức cách nhau 2–4 px. Lõi trắng lệch tâm, thân 140–170, khe 40–70. Hợp lửa toon, lóe, đốm, khói múi.
- **`flat`**: chỉ vẽ dáng, dồn công vào đường bao. Chuyển động bên trong do nhiễu và shader. Rẻ, hợp hạt nhỏ dưới 40 px và lớp nền phía sau.
- **`line`**: khúc dài khúc ngắn xen nhau, góc phình, đầu móc. Quầng 4–6 px sát nét là tối đa, loang rộng để bloom.
- **`soft`**: vẽ, nhấc từ ref, hoặc mô phỏng rồi nắn theo dáng ref. Lấy trong kho chỉ cho mù nền không có dáng. Mềm không có nghĩa là không có hình: vẫn có gốc, hướng, màng chồng, một mép rõ hơn mép kia, lỗ thủng.
- **`ornament`**: đọc được ở 64 px. Nét đều, không cọ. Thường chỉ 1–2 mức.

Dấu hiệu đổi kiểu theo phong cách game:

| Game | Thân, lóe | Khói | Tia, điện |
|---|---|---|---|
| anime, cartoon, vẽ tay | `brush` hoặc `cel` | `cel` nhiều múi | `line` |
| realistic | `soft` | `soft` | `line`, nhánh mảnh hơn |
| casual | `flat`, `cel` | `flat` tròn | `line` ít nhánh |
| pixel | `flat` không khử răng cưa | `cel` | `flat` |

## Lỗi hay gặp

| Thấy | Vì sao | Sửa |
|---|---|---|
| như sợi vải, như tóc | nhiều nét mảnh cùng cỡ | bỏ 70% số nét, tăng bề ngang gấp ba, cỡ nét chênh nhau 5 lần |
| như nhựa, thủy tinh | các bậc cùng một sắc | xoay sắc trong `ramp` |
| như củ hành | mảng sáng nằm chính giữa mảng tối | lệch về mép sắc, chỉ phủ phần bụng |
| lưỡi dao, lông chim | hai đầu thon đều, mép nào cũng sắc | để một mép mất, đuôi xé, thân phình lệch |
| sơn, nhựa màu khi vẽ nước | tông đục đều, mép nhẵn, trắng nhiều | tách hình và vân, để shader làm trong mờ, trắng dưới một phần mười |
| rối mà vẫn phẳng | thiếu mảng lớn và khe tối | 5–9 mảng lớn, 6–9 khe |
| ống neon | quầng nướng vào texture | nét sạch, quầng để shader |
