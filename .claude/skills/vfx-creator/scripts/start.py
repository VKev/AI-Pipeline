"""Nối vfx-creator với trang HTML chung: lấy quyết định của các bước trước ra, đưa bản dựng vào.

  python page.py start   INPUT_DIR effect.json     nháp effect.json từ các bước Motion, Part, 3D, Texture, Animation, Màn hình
  python page.py brief   INPUT_DIR [GOM | GOM-01]  in lại các quyết định của một nhóm hoặc một part, để đọc khi vẽ
  python page.py publish effect.json INPUT_DIR     ghi bản dựng vào bước Shader, Nhịp, Ghép lớp của trang chung

Mỗi part thành một lớp cùng ID. Lớp nháp có mục "todo": build bỏ qua cho tới khi xóa mục đó, nên dựng xong nhóm nào là
publish được nhóm đó. Chỉ điền phần các bước trước đã quyết; job, enter, leave, curve và số lượng cuối cùng vẫn là việc của người dựng.
"""
import base64, hashlib, json, math, os, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "vfx-pipeline-visualization" / "scripts")]
from book import Book, respace, stop
from form3d import layers_from

load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
F = lambda x, n=3: round(float(x), n)
V = lambda p: [F(x) for x in p]
add = lambda a, b: [x + y for x, y in zip(a, b)]
sub = lambda a, b: [x - y for x, y in zip(a, b)]
mul = lambda a, k: [x * k for x in a]
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
size = lambda a: math.sqrt(dot(a, a))
unit = lambda a: mul(a, 1 / (size(a) or 1))
NOISE = {"cloud": "real-fbm", "cell": "real-worley", "vein": "real-caustic", "streak": "real-flow", "bubble": "real-worley", "blob": "real-fbm", "pixel": "noise-01", "zigzag": "noise-01",
         **{k: f"nz-{k}" for k in ("ink", "fire", "ridge", "bands", "shard", "crack", "wisp")}}    # nz-*: noise.py vẽ vào tex/ khi có part dùng
MOVE = {"converge": "converge", "burst": "burst", "recoil": "burst", "splash": "burst", "debris": "ballistic", "fall": "ballistic", "rise": "rise", "ring": "expand", "along": "scroll", "orbit": "swirl", "drift": "drift"}
WRAP = {"repeat": "Repeat", "repeat-u": "RepeatU", "clamp": "Clamp"}
MAKE = ("painted", "ramp", "noise", "shader", "mesh")


def euler(n):
    """Góc để trục đứng của mesh (y) nằm theo n, cho orient fixed: xoay quanh x rồi quanh z."""
    n = unit(n)
    return [F(math.degrees(math.asin(max(-1, min(1, n[2])))), 1), 0, F(math.degrees(math.atan2(-n[0], n[1])), 1)]


def thin(c, eps=.03):
    """Bỏ mốc curve nằm gần như thẳng hàng với hai bên, để còn sửa tay được."""
    if len(c) < 3:
        return c
    (a, x), (b, y) = c[0], c[-1]
    k, gap = max(((i, abs(v - x - (y - x) * (u - a) / ((b - a) or 1))) for i, (u, v) in enumerate(c[1:-1], 1)), key=lambda q: q[1])
    return thin(c[:k + 1], eps)[:-1] + thin(c[k:], eps) if gap > eps else [c[0], c[-1]]


def seconds(space):
    k = space.get("clock")
    if not isinstance(k, list):
        return lambda t: t

    def to(t):
        i = max(0, min(len(k) - 2, sum(t >= q[0] for q in k) - 1))
        a, b = k[i], k[i + 1]
        return a[1] + (t - a[0]) * (b[1] - a[1]) / (b[0] - a[0])
    return to


class Steps:
    """Các bước trước, tra theo ID part. need shared đã được thay bằng texture nó dùng chung."""

    def __init__(self, folder):
        b = self.b = Book(folder)
        self.parts, self.motion = b.need("parts", "motion")
        self.space = b.space()
        if not self.space or not self.space.get("items"):
            stop("trang chưa có mô phỏng 3D, chạy vfx-3d trước")
        late = b.stale()
        self.lack = [k for k in ("d3", "texture", "animation") if not b.has(k) or late.get(k, {}).get("hard")]
        of = lambda k: {q["id"]: q for q in b.get(k)["parts"]} if k not in self.lack else {}
        self.d3, self.tex, self.anim = of("d3"), of("texture"), of("animation")
        self.post = b.get("post")                                  # hiệu ứng trên cả khung hình; None là chưa phân tích
        self.lack += [] if self.post else ["post"]
        self.forms = load("vfx-3d/assets/forms.json")["forms"]
        self.words = load("vfx-texture/assets/styles.json")
        self.tech = load("vfx-animation/assets/techniques.json")
        self.sec = seconds(self.space)
        self.items = {}
        for raw, own in zip(self.space["items"], respace(self.space, None, self.parts)["items"]):
            self.items.setdefault(own["p"], []).append(raw)

    def texture(self, i):
        t = self.tex.get(i, {})
        if t.get("need") == "shared":
            return {**self.tex.get(t["share"], {}), **{k: t[k] for k in ("ramp", "shader", "why", "outline", "same") if t.get(k)}, "need": self.tex.get(t["share"], {}).get("need", "draw"), "id": t["share"]}
        return t

    def when(self, q):
        """giây sinh đầu, giây tắt cuối, đời giữa của một hạt"""
        got = [[self.sec(p[0]) for p in (a["path"][0], a["path"][-1])] for a in self.items.get(q["id"], []) if a["path"]]
        if got:
            return min(a for a, _ in got), max(z for _, z in got), sorted(z - a for a, z in got)[len(got) // 2]
        a, _, z = q.get("clock") or [1, 1, len(self.parts["files"])]
        a, z = self.sec(a - 1), self.sec(z - 1)
        return a, max(z, a + .1), max(z - a, .1)


def brief(folder, who=None):
    s = Steps(folder)
    for g in s.parts["groups"]:
        mine = [q for q in s.parts["parts"] if q["group"] == g["id"] and (not who or who in (g["id"], q["id"]))]
        if not mine:
            continue
        c = next((c for c in s.space["components"] if c["id"] == g["id"]), {})
        print(f"\n== {g['id']} {g['name']} | gắn ở {c.get('anchor')} {c.get('at')} | {c.get('mode', '')}: {c.get('why', '')}")
        for v in s.space.get("vectors") or []:
            if v["id"] in (c.get("force") or []) or c.get("anchor") in (v.get("anchor"), v.get("to")):
                print(f"   lực {v['id']} {v.get('name', '')}: {v.get('kind')} lúc {v.get('time')} s")
        for q in mine:
            i, (a, z, life) = q["id"], s.when(q)
            d, t, m = s.d3.get(i, {}), s.texture(i), s.anim.get(i, {})
            print(f"\n{i} {q['name']} | {a:.2f}–{z:.2f} s, mỗi hạt {life:.2f} s × {len(s.items.get(i, [])) or d.get('count', 1)} | thứ tự {q.get('order')}, {q.get('blend')}")
            print("  động   ", q.get("motion"))
            if d:
                print("  3D     ", s.forms[d["form"]]["name"], d.get("size"), "|", d["why"], "| xoay:", d.get("turn", ""))
            if t:
                look = f"{s.words['styles'][t['style']]['name']}, {s.words['shapes'][t['shape']]}, ô {t.get('cell')} lưới {t.get('grid')}, {t.get('wrap')}, chảy {t.get('flow')}" if t.get("style") else ""
                print("  texture", s.words["needs"][t["need"]][0], f"({t['id']})", look)
                for k in ("outline", "stroke"):
                    if t.get(k):
                        print("          ", t[k])
                if t.get("tones"):
                    print("           xám:", ", ".join(f"{v} {w}" for v, w in t["tones"]), "| dải màu", t.get("ramp"))
                for k, how in t.get("shader") or []:
                    print("  shader ", s.words["shader"][k][0], "→", how)
            for x in m.get("tech") or []:
                print("  anim   ", s.tech[x["id"]]["name"], {k: v for k, v in x.items() if k not in ("id", "how")}, "|", x.get("how", ""))
            if m:
                print("           nhiễu", m.get("noise") or "không", "| họ", m.get("family") or "tự chọn", "| thân:", m.get("body", ""))
            for x in q.get("painted") or []:
                print("  nét vẽ ", x["how"])


def actors(space):
    """Vật cứng ở bước Motion → khối trên sân. Que mảnh gắn vào khối gần nó nhất. Sàn đã có sẵn trong trang."""
    out, rods, main = [], [], next((v for v in space.get("vectors") or [] if v.get("main")), None)
    push = unit(sub(space["anchors"][main["to"]], main["at"])) if main and main.get("to") in space["anchors"] else (main or {}).get("dir") or [1, 0, 0]
    for q in space.get("solids") or []:
        k = q["look"]
        if q["shape"] == "capsule":
            a, b = sorted((k["a"], k["b"]), key=lambda p: p[1])
            if k["r"] < .1:
                rods.append((q, a, b, k["r"]))
                continue
            e = {"shape": "capsule", "foot": [F(a[0]), F(max(0, a[1] - k["r"])), F(a[2])], "height": F(b[1] - a[1] + 2 * k["r"]), "radius": F(k["r"])}
        elif q["shape"] == "sphere":
            e = {"shape": "sphere", "foot": [F(k["c"][0]), F(k["c"][1] - k["r"]), F(k["c"][2])], "height": F(2 * k["r"]), "radius": F(k["r"])}
        elif q["shape"] == "box":
            x, y, z = k["half"]
            e = {"shape": "box", "foot": [F(k["c"][0]), F(k["c"][1] - y), F(k["c"][2])], "height": F(2 * y), "radius": F(x), "depth": F(2 * z), "face": V(k["z"])}
        else:
            continue
        behind = main and dot(sub(e["foot"], main["at"]), push) < .5 * dot(sub(space["anchors"].get(main.get("to"), add(main["at"], push)), main["at"]), push)
        e = {"id": q["id"], **e}
        e.setdefault("face", V(unit([push[0] * (1 if behind else -1), 0, push[2] * (1 if behind else -1)])))
        e["color"] = [.38, .42, .58] if behind else [.55, .38, .34]
        track = []
        for j in sorted(q.get("jolt") or [], key=lambda j: j["time"]):   # bị xô một quãng rồi về, theo chiều lực chính
            t, d, far = j["time"], mul([push[0], 0, push[2]], j["dist"] * (-1 if behind else 1)), j.get("settle") or .35
            if not track or t > track[-1][0]:
                track += [[F(t), [0, 0, 0]], [F(t + .05), V(d)], [F(t + .05 + far), [0, 0, 0]]]
        if track:
            e["move"] = [[min(0, F(track[0][0] - 1)), [0, 0, 0]], *track]
        out.append(e)
    for q, a, b, r in rods:
        if not out:
            continue
        o = min(out, key=lambda e: size(sub([e["foot"][0], 0, e["foot"][2]], [a[0], 0, a[2]])))
        f = unit([o["face"][0], 0, o["face"][2]])
        right = cross(f, [0, 1, 0])
        own = lambda p: V([dot(sub(p, o["foot"]), right), p[1] - o["foot"][1], dot(sub(p, o["foot"]), f)])
        o.setdefault("parts", []).append({"from": own(a), "to": own(b), "radius": F(r)})
    return out


def layer(s, q, order):
    """Một part thành một lớp nháp. Trả None khi bước 3D nói nó không có hình riêng."""
    i = q["id"]
    d, t, m = s.d3.get(i, {}), s.texture(i), s.anim.get(i, {})
    form = d.get("form") or "sprite"
    if s.forms[form]["kind"] == "none" or q.get("carrier") in ("warp", "screen") or (q.get("light") or {}).get("kind") == "mirror":
        return None
    (t0, t1, one), items = s.when(q), s.items.get(i, [])
    many = d.get("place") == "particles" and bool(items) or not d and len(items) > 3
    long, wide = d.get("size") or [.3, .3]
    A = add(s.space["anchors"].get(d.get("anchor")) or next((c["at"] for c in s.space["components"] if c["id"] == q["group"]), [0, 1, 0]), d.get("offset") or [0, 0, 0])
    B = add(s.space["anchors"][d["to"]], d.get("toOffset") or [0, 0, 0]) if d.get("to") in s.space["anchors"] else None
    ax = unit(sub(B, A)) if B else unit(d["axis"]) if d.get("axis") else [0, 1, 0]
    need, solid = t.get("need", "shader" if (q.get("surface") or [""])[0] == "shader" else "draw"), form in ("solid", "prop")
    todo, own = ["job, enter, leave"], (t.get("id") or i).lower()
    main = "white" if solid or need in ("shader", "none") else t.get("stock") if need == "stock" and t.get("stock") else own
    if main == own:
        todo.append(f"vẽ texture {own}")
    if need == "stock" and not t.get("stock"):
        main = NOISE.get(m.get("noise"), "real-fbm")
    strip = form in ("strip", "trail")
    moves = {x["id"] for x in m.get("tech") or []} & {"pan", "sweep", "dissolve", "wipe"}
    fam = m.get("family") or ("erosion" if moves else "simple")
    fam = "solid" if solid else "trail" if form == "trail" and many else "energy" if strip else "simple" if need == "shader" else "erosion" if fam in ("energy", "trail", "solid") and moves else "simple" if fam in ("energy", "trail", "solid") else fam
    tex, P, L = {"main": main, "erode": "white", "mask": "white", "warp": "white"}, {}, {}
    noise = NOISE.get(m.get("noise"), "real-fbm")
    tones = t.get("ramp") or []
    lum = [sum(int(h[k:k + 2], 16) * w for k, w in ((1, .299), (3, .587), (5, .114))) for _, h in tones]
    phase = "lóe" if t1 - t0 <= .25 else "tàn dư" if t0 >= .7 * s.space.get("end", t1) else "thân"
    tier = "tối" if lum and max(lum) < 105 else "lõi" if lum and min(lum) > 170 else "thân"
    L.update(id=i, name=q["name"], job="", comp=q["group"], phase=phase, tier=tier, group="main", order=order, family=fam, mesh="quad", orient="billboard",
             blend="opaque" if solid else "add" if "add" in str(q.get("blend")) else "alpha", tex=tex, hdr=[1, 1, 1], enter="", leave="", motion=[])
    # chỗ đứng, hướng
    if many:
        # dạng do bước 3D quyết, đường đi và tỉ lệ to nhỏ giữa các hạt do bước Motion quyết
        as_ = "bolt" if form == "strip" and all(a.get("line") for a in items) else "ribbon" if form == "strip" else "dot"
        got = layers_from([{**a, "shape": as_, "n": None} for a in items], s.sec, i)[0]
        note, k = got.pop("motion3d", ""), "size" if as_ == "dot" else "wid"
        mid = sorted(p[k] for p in got["emit"]["points"])[len(items) // 2] or 1
        for p in got["emit"]["points"]:
            p[k] = F((long if k == "size" else wide) * max(.4, min(2.5, p[k] / mid)))
        for k in ("alphaCurve", "sizeCurve"):
            if k in got:
                got[k] = thin(got[k])
        L.update(got)
        if form in ("streak", "spike", "sprite", "card", "bulge", "upright", "solid"):
            L["orient"] = {"streak": "velocity", "spike": "velocity", "sprite": "billboard", "card": "billboard", "bulge": "billboard", "upright": "upright", "solid": d.get("orient") if d.get("orient") in ("velocity", "random", "along") else "random"}[form]
            for p in L["emit"]["points"]:
                if "track" in p and form in ("streak", "spike"):
                    p["len"] = p.pop("size")
                    p["wid"] = F(p["len"] * wide / long)
        if form == "trail":
            L.update(mesh="ribbon", orient="billboard", trail=.15)
            for p in L["emit"]["points"]:
                p["wid"] = F(p.pop("size") * wide / long)
        L.update(delay=0, life=1, hint=note)
    else:
        L.update(delay=F(max(0, t0)), life=F(max(t1 - t0, min(m.get("life") or 0, s.space.get("end", 1e9) - t0), .05)), size=F(max(long, wide)), emit={"points": [{"at": V(A)}]})
        L.update(sizeCurve=[[0, .3], [.06, 1], [1, 1.04]], alphaCurve=[[0, 0], [.05, 1], [.8, 1], [1, 0]])
        if d.get("count", 1) > 1:
            L.update(count=d["count"], emit={"at": V(A), "r": d.get("spread") or F(long / 2)})
            todo.append("đặt từng tấm bằng form3d.py make, hoặc giữ rải ngẫu nhiên")
        if strip and B:
            P3, n = [V(add(A, mul(sub(B, A), k / 15))) for k in range(16)], len(q.get("members") or [])
            L.update(mesh="path", emit={"points": [{"path": P3, "wid": F(wide)}]}, head=[[0, 0], [.04, 1.02], [1, 1.02]], tail=[[0, 0], [.92, 0], [1, 1]])
            L.pop("size"), L.pop("sizeCurve")
        elif form == "spike":
            L.update(orient="radial", pivot=[.5, 0])
            L["emit"] = {"at": V(A), "points": [{"to": V(add(A, mul(ax, long))), "len": F(long), "wid": F(wide)}]} if d.get("count", 1) == 1 else {**L["emit"], "pitch": [-60, 80]}
            todo.append("chia hướng từng gai bằng form3d.py make burst hoặc strike")
        elif form == "upright":
            L.update(orient="upright", pivot=[.5, 0])
        elif form == "streak":
            L.update(orient="velocity")
    if form in ("card", "bulge"):                                             # quay về camera: billboard, xếp lớp để xoay thấy xô lệch
        todo.append("card: tách hình thành 2–3 nhóm, mỗi nhóm một điểm at lệch sâu 5–15% bề rộng, bù size theo độ sâu" if form == "card" else "bulge: dựng mesh vòm nông, orient billboard, bụng +z về phía mắt")
    if form in ("ring", "disc"):
        flat = form == "disc" or t.get("wrap") != "repeat-u"
        L.update({"mesh": "quad", "orient": "face", "axis": V(ax)} if flat else {"mesh": "flat-ring-narrow", "orient": "fixed", "euler": euler(ax)})
    elif form == "ground":
        L.update(mesh="flat-ring" if t.get("wrap") == "repeat-u" else "plane", orient="ground", lift=.02)
    elif form in ("tube", "cone", "helix", "cross", "flower", "dome", "wall", "arc"):
        L.update(mesh={"tube": "tube", "cone": "cone", "helix": "helix", "cross": "cross-planes", "flower": "cross-planes", "dome": "sphere" if ax != [0, 1, 0] else "dome", "wall": "wall-ring-straight", "arc": "arc-flat"}[form], orient="fixed", euler=euler(ax))
        if form in ("tube", "cone", "helix"):
            length = size(sub(B, A)) if B else long
            L.update(scale3=V([wide, length, wide]), size=1)
            L["emit"] = {"points": [{"at": V(add(A, mul(ax, length / 2)))}]}
    elif solid:
        L.update(mesh="ice" if form == "solid" else own)
        if L["orient"] == "billboard":
            L["orient"] = "fixed"
        if form == "prop" and not d.get("mesh"):
            todo.append(f"dựng mesh/{own}.obj")
    if d.get("mesh") and L["mesh"] not in ("path", "ribbon"):
        L["mesh"] = d["mesh"]
    if form == "sprite" and need != "shader":
        L["sort"] = True
    # ô texture
    g = t.get("grid") or [1, 1]
    if g[0] * g[1] > 1 and main == own:
        L["frame"] = {"grid": g, "frames": g[0] * g[1], "pick": True}
    if t.get("cell") and L["mesh"] == "quad" and "scale3" not in L and L["orient"] in ("billboard", "upright", "face"):
        w, h = t["cell"]
        L["aspect"] = [F(w / max(w, h)), F(h / max(w, h))]
    if main != "white":
        L["wrap"] = {"main": WRAP.get(t.get("wrap"), "Clamp")}
    if L["mesh"] == "path" and main != "white":
        L["uv"] = "stroke" if t.get("wrap", "clamp") == "clamp" else "even"
    # màu và việc của shader
    if tones and not solid:
        if main == "white":
            P.update(fall=3)
            L["hdrHex"] = tones[-1][1]
        else:
            P["ramp"] = tones
    elif solid and tones:
        L["hdrHex"] = tones[len(tones) // 2][1]
    jobs = dict(t.get("shader") or [])
    if "halo" in jobs and fam in ("simple", "energy") and main != "white":
        P["halo"] = [.08, .35]
        L["halo"] = tones[len(tones) // 2][1] if tones else "#ffffff"
    if "blur" in jobs and fam in ("simple", "energy"):
        P["blur"] = .01
    if "fresnel" in jobs and fam == "gradient":
        P["fres"] = [.35, .95, .6, 0]
    # texture tự đổi
    for x in m.get("tech") or []:
        k, c, u = x["id"], x.get("curve"), (x.get("dir") or "u+")
        sign = -1 if u[1] == "+" else 1                          # UV lùi thì hình đi tới
        if k == "pan":
            v = [F(sign * x["speed"]), 0] if u[0] == "u" else [0, F(sign * x["speed"])]
            a = P.setdefault("panWarpMain" if x.get("slot", "main") in ("main", "warp") else "panErodeMask", [0, 0, 0, 0])
            o = {"main": 2, "warp": 0, "erode": 0, "mask": 2}[x.get("slot", "main")]
            a[o:o + 2] = v
        elif k == "strata":
            todo.append("nhiều tầng: chép lớp này ra " + ", ".join(f"{q['name']} ({q['speed']:g}×)" for q in x["layers"]) + ". Mỗi tầng một texture có khoảng hở, cùng mesh; mặt phễu thì chung shell.grip và rib, khác shell.flow, climb, lift; ống và vòm thì khác params.panWarpMain và scale3 nhích 1–2%")
        elif k == "sweep":
            if L["mesh"] == "path":
                L.update(head=[[0, 0], [.55, 1.05], [1, 1.05]], tail=[[0, 0], [.4, 0], [1, 1]])
            elif fam == "erosion":
                a, z = x.get("from", -1), x.get("to", 1)
                L["dpz"] = [[p, F(a + (z - a) * v)] for p, v in c]
                P["scroll"] = [sign, 0, 0, 0] if u[0] == "u" else [0, sign, 0, 0]
            else:
                todo.append(f"quét UV cần họ erosion hoặc mesh path, lớp đang là {fam}")
        elif k == "dissolve":
            tex["erode"] = noise
            L["dpx"] = c
            if fam == "erosion":
                P["erosion"] = [0 if x.get("hard") else 1, 1, 1, 0]
            elif fam == "gradient":
                P["melt"] = [.08 if x.get("hard") else .2, .45, .55, .45]
        elif k == "warp":
            tex["warp"] = noise
            P["warp"] = [x.get("amount") or .1, 1, 1, 0]
        elif k == "flow":
            tex["warp"] = noise
            if fam in ("simple", "flipbook"):                     # chỉ họ gradient cuộn được ruột; nó cũng chạy được ô flipbook
                fam = L["family"] = "gradient"
            elif fam != "gradient":
                todo.append(f"cuộn ruột cần họ gradient, lớp đang là {fam}")
            if x.get("swirl"):
                P["curl"] = [F(x.get("amount") or .15), 1, 2, .1]
            else:
                P["flow"] = [F(x.get("amount") or .15), 1.5, .15]     # đúng số của bước Animation, tính theo bề rộng ô
        elif k == "flipbook":
            n = x.get("frames") or x["grid"][0] * x["grid"][1]
            L["frame"] = {"grid": x["grid"], "frames": n, "run": x["run"], "blend": True} if x.get("run") else {"grid": x["grid"], "frames": n, "fps": x.get("fps") or 15}
        elif k == "flicker":
            L.setdefault("frame", {"grid": g, "frames": g[0] * g[1]})["pick"] = True
            todo.append("nháy dáng: chia thành nhiều hạt đời 1–3 khung, sinh lệch nhau")
        elif k == "ramp" and tones:
            todo.append("đổi màu theo tuổi: đổi params.ramp sang dạng {pos, hot, cool} (page.py ramp in giúp)")
        elif k == "wipe":
            if L["mesh"] == "path":
                L["head"] = [[p, F(v * 1.04)] for p, v in c]
            else:
                tex["erode"] = own + "-order"
                L["dpx"] = c
                todo.append(f"vẽ ảnh thứ tự {own}-order (tối là hiện trước)")
        elif k == "morph":
            todo.append("biến hình: vẽ dáng đầu vào ô tex.from, khai morph")
        if x["id"] in ("pan", "strata", "sweep", "dissolve", "wipe"):
            L["motion"].append({"pan": "scroll", "strata": "scroll", "sweep": "scroll", "dissolve": "erode", "wipe": "sweep"}[x["id"]])
    laws = [a.get("law") for a in items]
    if laws and (k := MOVE.get(max(set(laws), key=laws.count))):
        L["motion"].insert(0, k)
    L["motion"] = list(dict.fromkeys(L["motion"]))[:3]
    if P:
        L["params"] = P
    for k in ("hdrHex", "halo"):
        if k in L:                                                # màu trên màn hình → số HDR của runtime
            from page import shades
            c = [F(x) for x in shades.linear(shades.rgbs([L.pop(k)])[0])]
            if k == "halo":
                P["haloColor"] = c
            else:
                L["hdr"] = c
    return {"id": L.pop("id"), "todo": "; ".join(todo), **L}


def lamps(s):
    """Đèn của bước 3D → lights của runtime. Runtime có bốn đèn điểm, nên đèn dạng vạch thành hai điểm khi còn chỗ."""
    from page import shades
    rows, out = s.space.get("lights") or [], []
    room = 4 - len(rows)
    for q in rows:
        tone = next((r[len(r) // 2][1] for i in q["from"] if (r := s.texture(i).get("ramp"))), "#ffffff")
        c = shades.linear(shades.rgbs([tone])[0])
        a, top, z = q["time"]
        spots = [q["at"]] if not q.get("to") else [add(q["at"], mul(sub(q["to"], q["at"]), u)) for u in ((.25, .75) if room > 0 else (.5,))]
        room -= len(spots) - 1
        # runtime sáng theo 1 / (1 + d²·k), không nhân góc chiếu: nửa sáng ở r khi 1/k = r² − h². r nhỏ hơn h thì không tới được, lấy hẹp nhất mà chân đèn chưa tắt
        h, wide = q["height"], min(20, max(.5 * q["height"] ** 2, q["reach"] ** 2 - q["height"] ** 2, .1))
        hot = (1 + h * h / wide) / len(spots)                               # chân đèn luôn sáng thêm đúng một lần màu của mặt đó
        for n, P in enumerate(spots):
            out.append({"id": q["id"] + (f".{n + 1}" if len(spots) > 1 else ""), "at": V(P), "hdr": [F(hot * x / max(max(c), 1e-3)) for x in c], "curve": [[F(max(0, a - .01)), 0], [F(max(a, min(top, z) - .01)), 1], [F(max(top, z)), 0]],
                        "k": F(1 / wide)})
    return out[:4]


def screen(post):
    """Bước Màn hình → post, shake, bloom của effect.json, và lời nhắc cho thứ runtime không tự làm (khựng, chậm nhịp)."""
    out, say, punch = {}, [], None
    for q in (post or {}).get("effects") or []:
        p, at = q["params"], {"at": q["at"]} if isinstance(q.get("at"), list) else {"center": q.get("center") or [.5, .5]}
        if q["run"] == "post":
            out.setdefault("post", []).append({"id": q["id"], "kind": q["kind"], "name": q["name"], "curve": q["curve"], **({"hold": True} if q.get("hold") else {}), **at, **p})
        elif q["kind"] == "bloom":
            out["bloom"] = p["amount"]
        elif q["kind"] == "shake":
            out.setdefault("shake", []).append({"at": q["t0"], "amp": p["amp"], "life": F(max(.05, q["t1"] - q["t0"])), "freq": p["freq"], "id": q["id"]})
        elif q["kind"] == "zoom":
            punch = {"at": q["t0"], "life": F(max(.05, q["t1"] - q["t0"])), "punch": p["amount"]}
        else:
            say.append(f"{q['name']} ({', '.join(f'{k} {v}' for k, v in p.items())}) lúc {q['t0']} s: việc của đồng hồ trận đấu, bản web không chạy")
    if punch:
        out.setdefault("shake", []).append({"amp": 0, "freq": 1, **punch})
    if len(out.get("shake", [])) == 1:
        out["shake"] = out["shake"][0]
    return out, say


def start(folder, out):
    s, out = Steps(folder), Path(out)
    if out.exists():
        sys.exit(f"{out} đã có, không ghi đè. Sửa tiếp tệp đó hoặc chọn tên khác.")
    if s.lack:
        need = {"d3": "vfx-3d", "texture": "vfx-texture", "animation": "vfx-animation", "post": "vfx-parts (screen.py)"}
        print("Chưa có bước", ", ".join(need[k] for k in s.lack) + ": nháp sẽ đoán phần đó. Nên chạy đủ rồi mới dựng.")
    sp, end, cam = s.space, s.space.get("end") or 2, s.space["camera"]
    mid = mul([sum(c["at"][k] for c in sp["components"]) for k in range(3)], 1 / len(sp["components"]))
    far = size(sub(cam["pos"], mid))
    eye = lambda yaw, up: [F(mid[0] + far * math.sin(math.radians(yaw)) * (1 - .6 * (up > .5))), F(mid[1] + far * up), F(mid[2] + far * math.cos(math.radians(yaw)) * (1 - .6 * (up > .5)))]
    cams = {"game": {"name": "Camera ref", "pos": cam["pos"], "target": cam["target"], "vfov": cam["vfov"]}}
    for k, name, yaw, up in (("ben", "Nhìn ngang", 90, .12), ("sau", "Từ phía sau", 180, .2), ("tren", "Từ trên", 0, .95)):
        cams[k] = {"name": name, "pos": eye(yaw, up), "target": V(mid), "vfov": cam["vfov"]}
    layers, folded = [], []
    for n, q in enumerate(sorted(s.parts["parts"], key=lambda q: q.get("order", 0))):
        L = layer(s, q, n + 1)
        layers.append(L) if L else folded.append(q)
    has = {L["id"]: L for L in layers}
    comps, detail, change = [], [], []
    for g in s.parts["groups"]:
        c = next((c for c in sp["components"] if c["id"] == g["id"]), None)
        mine = [q for q in s.parts["parts"] if q["group"] == g["id"]]
        if not c or not any(q["id"] in has for q in mine):
            continue
        w = [s.when(q) for q in mine]
        box = [[(b["union"][i]) for b in mine if b.get("union") and b["union"][i]] for i in range(len(s.parts["files"]))]
        ref = [{"i": i, "box": [int(min(b[0] for b in B)), int(min(b[1] for b in B)), int(max(b[0] + b[2] for b in B) - min(b[0] for b in B)), int(max(b[1] + b[3] for b in B) - min(b[1] for b in B))]} for i, B in enumerate(box) if B]
        comps.append({"id": g["id"], "name": g["name"], "at": V(c["at"]), "axis": V(c.get("axis") or [0, 1, 0]), "radius": F(max(.2, c.get("radius") or 1)), "when": [F(max(0, min(a for a, _, _ in w)), 2), F(min(end, max(z for _, z, _ in w)), 2)],
                      "shape": next((str(q["form"]) for q in mine if q.get("form")), ""), "ref": ref})
        if c.get("mode") == "remake":
            change.append({"comp": g["id"], "ref": "Hướng và đường bay vẽ phẳng trong ảnh", "now": "Dựng lại trong 3D theo lực ở bước Motion", "why": c.get("why", "")})
    for q in s.parts["parts"]:
        t, home = s.texture(q["id"]), q["id"] if q["id"] in has else s.d3.get(q["id"], {}).get("into")
        kind = (q.get("surface") or [""])[0]
        kind = {"shader": "shader", "none": "mesh", "stock": "noise"}.get(t.get("need")) or (kind if kind in MAKE else "painted")
        base = {"id": q["id"], "comp": q["group"], "what": q["name"]}
        detail.append({**base, "style": q.get("style") or t.get("stroke") or q.get("texture") or "", "make": kind, "layers": [home]} if home in has else {**base, "why": s.d3.get(q["id"], {}).get("why") or "Không có hình riêng"})
        for n, p in enumerate(q.get("painted") or []):
            if home in has:
                detail.append({"id": f"{q['id']}/{n + 1}", "comp": q["group"], "what": ", ".join(p["ids"]), "style": p["how"], "make": "painted", "layers": [home]})
    beats = sorted({F(max(0, f["time"][0] if isinstance(f.get("time"), list) else f.get("time") or 0), 2) for f in sp.get("forces") or []}) or [0]
    marks = sorted({round(t * 30) for b in beats for t in (b, b + .07)} | {round(end * 30 * k / 8) for k in range(1, 8)})
    while len(marks) > 8:                                         # bỏ mốc sát hàng xóm nhất tới khi còn tám khung
        marks.pop(min(range(1, len(marks) - 1), key=lambda k: marks[k + 1] - marks[k - 1]))
    pics, refs = s.b.get("images") or [], []
    out.parent.mkdir(parents=True, exist_ok=True)
    (out.parent / "ref").mkdir(exist_ok=True)
    for i, im in enumerate(pics):
        head, data = im["src"].split(",", 1)
        f = out.parent / "ref" / f"{i + 1}.{re.search(r'image/(\w+)', head)[1].replace('jpeg', 'jpg')}"
        f.write_bytes(base64.b64decode(data))
        refs.append({"file": f"ref/{f.name}", "t": F(s.sec(i))})
    over, remind = screen(s.post)
    owned = {i: q for q in (s.post or {}).get("effects") or [] for i in q.get("parts") or []}
    for d in detail:
        if d["id"] in owned and "layers" not in d:
            d["why"] = f"Hiệu ứng màn hình {owned[d['id']]['id']}, chạy ở post"
    styles = [s.texture(q["id"]).get("style") for q in s.parts["parts"]]
    spec = {"title": s.parts["title"], "situation": "", "style": "stylized" if sum(x in ("brush", "cel", "line", "flat") for x in styles) > len(styles) / 4 else "", "fps": 30, "duration": [0, F(end, 2)],
            "film": marks, "bloom": .045, **over, "groups": [{"id": "main", "name": s.parts["title"], "at": 0}], "cameras": cams, "stage": {"actors": actors(sp)}, "components": comps, "refs": refs, "layers": layers, **({"lights": lit} if (lit := lamps(s)) else {}), "details": detail, "changes": change,
            "notes": [*([f"Camera suy từ ảnh: {cam['why']}"] if cam.get("why") else []), *remind], "review": []}
    if cam.get("shots"):          # nhiều góc máy: target nằm ngang tầm effect của đoạn đó, để xoay thì effect ở giữa
        spec["shots"] = []
        for q in cam["shots"]:
            near = [c["at"] for c in sp["components"] if c.get("shot") == q["id"]] or [mid]
            m = mul([sum(p[k] for p in near) for k in range(3)], 1 / len(near))
            deep = sum(a * b for a, b in zip(sub(m, q["pos"]), q["f"]))
            spec["shots"].append({"id": q["id"], "name": q["name"], "time": q["time"], "pos": q["pos"], "target": [round(a + b * deep, 4) for a, b in zip(q["pos"], q["f"])], "vfov": q["vfov"], "grid": q.get("grid")})
        spec["cameras"]["game"].update({k: spec["shots"][0][k] for k in ("pos", "target", "vfov")})
    out.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    fresh = sorted({v[3:] for L in layers for v in L["tex"].values() if v.startswith("nz-")} - {f.stem[3:] for f in (out.parent / "tex").glob("nz-*.png")})
    if fresh:
        from noise import make
        make(fresh, out.parent / "tex")
    print(f"{out}: {len(layers)} lớp nháp trong {len(comps)} component, {len(spec['stage']['actors'])} khối trên sân, {len(refs)} ảnh ref, {len(detail)} dòng kiểm kê, {len(over.get('post', []))} hiệu ứng màn hình")
    if folded:
        print("Không thành lớp riêng (bước 3D nói vẽ chung hoặc là ánh sáng):", ", ".join(q["id"] for q in folded))
    for g in comps:
        print(f"\n{g['id']} {g['name']} {g['when']} s")
        for L in layers:
            if L["comp"] == g["id"]:
                print(f"  {L['id']:10} {L['family']:8} {L['mesh']:12} {L['orient']:9} | {L['todo']}")
    print("\nĐiền situation, rồi làm từng component: xong lớp nào thì xóa mục todo của lớp đó.")


def publish(src, folder, pack_spec):
    """Bản dựng → bước creator của trang chung."""
    from likeness import own_tex, plan, ungraded, whole
    b, raw = Book(folder), json.loads(Path(src).read_text(encoding="utf-8"))
    late = ungraded(raw, Path(src).parent)
    if late:
        sys.exit("Chưa đưa lên trang được:\n  " + "\n  ".join(late))
    from form3d import facing
    from angles import shots, unseen
    turned = [f"{l['id']} {l.get('name', '')}: {why}" for hard, l, why in facing(raw, Path(src).parent) if hard and not l.get("faceNote")]
    if turned:
        sys.exit("Chưa đưa lên trang được, đổi góc camera là sai (sửa hình, hoặc ghi faceNote nói vì sao game không bao giờ thấy góc đó):\n  " + "\n  ".join(turned))
    stop, weak = unseen(raw)
    if stop:
        sys.exit("Chưa đưa lên trang được, phải soi mọi góc trước (references/angles.md):\n  " + "\n  ".join(stop))
    for t in plan(raw, folder, own_tex(src)):
        print("LỆCH", t)
    data = pack_spec(src)
    bad = [r for r in raw.get("regions") or [] if not r["ok"]]
    data["spec"]["review"] = [q for q in data["spec"].get("review") or [] if not str(q.get("line", "")).startswith("So ref: ")] + [{"line": f"So ref: {r.get('name') or r['id']}", "ok": r["ok"], "text": f"Giống: {r['same']} Khác: {r['off']}" + (f" Đo ref / dựng: {r['measured']}." if r.get("measured") else "")} for r in raw.get("regions") or []]
    data["spec"]["review"] = [q for q in data["spec"]["review"] if q["line"] not in {w["line"] for w in whole(raw)}] + whole(raw)
    if bad:
        print("CHƯA ĐẠT so với ref:", ", ".join(r["id"] for r in bad))
    data["spec"]["angles"] = [shots(q, Path(src).parent) for q in raw["angles"]]
    if weak:
        print("CHƯA ĐẠT ở góc:", ", ".join(weak))
    data["runtime"] = (ROOT / "vfx-creator" / "assets" / "web" / "runtime.js").read_text(encoding="utf-8")
    pics = b.get("images")
    if pics and len(pics) == len(data.get("refs") or []):
        data["refs"] = None                                       # ảnh ref đã nằm trong trang, không nhúng lần hai
    b.put("creator", data)
    b.save()


def built(folder):
    """Bước creator trong trang chung → dữ liệu như trang rời của skill này."""
    d = dict(Book(folder).need("creator"))
    if not d.get("refs"):
        d["refs"] = [q["src"] for q in Book(folder).get("images") or []]
    run = d.pop("runtime")
    return d, run


def scratch(text):
    f = Path(tempfile.gettempdir()) / "vfx-page" / (hashlib.sha1(text.encode("utf-8")).hexdigest()[:16] + ".html")
    f.parent.mkdir(exist_ok=True)
    if not f.exists():
        f.write_text(text, encoding="utf-8", newline="\n")
    return f
