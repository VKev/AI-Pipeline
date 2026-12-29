"""Trang HTML 3D cho một effect: nháp từ các bước phân tích, dựng, kiểm, chụp, đưa vào trang chung.

  python page.py start INPUT_DIR effect.json   nháp mọi lớp từ các bước Motion, Part, 3D, Texture, Animation của trang chung
  python page.py brief INPUT_DIR GOM           in lại quyết định của một nhóm hoặc một part
  python page.py publish effect.json INPUT_DIR ghi bản dựng vào trang chung INPUT_DIR/.output/vfx-pipeline-visualization.html
  python page.py build effect.json RA.html     dựng trang offline, mọi thứ nhúng sẵn
  python page.py check RA.html                 mở bằng Chrome, in luật, mục soát và phép tắt từng lớp
  python page.py film RA.html RA.png           phim 8 khung trên 4 nền; thêm --row dark để chỉ lấy một nền
  python page.py shot RA.html RA.png --t 0.3 --cam near --bg dark --solo V07
  python page.py shot RA.html RA.png --t 0.3 --comp HIT --yaw 90 --pitch 10   một component, nhìn từ góc tùy ý quanh tâm của nó
  python page.py comp RA.html HIT RA.png       tờ duyệt một component: 8 nhịp ở góc ref, 7 góc xoay ở lúc mạnh nhất, ảnh ref cắt cùng vùng
  python page.py jumps RA.html --cam game,near  soát từng nhịp 1/60 giây, báo chỗ bật ra hay tắt phụt
  python page.py spec RA.html MOI/effect.json  lấy effect.json và các ảnh nền, ảnh ref ra khỏi trang để sửa tiếp
  python page.py ramp effect.json V06 ramp.png  nướng dải màu của một lớp cho VfxRamp.shader, in ra _RampMax

RA.html là trang nháp ngoài .output. Chỗ nào nhận RA.html cũng nhận INPUT_DIR: khi đó lấy bản dựng trong trang chung.
build, ramp cần Pillow. check, film, shot cần thêm Playwright và Chrome hoặc Edge có sẵn trên máy.
"""
import argparse, base64, io, json, math, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent / "vfx-texture" / "scripts"))
import grey as shades
from pack import ASSETS, SLOTS, image_uri, meshes, pack, textures

MARK = "<!-- vfx-creator:1 -->"
MARKS = (MARK, "<!-- vfx-stylized:1 -->")  # trang dựng bằng bản cũ vẫn mở và ghi đè được
SITUATIONS = {"slash", "hit", "explosion", "muzzle", "projectile", "beam", "slam", "dust", "dash", "telegraph", "charge", "zone", "aura", "shield", "appear", "ambient"}
FAMILIES = {"energy", "erosion", "simple", "flipbook", "gradient", "trail", "toon", "solid", "wind", "water", "splash"}
BLOCKS = ("capsule", "cylinder", "sphere", "box")
MAKES = ("painted", "ramp", "noise", "shader", "mesh")
NEED = ("id", "name", "job", "phase", "tier", "group", "order", "family", "mesh", "blend", "hdr", "life", "enter", "leave")


def zigzag(q):
    """Đa số đường của lớp có từ hai góc gắt trở lên: đó là sét, không phải dải cong."""
    sharp = []
    for p in ((q.get("emit") or {}).get("points") or [])[:12]:
        P = p.get("path") or []
        n = 0
        for a, b, c in zip(P, P[1:], P[2:]):
            u, v = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(b, c)]
            d = sum(x * y for x, y in zip(u, v)) / max(1e-9, math.dist(a, b) * math.dist(b, c))
            n += d < .87
        sharp.append(n >= 2)
    return bool(sharp) and sum(sharp) > len(sharp) / 2


def coloured(path):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        if im.mode in ("L", "LA", "P", "1"):
            return False
        a = np.asarray(im.convert("RGBA").resize((96, 96)), np.float32)
    m = a[..., 3] > 25
    return bool(m.any()) and float(np.abs(a[..., 0] - a[..., 2])[m].mean()) > 4


def swing(spec, base):
    """Ba lỗi hay gặp của nhát chém: dải bị vặn méo, nét đứng im sau khi kiếm đi qua, vệt trúng đòn giữ nguyên một dáng. Xem references/situations/slash.md."""
    sys.path.insert(0, str(ASSETS.parents[1] / "vfx-3d" / "scripts"))
    from arc import measure
    own, out, still, stiff, size = Path(base) / "mesh", [], [], [], {}
    span = lambda c, a=0., b=1.: 0 if not isinstance(c, list) or not c or not isinstance(c[0], list) else max((v for t, v in c if a <= t <= b), default=0) - min((v for t, v in c if a <= t <= b), default=0)
    for q in spec["layers"]:
        P, m, f = q.get("params") or {}, str(q.get("mesh")), q.get("frame") or {}
        life = q.get("life")
        points = (q.get("emit") or {}).get("points") or []
        lives = [p["life"] for p in points if isinstance(p.get("life"), (int, float))] or (life if isinstance(life, list) else [life or 0])
        band = "sweep" in (q.get("motion") or []) and (m.startswith("arc-") or (own / f"{m}.obj").exists())
        if band and m not in size and (own / f"{m}.obj").exists():
            size[m] = measure(own / f"{m}.obj")
        if band and max(lives) >= .35 and span(q.get("dpz"), .25) < .02 and not any(P.get("panWarpMain", [0, 0])[:2]) and not q.get("spin"):
            still.append(q["id"])
        big = max([p.get("size") or p.get("len") or 0 for p in points if all(isinstance(p.get(k, 0), (int, float)) for k in ("size", "len"))] or [0])
        moves = f.get("run") or f.get("fps") or f.get("curve") or q.get("morph") or any(P.get("flow") or []) or span(q.get("dpx"), 0, .5) > .15
        if m == "quad" and q.get("phase") != "tàn dư" and q.get("orient") != "velocity" and max(lives) >= .4 and .4 <= big and len(points) <= 12 and not moves and not q.get("flicker") and "glow" not in str((q.get("tex") or {}).get("main")) and (q.get("tex") or {}).get("main") != "white":
            stiff.append(q["id"])
    for m, (flat, even, _) in size.items():
        if flat > 4 or even is not None and even > 6:
            out.append(f"HỎNG chém: mesh {m} vênh khỏi mặt phẳng {flat:.0f}%" + (f", bán kính mép ngoài lệch {even:.0f}%" if even is not None else "") + ". Dải sẽ méo khi xoay: dựng lại bằng vfx-3d/scripts/arc.py fit rồi mesh.")
    if still:
        out.append("HỎNG chém: nét trên dải đứng im sau khi kiếm đi qua: " + ", ".join(still) + ". Cho dpz chạy về phía kiếm suốt đời lớp (params.scroll [1,0,0,0], lớp tan [1,0,1,0]).")
    if stiff:
        out.append("HỎNG chém: vệt trúng đòn sống từ 0,4 s mà giữ một dáng: " + ", ".join(stiff) + ". Vẽ chuỗi dáng (frame.run), hoặc morph, flow.")
    return out


def validate(spec, base):
    """Dừng sớm với câu lỗi chỉ đúng chỗ, thay vì để trang trắng."""
    bad, ids = [], set()
    curves = json.loads((ASSETS / "motion" / "curves.json").read_text(encoding="utf-8"))
    motions = json.loads((ASSETS / "motion" / "motions.json").read_text(encoding="utf-8"))
    tex, mesh = textures(base), meshes(base)
    comps = spec.get("components") or []
    names = {c.get("id") for c in comps}
    groups = {g["id"] for g in spec.get("groups", [])}

    def curve(where, c):
        if isinstance(c, dict):
            return curve(where, c.get("c"))
        if isinstance(c, str) and c != "linear" and c.split("@")[0] not in curves:
            bad.append(f"{where}: không có curve {c}")
        if isinstance(c, list) and c and isinstance(c[0], list) and any(b[0] <= a[0] for a, b in zip(c, c[1:])):
            bad.append(f"{where}: tuổi trong curve phải tăng dần")

    for key in ("title", "duration", "groups", "cameras", "layers"):
        if not spec.get(key):
            bad.append(f"thiếu {key}")
    if spec.get("situation") and spec["situation"] not in SITUATIONS:
        bad.append(f"situation phải là một trong {', '.join(sorted(SITUATIONS))}")
    if spec.get("film") and len(spec["film"]) != 8:
        bad.append("film phải có đúng 8 khung")
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if len(names) != len(comps):
        bad.append("components: id trùng nhau hoặc bỏ trống")
    for c in comps:
        w = f"component {c.get('id')}"
        if not c.get("name") or not (isinstance(c.get("at"), list) and len(c["at"]) == 3 and all(map(number, c["at"]))) or not (number(c.get("radius")) and c["radius"] > 0):
            bad.append(f"{w}: cần name, at [x,y,z] và radius lớn hơn 0 (mét)")
        if c.get("axis") is not None and not (isinstance(c["axis"], list) and len(c["axis"]) == 3 and any(c["axis"])):
            bad.append(f"{w}: axis là [x,y,z] khác 0")
        if not any(q.get("comp") == c.get("id") for q in spec.get("layers", [])):
            bad.append(f"{w}: chưa có lớp nào")
    screen = json.loads((ASSETS.parents[1] / "vfx-parts" / "assets" / "effects.json").read_text(encoding="utf-8"))["kinds"]
    for q in spec.get("post") or []:
        w, k = f"post {q.get('id')}", q.get("curve") or []
        if (screen.get(q.get("kind")) or {}).get("run") != "post":
            bad.append(f"{w}: không có hiệu ứng màn hình {q.get('kind')}. Có: {', '.join(i for i, v in screen.items() if v['run'] == 'post')}")
        elif len(k) < 2 or not all(isinstance(p, list) and len(p) == 2 and all(map(number, p)) for p in k) or any(b[0] <= a[0] for a, b in zip(k, k[1:])):
            bad.append(f"{w}: curve là [[giây, 0–1], …], giây tăng dần, ít nhất hai mốc")
        elif q.get("id") in {x.get("id") for x in spec["post"] if x is not q}:
            bad.append(f"{w}: id trùng nhau")
        if q.get("tex") and (q["kind"] != "edge" or q["tex"] not in tex or not (isinstance(q.get("grid"), list) and len(q["grid"]) == 2) or not number(q.get("t0")) or not number(q.get("fps"))):
            bad.append(f"{w}: phim chỉ dùng cho edge, cần tex có trong tex/, grid [cột, hàng], t0 giây của khung đầu, fps")
    for c in spec.get("changes") or []:
        if not all(str(c.get(k, "")).strip() for k in ("comp", "ref", "now", "why")):
            bad.append("changes: mỗi dòng cần comp, ref, now, why")
    have, seen = {q.get("id") for q in spec.get("layers", [])}, set()
    for c in spec.get("details") or []:                             # kiểm kê: mỗi chi tiết của ref có lớp dựng nó, hoặc lý do bỏ
        w = f"details {c.get('id')}"
        if not c.get("id") or c["id"] in seen or not str(c.get("what", "")).strip():
            bad.append(f"{w}: cần id riêng và what")
        seen.add(c.get("id"))
        if c.get("comp") not in names:
            bad.append(f"{w}: comp {c.get('comp')} chưa khai trong components")
        if c.get("layers"):
            bad += [f"{w}: không có lớp {k}" for k in c["layers"] if k not in have]
            if c.get("make") not in MAKES or not str(c.get("style", "")).strip():
                bad.append(f"{w}: cần style (nét vẽ thế nào) và make là một trong {', '.join(MAKES)}")
        elif not str(c.get("why", "")).strip():
            bad.append(f"{w}: chưa có lớp nào dựng, hoặc ghi why là vì sao bỏ")
    winds = {q.get("id") for q in spec.get("winds") or []}
    for q in spec.get("winds") or []:
        if not all(q.get(k) for k in ("id", "at", "height", "profile", "keys")):
            bad.append(f"winds {q.get('id')}: cần id, at, height, profile, keys")
    for i, q in enumerate(spec.get("layers", [])):
        w = q.get("id", f"lớp thứ {i + 1}")
        bad += [f"{w}: thiếu {k}" for k in NEED if q.get(k) in (None, "")]
        life = q.get("life"); long = max(life) if isinstance(life, list) and life else life
        if q.get("loop") and isinstance(long, (int, float)) and long > q["loop"] + 1e-6:
            bad.append(f"{w}: life {long} dài hơn chu kỳ loop {q['loop']}")
        if w in ids:
            bad.append(f"{w}: trùng id")
        ids.add(w)
        if comps and q.get("comp") not in names:
            bad.append(f"{w}: comp {q.get('comp')} chưa khai trong components")
        if q.get("mesh") == "path" and not all(p.get("path") or p.get("gust") for p in (q.get("emit") or {}).get("points") or [{}]):
            bad.append(f"{w}: mesh path cần emit.points[].path, hoặc gust nếu dải bám theo gió")
        rides = q.get("mesh") == "wind" or any(p.get("gust") for p in (q.get("emit") or {}).get("points") or [])
        if rides and q.get("wind") not in winds:
            bad.append(f"{w}: lớp bám gió cần wind là id trong spec.winds")
        if (q.get("mesh") == "wind") != (q.get("family") == "wind"):
            bad.append(f"{w}: mesh wind đi cùng family wind")
        if q.get("family") == "water" and (q.get("mesh") != "path" or not q.get("flowCurve") or not q.get("band") or not {"main", "mask", "foam", "warp"} <= set(q.get("tex") or {})):
            bad.append(f"{w}: family water cần mesh path có band, flowCurve (mét nước đã trượt theo tuổi) và bốn ô texture main, mask, foam, warp. Xem references/liquid.md")
        if q.get("orient") == "face" and not q.get("axis"):
            bad.append(f"{w}: orient face cần axis")
        if (q.get("move") or {}).get("type") == "orbit" and not all((q["move"].get(k) is not None) for k in ("at", "axis", "radius")):
            bad.append(f"{w}: move orbit cần at, axis, radius")
        if q.get("group") not in groups:
            bad.append(f"{w}: group {q.get('group')} chưa khai báo")
        if q.get("family") not in FAMILIES:
            bad.append(f"{w}: family phải là một trong {', '.join(sorted(FAMILIES))}")
        if q.get("phase") not in ("lóe", "thân", "tàn dư"):
            bad.append(f"{w}: phase phải là lóe, thân hoặc tàn dư")
        if q.get("tier") not in ("tối", "thân", "lõi"):
            bad.append(f"{w}: tier phải là tối, thân hoặc lõi")
        for m in q.get("motion") or []:
            if m not in motions:
                bad.append(f"{w}: không có motion {m}")
        if q.get("mesh") not in ("quad", "ribbon", "path", "wind") and q.get("mesh") not in mesh:
            bad.append(f"{w}: không có mesh {q.get('mesh')}")
        for s, v in (q.get("tex") or {}).items():
            if s not in (*SLOTS, "from", *(("foam", "clip") if q.get("family") == "water" else ())) or (v != "white" and v not in tex) or (s == "from" and not q.get("morph")):
                bad.append(f"{w}: ô {s}: " + (f"chưa có texture {v}, vẽ vào tex/ bằng paint.py" if s in SLOTS else f"không hợp lệ ({v}), from đi cùng morph"))
        for k in ("sizeCurve", "alphaCurve", "dpx", "dpy", "dpz", "dpw", "lenCurve", "widCurve", "heatCurve", "heatAdd", "hdrCurve", "flowCurve", "born", "gone"):
            if q.get(k) is not None:
                curve(f"{w}.{k}", q[k])
        if (q.get("move") or {}).get("speed") is not None:
            curve(f"{w}.move.speed", q["move"]["speed"])
    files = [r["file"] for r in spec.get("refs") or []]
    st = spec.get("stage") or {}
    files += [st["plate"]] if st.get("plate") else []
    files += [st["standee"]["file"]] if st.get("standee") else []
    files += [f for a in st.get("actors") or [] for f in a.get("files") or []]
    held = set()
    for i, a in enumerate(st.get("actors") or []):
        w = f"stage.actors {a.get('id', i)}"
        if not a.get("shape"):
            if not a.get("files") or not a.get("grid"):
                bad.append(f"{w}: cần shape (khối đơn giản) hoặc files và grid (cắt từ ảnh)")
            continue
        held.add(a.get("id"))
        ok = a["shape"] in BLOCKS and a.get("id") and isinstance(a.get("foot"), list) and len(a["foot"]) == 3 and all(number(a.get(k)) and a[k] > 0 for k in ("height", "radius"))
        if not ok or any(not all(q.get(k) for k in ("from", "to", "radius")) for q in a.get("parts") or []):
            bad.append(f"{w}: khối cần id, shape ({', '.join(BLOCKS)}), foot [x,y,z], height, radius lớn hơn 0; mỗi que trong parts cần from, to, radius")
        for k in ("move", "lean", "squash"):
            curve(f"{w}.{k}", a.get(k))
    for q in spec.get("layers", []):
        if isinstance(q.get("stick"), str):
            if q["stick"] not in held:
                bad.append(f"{q.get('id')}: stick {q['stick']} không phải id của khối nào trong stage.actors")
            if q.get("orient") == "velocity" or q.get("mesh") == "ribbon":
                bad.append(f"{q.get('id')}: hạt bay và vệt đuôi rời khỏi thân, bỏ stick")
    bad += [f"không thấy ảnh {f}" for f in files if not (Path(base) / f).exists()]
    if bad:
        sys.exit("effect.json chưa dùng được:\n  " + "\n  ".join(bad))
    if not spec.get("style"):
        print("Lưu ý: chưa ghi style, trang chỉ chấm luật chung. Ghi \"stylized\" nếu muốn chấm sáu luật stylized.")
    if not comps and len(spec["layers"]) > 12:
        print("Lưu ý: effect nhiều lớp mà chưa khai components, trang bỏ qua phép soát từng component khi xoay. Xem references/components.md, cách chia ở vfx-parts.")
    if spec.get("refs"):
        todo = [c["id"] for c in comps if not any(d["comp"] == c["id"] for d in spec.get("details") or [])]
        if todo:
            print("Lưu ý: chưa kiểm kê chi tiết của ref cho", ", ".join(todo) + ". Quay lại vfx-parts, hoặc ghi thẳng vào details.")
        flat = [c["id"] for c in comps if not c.get("shape")]
        if flat:
            print("Lưu ý: component chưa ghi shape (khối, tiết diện, bề ngang thật dọc trục, hai đầu):", ", ".join(flat))
    flips = [q["id"] for q in spec["layers"] if (q.get("frame") or {}).get("frames", 1) > 1 and not {"pick", "hold", "fps", "curve", "blend"} & set(q["frame"]) and len({p.get("frame") for p in (q.get("emit") or {}).get("points") or []}) > 1]
    if flips:                                                        # mỗi hạt đã chọn ô riêng mà thiếu pick: hạt vẫn chạy hết các ô trong đời nó
        print("Lưu ý: points có frame riêng nhưng frame chưa ghi pick:true, hình sẽ nhảy dáng giữa chừng:", ", ".join(flips))
    flatbolt = [q["id"] for q in spec["layers"] if q.get("mesh") == "path" and not isinstance(q.get("stick"), str) and zigzag(q)]
    if flatbolt:
        print("Lưu ý: tia gãy khúc dựng bằng mesh path, góc nào cũng phẳng và bề ngang đều:", ", ".join(flatbolt) + ". Vẽ trọn tia vào texture rồi đặt từ điểm này tới điểm kia. Xem references/stylized-painting.md, mục Tia điện.")
    dyed, bare = set(), []
    for q in spec["layers"]:                                         # màu nằm ở shader: texture phải xám, và lớp dùng texture vẽ phải có dải màu
        k, P = (q.get("tex") or {}).get("main"), q.get("params") or {}
        if k in tex and tex[k].get("own"):
            dyed |= {k} if q.get("family") != "water" and coloured(tex[k]["path"]) else set()      # họ water: mỗi kênh là một bản đồ xám riêng
            if k not in dyed and P.get("paint") and not P.get("ramp"):
                bare.append(q["id"])
    if dyed:
        print("Lưu ý: texture còn màu:", ", ".join(sorted(dyed)) + ". Chạy lại paint.py make để đổi sang xám kèm dải màu; để nguyên thì muốn đổi hệ màu phải vẽ lại.")
    if bare:
        print("Lưu ý: texture xám mà chưa có params.ramp, sẽ hiện trắng đen:", ", ".join(bare) + '. Ghi "ramp": "<id texture>".')
    if not spec.get("situation"):
        print("Lưu ý: chưa ghi situation, trang bỏ qua các mục soát theo tình huống.")
    if spec.get("situation") in ("slash", "hit"):
        for line in swing(spec, base):
            print(line)
    if spec.get("refs") and "stylized" in str(spec.get("style") or ""):
        f = Path(base) / "tex" / "style.json"
        if not f.exists():
            print("Lưu ý: effect stylized có ref mà chưa có tex/style.json: chưa chấm được từng nét. Tối thiểu phải chấm từng vùng bằng likeness.py, xem references/match-ref.md.")
        else:
            J = json.loads(f.read_text(encoding="utf-8"))
            want = sorted({i for r in J["regions"] if r.get("treat") == "stylized" for i in r.get("tex") or []})
            left = [i for i in want if not J.get("match", {}).get(i)]
            if left:
                print("Lưu ý: texture chưa qua style.py match:", ", ".join(left) + ".")
            idle = [i for i in want if not any(i in (q.get("tex") or {}).values() for q in spec["layers"])]
            if idle:
                print("Lưu ý: texture đã khai trong style.json mà không lớp nào dùng:", ", ".join(idle) + ".")


def dye(spec, base):
    """params.ramp viết gọn thành số cho shader: "<id texture>" lấy trong tex/ramps.json, [[vị trí, "#hex"], …] là dải của bước Texture."""
    f = Path(base) / "tex" / "ramps.json"
    kept, bad = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}, []
    for q in spec.get("layers", []):
        r = (q.get("params") or {}).get("ramp")
        if isinstance(r, str):
            if r not in kept:
                bad.append(f"{q.get('id')}: ramp {r} không có trong tex/ramps.json. Có: {', '.join(kept) or 'chưa có gì'}")
                continue
            q["params"]["ramp"] = shades.ramp(kept[r]["pos"], shades.rgbs(kept[r]["hex"]))
        elif isinstance(r, list):
            q["params"]["ramp"] = shades.ramp([p for p, _ in r], shades.rgbs([h for _, h in r]))
    if bad:
        sys.exit("effect.json chưa dùng được:\n  " + "\n  ".join(bad))


def finished(spec):
    """Bỏ các lớp còn todo, cùng component và dòng kiểm kê chỉ thuộc về chúng."""
    left = {q.get("id"): q for q in spec.get("layers", []) if q.get("todo")}
    if not left:
        return
    spec["layers"] = [q for q in spec["layers"] if not q.get("todo")]
    if not spec["layers"]:
        sys.exit("Lớp nào cũng còn todo. Làm xong một component, xóa todo của các lớp đó rồi build.")
    live = {q.get("comp") for q in spec["layers"]}
    spec["components"] = [c for c in spec.get("components") or [] if c.get("id") in live]
    for k in ("details", "changes"):
        spec[k] = [d for d in spec.get(k) or [] if d.get("comp") in live and not (d.get("layers") and all(i in left for i in d["layers"]))]
    for d in spec["details"]:
        if d.get("layers"):
            d["layers"] = [i for i in d["layers"] if i not in left]
    by = {}
    for q in left.values():
        by.setdefault(q.get("comp"), []).append(q["id"])
    print("Còn nháp:", "; ".join(f"{c} {', '.join(v)}" for c, v in by.items()))


def packed(src):
    """effect.json → dữ liệu nhúng, đã soát."""
    src = Path(src)
    spec = json.loads(src.read_text(encoding="utf-8"))
    spec.setdefault("refs", [])
    finished(spec)
    dye(spec, src.parent)
    validate(spec, src.parent)
    return pack(spec, src.parent)


def compose(data, runtime):
    page = (ASSETS / "web" / "viewer.html").read_text(encoding="utf-8")
    parts = {"@@TITLE@@": re.sub(r"[<>&]", "", data["spec"]["title"]), "@@DATA@@": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"), "@@RUNTIME@@": runtime}
    return re.sub("|".join(parts), lambda m: parts[m[0]], page)


def build(src, out):
    src, out = Path(src), Path(out)
    if out.parent.name == ".output":
        sys.exit("Trang nháp để ngoài .output. Muốn đưa vào trang chung thì dùng: page.py publish effect.json INPUT_DIR")
    if out.exists() and not out.read_text(encoding="utf-8", errors="replace")[:200].startswith(MARKS):
        sys.exit(f"{out} không phải trang do script này tạo. Chọn tên khác.")
    data = packed(src)
    spec = data["spec"]
    recipe = ASSETS / "recipes" / f"{spec.get('recipe')}.jpg"
    if recipe.exists():
        data["recipe"] = "data:image/jpeg;base64," + base64.b64encode(recipe.read_bytes()).decode()
    page = compose(data, (ASSETS / "web" / "runtime.js").read_text(encoding="utf-8"))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(page, encoding="utf-8", newline="\n")
    os.replace(tmp, out)
    if spec.get("details"):
        print(f"Chi tiết của ref: {sum(bool(d.get('layers')) for d in spec['details'])} có lớp dựng, {sum(not d.get('layers') for d in spec['details'])} bỏ có lý do")
    print(f"{out}: {len(spec['layers'])} lớp, {len(data['textures'])} texture, {len(data['meshes'])} mesh, {out.stat().st_size / 1e6:.1f} MB")


def lone(target):
    """INPUT_DIR hoặc trang chung → trang rời tạm thời, để check, film, shot, comp, spec dùng như nhau."""
    p = Path(target)
    if p.is_dir() or p.name == "vfx-pipeline-visualization.html":
        import start
        return str(start.scratch(compose(*start.built(p))))
    return target


def read(page):
    text = Path(page).read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="source">(.*?)</script>', text, re.S)
    if not text.startswith(MARKS) or not m:
        sys.exit(f"{page} không phải trang do script này tạo.")
    return json.loads(m[1])


def unpack(page, out):
    """Ghi effect.json và ảnh kèm theo. Không ghi đè tệp đã có."""
    d, out = read(page), Path(out)
    st, todo = d["spec"].get("stage") or {}, []

    def take(o, k, u):
        o[k] = Path(o[k]).stem + ".webp"
        todo.append((o[k], u))

    if st.get("plate"):
        take(st, "plate", d["plate"])
    if st.get("standee"):
        take(st["standee"], "file", d["standee"])
    for a, us in zip(st.get("actors") or [], d.get("actors") or []):
        for i, u in enumerate(us):
            a["files"][i] = Path(a["files"][i]).stem + ".webp"
            todo.append((a["files"][i], u))
    for r, u in zip(d["spec"].get("refs", []), d["refs"]):
        take(r, "file", u)
    files = [(out, json.dumps(d["spec"], ensure_ascii=False, indent=1).encode("utf-8"))]
    files += [(out.parent / n, base64.b64decode(u.split(",")[1])) for n, u in todo]
    own = {i: x for i, x in d["texinfo"].items() if x.get("own")}
    if own:  # texture vẽ riêng chỉ có trong trang, nên trả lại cả thư mục tex
        rows = ["id,file,slots,grid,frames,wrap,foot,even"] + [",".join([i, i + ".webp", *(str(x.get(k) or "") for k in ("slots", "grid", "frames", "wrap", "foot", "even"))]) for i, x in own.items()]
        files.append((out.parent / "tex" / "index.csv", ("\ufeff" + "\n".join(rows) + "\n").encode("utf-8")))
        if d.get("paint"):
            files.append((out.parent / "tex" / "paint.json", d["paint"].encode("utf-8")))
        files += [(out.parent / "tex" / f"{i}.webp", base64.b64decode(d["textures"][i].split(",")[1])) for i in own]
    files += [(out.parent / "mesh" / f"{i}.obj", d["meshes"][i].encode("utf-8")) for i, x in d.get("meshinfo", {}).items() if x.get("own")]
    if d.get("style"):
        files.append((out.parent / "tex" / "style.json", d["style"].encode("utf-8")))
    old = [str(f) for f, _ in files if f.exists()]
    if old:
        sys.exit("Đã có sẵn, không ghi đè: " + ", ".join(old))
    out.parent.mkdir(parents=True, exist_ok=True)
    for f, b in files:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b)
        print(f)


class Browser:
    """Chrome thật với GPU. Chrome không đầu dùng card đồ họa qua ANGLE; máy không có card thì chạy chậm hơn, hình như nhau."""

    def __init__(self, page, size=(1500, 950)):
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
        self.p = self.b.new_page(viewport=dict(width=size[0], height=size[1]))
        self.log = []
        self.p.on("console", lambda m: self.log.append(m.text) if m.type in ("error", "warning") else None)
        self.p.on("pageerror", lambda e: self.log.append(str(e)))
        self.p.goto(Path(page).resolve().as_uri())
        self.p.evaluate("window.ready")
        err = self.p.evaluate("window.err")
        if err:
            self.close()
            sys.exit("Trang lỗi: " + err)

    def close(self):
        self.b.close()
        self.pw.stop()


def check(page):
    b = Browser(page)
    r = b.p.evaluate("REPORT")
    ok = True
    for q in r["rules"]:
        ok &= q["ok"]
        print("ĐẠT " if q["ok"] else "HỎNG", q["rule"], "|", q["text"])
    for q in r["review"]:
        ok &= q["ok"]
        print("ĐẠT " if q["ok"] else "HỎNG", q["line"], "|", q["text"])
    print("Tắt từng lớp (px đổi trên 480x270):", ", ".join(f"{a['id']} {a['px']}" for a in r["ablate"]))
    print("Lỗi console:", b.log or "không")
    b.close()
    sys.exit(0 if ok and not b.log else 1)


JUMPS = """([cam, a, b]) => { const w = 320, h = 180, c = document.createElement('canvas'), o = []; lab.resize(w, h); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); let p = null;
  for (let i = a; i <= b; i++) { lab.draw(i / 60, { cam, bg: 'stage', person: true, post: false }); x.drawImage($lab, 0, 0, w, h); const d = x.getImageData(0, 0, w, h).data; let n = 0;
    if (p) for (let k = 0; k < d.length; k += 4) if (Math.abs(d[k] + d[k + 1] + d[k + 2] - p[k] - p[k + 1] - p[k + 2]) > 60) n++; o.push([i, n]); p = d; } return o; }"""


def _jumps(a):
    page, cam, lo, hi = a
    b = Browser(page, (400, 300))
    try:
        return b.p.evaluate(JUMPS, [read(page)["spec"]["cameras"][cam], lo, hi])
    finally:
        b.close()


def jumps(page, cams):
    """Đi từng nhịp 1/60 giây, báo nhịp nào đổi nhiều hẳn so với các nhịp quanh nó: thứ bật ra, tắt phụt, đổi hình cứng."""
    from concurrent.futures import ProcessPoolExecutor
    s = read(page)["spec"]
    lack = set(cams) - set(s["cameras"])
    if lack:
        sys.exit("Không có camera " + ", ".join(lack) + ". Có: " + ", ".join(s["cameras"]))
    lo, end = (round(v * 60) for v in s["duration"])
    cut = [lo + (end - lo) * k // 4 for k in range(5)]
    jobs = [(page, c, max(lo, cut[k] - 6), min(end, cut[k + 1] + 6)) for c in cams for k in range(4)]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(_jumps, jobs))
    for c in cams:
        n = {i: v for j, r in zip(jobs, got) if j[1] == c for i, v in r[1:]}
        bad = []
        for i, v in sorted(n.items()):
            q = sorted(n[k] for k in range(i - 6, i + 7) if k != i and k in n)
            if v > max(260, 2.6 * q[len(q) // 2]):
                bad.append(f"{i / 60:.3f} s ({v} px, quanh đó {q[len(q) // 2]})")
        print(f"{c}: {len(n)} nhịp, " + ("nhảy ở " + ", ".join(bad) + ". Chỉ cú bắn, cú chạm được phép" if bad else "không nhịp nào nhảy"))


def film(page, out, row=None):
    from PIL import Image, ImageDraw
    b = Browser(page)
    cells = b.p.evaluate("[...document.querySelectorAll('#film canvas')].map(c=>c.toDataURL('image/png'))")
    marks = b.p.evaluate("FR")
    b.close()
    if row:
        k = ("stage", "dark", "light", "grey").index(row) * 8
        cells = cells[k:k + 8]
    ims = [Image.open(io.BytesIO(base64.b64decode(c.split(",")[1]))).convert("RGB") for c in cells]
    w, h = ims[0].size
    o = Image.new("RGB", (w * 8 + 14, h * (len(ims) // 8) + (len(ims) // 8 - 1) * 2))
    for i, im in enumerate(ims):
        if i < 8:
            ImageDraw.Draw(im).text((6, 5), f"khung {marks[i]}", fill=(255, 255, 0))
        o.paste(im, (i % 8 * (w + 2), i // 8 * (h + 2)))
    o.save(out)
    print(out, o.size)


def shot(page, out, a):
    b = Browser(page)
    d = b.p.evaluate(
        "([t,cam,bg,solo,off,w,h,comp,yaw,pitch])=>{const c=comp?COMPS.find(q=>q.id===comp):null;if(comp&&!c)return null;lab.resize(w,h);lab.draw(t,{cam:c?around(c,yaw,pitch):S.cameras[cam],bg:c&&bg==='stage'?'dark':bg,person:((S.stage||{}).actors||[]).some(q=>q.shape)||(!c&&bg==='stage'),show:i=>(!c||by[i].comp===comp)&&(solo?solo.split(',').includes(i):!(off||'').split(',').includes(i))});return $lab.toDataURL('image/png')}",
        [a.t, a.cam, a.bg, a.solo, a.hide, a.width, round(a.width * 9 / 16), a.comp, a.yaw, a.pitch])
    b.close()
    if not d:
        sys.exit(f"Trang không có component {a.comp}.")
    Path(out).write_bytes(base64.b64decode(d.split(",")[1]))
    print(out)


def comp(page, cid, out):
    """Tờ duyệt một component đứng riêng: nhịp ở góc ref, sáu góc xoay, nền sáng, và ảnh ref cắt đúng vùng của nó."""
    from PIL import Image, ImageDraw
    d = read(page)
    c = next((q for q in d["spec"].get("components") or [] if q["id"] == cid), None)
    if not c:
        sys.exit(f"Trang không có component {cid}.")
    b, s = Browser(page), 300
    r = b.p.evaluate(
        "([id,s])=>{const c=COMPS.find(q=>q.id===id),ids=compLayers(c).map(l=>l.id),q=(REPORT.turns||[]).find(x=>x.id===id),[a,z]=reach(c),pic=(t,y,p,bg)=>{lab.resize(s,s);lab.draw(t,{cam:around(c,y,p),bg,person:false,show:i=>ids.includes(i)});return $lab.toDataURL('image/png')};"
        "return {beat:[.04,.14,.26,.4,.54,.68,.82,.95].map(u=>[a+(z-a)*u,pic(a+(z-a)*u,0,null,'dark')]),turn:TURNS.map(([n,y,p])=>[n,pic(q.at,y,p,'dark')]),light:pic(q.at,0,null,'light'),at:q.at,text:q.text}}", [cid, s])
    b.close()
    load = lambda u: Image.open(io.BytesIO(base64.b64decode(u.split(",")[1]))).convert("RGB")
    rows = [[(f"{t:.2f} s", load(u)) for t, u in r["beat"]], [(n, load(u)) for n, u in r["turn"]] + [("nền sáng", load(r["light"]))], []]
    for q in c.get("ref") or []:
        im = load(d["refs"][q["i"]])
        x, y, w, h = q["box"]
        cut = im.crop((x, y, x + w, y + h))
        cut.thumbnail((s, s))
        rows[2].append((f"ref {q['i'] + 1}", cut))
    rows = [q for q in rows if q]
    o = Image.new("RGB", (8 * (s + 3), len(rows) * (s + 3)), (30, 34, 40))
    for j, row in enumerate(rows):
        for i, (n, im) in enumerate(row[:8]):
            ImageDraw.Draw(im).text((6, 5), n, fill=(255, 255, 0))
            o.paste(im, (i * (s + 3), j * (s + 3)))
    o.save(out)
    print(out, "| lúc mạnh nhất", f"{r['at']:.2f} s |", r["text"])


ORBIT = [(0, 16), (60, 12), (120, 6), (200, 16), (270, 8), (0, 48)]


def orbit(page, out, times, width):
    """Cả effect ở sáu góc, mỗi giây một hàng: ngang tầm mắt, chéo, sau lưng, từ trên. Nhìn một lần là thấy tấm nào cong sẵn mà quay về camera."""
    from PIL import Image, ImageDraw
    b, w, h = Browser(page), width, round(width * 9 / 16)
    pics = b.p.evaluate(
        "([T,A,w,h])=>{lab.resize(w,h);"
        "return T.map(t=>A.map(([y,p])=>{const c={...(lab.shotAt?lab.shotAt(t):S.cameras.game||Object.values(S.cameras)[0]),rel:false},g=c.target,D=Math.hypot(...c.pos.map((v,i)=>v-g[i])),y0=Math.atan2(c.pos[0]-g[0],c.pos[2]-g[2]);y=y0+y*Math.PI/180;p*=Math.PI/180;lab.draw(t,{cam:{...c,pos:[g[0]+D*Math.sin(y)*Math.cos(p),Math.max(.15,g[1]+D*Math.sin(p)),g[2]+D*Math.cos(y)*Math.cos(p)]},bg:'stage',person:((S.stage||{}).actors||[]).length>0});return $lab.toDataURL('image/png')}))}",
        [times, ORBIT, w, h])
    b.close()
    o = Image.new("RGB", (len(ORBIT) * (w + 4), len(times) * (h + 4)))
    for j, (t, row) in enumerate(zip(times, pics)):
        for i, ((y, p), u) in enumerate(zip(ORBIT, row)):
            im = Image.open(io.BytesIO(base64.b64decode(u.split(",")[1]))).convert("RGB")
            ImageDraw.Draw(im).text((6, 5), f"{t:g} s, xoay {y}, cao {p}", fill=(255, 255, 0))
            o.paste(im, (i * (w + 4), j * (h + 4)))
    o.save(out)
    print(out)


def ramp(src, layer, out):
    """Dải màu của một lớp: u = độ xám, v = tuổi (đáy ảnh là lúc sinh). Lưu căn bậc hai của màu tuyến tính chia cho _RampMax."""
    from PIL import Image
    rows = {q["id"]: (q.get("params") or {}).get("ramp") for q in json.loads(Path(src).read_text(encoding="utf-8"))["layers"]}
    spec = {"layers": [{"id": k, "params": {"ramp": v}} for k, v in rows.items() if v and k == layer]}
    dye(spec, Path(src).parent)
    r = spec["layers"][0]["params"]["ramp"] if spec["layers"] else None
    if not r:
        sys.exit(f"{layer} không có params.ramp. Lớp có: {', '.join(k for k, v in rows.items() if v) or 'không lớp nào'}")

    def at(keys, x):
        for (a, p), (b, q) in zip(keys, keys[1:]):
            if x <= b:
                k = min(max((x - a) / (b - a), 0), 1)
                return [(m ** (1 / 2.4) * (1 - k) + n ** (1 / 2.4) * k) ** 2.4 for m, n in zip(p, q)]
        return keys[-1][1]

    w, h, ages = 256, 64, [[a, [v for c in cs for v in c]] for a, cs in r["hot"]]
    top = max(v for _, c in ages for v in c)
    im = Image.new("RGB", (w, h))
    for y in range(h):
        c = at(ages, y / (h - 1))
        stops = [[p, c[i * 3:i * 3 + 3]] for i, p in enumerate(r["pos"])]
        for x in range(w):
            im.putpixel((x, h - 1 - y), tuple(round(255 * (v / top) ** .5) for v in at(stops, x / (w - 1))))
    im.save(out)
    print(f"{out}: _RampMax = {top:g}")
    print("Dạng đầy đủ, để đổi màu theo tuổi:", json.dumps({"ramp": r}))


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n, args in (("start", ("folder", "out")), ("brief", ("folder",)), ("publish", ("src", "folder")), ("build", ("src", "out")), ("check", ("page",)), ("film", ("page", "out")), ("shot", ("page", "out")), ("comp", ("page", "id", "out")), ("orbit", ("page", "out")), ("spec", ("page", "out")), ("jumps", ("page",)), ("ramp", ("src", "layer", "out"))):
        p = sub.add_parser(n)
        for x in args:
            p.add_argument(x)
        if n == "brief":
            p.add_argument("who", nargs="?", help="ID nhóm hoặc part; bỏ trống là in hết")
        if n == "orbit":
            p.add_argument("--t", default="0.1", help="các giây cần xem, cách nhau dấu phẩy: lúc giữ, khung chạm, lúc tan")
            p.add_argument("--width", type=int, default=400)
        if n == "jumps":
            p.add_argument("--cam", default="game", help="tên camera, cách nhau dấu phẩy")
        if n == "film":
            p.add_argument("--row", choices=("stage", "dark", "light", "grey"))
        if n == "shot":
            p.add_argument("--t", type=float, default=0.1)
            p.add_argument("--cam", default="game")
            p.add_argument("--bg", default="stage", choices=("stage", "dark", "light"))
            p.add_argument("--solo", help="chỉ hiện các lớp này, cách nhau dấu phẩy")
            p.add_argument("--hide", help="tắt các lớp này")
            p.add_argument("--comp", help="chỉ hiện component này, camera quay quanh tâm của nó")
            p.add_argument("--yaw", type=float, default=0, help="độ, tính từ góc ref; đi với --comp")
            p.add_argument("--pitch", type=float, help="độ cao camera (độ); bỏ trống thì giữ như góc ref")
            p.add_argument("--width", type=int, default=1344)
    a = ap.parse_args()
    if a.cmd in ("start", "brief", "publish"):
        import start
        return start.start(a.folder, a.out) if a.cmd == "start" else start.brief(a.folder, a.who) if a.cmd == "brief" else start.publish(a.src, a.folder, packed)
    if hasattr(a, "page"):
        a.page = lone(a.page)
    if a.cmd == "build":
        build(a.src, a.out)
    elif a.cmd == "check":
        check(a.page)
    elif a.cmd == "film":
        film(a.page, a.out, a.row)
    elif a.cmd == "shot":
        shot(a.page, a.out, a)
    elif a.cmd == "comp":
        comp(a.page, a.id, a.out)
    elif a.cmd == "orbit":
        orbit(a.page, a.out, [float(v) for v in a.t.split(",")], a.width)
    elif a.cmd == "jumps":
        jumps(a.page, a.cam.split(","))
    elif a.cmd == "ramp":
        ramp(a.src, a.layer, a.out)
    else:
        unpack(a.page, a.out)


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
