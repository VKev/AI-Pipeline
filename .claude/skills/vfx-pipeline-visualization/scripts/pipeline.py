"""Trang HTML chung của cả quy trình VFX: xem đã có bước nào, viết lời giải thích, kiểm, chụp.

  python pipeline.py status INPUT_DIR              đã có bước nào, bước nào cũ hoặc lệch, chạy skill nào tiếp
  python pipeline.py import INPUT_DIR              gom các báo cáo rời của bản skill cũ (vfx-bbox.html…) vào trang chung, không xóa tệp nào
  python pipeline.py trace  INPUT_DIR [PART]       truy vết: hình trong ref → hộp → part → 3D → texture → animation → lớp dựng, đứt ở đâu
  python pipeline.py init   INPUT_DIR story.json   in số liệu từng part, ghi khung story.json để viết lời giải thích
  python pipeline.py story  INPUT_DIR story.json   đưa lời giải thích vào trang
  python pipeline.py story  INPUT_DIR story.json --take   lấy lời đang có trong trang ra để sửa tiếp
  python pipeline.py build  INPUT_DIR              vẽ lại trang bằng khung mới nhất, giữ nguyên dữ liệu
  python pipeline.py check  INPUT_DIR              mở bằng Chrome, in ĐẠT/HỎNG, thoát mã 1 nếu còn mục hỏng
  python pipeline.py shot   INPUT_DIR ANH.png --step mesh --part PT06 --t 0.112 --width 1500

Trang: INPUT_DIR/.output/vfx-pipeline-visualization.html. Các skill khác tự ghi vào đó, không cần build.
check, shot cần Playwright và Chrome hoặc Edge có sẵn trên máy.
"""
import argparse, json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import GATED, HERE, LEGACY, RUNTIME, SKILL, SOURCE, Book, layers_of, package, stop

# thứ tự chạy, và câu nói bước đó cho biết gì
ORDER = [("bbox", "trong ảnh có gì"), ("parts", "gộp thành part và nhóm; ánh sáng hắt, phản chiếu, bề mặt, vùng méo tàng hình"),
         ("post", "screen.py: hiệu ứng nào chạy trên cả khung hình, tách màu, chớp, rung, nhiễu rìa; ảnh ref nào vì thế bị méo"),
         ("motion", "lực trên mặt ảnh và việc của từng part"), ("d3", "không gian, nguồn sáng, dạng và UV của từng part"),
         ("texture", "part nào cần texture, kiểu gì, hình gì, lấy từ đâu; phần nào để shader"), ("animation", "part nào động nhờ shader đổi texture"), ("creator", "dựng effect chạy được")]


def gated(b, k):
    """cổng dựng lại của bước này: qua, còn lỗi, hay chưa đo"""
    if k not in (*GATED, "creator") or not b.has(k):
        return ""
    g = b.meta.get("gates", {}).get(k) or {}
    return " | cổng CHƯA ĐO" if g.get("rev") != b.rev(k) else (" | cổng QUA" + ("" if g["n"] else " (máy không đo được gì, chỉ dựa vào mắt)")) if g["ok"] else f" | cổng HỎNG {sum(not q.get('why') for q in g['bad'])} lỗi"


def status(folder):
    b = Book(folder)
    late, made = b.stale(), b.meta.get("made", {})
    print(b.path, "" if b.path.exists() else "| chưa có trang")
    for k, what in ORDER:
        v = late.get(k)
        print(f"  {'xong ' if b.has(k) and not (v or {}).get('hard') else 'KHÓA ' if v and v['hard'] else 'chưa '} {SKILL[k]:14} {k:9} {what}" + (f" | {made[k]['at'][:16].replace('T', ' ')}" if k in made else "") + (f" | {v['text']}" if v else "") + gated(b, k))
    nxt = next((k for k, _ in ORDER if not b.has(k) or late.get(k, {}).get("hard") or any(w in gated(b, k) for w in ("CHƯA ĐO", "HỎNG"))), None)
    print("Tiếp theo:", f"{SKILL[nxt]}, bước {nxt}" if nxt else "đủ các bước. Viết lời giải thích bằng init, story nếu cần" if not b.has("story") else "đủ các bước")
    loose = [f.name for f in b.path.parent.glob("vfx-*.html") if f != b.path and ".v1" not in f.name] if b.path.parent.exists() else []
    if loose:
        print("Báo cáo rời của bản cũ:", ", ".join(loose) + ("" if b.has("bbox") else ". Gom vào trang bằng lệnh import"))


def points(p, t, d):
    """những điều bước phân tích đã nói về một hình chính và bước dựng phải trả lời từng điều: {khóa: nội dung}"""
    out = {f"nối:{j['to']}": j["how"] for j in p.get("joins") or []}
    out |= {f"lúc:{k}": v for k, v in (p.get("stages") or {}).items()}
    out |= {f"lớp:{q[0]}": q[1] for q in t.get("layers") or [] if isinstance(q, list) and len(q) == 2}
    if t.get("soft"):
        out["mềm"] = f"mép {t['soft'].get('px')} px, do {t['soft'].get('by')}"
    return out


def handed(b):
    """[(part, khóa, nội dung, lý do hở)] cho mọi hình chính. Bước dựng trả lời ở `carry` của effect.json: {part: {khóa: "id lớp và cách làm" hoặc "bỏ: lý do"}}"""
    of = lambda k: {q["id"]: q for q in (b.get(k) or {}).get("parts", [])}
    made, tx, d3, out = (b.get("creator") or {}).get("spec") or {}, of("texture"), of("d3"), []
    live, carry = {x["id"] for x in made.get("layers") or []}, made.get("carry") or {}
    for p in b.need("parts")["parts"]:
        if not p.get("hero") or not made:
            continue
        for k, v in points(p, tx.get(p["id"], {}), d3.get(p["id"], {})).items():
            said = str((carry.get(p["id"]) or {}).get(k) or "").strip()
            if not said:
                if not layers_of(p["id"], made.get("layers") or []):      # part đã có lớp riêng thì coi như đã trả lời: mỗi lớp một hình, nhìn là biết
                    out.append((p["id"], k, v, "bước dựng chưa trả lời và part không có lớp nào"))
            elif not said.lower().startswith("bỏ:") and not live & set(re.findall(r"[\w-]+", said)):
                out.append((p["id"], k, v, f"trả lời “{said}” mà không có lớp nào như vậy"))
    return out


def trace(folder, only=None):
    """Mỗi họ khối trong ref đi qua từng bước còn lại gì. Đứt khúc nào là chỗ hình bị mất."""
    b = Book(folder)
    bb, p = b.need("bbox", "parts")
    of = lambda k: {q["id"]: q for q in (b.get(k) or {}).get("parts", [])}
    d3, tx, an, made = of("d3"), of("texture"), of("animation"), b.get("creator")
    layers = made["spec"]["layers"] if made else []
    marks = {r: q for q in (made or {"spec": {}})["spec"].get("regions") or [] for r in q.get("parts", [])}
    fam, cut = {f["id"]: f for f in bb.get("families") or []}, 0
    print("ref → part → 3D → texture → animation → dựng")
    for f in fam.values():
        mine = [q for q in p["parts"] if f["id"] in (q.get("family") or [])]
        if only and only not in (f["id"], *[q["id"] for q in mine]):
            continue
        if not f.get("count") and not any(q.get("hero") for q in mine):
            continue
        print(f"\n{f['id']} {f['name']} | {f['kind']}, đếm {f.get('count', '?')} | {f.get('rhythm', '')}")
        if not mine:
            cut += 1
            print("   ĐỨT  không part nào nhận")
        for q in mine:
            i, d = q["id"], d3.get(q["id"], {})
            t = tx.get(i, {})
            L = layers_of(i, layers)
            n = sum(len((x.get("emit") or {}).get("points") or []) or x.get("count", 1) for x in L)
            say = [f"{'★ ' if q.get('hero') else ''}{i} {q['name']}", f"{d.get('form', '—')}×{d.get('count', 1)}" if d else "—", f"{t.get('need', '—')}{' ' + t['share'] if t.get('share') else ''}", "+".join(x["id"] for x in an.get(i, {}).get("tech", [])) or "—", f"{len(L)} lớp, {n} hạt" if L else "—"]
            miss = [w for w, v in (("3D", d), ("Texture", t), ("Animation", an.get(i)), ("dựng", L or not made or d.get("form") in ("painted", "screen", "light"))) if not v]
            r = marks.get(i)
            cut += bool(miss) or bool(r and not r.get("ok"))
            print("   " + ("ĐỨT  " if miss else "     ") + " → ".join(say) + (f" | thiếu {', '.join(miss)}" if miss else "") + (f" | {'giống ref' if r['ok'] else 'CHƯA ĐẠT: ' + r['off']}" if r else ""))
    lost = [q for q in handed(b) if not only or only == q[0]]
    if lost:
        print("\nĐã phân tích mà chưa thấy trong bản dựng (trả lời ở carry của effect.json):")
        for i, k, v, why in lost:
            print(f"   HỞ    {i} {k} | {str(v)[:110]} | {why}")
        cut += len(lost)
    print(f"\n{cut} chỗ đứt hoặc chưa đạt" if cut else "\nkhông đứt chỗ nào")


def gather(folder):
    """Báo cáo rời của bản cũ → trang chung. Chỉ đọc, không xóa. Bước nào trang đã có thì giữ bản trong trang."""
    b, out = Book(folder), None
    out = b.path.parent
    took = []
    for k, mark in LEGACY.items():
        f = out / f"vfx-{k}.html"
        if not f.exists() or b.has(k):
            continue
        text = f.read_text(encoding="utf-8")
        m = SOURCE.search(text)
        if mark not in text[:200] or not m:
            print(f"Bỏ qua {f.name}: không phải báo cáo của skill {SKILL[k]}")
            continue
        d = json.loads(m[1])
        if k == "creator":
            run = RUNTIME.search(text)
            d["runtime"] = run[1]
            if b.has("images") and len(d.get("refs") or []) == len(b.get("images")):
                d["refs"] = None
        b.put(k, d, old=True)
        took.append(k)
    old = b.path if b.old else None
    if old and not b.has("story"):
        story = json.loads(SOURCE.search(old.read_text(encoding="utf-8"))[1]).get("story")
        if story:
            b.put("story", story, old=True)
            took.append("story")
    if not took:
        stop("không có gì để gom: trang đã có đủ, hoặc thư mục .output không có báo cáo rời nào")
    b.save()
    print("Đã gom:", ", ".join(took) + ". Các tệp rời vẫn còn nguyên, không cần nữa thì tự xóa.")


def gaps(b, story):
    """Những chỗ story nhắc tới thứ không có, và những part chưa có lời giải thích."""
    bad, todo = [], []
    p, c = b.get("parts"), b.get("creator")
    parts = {q["id"] for q in (p or {}).get("parts", [])}
    layers = c["spec"]["layers"] if c else []
    steps = {s["id"] for s in json.loads((HERE / "assets" / "steps.json").read_text(encoding="utf-8"))}
    bad += [f"story.parts nhắc {k}, không có part này" for k in story.get("parts", {}) if k not in parts]
    bad += [f"story.adopt nối {a} với {q}: không có lớp hoặc part này" for a, q in story.get("adopt", {}).items() if q not in parts or (c and a not in {l["id"] for l in layers})]
    bad += [f"story.parts.{k} có bước lạ: {s}" for k, v in story.get("parts", {}).items() for s in v if s not in steps]
    bad += [f"story.steps có bước lạ: {s}" for s in story.get("steps", {}) if s not in steps | {"all"}]
    if c:
        for q in sorted(parts):
            mine = story.get("parts", {}).get(q, {})
            if not layers_of(q, layers) and not mine.get("stack"):
                todo.append(f"{q} không có lớp nào trong bản dựng, ghi lý do vào story.parts.{q}.stack")
            miss = [s for s in ("mesh", "texture", "shader", "timing") if not mine.get(s)]
            if miss:
                todo.append(f"{q} chưa có lời cho {', '.join(miss)}")
    return bad, todo


def tell(folder, path, take):
    b, path = Book(folder), Path(path)
    if take:
        if path.exists():
            stop(f"{path} đã có, không ghi đè")
        path.write_text(json.dumps(b.need("story"), ensure_ascii=False, indent=1), encoding="utf-8")
        return print(path)
    story = json.loads(path.read_text(encoding="utf-8-sig"))
    bad, todo = gaps(b, story)
    if bad:
        stop("\n  ".join(["story chưa khớp", *bad]))
    b.put("story", story)
    b.save()
    for t in todo:
        print("Còn thiếu:", t)


def init(folder, out):
    """Khung story.json, kèm số liệu in ra màn hình để viết lời dựa trên số thật."""
    if Path(out).exists():
        stop(f"{out} đã có, không ghi đè")
    b = Book(folder)
    p, c = b.need("parts"), b.get("creator")
    data, _ = package(b)
    layers = c["spec"]["layers"] if c else []
    show = ("mesh", "orient", "family", "blend", "life", "delay", "stagger", "tex", "frame", "morph", "move", "sizeCurve", "lenCurve", "widCurve", "alphaCurve", "dpx", "fuse", "rig", "job", "enter", "leave", "note")
    plans = {k: {q["id"]: q for q in (b.get(k) or {}).get("parts", [])} for k in ("d3", "texture", "animation")}
    parts = {}
    for q in p["parts"]:
        print(f"\n== {q['id']} {q['name']} | {q['shape']} | {q['texture']} | {q['motion']}")
        for k, v in plans.items():
            if q["id"] in v:
                print(f"  {SKILL[k]}:", json.dumps({x: y for x, y in v[q["id"]].items() if x not in ("id", "drafts", "crop")}, ensure_ascii=False)[:700])
        for l in layers_of(q["id"], layers):
            n = len((l.get("emit") or {}).get("points") or []) or l.get("count", 1)
            print(f"  {l['id']} {l['name']}: {n} hạt,", json.dumps({k: l[k] for k in show if l.get(k) is not None}, ensure_ascii=False))
        parts[q["id"]] = {"mesh": "", "texture": "", "anim": "", "shader": "", "timing": ""}
    sp = data["space"]
    if sp:
        print("\n== Điểm gắn trong bước motion")
        for k, v in sp["anchors"].items():
            print(f"  {k}", [round(x, 3) for x in v])
        if c:
            print("   Component của bản dựng. Điểm gắn nào đứng khác chỗ thì ghi chỗ mới vào story.stand:")
            for x in c["spec"].get("components") or []:
                print(f"  {x['id']}", x.get("at"), x.get("name"))
    draft = {"title": "", "lead": "", "stand": {}, "adopt": {}, "steps": {"all": "", **{s["id"]: "" for s in data["steps"]}}, "parts": parts, "limits": []}
    Path(out).write_text(json.dumps(draft, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n" + str(out))


def build(folder):
    b = Book(folder)
    if not b.raw:
        stop("trang chưa có bước nào. Chạy vfx-bbox trước, hoặc import nếu thư mục có báo cáo rời của bản cũ")
    b.save()


class Browser:
    def __init__(self, page, width=1500, height=950, hash_="", ratio=1):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        args = ["--ignore-gpu-blocklist"] + (["--use-angle=d3d11"] if os.name == "nt" else [])
        for ch in ("chrome", "msedge", None):
            try:
                self.b = self.pw.chromium.launch(channel=ch, args=args)
                break
            except Exception:
                if ch is None:
                    raise
        self.p = self.b.new_page(viewport=dict(width=width, height=height), device_scale_factor=ratio)
        self.log = []
        self.p.on("console", lambda m: self.log.append(m.text) if m.type in ("error", "warning") else None)
        self.p.on("pageerror", lambda e: self.log.append(str(e)))
        self.p.goto(Path(page).resolve().as_uri() + hash_)
        if not self.p.evaluate("typeof CHECK === 'function'"):  # script chết từ lúc nạp thì chỉ còn log nói được vì sao
            self.close()
            stop("Trang không chạy được: " + ("; ".join(self.log) or "không rõ lỗi"))
        self.p.evaluate("window.ready")

    def close(self):
        self.b.close()
        self.pw.stop()


def check(folder):
    b = Browser(Book(folder).path)
    rows = b.p.evaluate("CHECK()")
    for w in (1920, 1280, 820, 390):
        b.p.set_viewport_size(dict(width=w, height=900))
        b.p.wait_for_timeout(250)
        over = b.p.evaluate("document.documentElement.scrollWidth-innerWidth")
        rows.append({"ok": over <= 0, "name": f"Rộng {w}px không tràn ngang", "text": f"dư {max(0, over)}px"})
    rows.append({"ok": not b.log, "name": "Console sạch", "text": "; ".join(b.log)[:600] or "không có lỗi"})
    b.close()
    for r in rows:
        print("ĐẠT " if r["ok"] else "HỎNG", r["name"], "|", r["text"])
    sys.exit(0 if all(r["ok"] for r in rows) else 1)


SAME = {"d3": "mesh", "3d": "mesh", "parts": "part", "animation": "anim"}


def shot(folder, out, a):
    known = {"all", *(s["id"] for s in json.loads((HERE / "assets" / "steps.json").read_text(encoding="utf-8")))}
    a.step = a.step if a.step in known else SAME.get(a.step, a.step)
    if a.step not in known:
        sys.exit(f"Không có bước {a.step} trên trang. Có: {', '.join(sorted(known))}")
    q = [f"step={a.step}"] + ([f"part={a.part}"] if a.part else []) + ([f"t={a.t}"] if a.t is not None else []) + ([f"yaw={a.yaw}"] if a.yaw else []) + ([f"pitch={a.pitch}"] if a.pitch else []) + ([f"src={a.src}"] if a.src else []) + ([f"view={a.view}"] if a.view else []) + ([f"tab={a.tab}"] if a.tab else [])
    b = Browser(Book(folder).path, a.width, a.height, "#" + "&".join(q), a.ratio)
    b.p.wait_for_timeout(900)
    b.p.screenshot(path=out, full_page=a.full)
    print(out, "| lỗi console:", b.log or "không")
    b.close()


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("status", "import", "build", "check"):
        sub.add_parser(n).add_argument("folder")
    q = sub.add_parser("trace"); q.add_argument("folder"); q.add_argument("who", nargs="?")
    q = sub.add_parser("init"); q.add_argument("folder"); q.add_argument("out")
    q = sub.add_parser("story"); q.add_argument("folder"); q.add_argument("file"); q.add_argument("--take", action="store_true")
    q = sub.add_parser("shot"); q.add_argument("folder"); q.add_argument("out")
    q.add_argument("--step", default="all"); q.add_argument("--part"); q.add_argument("--t", type=float, help="giây, không phải số ảnh"); q.add_argument("--yaw", type=float); q.add_argument("--pitch", type=float, help="độ nghiêng so với góc ref, âm là nhìn từ trên xuống: -50"); q.add_argument("--src", choices=["plan", "built"])
    q.add_argument("--view", choices=["plan", "built"], help="bước 3D, Texture, Animation: xem bản phân tích hay bản dựng"); q.add_argument("--tab", help="bước Animation: wall hoặc map")
    q.add_argument("--width", type=int, default=1500); q.add_argument("--height", type=int, default=950); q.add_argument("--ratio", type=float, default=1); q.add_argument("--full", action="store_true")
    a = ap.parse_args()
    if a.cmd == "init":
        init(a.folder, a.out)
    elif a.cmd == "trace":
        trace(a.folder, a.who)
    elif a.cmd == "story":
        tell(a.folder, a.file, a.take)
    elif a.cmd == "shot":
        shot(a.folder, a.out, a)
    else:
        {"status": status, "import": gather, "build": build, "check": check}[a.cmd](a.folder)


if __name__ == "__main__":
    import journal
    journal.start(__file__)
    main()
