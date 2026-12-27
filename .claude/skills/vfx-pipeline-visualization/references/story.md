# Viết lời giải thích từng part

**Loại:** Cách làm.

Đọc khi viết hoặc sửa lời giải thích trên trang (`pipeline.py init`, `story`), sau khi `vfx-creator` đã ghi bước của nó.

Mục: [bốn mục của mỗi part](#bốn-mục-của-mỗi-part) · [giữ cho lời đúng](#giữ-cho-lời-đúng) · [tệp story.json](#tệp-storyjson)

## Bốn mục của mỗi part

Trang đã tự hiện số hạt, curve, texture, blend, mã shader: viết lại các số đó là thừa. Mỗi part cần bốn mục, mỗi mục một tới ba câu:

| Mục | Trả lời |
|---|---|
| `mesh` | vì sao khối, mesh hay tấm quay về camera, đặt chân ở đâu |
| `texture` | hình đến từ đâu, vì sao cần từng đó ô, ô nào để trống và vì sao |
| `shader` | màu đi thế nào theo độ xám và theo tuổi, vì sao alpha hay add |
| `timing` | khung nào mạnh nhất, vào bằng gì, ra bằng gì, nối với lớp nào |

Thêm `anim`, `motion`, `part`, `stack` khi có điều đáng nói: kỹ thuật động đổi so với bản phân tích, ref vẽ sai nên phải bỏ, tắt lớp này thì mất gì.

- Nên: "Khoét từ rìa vào bằng nhiễu to, mép mềm dần, nên tan từ từ chứ không vỡ lốm đốm."
- Không nên: "Dùng curve dp.x từ 1 về 0 với life 3,9." Người xem đã thấy curve đó ngay bên dưới.

## Giữ cho lời đúng

- Mọi con số trong lời phải có trong kết quả của `init` hoặc trong trang. Mốc của curve là phần của đời hạt, nhân với `life` mới ra giây.
- Phân biệt đo được với tự đặt. Ảnh tĩnh không cho biết chiều sâu, giây, blend, đường bay giữa hai ảnh. Chỗ nào bản dựng tự chọn thì nói là bản dựng chọn.
- Viết cho người dựng VFX đọc lần đầu: câu ngắn, từ thường. Thuật ngữ giữ tiếng Anh khi đó là tên trong công cụ (alpha, HDR, UV).

## Tệp story.json

```json
{
  "title": "Quy trình dựng …",
  "lead": "một câu: từ gì tới gì",
  "hero": 2,
  "stand": { "HIT": [0.2, 1.8, -1.6] },
  "adopt": { "PT10": "PT05" },
  "textures": { "hit-spike": "Vẽ mới theo ảnh 3" },
  "steps": { "all": "…", "ref": "…", "bbox": "…", "motion": "…", "part": "…", "mesh": "…", "texture": "…", "anim": "…", "shader": "…", "timing": "…", "stack": "…" },
  "parts": { "PT06": { "mesh": "…", "texture": ["đoạn 1", "đoạn 2"], "shader": "…", "timing": "…", "stack": "…" } },
  "limits": ["giả định hoặc chỗ còn lệch chưa có trong ghi chú của vfx-creator"]
}
```

- `hero`: số thứ tự ảnh ref cho dải đầu trang. Bỏ trống thì lấy ảnh nhiều thành phần nhất.
- `stand`: điểm gắn của bước Motion đứng ở đâu trong bản dựng (mét), khi bản dựng đặt nó xa hoặc gần hơn. Đường bay và vector dời theo. `init` in vị trí hai bên để đối chiếu. Không sửa bước Motion vì chuyện này.
- `adopt`: `{"ID lớp": "PART"}`, giao một lớp cho part khác khi tên không khớp. Part `PT07` tự nhận `PT07`, `PT07b`, `PT07c`, và phần vẽ chung đọc từ bảng `details` của bản dựng, nên hiếm khi cần.
- `textures`: nguồn của từng texture, một câu.
- `steps`: điều riêng của effect này ở bước đó. Cách làm chung đã có trong `assets/steps.json`.
- `focus`, `close`: `[x0,y0,x1,y1]` theo phần của ảnh, khi khung nhìn tự chọn bị lệch.
- Part không có lớp riêng: ghi lý do vào `stack` của part đó.
