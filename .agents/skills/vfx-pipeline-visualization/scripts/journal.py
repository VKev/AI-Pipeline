"""Nhật ký chạy script của cả bộ skill vfx-*. Trang chung đọc nhật ký này để hiện lệnh đã chạy, kết quả in ra, ảnh và tệp đã ghi.

Mỗi script gọi đúng một lần, dòng đầu của cổng vào:

  journal.start(__file__)       INPUT_DIR được tìm trong tham số
  journal.start(__file__, 2)    tham số thứ 2 là INPUT_DIR: dùng cho script chạy trước khi có .output

Từ đó không phải làm gì thêm: lúc script thoát, mô đun này ghi một tệp vào INPUT_DIR/.output/nhat-ky/.
book.py gom cả thư mục đó vào khối book-log của trang mỗi lần trang được ghi. Lệnh nào tự ghi trang thì phần in ra sau
lúc ghi cũng được thêm vào. Chạy lại đúng một lệnh thì bản mới thay bản cũ; khác tham số thì giữ KEEP bản gần nhất.

Script không có INPUT_DIR trong tham số (chỉ có tệp ở thư mục tạm): khi một lệnh khác vừa ghi tệp vào thư mục tạm đó,
mô đun này để lại tệp nhỏ .vfx-input cho biết thư mục tạm thuộc effect nào. Không tìm ra effect thì không ghi gì.

Nhật ký hỏng không bao giờ làm hỏng script: lỗi chỉ in một dòng. Tắt hẳn: đặt biến môi trường VFX_JOURNAL=0.
"""
import atexit, base64, contextlib, io, json, os, re, sys, time
from pathlib import Path

FOLDER, POINT = "nhat-ky", ".vfx-input"
KEEP = 4                      # số bản giữ lại cho một lệnh, mỗi bản một bộ tham số
TEXT = 60_000                 # chữ in ra dài hơn thì bỏ đoạn giữa
PICS, WIDE, TALL = 8, 1400, 2600    # số ảnh mỗi lần chạy, cỡ lớn nhất
ROOM = 12_000_000             # tổng ảnh nhật ký nhúng vào trang, tính bằng ký tự base64
IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
QUIET = {"test"}              # tự kiểm script, không phải kết quả phân tích
LOOK = {"status", "shot", "build"}  # của pipeline.py: xem hoặc vẽ lại chính trang này
KEY = {"vfx-bbox": "bbox", "vfx-parts": "parts", "vfx-motion": "motion", "vfx-3d": "d3", "vfx-texture": "texture",
       "vfx-animation": "animation", "vfx-creator": "creator", "vfx-pipeline-visualization": "story"}
HEAD = '<script type="application/json" id="book-log">'
SCREEN = {"screen", "measure", "clean", "bend"}      # script của vfx-parts thuộc bước Màn hình. bend.py scan tìm vùng méo tàng hình nên thuộc bước Part
NOW, PAGES = {}, set()


class Tee:
    """in ra như thường, đồng thời giữ một bản"""
    def __init__(self, to, keep):
        self.to, self.keep = to, keep

    def write(self, s):
        self.keep.append(s)
        return self.to.write(s)

    def __getattr__(self, k):
        return getattr(self.to, k)


def start(file, folder=None):
    """gọi ở cổng vào của script. folder: vị trí của INPUT_DIR trong sys.argv"""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if NOW or os.environ.get("VFX_JOURNAL") == "0" or not args or {"-h", "--help", "--test"} & set(args) or args[0] in QUIET or Path(file).stem == "pipeline" and args[0] in LOOK:
        return
    NOW.update(file=Path(file).resolve(), args=args, folder=folder, at=time.time(), out=[], err=[], code=0)
    sys.stdout, sys.stderr = Tee(sys.stdout, NOW["out"]), Tee(sys.stderr, NOW["err"])
    leave = sys.exit

    def bye(code=None):
        NOW["code"] = code if isinstance(code, int) else 1 if code else 0
        leave(code)
    sys.exit = bye
    atexit.register(finish)


def paths(args):
    """mọi tham số trông như đường dẫn, kể cả dạng --out=TỆP"""
    for a in args:
        a = a.split("=", 1)[1] if a.startswith("--") and "=" in a else a
        if not a or a.startswith("--") or len(a) > 400 or "\n" in a:
            continue
        with contextlib.suppress(OSError, ValueError):
            p = Path(a)
            if p.exists() or "/" in a or "\\" in a:
                yield p.resolve()


def home(args, folder=None):
    """INPUT_DIR mà lệnh này làm việc, None nếu không biết"""
    if folder and len(sys.argv) > folder and Path(sys.argv[folder]).is_dir():
        return Path(sys.argv[folder]).resolve()
    dirs = [d for p in paths(args) for d in [p if p.is_dir() else p.parent] if d.is_dir()]
    for d in dirs:
        for q in (d, *d.parents)[:3]:
            if (q / ".output").is_dir():
                return q
    for d in dirs:
        for q in (d, *d.parents)[:3]:
            f = q / POINT
            if f.is_file():
                h = Path(f.read_text(encoding="utf-8").strip())
                if (h / ".output").is_dir():
                    return h
    return None


def fresh(folder, since, deep=1):
    """tệp vừa được ghi trong một thư mục, xuống thêm deep tầng"""
    out = []
    with contextlib.suppress(OSError):
        for e in sorted(os.scandir(folder), key=lambda e: e.name):
            if e.is_dir(follow_symlinks=False):
                if deep and not e.name.startswith("."):
                    out += fresh(e.path, since, deep - 1)
            elif e.stat().st_mtime >= since and not e.name.startswith("."):
                out.append(Path(e.path))
    return out


def picture(p):
    """ảnh thu nhỏ vừa đủ đọc, nhúng thẳng được"""
    raw, w, h, kind = p.read_bytes(), 0, 0, p.suffix.lower().lstrip(".").replace("jpg", "jpeg")
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw))
        w, h = im.size
        if len(raw) > 60_000 or w > WIDE or h > TALL:
            im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
            im.thumbnail((WIDE, TALL))
            b = io.BytesIO()
            im.save(b, "WEBP", quality=74, method=4)
            raw, kind = b.getvalue(), "webp"
    except ImportError:
        if len(raw) > 400_000:
            return dict(name=p.name, w=w, h=h)
    return dict(name=p.name, w=w, h=h, src=f"data:image/{kind};base64,{base64.b64encode(raw).decode()}")


def short(text, folder):
    """đường dẫn đầy đủ trên máy không đưa vào trang: INPUT_DIR, bộ skill và thư mục người dùng được gọi bằng tên chung"""
    skills = Path(__file__).resolve().parents[2]
    for p, name in ((folder, "INPUT_DIR"), (skills, "skills"), (Path.home(), "~")):
        for s in {str(p), p.as_posix(), str(p).replace("\\", "\\\\")}:
            text = re.sub(re.escape(s), lambda _: name, text, flags=re.I)
    return re.sub(r"~((?:[\\/]+[^\\/\s\"']+)+)", lambda m: "…/" + "/".join(re.split(r"[\\/]+", m[1])[-2:]).lstrip("/"), text)


def clip(text):
    if len(text) <= TEXT:
        return text
    a, b = text[:TEXT // 2], text[-TEXT // 2:]
    return f"{a}\n\n… lược {text.count(chr(10)) - a.count(chr(10)) - b.count(chr(10))} dòng ở giữa …\n\n{b}"


def name_of(file, args):
    """khóa của một lệnh: bước.script.lệnh con. gate.py thuộc về bước mà nó đo"""
    step, sub = KEY.get(file.parents[1].name, "story"), ""
    if re.fullmatch(r"[a-z][a-z0-9_-]{1,15}", args[0]) and not Path(args[0]).is_dir():
        sub = args[0]
    if step == "parts" and file.stem in SCREEN and sub != "scan":
        step = "post"
    if file.stem == "gate":
        step, sub = ("parts", sub) if sub in ("eye", "see") else (args[2], sub) if sub == "why" and len(args) > 2 else (sub, "") if sub in KEY.values() else ("story", sub)
    if file.stem == "render" and "--plan" in args:
        sub = "plan"
    return ".".join(x for x in (step, file.stem, sub) if x)


def finish():
    try:
        record()
    except Exception as e:                        # nhật ký chỉ để xem lại, không được làm hỏng việc chính
        NOW["err_to"] = getattr(sys.stderr, "to", sys.stderr)
        print(f"Nhật ký không ghi được: {type(e).__name__}: {e}", file=NOW["err_to"])


def record():
    folder = home(NOW["args"], NOW["folder"])
    if not folder:
        return
    since, out, err = NOW["at"] - 1, "".join(NOW["out"]), "".join(NOW["err"])
    made, dirs = [], []
    for p in paths(NOW["args"]):
        if p.is_file() and p.stat().st_mtime >= since and p.name != "vfx-pipeline-visualization.html":
            made.append(p)
        elif p.is_dir() and p != folder:
            made += fresh(p, since)
        if p.is_file() and p.suffix.lower() == ".json" and folder not in p.parents:
            dirs.append(p.parent)
    if not any(p.suffix.lower() in IMAGE for p in made):              # nơi ghi ảnh khai trong tệp json, không nằm ở tham số
        made += [p for d in dirs for p in fresh(d, since) if p.suffix.lower() in IMAGE]
    made = list(dict.fromkeys(p for p in made if folder / ".output" not in p.parents))
    pics, rest = [p for p in made if p.suffix.lower() in IMAGE], [p for p in made if p.suffix.lower() not in IMAGE]
    for d in {p.parent for p in made if folder != p.parent and folder not in p.parents}:
        f = d / POINT
        if not f.is_file() or f.read_text(encoding="utf-8").strip() != str(folder):
            f.write_text(str(folder), encoding="utf-8")
    shown = []
    for p in pics[:PICS]:
        try:
            shown.append(picture(p))
        except Exception as e:
            shown.append(dict(name=p.name, w=0, h=0, bad=type(e).__name__))
    said = lambda a: short(a, folder) if len(a) < 400 else a[:200] + "…"
    run = dict(at=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(NOW["at"])), sec=round(time.time() - NOW["at"], 1),
               args=[said(str(Path(a).resolve())) if not a.startswith("--") and Path(a).exists() and ("/" in a or "\\" in a or Path(a).resolve() == folder) else said(a) for a in NOW["args"]],
               code=1 if "Traceback (most recent call last)" in err else NOW["code"], out=clip(short(out, folder)), pics=shown, more=max(0, len(pics) - PICS),
               files=[dict(name=p.name, size=p.stat().st_size) for p in rest[:24]])
    if err.strip():
        run["err"] = clip(short(err, folder))
    key = name_of(NOW["file"], NOW["args"])
    box = folder / ".output" / FOLDER
    box.mkdir(parents=True, exist_ok=True)
    f = box / f"{key}.json"
    old = []
    with contextlib.suppress(OSError, ValueError):
        old = json.loads(f.read_text(encoding="utf-8"))["runs"]
    same = next((q for q in old if q["args"] == run["args"]), None)
    run["n"] = (same or {}).get("n", 0) + 1
    data = dict(key=key, script=NOW["file"].name, skill=NOW["file"].parents[1].name, runs=[run, *(q for q in old if q["args"] != run["args"])][:KEEP])
    tmp = f.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8", newline="\n")
    os.replace(tmp, f)
    for page in PAGES:                            # lệnh này vừa ghi trang: thêm cả phần in ra sau lúc ghi
        refold(page, folder)


# ---------- phần book.py dùng ----------
def gather(folder, old=None):
    """{khóa lệnh: {script, skill, runs}}, gộp nhật ký đang có trong trang với thư mục nhat-ky. Ảnh quá ROOM thì bản cũ nhất chỉ còn tên"""
    out = dict(old or {})
    for f in sorted((Path(folder) / ".output" / FOLDER).glob("*.json")):
        with contextlib.suppress(OSError, ValueError, KeyError):
            d = json.loads(f.read_text(encoding="utf-8"))
            out[d["key"]] = {k: d[k] for k in ("script", "skill", "runs")}
    room = ROOM
    for r in sorted((r for q in out.values() for r in q["runs"]), key=lambda r: r["at"], reverse=True):
        for p in r.get("pics") or []:
            room -= len(p.get("src") or "")
            if room < 0:
                p.pop("src", None)
    return out


@contextlib.contextmanager
def hold(page, wait=20):
    """mỗi lúc một lệnh ghi trang: hai lệnh chạy song song không đè mất bước của nhau"""
    f, mine, t = Path(page).with_suffix(".lock"), False, time.time()
    while True:
        try:
            os.close(os.open(f, os.O_CREAT | os.O_EXCL))
            mine = True
            break
        except OSError:                           # đang có lệnh khác giữ, hoặc Windows đang xóa dở
            with contextlib.suppress(OSError):
                if time.time() - f.stat().st_mtime > 90:      # lệnh giữ khóa đã chết giữa chừng
                    f.unlink()
            if time.time() - t > wait:
                break
            time.sleep(.1)
    try:
        yield
    finally:
        if mine:
            with contextlib.suppress(OSError):
                f.unlink()


def refold(page, folder):
    """thay riêng khối nhật ký trong trang, không đụng các khối khác"""
    from book import pack
    with hold(page):
        text = Path(page).read_text(encoding="utf-8")
        i = text.find(HEAD)
        if i < 0:
            return
        i += len(HEAD)
        j = text.index("</script>", i)
        tmp = Path(page).with_suffix(".tmp")
        tmp.write_text(text[:i] + pack(gather(folder, json.loads(text[i:j]))) + text[j:], encoding="utf-8", newline="\n")
        os.replace(tmp, page)
