# Cho người sửa bộ skill

**Loại:** Cách làm.

Đọc khi thêm một bước vào quy trình, sửa khung trang, sửa cách các skill ghi trang, khi runtime của `vfx-creator` đổi cấu trúc, và khi thêm một điều vừa học được vào skill.

Mục: [Khung trang và mã chung](#khung-trang-và-mã-chung) · [Điều mới thuộc loại nào](#điều-mới-thuộc-loại-nào) · [Khi người dùng góp ý về một effect](#khi-người-dùng-góp-ý-về-một-effect) · [Thiếu kỹ thuật thì đi tìm](#thiếu-kỹ-thuật-thì-đi-tìm) · [Sửa xong thì chép đủ nơi](#sửa-xong-thì-chép-đủ-nơi)

## Khung trang và mã chung

- Mọi skill ghi trang qua `scripts/book.py` (`Book(INPUT_DIR)`, `get`, `need`, `put`, `save`). Mỗi bước một thẻ dữ liệu, ảnh ref lưu một lần. Hai skill ghi hai bước khác nhau cùng lúc thì cả hai được giữ. Vì vậy chín thư mục skill phải nằm cạnh nhau.
- Thêm một bước: thêm khóa vào `SKILL`, `READS` trong `book.py`, `ORDER` trong `pipeline.py`, một mục trong `assets/steps.json`, một khung vẽ trong `assets/viewer.html`; bước không tính theo từng part thì để khung vẽ ở tệp riêng như `assets/post.js`. Có từ vựng thì thêm vào `WORDS`. Sửa bảng thứ tự trong `SKILL.md` của skill này và dòng "Bước kế" của skill đứng trước.
- Runtime của vfx-creator đổi cấu trúc thì script dừng và chỉ ra chỗ không khớp (`ANCHOR` trong `book.py`), không ra trang hỏng. Mã GLSL trên trang cắt từ chính runtime đó, không chép tay; khối hậu kỳ nằm giữa hai dấu `==HAUKY==` để bước Màn hình cắt ra chạy mẫu.
- Màu trên trang chỉ mang nghĩa pha (lóe, thân, tàn dư). Đổi ba màu này thì kiểm lại khả năng phân biệt cho người mù màu.
- `build INPUT_DIR` vẽ lại trang bằng khung mới nhất và giữ nguyên dữ liệu: dùng khi khung trang (`assets/viewer.html`) vừa được sửa. Sửa khung xong thì `build` rồi `check` ngay: `viewer.html`, `analysis.js`, `post.js`, `motion3d.js` và runtime nằm chung một phạm vi, trùng một tên biến là cả trang trắng.

## Điều mới thuộc loại nào

Hỏi lần lượt, dừng ở câu đầu tiên trả lời "có":

| # | Hỏi | Loại | Ghi ở |
|---|---|---|---|
| 1 | Nó gắn với một chất (bọt, băng, gió), một effect, một thư viện, hoặc là con số chỉnh tay cho đẹp? | **Kinh nghiệm** | `references/experience/<chất>.md` của skill lo bước đó. Chỉ một dòng thì để trong file chung và ghi *(KN: nguồn)* |
| 2 | Nó là việc phải làm, một kỹ thuật, một lệnh, một định dạng, làm được cho nhiều chất? | **Cách làm** | file của việc đó trong `references/`, kèm "dùng khi" |
| 3 | Nó đúng với mọi VFX, dù chất gì, phong cách gì? | **Kiến thức** | file nguyên tắc của bước đó |

- **Một điều có cả hai phần thì tách đôi.** Kéo thẳng ref để đọc texture là cách làm chung. Bọt có sợi rộng 1,5 điểm ảnh gốc là kinh nghiệm của một nhát chém nước. Theo dõi từng mảng rời là cách làm, chỗ nào hay sót bọt là kinh nghiệm.
- **Bài học từ một effect luôn vào Kinh nghiệm trước.** Chỉ chuyển lên Cách làm hoặc Kiến thức khi nó đã đúng ở effect thứ hai khác chất, hoặc giải thích được bằng lý do không dính tới chất (phối cảnh, mắt nhìn, vật lý).
- Tệp kinh nghiệm mở đầu bằng **Loại**, **Nguồn** (effect gì, phong cách gì, ref là ảnh hay video), **Đọc khi**, và chỉ tới phần chung. Cùng một chất thì mọi skill dùng cùng tên tệp.
- File nào trong `references/` cũng có dòng **Loại** (tiếng Anh: **Kind**) ngay dưới tiêu đề. Tìm file còn thiếu, chạy ở thư mục chứa chín skill:

  ```sh
  grep -rLE "^\*\*(Loại|Kind):\*\*" vfx-*/references --include=*.md
  ```

- Mỗi điều chỉ nằm ở **một** skill, chỗ khác thì dẫn tới. Không bỏ kiến thức cũ khi sắp xếp lại: chuyển nguyên văn, sao lưu trước, rồi đối chiếu.

## Khi người dùng góp ý về một effect

1. Chạy `trace`, tìm bước **đầu tiên** sai, sửa effect từ bước đó.
2. Sửa cả skill của bước đó, để lần sau không sai lại. Skill đã nói đúng mà vẫn làm sai thì viết lại cho rõ, đưa lên chỗ dễ thấy, hoặc thêm phép kiểm vào script.
3. Ghi lời chê vào bảng "Lỗi đã gặp" theo ba cột: thấy gì, vì sao, sửa thế nào.
4. **Tìm luật nào trong skill đã dẫn tới lỗi đó.** Lỗi hay đến từ một câu dạy sai chứ không chỉ từ chỗ thiếu: skill từng khuyên thêm ụ sáng cho vũng đỡ dẹt, và chính nó sinh ra tấm dựng đứng. `grep` từ khóa của lỗi trong cả chín skill, sửa câu sai, đừng chỉ thêm câu đúng bên cạnh.
5. Mã tự viết trong lúc làm mà effect sau dùng lại được thì đưa thành script có `--help`, thử trên dữ liệu thật, thêm một dòng vào `toolbox.md`. Kết quả của script phải kèm **nhìn vào đâu, thấy gì là đạt, không đạt thì sửa ở đâu**: người dùng nó có thể không biết vì sao nó ra đời.

## Thiếu kỹ thuật thì đi tìm

Dựng mãi vẫn khác ref vì chưa có kỹ thuật thì tra mạng, rồi đưa vào skill thành thứ dùng được: **khi nào dùng, khi nào không**, và một script chạy được. Đừng chỉ tóm tắt bài đọc. Đọc giấy phép trước khi mượn mã: [licenses.md](../../vfx-creator/references/licenses.md) của `vfx-creator`.

## Sửa xong thì chép đủ nơi

Bộ skill có tới ba bản phải giống nhau: `.claude/skills` và `.agents/skills` trong project, và `~/.codex/skills` của người dùng. Sửa ở một bản rồi chạy lệnh này từ chính bản đó:

```sh
python scripts/mirror.py            # chép sang các bản đang có
python scripts/mirror.py --check    # chỉ so; mã thoát 1 khi còn khác
```

Tệp chỉ có ở nơi nhận thì lệnh in tên ra, không xóa. Xem nó là gì rồi mới quyết.
