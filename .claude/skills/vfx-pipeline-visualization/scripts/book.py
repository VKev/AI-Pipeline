"""Trang HTML chung của mọi skill VFX. Mỗi skill ghi phần của mình vào đây, không ra tệp riêng.

  from book import Book
  b = Book(INPUT_DIR)            hoặc Book(đường dẫn tới chính trang đó)
  b.get("parts")                 dữ liệu một bước, None nếu chưa làm. bbox, motion, parts được trả kèm ảnh
  b.need("motion")               như get, nhưng dừng với câu nói rõ phải chạy skill nào
  b.put("parts", data)           thay dữ liệu một bước
  b.save()                       ghi lại trang; người xem chỉ cần tải lại trong trình duyệt

Trang nằm ở INPUT_DIR/.output/vfx-pipeline-visualization.html. Dữ liệu từng bước nằm trong thẻ
<script type="application/json" id="step-…">, ảnh ref chỉ lưu một lần ở step-images. Lệnh đã chạy, kết quả in ra và ảnh
script đã ghi nằm ở book-log, lấy từ INPUT_DIR/.output/nhat-ky (xem journal.py).
Tệp này chỉ dùng thư viện chuẩn của Python, trừ khi trang có bản dựng 3D (cần Pillow để đọc cỡ texture).
"""
import base64, hashlib, io, json, math, os, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journal

HERE = Path(__file__).resolve().parent.parent
NAME = "vfx-pipeline-visualization.html"
MARK, OLD = "<!-- vfx-pipeline-visualization:2 -->", "<!-- vfx-pipeline-visualization:1 -->"
SKILL = {"bbox": "vfx-bbox", "parts": "vfx-parts", "post": "vfx-parts", "motion": "vfx-motion", "d3": "vfx-3d", "texture": "vfx-texture",
         "animation": "vfx-animation", "creator": "vfx-creator", "story": "vfx-pipeline-visualization"}
KEYS = ("images", *SKILL)
# mỗi bước đọc những bước nào: để biết bước nào đã cũ khi bước trước nó đổi
READS = {"parts": ("bbox",), "motion": ("bbox", "parts"), "d3": ("parts", "motion"), "post": ("bbox", "parts"), "texture": ("parts", "d3", "post"),
         "animation": ("parts", "d3", "post", "texture"), "creator": ("parts", "motion", "d3", "post", "texture", "animation"), "story": ("creator",)}
# bước có cổng dựng lại (gate.py). Bước đọc nó chỉ ghi được khi cổng đã qua với đúng bản đang có
GATED = ("bbox", "parts", "motion", "d3", "texture", "animation")
LEGACY = {"bbox": "<!-- vfx-bbox:1 -->", "motion": "<!-- vfx-motion:1 -->", "parts": "<!-- vfx-parts:1 -->", "creator": "<!-- vfx-creator:1 -->"}
SOURCE = re.compile(r'<script type="application/json" id="source">(.*?)</script>', re.S)
RUNTIME = re.compile(r"<script>(/\* VFX runtime.*?)</script>", re.S)
# Runtime của vfx-creator giữ kín phần bên trong. Trang này cần đọc vị trí từng tấm để vẽ lưới, và đổi dải màu để tách pass.
ANCHOR = "return { gl, resize, draw,"
OPEN = ("return { inside: { ramps, instances, inUse, where, state, groupAt, BG, FLOATS, held: typeof held === 'undefined' ? {} : held, "
        "solids: Object.fromEntries(Object.entries(pack.meshes).map(([i, s]) => [i, build(parseObj(s))])) }, gl, resize, draw,")


def stop(text):
    sys.exit("Dừng: " + text)


def pack(data):
    """JSON nhúng được vào thẻ script: không còn dấu < nào nên không thể đóng thẻ sớm."""
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")


def blocks_of(text, prefix="step-"):
    out = {}
    for m in re.finditer(r'<script type="application/json" id="' + prefix + r'([a-z0-9]+)">', text):
        out[m[1]] = text[m.end():text.index("</script>", m.end())]
    return out


def place(target):
    """INPUT_DIR hoặc đường dẫn trang → (INPUT_DIR, trang)."""
    p = Path(target).resolve()
    if p.suffix.lower() == ".html":
        if p.parent.name != ".output":
            stop(f"{p} không nằm trong thư mục .output. Đưa thư mục chứa ảnh ref, trang chung sẽ ở INPUT_DIR/.output/{NAME}")
        return p.parent.parent, p.parent / NAME
    if not p.is_dir():
        stop(f"không có thư mục {p}")
    return p, p / ".output" / NAME


class Book:
    def __init__(self, target):
        self.folder, self.path = place(target)
        self.raw, self.meta, self.cache, self.touched, self.old, self.log = {}, {"made": {}}, {}, set(), False, {}
        self._load()

    def _load(self):
        if not self.path.exists():
            return
        text = self.path.read_text(encoding="utf-8")
        if MARK in text[:200]:
            self.raw = blocks_of(text)
            own = blocks_of(text, "book-")
            self.meta, self.log = json.loads(own["meta"]), json.loads(own.get("log", "{}"))
        elif OLD in text[:200]:
            self.old = True                                        # trang bản cũ: giữ lại bên cạnh, xem save()
        else:
            stop(f"{self.path} không phải trang do bộ skill này tạo, đổi tên nó rồi chạy lại")

    def has(self, k):
        return k in self.raw

    def get(self, k):
        if k not in self.raw:
            return None
        if k not in self.cache:
            self.cache[k] = json.loads(self.raw[k])
        d = self.cache[k]
        return {**d, "images": self.get("images")} if k in ("bbox", "motion", "parts") else d

    def space(self):
        """Mô phỏng 3D: camera, điểm gắn, vector lực, đường bay theo mét và giây. Bước 3D giữ nó; trang cũ thì nằm ở bước motion."""
        return (self.get("d3") or {}).get("space") or (self.get("motion") or {}).get("space")

    def need(self, *keys):
        """Dữ liệu các bước trước. Thiếu hoặc lệch nhau thì dừng, nói rõ phải chạy skill nào."""
        for k in keys:
            if k not in self.raw:
                loose = [f.name for f in self.path.parent.glob("vfx-*.html") if f.name != NAME] if self.path.parent.exists() else []
                hint = f" Có báo cáo rời của bản skill cũ ({', '.join(loose)}): gom vào bằng python {HERE / 'scripts' / 'pipeline.py'} import \"{self.folder}\"" if loose and k in LEGACY else ""
                stop(f"trang chưa có bước {k}, chạy skill {SKILL.get(k, k)} trước.{hint}")
        late = self.stale()
        for k in keys:
            if late.get(k, {}).get("hard"):
                stop(f"bước {k} không còn khớp: {late[k]['text']}")
        got = [self.get(k) for k in keys]
        return got[0] if len(got) == 1 else got

    def put(self, k, data, old=False):
        if k not in KEYS or k == "images":
            raise ValueError(f"không có bước {k}")
        old or self.passed(k)          # old: gom báo cáo rời của bản cũ, chưa có cổng nào để hỏi
        if k in ("bbox", "motion", "parts"):
            data = dict(data)
            pics = data.pop("images", None)
            if k == "bbox" and pics is not None:
                self.raw["images"], self.cache["images"] = pack(pics), pics
                self.touched.add("images")
        self.raw[k], self.cache[k] = pack(data), data
        self.touched.add(k)
        self.meta.setdefault("made", {})[k] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "rev": self.rev(k), "from": {q: self.rev(q) for q in READS.get(k, ()) if q in self.raw}}
        self.meta["last"] = k

    def passed(self, k):
        """Dừng nếu một bước mà k đọc chưa qua cổng: phân tích sai từ bước trước thì làm bước sau chỉ tốn công"""
        for q in READS.get(k, ()):
            if q not in GATED or q not in self.raw:
                continue
            g = self.meta.get("gates", {}).get(q) or {}
            why = "chưa đo cổng" if "ok" not in g else "đã sửa sau lần đo cổng" if g.get("rev") != self.rev(q) else "" if g["ok"] else f"cổng còn {sum(not z.get('why') for z in g['bad'])} lỗi"
            if why:
                stop(f"bước {SKILL[q]} {why}, nên chưa ghi được bước {SKILL.get(k, k)}. Chạy: python scripts/gate.py {q} INPUT_DIR --save (trong vfx-pipeline-visualization), sửa ở bước {SKILL[q]} rồi đo lại.")

    def drop(self, k):
        for q in (self.raw, self.cache, self.meta.get("made", {})):
            q.pop(k, None)
        self.touched.add(k)

    def rev(self, k):
        return hashlib.sha1(self.raw[k].encode("utf-8")).hexdigest()[:12]

    def stale(self):
        """Bước nào không còn khớp với bước trước nó. hard: khác bộ hộp, trang phải khóa; mềm: chỉ báo là cũ hơn."""
        out, b = {}, self.get("bbox")
        ids = {t["id"]: [q and q[:4] for q in t["boxes"]] for t in b["tracks"]} if b else {}
        for k in ("parts", "motion"):
            d = self.get(k)
            if not d:
                continue
            why = ""
            if not b:
                why = "chưa có bước bbox"
            elif d["files"] != b["files"]:
                why = "làm từ bộ ảnh khác"
            else:
                mine = {t["id"]: [q and q[:4] for q in t["boxes"]] for t in d["tracks"]}
                diff = [i for i in {**ids, **mine} if ids.get(i) != mine.get(i)]
                why = f"hộp đã đổi ở {', '.join(diff[:6])}{'…' if len(diff) > 6 else ''}" if diff else ""
            if why:
                out[k] = {"hard": True, "text": f"{why}, chạy lại skill {SKILL[k]}"}
        lost = "parts" not in self.raw or "parts" in out
        parts = {q["id"] for q in (self.get("parts") or {}).get("parts", [])}
        for k in ("d3", "texture", "animation"):
            d = self.get(k)
            if not d:
                continue
            mine = {q["id"] for q in d["parts"]}
            if lost or not mine & parts:
                out[k] = {"hard": True, "text": f"danh sách part đã đổi, chạy lại skill {'vfx-parts rồi ' if lost else ''}{SKILL[k]}"}
            elif mine != parts:
                new, gone = sorted(parts - mine), sorted(mine - parts)
                out[k] = {"hard": False, "text": "; ".join([*([f"chưa xét {', '.join(new)}"] if new else []), *([f"nhắc part đã bỏ: {', '.join(gone)}"] if gone else [])])}
        for k, m in self.meta.get("made", {}).items():
            newer = [q for q, r in m.get("from", {}).items() if q in self.raw and self.rev(q) != r]
            if newer and k in self.raw and k not in out and k != "story":
                out[k] = {"hard": False, "text": f"làm trước lần sửa gần nhất của {', '.join(SKILL[q] for q in newer)}"}
        d, s = self.get("post"), self.space() or {}
        if d and "post" not in out and s.get("clock") and d.get("clock") != s["clock"] and any(q.get("when") for q in d["effects"]):
            out["post"] = {"hard": False, "text": "còn tính theo số thứ tự ảnh hoặc giờ cũ, chạy screen.py settle của vfx-parts để treo vào giây và điểm gắn của bước 3D"}
        return out

    def save(self):
        """Ghi trang. Skill khác vừa ghi bước khác trong lúc này thì phần đó được giữ."""
        self.path.parent.mkdir(exist_ok=True)
        with journal.hold(self.path):
            self._write()
        journal.PAGES.add(self.path)
        self.touched.clear()
        late = self.stale()
        done = [k for k in SKILL if k in self.raw and k != "story"]
        print(f"{self.path} | {self.path.stat().st_size / 1e6:.1f} MB | đã có: {', '.join(done)}")
        for k, v in late.items():
            print(f"  {'KHÓA' if v['hard'] else 'cũ hơn'} {k}: {v['text']}")
        print("Tải lại trang trong trình duyệt để xem phần vừa cập nhật.")
        return self.path

    def _write(self):
        if self.path.exists() and not self.old:
            now = Book(self.path)
            for k in (*KEYS,):
                if k not in self.touched and now.raw.get(k) != self.raw.get(k):
                    if k in now.raw:
                        self.raw[k] = now.raw[k]
                        if k in now.meta["made"]:
                            self.meta["made"][k] = now.meta["made"][k]
                    else:
                        self.raw.pop(k, None)
                        self.meta["made"].pop(k, None)
                    self.cache.pop(k, None)
        if self.old:
            keep = self.path.with_name(self.path.stem + ".v1.html")
            if not keep.exists():
                os.replace(self.path, keep)
                print(f"Trang bản cũ được giữ ở {keep}")
            self.old = False
        page = compose(self)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(page, encoding="utf-8", newline="\n")
        os.replace(tmp, self.path)


def layers_of(part, layers):
    """PT07 gồm lớp PT07 và mọi lớp tách thêm khi dựng: PT07b, PT07c."""
    return [q for q in layers if q["id"] == part or re.fullmatch(re.escape(part) + r"[a-z]\w*", q["id"])]


def size(src):
    from PIL import Image
    return list(Image.open(io.BytesIO(base64.b64decode(src.split(",", 1)[1]))).size)


def tidy(code):
    """Xuống dòng và thụt lề cho mã viết gọn, để đọc được. Không đổi một ký tự nào của câu lệnh."""
    out, line, deep, par = [], "", 0, 0

    def flush():
        nonlocal line
        if line.strip():
            out.append("  " * deep + line.strip())
        line = ""
    for raw in code.split("\n"):
        s = raw.strip()
        if s.startswith(("//", "#")) or not s:
            flush()
            out.append("  " * deep + s if s.startswith("//") else s)
            continue
        cut = s.find("//")
        note, s = (s[cut:], s[:cut]) if cut >= 0 else ("", s)
        for i, ch in enumerate(s):
            if ch == "}":
                flush()
                deep = max(0, deep - 1)
                line = "}"
                if not s[i + 1:].lstrip().startswith("else"):
                    flush()
                continue
            line += ch
            par += {"(": 1, ")": -1}.get(ch, 0)
            if ch == "{":
                flush()
                deep += 1
            elif ch == ";" and not par:
                flush()
        if note:
            if line.strip() or not out:
                flush()
            out[-1:] = [(out[-1] if out else "") + "  " + note]
        elif line and not line.endswith(" "):
            line += " "
    flush()
    return "\n".join(out)


def shader_code(run, families):
    """Mã GLSL đang chạy của từng họ, cắt thẳng từ runtime mà vfx-creator đã ghi vào trang: đoạn riêng của họ, kèm các hàm nó gọi tới."""
    block = lambda name: (re.search(r"^const " + name + r" = (?:fam => )?`(.*?)`;", run, re.S | re.M) or [None, ""])[1]
    shared, whole = block("TONE") + "\n" + block("COMMON"), block("FS")
    if "void main(){" not in whole:
        stop("không tìm thấy shader FS trong runtime của vfx-creator, sửa shader_code trong book.py cho khớp")
    head, main = whole.split("void main(){", 1)
    text, calls = shared + "\n" + head, {}
    for m in re.finditer(r"^((?://[^\n]*\n)*)(?:vec[234]|float|void)\s+(\w+)\([^)]*\)\s*\{", text, re.M):
        depth, i = 1, m.end()
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        calls[m[2]] = text[m.start():i].strip()
    out = {}
    for fam in families:
        m = re.search(r"#(?:el)?if defined\(FAMILY_" + fam + r"\)\n(.*?)(?=\n#elif defined|\n#endif)", main, re.S)
        if not m:
            stop(f"runtime không có đoạn shader của họ {fam}")
        need, todo = [], [m[1]]
        while todo:
            now = todo.pop()
            for n in calls:
                if n not in need and re.search(r"\b" + n + r"\(", now):
                    need.append(n)
                    todo.append(calls[n])
        body = re.sub(r"^  ", "", m[1].strip("\n"), flags=re.M)
        out[fam] = {"text": "\n".join([f"// trong main(), họ {fam}", tidy(body), "", "// các hàm được gọi ở trên", *(tidy(calls[n]) for n in calls if n in need)]).strip()}
    return out


def motion_kit():
    """Bảng motion nằm trong skill vfx-creator, cài cạnh skill này. Không có thì trang bỏ phần đó."""
    f = HERE.parent / "vfx-creator" / "assets" / "motion" / "motions.json"
    return {k: {n: v.get(n, "") for n in ("name", "numbers", "effect")} for k, v in json.loads(f.read_text(encoding="utf-8")).items()} if f.exists() else {}


def respace(space, stand, parts):
    """Phần 3D của báo cáo motion, gọn lại để nhúng: mỗi hạt biết nó thuộc part nào.
    stand = {"HIT": [x, y, z]}: bản dựng đặt điểm gắn ở chỗ khác báo cáo motion thì dời hạt và lực theo.
    Dời theo tia nhìn và phóng theo độ sâu, nên ở góc ảnh ref mọi thứ vẫn nằm đúng chỗ cũ."""
    if not space or not space.get("items"):
        return None
    sub = lambda a, b: [x - y for x, y in zip(a, b)]
    add = lambda a, b: [x + y for x, y in zip(a, b)]
    mul = lambda a, k: [x * k for x in a]
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    norm = lambda a: mul(a, 1 / (math.sqrt(dot(a, a)) or 1))
    cam, old = space["camera"], space["anchors"]
    unknown = set(stand or {}) - set(old)
    if unknown:
        print(f"Bỏ qua story.stand: motion không có điểm gắn {', '.join(sorted(unknown))}. Có: {', '.join(old)}")
    new = {k: list((stand or {}).get(k, v)) for k, v in old.items()}
    depth = lambda q: dot(sub(q, cam["pos"]), cam["f"])
    grow = {k: depth(new[k]) / depth(old[k]) for k in old}
    comp = {c["id"]: c for c in space["components"]}

    def turn(a, b):
        """phép xoay đưa hướng a về hướng b"""
        a, b = norm(a), norm(b)
        k = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
        c = dot(a, b)
        cross = lambda v: [k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]]
        return lambda v: add(add(mul(v, c), cross(v)), mul(k, dot(k, v) / (1 + c) if c > -0.999 else 0))

    def mover(c, law):
        a, far = c["anchor"], c.get("toward")
        A, B = old[a], new[a]
        if law == "along" and far:                                  # chạy dọc hai điểm gắn: kéo theo cả hai đầu
            u, U = sub(old[far], A), sub(new[far], B)
            L, r = dot(u, u), turn(u, U)
            def go(q):
                d = sub(q, A)
                s = dot(d, u) / L
                k = grow[a] + (grow[far] - grow[a]) * max(0, min(1, s))
                return add(add(B, mul(U, s)), mul(r(sub(d, mul(u, s))), k)), k
            return go, r
        r = turn(sub(old[far], A), sub(new[far], B)) if far else (lambda v: v)
        return (lambda q: (add(B, mul(sub(q, A), grow[a])), grow[a])), r

    owner, like = {}, {}
    for q in (parts or {}).get("parts", []):
        for i, _ in q["members"]:
            owner.setdefault(i, q["id"])
    for c in space["components"]:
        for e in c.get("emitters") or []:
            near = [owner[i] for i in e.get("like") or [] if i in owner]
            near = [i for i in near if any(q["id"] == i and q["group"] == c["id"] for q in parts["parts"])] if parts else near
            like[c["id"], e["id"]] = max(near, key=near.count) if near else ""
    items = []
    for a in space["items"]:
        c = comp[a["comp"]]
        go, r = mover(c, a["law"])
        path = []
        for t, x, y, z, size, alpha in a["path"]:
            q, k = go([x, y, z])
            path.append([round(t, 4), round(q[0], 3), round(max(0, q[1]) if y >= 0 else q[1], 3), round(q[2], 3), round(size * k, 4), round(alpha, 2)])
        em = str(a.get("emitter") or a["id"].rsplit(".", 1)[0])
        items.append({"c": a["comp"], "k": a["shape"], "p": owner.get(a.get("src")) or like.get((a["comp"], em), ""), "e": em, "q": path,
                      **({"s": a["src"]} if a.get("src") else {}), **({"n": [round(x, 3) for x in r(a["n"])]} if a.get("n") else {}), **({"l": [[round(x, 3) for x in go(q)[0]] for q in a["line"]]} if a.get("line") else {})})
    first = next((c for c in space["components"] if c.get("toward")), None)
    main = mover(first, "")[1] if first else (lambda v: v)
    vectors = []
    for v in space.get("vectors") or []:
        d, at = v.get("dir"), v["at"]
        if v["anchor"] in new:
            at = add(at, sub(new[v["anchor"]], old[v["anchor"]]))
        span = v.get("span")
        if v.get("to") in new:
            d = sub(new[v["to"]], at)
            span = math.sqrt(dot(d, d))
            d = norm(d)
        elif d and abs(d[1]) < 0.95:
            d = main(d)
        vectors.append({**{k: v.get(k) for k in ("id", "name", "kind", "time", "strength", "use", "word", "why", "main", "of", "on", "n", "field", "about", "loops", "way")}, "peaks": v.get("peaks") or [], "at": at, "dir": d, "span": span})
    solids = []
    for q in space.get("solids") or []:                          # vật cứng dời theo điểm gắn, giữ nguyên cỡ thật
        far = sub(new[q["anchor"]], old[q["anchor"]]) if q.get("anchor") in new else [0, 0, 0]
        solids.append({**{k: q.get(k) for k in ("id", "name", "shape", "matter", "hold", "gives", "why", "jolt", "bad", "say")}, **{k: q[k] for k in ("material", "finish") if q.get(k)}, **({"shot": q["shot"]} if q.get("shot") else {}), "shift": far,
                       "look": {k: add(v, far) if k in ("a", "b", "c", "p") else v for k, v in q["look"].items()}})
    shift = {q["id"]: q.pop("shift") for q in solids}
    drift = lambda k: sub(new[k], old[k]) if k in new else [0, 0, 0]
    lamps = [{**q, "at": add(q["at"], drift(q.get("anchor"))), **({"to": add(q["to"], drift(q.get("end")))} if q.get("to") else {})} for q in space.get("lights") or []]
    contacts = [{**m, "at": add(m["at"], shift.get(m["solid"], [0, 0, 0]))} for m in space.get("contacts") or []]
    return {"camera": cam, "anchors": new, "clock": space.get("clock"), "fps": space.get("fps"), "items": items, "vectors": vectors, "solids": solids, "lights": lamps, "contacts": contacts,
            "components": [{**{k: c.get(k) for k in ("id", "name", "mode", "why", "anchor", "toward")}, **({"shot": c["shot"]} if c.get("shot") else {}), "at": new[c["anchor"]]} for c in space["components"]],
            "forces": [{k: f.get(k) for k in ("id", "name", "kind", "at", "time")} for f in space.get("forces") or []]}


def package(book):
    """Phần dữ liệu suy ra, không trùng với các khối step-…: lời giải thích, mã shader, motion đã dời theo bản dựng."""
    late = book.stale()
    use = lambda k: book.get(k) if not late.get(k, {}).get("hard") else None
    b, m, p, c, story = use("bbox"), use("motion"), use("parts"), book.get("creator"), book.get("story") or {}
    title = story.get("title") or (c or {}).get("spec", {}).get("title") or (p or b or {}).get("title") or book.folder.name
    data = {"title": title, "story": story, "stale": late, "space": None, "motions": {}, "code": {}, "dims": {}, "folder": book.folder.name,
            **{k: json.loads((HERE / "assets" / f"{k}.json").read_text(encoding="utf-8")) for k in ("steps", "flow", "fields")},
            "reads": READS, "skills": SKILL, "gated": [*GATED, "creator"], "sizes": {k: len(v) for k, v in book.raw.items()}}
    im = book.get("images") or []
    shots = (c or {}).get("refs") or []
    data["frame"] = [im[0]["w"], im[0]["h"]] if im else size(shots[0]) if shots else [1344, 756]
    data["words"] = {k: json.loads((HERE.parent / f).read_text(encoding="utf-8")) for k, f in WORDS.items()}
    room = (use("d3") or {}).get("space") or (m or {}).get("space")
    if room:
        data["space"] = respace(room, story.get("stand"), p)
    runtime = "window.VFX=null;"
    if c:
        run = c.get("runtime", "")
        if run.count(ANCHOR) != 1:
            stop("runtime của vfx-creator đã đổi, sửa ANCHOR và OPEN trong book.py cho khớp dòng return cuối hàm create")
        runtime = run.replace(ANCHOR, OPEN)
        data["dims"] = {k: size(v) for k, v in c["textures"].items()}
        data["code"] = shader_code(run, sorted({q["family"] for q in c["spec"]["layers"]}))
        used = {i for q in c["spec"]["layers"] for i in q.get("motion") or []}
        data["motions"] = {k: v for k, v in motion_kit().items() if k in used}
    return data, runtime


# từ vựng dùng chung giữa script và trang: dạng khối, kiểu texture, kỹ thuật animation
WORDS = {"d3": "vfx-3d/assets/forms.json", "texture": "vfx-texture/assets/styles.json", "animation": "vfx-animation/assets/techniques.json", "post": "vfx-parts/assets/effects.json"}
VIEWS = {"bbox": "vfx-bbox/assets/viewer.html", "motion": "vfx-motion/assets/viewer.html", "parts": "vfx-parts/assets/viewer.html", "creator": "vfx-creator/assets/web/viewer.html"}


def screen_kit():
    """Shader hậu kỳ dùng chung, cắt thẳng từ runtime của vfx-creator: trang chạy mẫu bằng đúng mã mà effect sẽ dùng."""
    run = (HERE.parent / "vfx-creator" / "assets" / "web" / "runtime.js").read_text(encoding="utf-8")
    m = re.search(r"/\* ==HAUKY==.*?/\* ==/HAUKY== \*/", run, re.S)
    if not m:
        stop("runtime của vfx-creator không còn khối HAUKY, sửa screen_kit trong book.py cho khớp")
    return m[0]


def compose(book):
    data, runtime = package(book)
    asset = lambda n: (HERE / "assets" / n).read_text(encoding="utf-8")
    views = {k: (HERE.parent / f).read_text(encoding="utf-8") for k, f in VIEWS.items() if k in book.raw and (HERE.parent / f).exists()}
    tag = lambda i, t: f'<script type="application/json" id="{i}">{t}</script>'
    fill = {"@@TITLE@@": re.sub(r"[<>&]", "", data["title"]), "@@RUNTIME@@": runtime, "@@MOTION@@": asset("motion3d.js"), "@@ANALYSIS@@": "\n".join([asset("analysis.js"), screen_kit(), asset("post.js")]),
            "@@FLOW@@": asset("flow.js"), "@@FLOWCSS@@": asset("flow.css"),
            "@@BLOCKS@@": "\n".join([tag("book-meta", pack(book.meta)), tag("book-log", pack(journal.gather(book.folder, book.log))), *(tag("step-" + k, book.raw[k]) for k in KEYS if k in book.raw), tag("views", pack(views)), tag("source", pack(data))])}
    return re.sub("|".join(fill), lambda q: fill[q[0]], asset("viewer.html"))


def desk(doc, key, draft, audit, extra=None, back=None):
    """Dòng lệnh chung của ba skill phân tích (vfx-3d, vfx-texture, vfx-animation): init, plan, check, render.

    draft(book) → plan nháp. audit(book, plan, base) → (lỗi, nghi ngờ, dữ liệu để nhúng). extra: {tên lệnh: (tham số, hàm)}.
    back(dữ liệu đã nhúng) → plan để sửa tiếp, khi hai thứ khác nhau."""
    import argparse
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("init", "plan", "check", "render"):
        q = sub.add_parser(n)
        q.add_argument("folder")
        q.add_argument("file", type=Path)
        if n == "init":
            q.add_argument("--fresh", action="store_true", help="bỏ bản phân tích đang có trong trang, nháp lại từ đầu")
    for n, (args, _) in (extra or {}).items():
        q = sub.add_parser(n)
        for x, o in args:
            q.add_argument(x, **o)
    a = ap.parse_args()
    if a.cmd in (extra or {}):
        return extra[a.cmd][1](a)
    b = Book(a.folder)
    if a.cmd in ("init", "plan"):
        if a.file.exists():
            stop(f"{a.file} đã có, không ghi đè. Sửa tiếp tệp đó hoặc chọn tên khác")
        if a.cmd == "plan":
            plan = b.need(key)
            plan = back(plan) if back else plan
            plan = {**plan, "parts": [{k: v for k, v in q.items() if k != "draft" or not str(v).startswith("data:")} for q in plan["parts"]]}
            for q in plan["parts"]:                                                   # ảnh nhúng của băng hình không chép ra tệp: lúc ghi lại, trang tự lấy bản đang có
                if (q.get("evolve") or {}).get("strips"):
                    q["evolve"] = {**q["evolve"], "strips": [{k: v for k, v in s.items() if k not in ("img", "roll")} for s in q["evolve"]["strips"]]}
        else:
            plan = draft(b)
            old = {q["id"]: q for q in (b.get(key) or {}).get("parts", [])} if not a.fresh else {}
            kept = [q["id"] for q in plan["parts"] if q["id"] in old]
            plan["parts"] = [{k: v for k, v in old[q["id"]].items() if k not in ("draft", "play")} if q["id"] in old else q for q in plan["parts"]]
            if kept:
                print(f"Giữ lại {len(kept)} part đã phân tích trong trang. Muốn nháp lại hết thì thêm --fresh.")
        a.file.parent.mkdir(parents=True, exist_ok=True)
        a.file.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        return print(a.file)
    plan = json.loads(a.file.read_text(encoding="utf-8-sig"))
    ids = [q["id"] for q in b.need("parts")["parts"]]
    mine = [q.get("id") for q in plan.get("parts") or []]
    bad = [f"{i}: khai hai lần" for i in sorted({i for i in mine if mine.count(i) > 1}, key=str)]
    bad += [f"{i}: không có part này trong bước Part" for i in mine if i not in ids]
    bad += [f"{i}: chưa phân tích" for i in ids if i not in mine]
    if not bad:
        more, doubt, data = audit(b, plan, a.file.resolve().parent)
        bad += more
    if bad:
        stop("\n  ".join([f"{a.file.name} chưa dùng được", *bad]) + (f"\nCHƯA GHI GÌ. Trang vẫn giữ bản {key} cũ, và cổng của bước này vẫn đo bản cũ đó: QUA lúc này không nói gì về {a.file.name}" if a.cmd == "render" and b.get(key) else ""))
    for x in doubt:
        print("XEM LẠI", x)
    print(f"{len(ids)} part, {len(doubt)} chỗ nên xem lại")
    if a.cmd == "render":
        b.put(key, data)
        b.save()
