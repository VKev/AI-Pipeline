"""Bảng dựng trong game: mỗi lớp của effect.json thành renderer nào, nặng bao nhiêu, chỗ nào phải làm khác trang HTML.

  python game.py effect.json            bảng gọn và danh sách việc phải làm khi đưa vào engine
  python game.py effect.json --md       bảng Markdown để dán vào tài liệu bàn giao

Số tấm, số tam giác, số lần vẽ đếm từ chính effect.json ở lúc đông nhất. Chưa đo trên máy thật.
"""
import argparse, csv, json, math, sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
num = lambda v, d=0: d if v is None else (sum(v) / len(v) if isinstance(v, list) else v)


def verts():
    with open(ASSETS / "meshes" / "index.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return {(r.get("id") or r.get("mesh") or Path(r["file"]).stem): int(float(r["verts"])) for r in rows}


def spans(l, groups):
    """(giây sinh, giây tắt) của từng hạt."""
    g, pts, n = groups.get(l.get("group"), 0), (l.get("emit") or {}).get("points") or [], l.get("count")
    if pts:
        return [(g + num(p.get("delay"), num(l.get("delay"))), num(p.get("life"), num(l.get("life"), 1) * num(p.get("lifeScale"), 1))) for p in pts]
    n = int(num(n, 1))
    d0, st = num(l.get("delay")), num(l.get("stagger"))
    return [(g + d0 + st * i / max(1, n - 1), num(l.get("life"), 1)) for i in range(n)]


def busiest(s, loop=None):
    s = [(a, a + b) for a, b in s if b > 0]
    if loop:
        return len(s), min((a for a, _ in s), default=0)
    marks = sorted({a for a, _ in s})
    best = max(marks, key=lambda t: sum(a <= t < b for a, b in s), default=0)
    return sum(a <= best < b for a, b in s), best


def build(l):
    """(cách dựng, Unity, Niagara)"""
    m, o, solid = l["mesh"], l.get("orient") or "billboard", l.get("blend") == "opaque"
    if m == "path":
        return "dải 3D", "Mesh dải sinh bằng script, hoặc Line Renderer Alignment View", "Ribbon Renderer, Facing Screen"
    if m == "ribbon":
        return "vệt đuôi", "Trails trong Particle System, hoặc Trail Renderer", "Ribbon Renderer theo Particle ID"
    if solid:
        return "khối đặc", "Particle System, Render Mode Mesh, material có ghi depth", "Mesh Renderer"
    if o == "ground":
        return "nằm sàn", "Render Mode Mesh hoặc Horizontal Billboard; sàn gồ ghề thì Decal Projector", "Mesh Renderer, hoặc Decal"
    if m == "quad":
        return {"billboard": ("sprite", "Billboard", "Sprite Renderer, Face Camera"), "velocity": ("sprite theo hướng bay", "Stretched Billboard", "Sprite, Alignment Velocity"),
                "radial": ("sprite có chân", "Stretched Billboard, pivot ở chân", "Sprite, Custom Alignment, pivot ở chân"), "upright": ("sprite đứng", "Vertical Billboard", "Sprite, Custom Alignment theo trục đứng"),
                "face": ("tấm theo trục", "Render Mode Mesh, Alignment Local, object quay theo trục", "Mesh Renderer theo hướng của emitter")}.get(o, ("tấm cố định", "Render Mode Mesh, Alignment Local", "Mesh Renderer"))
    return "mesh vỏ", "Render Mode Mesh, material hai mặt hoặc Cull chọn mặt", "Mesh Renderer"


def read(src):
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    V, groups, ends, rows = verts(), {g["id"]: g.get("at", 0) for g in d.get("groups", [])}, [c for c in d.get("components") or [] if c.get("long")], []
    for l in d["layers"]:
        s, pts, m = spans(l, groups), (l.get("emit") or {}).get("points") or [], l["mesh"]
        n, at = busiest(s, l.get("loop"))
        seg = l.get("segments") or (18 if m == "ribbon" else 40)
        tri = n * (2 * seg if m in ("path", "ribbon") else 2 if m == "quad" else V.get(m, 100))
        todo = []
        if m == "path" and n > 6:
            todo.append(f"{n} dải cùng lúc: gộp vào một mesh, đừng để mỗi dải một Line Renderer")
        tr = [[k[1] for k in p["track"]] for p in pts if p.get("track")]
        if tr and max(math.dist(q[0], v) for q in tr for v in q) < .4:
            todo.append("đi theo chỗ gắn: đặt làm con của nòng, điểm trúng hoặc thân, bỏ đường ghi sẵn")
        elif tr:
            todo.append("đường bay ghi sẵn từng giây: đổi sang vận tốc đầu cộng hãm và trọng lực, hoặc cho script đặt vị trí")
        if any(l.get("comp") == c["id"] for c in ends):
            todo.append("nằm giữa hai người: lưu theo trục 0–1 và mét quanh trục, để kéo dài khi khoảng cách đổi")
        if l.get("stick"):
            todo.append("bám thân: gắn vào xương hoặc object của nhân vật, Simulation Space Local")
        if l.get("rig"):
            todo.append("khối xoay theo camera: cần script xoay object cha")
        if l.get("fuse"):
            todo.append("vẽ gộp vào ảnh riêng: cần Render Feature, hoặc bỏ và giảm số tấm chồng")
        if m not in ("path", "ribbon", "quad") and l.get("orient") == "ground" and l.get("tex", {}).get("main") not in (None, "white"):
            todo.append("sàn không phẳng thì thay bằng decal")
        k = build(l)
        rows.append(dict(l=l, kind=k[0], unity=k[1], niagara=k[2], n=n, at=at, tri=tri, draws=n if m == "path" else 1, spans=s, todo=todo))
    return d, rows


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--md", action="store_true")
    o = ap.parse_args()
    d, rows = read(o.src)
    if o.md:
        print("| Lớp | Dựng bằng | Unity | Niagara | Nhiều nhất cùng lúc | Tam giác |\n|---|---|---|---|---|---|")
        for r in rows:
            print(f"| {r['l']['id']} {r['l']['name']} | {r['kind']} | {r['unity']} | {r['niagara']} | {r['n']} | {r['tri']} |")
    else:
        for r in rows:
            print(f"{r['l']['id']:<6}{r['kind']:<22}{r['n']:>4} cùng lúc {r['tri']:>7} tam giác  {r['l']['name']}")
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    ticks = sorted({round(a, 2) for r in rows for a, _ in r["spans"]})
    live = lambda t: [r for r in rows if r["l"].get("loop") or any(a <= t < a + b for a, b in r["spans"])]
    count = lambda r, t: r["n"] if r["l"].get("loop") else sum(a <= t < a + b for a, b in r["spans"])
    top = max(ticks, key=lambda t: len(live(t)), default=0)
    on = live(top)
    merged = len(on)
    loose = sum(count(r, top) if r["l"]["mesh"] == "path" else 1 for r in on)
    print("\n" + ", ".join(f"{v} {k}" for k, v in sorted(kinds.items(), key=lambda q: -q[1])))
    print(f"Đông nhất ở {top:.2f} s: {len(on)} lớp, {sum(count(r, top) for r in on)} tấm hoặc dải, khoảng {sum(r['tri'] * count(r, top) / max(1, r['n']) for r in on):.0f} tam giác. {merged} lần vẽ nếu gộp dải, {loose} nếu mỗi dải một renderer.")
    ids = {v for r in rows for v in (r["l"].get("tex") or {}).values() if v and v != "white"}
    print(f"Texture: {len(ids)} ảnh.")
    heavy = sorted(rows, key=lambda r: -r["tri"])[:5]
    print("Nặng nhất: " + ", ".join(f"{r['l']['id']} {r['l']['name']} ({r['n']} × {r['tri'] // max(1, r['n'])} tam giác)" for r in heavy))
    need = {}
    for r in rows:
        for t in r["todo"]:
            t2 = t.split(": ", 1)[1] if t[0].isdigit() else t
            need.setdefault(t2, []).append(r["l"]["id"])
    if need:
        print("\nPhải làm khác trang HTML khi đưa vào game:")
        for t, ids in need.items():
            print(f"- {t} ({', '.join(ids)})")


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
