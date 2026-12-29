"""Bước Màn hình: hiệu ứng chạy trên cả khung hình (tách màu, chớp, âm bản, rung, nhòe, nhiễu rìa, tông cảnh…).

  python post.py init    INPUT_DIR post.json [--measure m.json]   đo ảnh ref, ghi nháp: cái đo thấy thành hiệu ứng, cái không thấy chờ lý do bỏ
  python post.py plan    INPUT_DIR post.json                      lấy bản đang có trong trang ra để sửa
  python post.py check   INPUT_DIR post.json                      soát, không ghi gì
  python post.py render  INPUT_DIR post.json                      soát rồi ghi vào trang chung
  python post.py compare INPUT_DIR ANH.png [--only FX1,FX2]       ảnh sạch | mẫu chạy trên trang | ref, kèm số đo của mẫu và của ref

Đo từng khung của video: measure.py. compare cần Playwright và Chrome hoặc Edge.
"""
import argparse, base64, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parent / "vfx-pipeline-visualization" / "scripts"))
sys.path.insert(0, str(HERE / "scripts"))
from book import Book, stop

VOC = json.loads((HERE / "assets" / "effects.json").read_text(encoding="utf-8"))
KINDS = VOC["kinds"]
FLASH = {k for k, v in KINDS.items() if v.get("flash")}
R = lambda v, n=4: round(float(v), n)


def simplify(p, tol=.05, most=8):
    """bớt điểm của một đường gấp khúc [[t, k], …], giữ hai đầu và các đỉnh"""
    if len(p) < 3:
        return p
    keep = {0, len(p) - 1}
    while len(keep) < most:
        q = sorted(keep)
        far = (0, None)
        for a, b in zip(q, q[1:]):
            for i in range(a + 1, b):
                k = p[a][1] + (p[b][1] - p[a][1]) * (p[i][0] - p[a][0]) / ((p[b][0] - p[a][0]) or 1)
                far = max(far, (abs(p[i][1] - k), i))
        if far[1] is None or far[0] < tol:
            break
        keep.add(far[1])
    return [p[i] for i in sorted(keep)]


def project(space, P, t=None):
    c = space["camera"]
    shots = c.get("shots") or []                                  # video cắt cảnh: góc máy đang chạy ở giây t
    if shots:
        c = {**c, **(next((k for k in reversed(shots) if k["time"][0] - .001 <= (t or 0)), shots[0]))}
    v = [a - b for a, b in zip(P, c["pos"])]
    d = lambda k: sum(a * b for a, b in zip(v, c[k]))
    z = d("f")
    w, h = c["size"]
    return [R(.5 + d("r") / z * c["focal_px"] / w), R(.5 - d("u") / z * c["focal_px"] / h)] if z > .01 else None


def around(forces, t):
    """lực gần giây t nhất"""
    q = [(abs((f.get("peak") or (f["time"][0] if isinstance(f.get("time"), list) else f.get("time") or 0)) - t), f) for f in forces]
    return min(q, key=lambda x: x[0], default=(9, None))


def forces_of(b):
    sp = b.space() or {}
    out = []
    for v in sp.get("vectors") or []:
        pk = v.get("peaks") or [v.get("peak")] if v.get("peak") is not None or v.get("peaks") else [v["time"][0] if isinstance(v.get("time"), list) else v.get("time") or 0]
        out += [{"id": v["id"], "name": v["name"], "anchor": v.get("anchor") or v.get("on"), "time": v.get("time"), "peak": x} for x in pk if x is not None]
    return out, sp


def screens(b):
    """part mà bước 3D gọi là ánh sáng hoặc hiệu ứng màn hình"""
    name = {q["id"]: q["name"] for q in (b.get("parts") or {}).get("parts", [])}
    return {q["id"]: name.get(q["id"], "") for q in (b.get("d3") or {}).get("parts", []) if q.get("form") == "screen"}


def draft(b, m):
    from measure import seconds, signals
    F, sp = forces_of(b)
    step = 1 / m["fps"] if m.get("fps") else None
    out, seen, sig = [], set(), signals(m)
    say = lambda k: next(q["text"] for q in sig if q["kind"] == k)

    def add(kind, curve, i, params, hold=False, proof=""):
        near = around(F, m["t"][i])
        q = {"id": f"FX{len(out) + 1}", "kind": kind, "name": KINDS[kind]["name"], "curve": [[R(t, 3), R(k, 3)] for t, k in curve], **({"hold": True} if hold else {}), "params": params,
             **({"at": near[1]["anchor"], "force": near[1]["id"]} if near[0] < .25 and near[1] and near[1].get("anchor") in (sp.get("anchors") or {}) else {"center": [.5, .5]}),
             "seen": [], "clean": None, "parts": [], "reads": "", "why": "", "proof": proof, "confidence": "medium"}
        out.append(q)
        seen.add(kind)
    pics, clock = seconds(b, len(b.need("bbox")["files"]))

    def pick(i):
        """số thứ tự ảnh ref ứng với khung i, None khi không có ảnh nào ở lúc đó"""
        if m["source"] == "ảnh ref":
            return int(m["name"][i])
        j = min(range(len(pics)), key=lambda j: abs(pics[j] - m["t"][i]))
        return j + 1 if clock and abs(pics[j] - m["t"][i]) < 2.5 / m.get("fps", 30) else None
    for q in sig:
        i, a, z = q["top"], q["i0"], q["i1"]
        t = m["t"]
        nxt = t[z + 1] if z + 1 < len(t) else t[z] + .04
        if q["kind"] in FLASH:
            add(q["kind"], [[t[a], 1], [min(nxt, t[z] + (step or 1 / 30)) if q["kind"] != "flash" else nxt, 0]], i, {"color": "#ffffff", "amount": .8} if q["kind"] == "flash" else {"gain": 1} if q["kind"] == "invert" else {"threshold": .4}, True, q["text"])
        elif q["kind"] == "chroma":
            at = lambda j: next((abs(m[k][j]) / (2 * r ** 1.5) for k, r in (("sepOut", .8), ("sepMid", .5)) if m[k][j] is not None), 0)
            v = [[t[j], at(j)] for j in range(max(0, a - 1), min(len(t), z + 2))]
            top = max(x for _, x in v) or 1
            add("chroma", simplify([[s, x / top] for s, x in v]), i, {"amount": R(top), "power": 1.5}, proof=q["text"])
        elif q["kind"] == "edge":
            base = sorted(m["noise"])[len(t) // 5]
            v = [[t[j], max(0, m["noise"][j] - base)] for j in range(max(0, a - 1), min(len(t), z + 2))]
            top = max(x for _, x in v) or 1
            add("edge", simplify([[s, x / top] for s, x in v]), i, {"amount": .01, "ink": R(min(2, top * 8), 2), "inner": .45, "scale": 5, "speed": .6}, proof=q["text"])
        elif q["kind"] == "shake":
            add("shake", [[t[a], 1], [nxt + .2, 0]], i, {"amp": .12, "freq": 18}, proof=q["text"])
        elif q["kind"] == "radial":
            add("radial", [[t[a], 1], [nxt, 0]], i, {"amount": .12}, proof=q["text"])
        elif q["kind"] == "grade":
            add("grade", [[t[a], 1], [t[z], 1], [nxt, 0]], i, {"exposure": R(math.log2(max(.1, 1 + q["value"] * 2)), 2)}, proof=q["text"])
        if out and pick(i):
            out[-1]["seen"] = [pick(i)]
            out[-1]["clean"] = pick(max(0, a - 1))
    return {"note": "", "effects": out, "skip": {k: "" for k, v in KINDS.items() if v["asks"] and k not in seen}, "look": {"soft": "", "glow": ""}, "leave": {i: "" for i in screens(b)}}


def value(q, t):
    """độ mạnh lúc t, khớp HAUKY.at trong runtime"""
    k = q["curve"]
    if t < k[0][0] or t > k[-1][0]:
        return 0
    i = max(j for j, p in enumerate(k) if p[0] <= t + 1e-6)
    if q.get("hold") or i == len(k) - 1:
        return k[i][1]
    (a, x), (z, y) = k[i], k[i + 1]
    return x + (y - x) * (t - a) / (z - a)


def frame(b):
    """độ nét và quầng của cả khung hình lúc effect mạnh: hai số mà không part nào chịu trách nhiệm"""
    import io
    import numpy as np
    from PIL import Image
    sys.path.insert(0, str(HERE.parent / "vfx-creator" / "scripts"))
    from alike import edge, haze
    P = [np.asarray(Image.open(io.BytesIO(base64.b64decode(q["src"].split(",", 1)[1]))).convert("RGB")) for q in b.need("bbox")["images"]]
    bare = np.median(np.stack(P[:: max(1, len(P) // 12)]), 0).astype(np.uint8)
    top = sorted(P, key=lambda a: -float(np.abs(a.astype(np.float32) - bare).mean()))[:8]
    e = [v for v in map(edge, top) if v]
    return {"edge": R(float(np.median(e)), 1) if e else None, "haze": R(float(np.median([haze(a, bare) for a in top])), 2)}


def pictures_size(b):
    from measure import decode
    return decode(b.need("bbox")["images"][0]["src"]).shape[0]


def audit(b, plan, base):
    from measure import pictures, seconds, signals
    bad, doubt = [], []
    n = len(b.need("bbox")["files"])
    timed = seconds(b, n)[1]                                  # chưa có đồng hồ của bước 3D thì trục là số thứ tự ảnh, mọi luật tính bằng giây phải đợi
    F, sp = forces_of(b)
    A = sp.get("anchors") or {}
    fps = sp.get("fps") or 30
    ids = {q["id"] for q in (b.get("parts") or {}).get("parts", [])}
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    out, seen = [], set()
    for q in plan.get("effects") or []:
        w = q.get("id") or "?"
        if w in seen:
            bad.append(f"{w}: khai hai lần")
        seen.add(w)
        k = KINDS.get(q.get("kind"))
        if not k:
            bad.append(f"{w}: không có loại {q.get('kind')}. Có: {', '.join(KINDS)}")
            continue
        c = q.get("curve") or []
        if k["run"] == "scene" and not c:
            c = [[0, 1], [sp.get("end") or n - 1, 1]]
        if len(c) < 2 or not all(isinstance(p, list) and len(p) == 2 and all(map(number, p)) for p in c):
            bad.append(f"{w}: curve là [[giây, độ mạnh 0–1], …], ít nhất hai điểm")
            continue
        if any(z[0] <= a[0] for a, z in zip(c, c[1:])):
            bad.append(f"{w}: giây trong curve phải tăng dần")
        if any(not 0 <= p[1] <= 1 for p in c) or max(p[1] for p in c) < .5:
            bad.append(f"{w}: độ mạnh nằm trong 0–1 và đỉnh gần 1; mạnh nhẹ chỉnh ở params")
        for name, v in (q.get("params") or {}).items():
            r = k["params"].get(name)
            if not r:
                bad.append(f"{w}: loại {q['kind']} không có thông số {name}. Có: {', '.join(k['params'])}")
            elif r[1] == "color":
                if not (isinstance(v, str) and len(v) == 7 and v[0] == "#"):
                    bad.append(f"{w}: {name} là màu dạng #rrggbb")
            elif r[1] == "pair":
                if not (isinstance(v, list) and len(v) == 2 and all(map(number, v))):
                    bad.append(f"{w}: {name} là hai số [đầu, cuối]")
            elif not number(v) or not r[1] <= v <= r[2]:
                bad.append(f"{w}: {name} = {v}, chỉ nhận {r[1]} tới {r[2]} ({r[0]})")
        for name, what in (("name", "tên"), ("reads", "người xem thấy và hiểu gì"), ("why", "vì sao cần")):
            if not str(q.get(name) or "").strip():
                bad.append(f"{w}: thiếu {name} ({what})")
        pics = q.get("seen") or []
        if any(not (isinstance(i, int) and 1 <= i <= n) for i in [*pics, *([q["clean"]] if q.get("clean") else [])]):
            bad.append(f"{w}: seen và clean là số thứ tự ảnh ref, 1 tới {n}")
            continue
        if not pics and not q.get("added"):
            bad.append(f"{w}: không có ảnh ref nào (seen). Tự thêm cho hay hơn ref thì ghi \"added\": true và nói rõ trong why")
        if pics and not str(q.get("proof") or "").strip():
            bad.append(f"{w}: thiếu proof, số đo hoặc điều nhìn thấy trên ảnh ref")
        if k["run"] == "post" and not q.get("clean"):
            bad.append(f"{w}: thiếu clean, ảnh ref gần nhất chưa có hiệu ứng này, để trang chạy mẫu lên đó")
        for i in q.get("parts") or []:
            if ids and i not in ids:
                bad.append(f"{w}: không có part {i}")
        e = {**q, "curve": c, "run": k["run"], "params": {n_: v[2] if isinstance(v[1], str) else v[3] for n_, v in k["params"].items()} | (q.get("params") or {})}
        if q.get("at") is not None:
            P = A.get(q["at"]) if isinstance(q["at"], str) else q["at"]
            if not (isinstance(P, list) and len(P) == 3 and all(map(number, P))):
                bad.append(f"{w}: at là tên điểm gắn của bước 3D ({', '.join(A) or 'chưa có'}) hoặc [x, y, z] mét")
            else:
                e["at"], e["anchor"] = [R(x, 3) for x in P], q["at"] if isinstance(q["at"], str) else ""
                e["center"] = project(sp, P, max(c, key=lambda p: p[1])[0]) or [.5, .5]
        elif not (isinstance(q.get("center", [.5, .5]), list) and len(q.get("center", [.5, .5])) == 2):
            bad.append(f"{w}: center là [ngang, dọc] 0–1 từ góc trên trái")
        on = [p[0] for p in c if p[1] > .02]
        top = max(c, key=lambda p: p[1])
        off = c[-1][0] if not q.get("hold") else next((z[0] for a, z in zip(c, c[1:]) if a[1] > .02 >= z[1]), c[-1][0])
        e.update(t0=R(on[0] if on else c[0][0], 3), t1=R(off, 3), peak=R(top[0], 3))
        out.append(e)
        live = off - e["t0"]
        amount = (q.get("params") or {}).get("amount", 1)
        if not timed:
            continue
        if q["kind"] in FLASH and live > .25 and amount > .4:
            bad.append(f"{w}: {k['name'].lower()} kéo dài {live:.2f} s, quá 0,25 s thì che mất effect")
        elif q["kind"] in FLASH and live > .12:
            doubt.append(f"{w}: {k['name'].lower()} dài {live:.2f} s, thường chỉ một tới ba khung")
        if live < .9 / fps:
            doubt.append(f"{w}: chỉ sống {live:.3f} s, ngắn hơn một khung ({1 / fps:.3f} s) nên có thể không hiện")
        if q["kind"] == "chroma" and amount > .03 and live > .3:
            doubt.append(f"{w}: lệch màu {amount * 200:.0f}% chiều cao khung trong {live:.1f} s, nhìn lâu mỏi mắt")
        if q["kind"] == "edge" and (q.get("params") or {}).get("inner", .45) < .25:
            doubt.append(f"{w}: nhiễu rìa bắt đầu từ {q['params']['inner']}, lấn vào chỗ người chơi đang nhìn")
        if q["kind"] in ("shake", "flash") and top[0] - c[0][0] > max(.07, live * .5):
            doubt.append(f"{w}: lên đỉnh chậm hơn lúc tắt. {k['name']} do va chạm thì mạnh nhất ngay khung đầu")
        if q.get("force"):
            f = [x for x in F if x["id"] == q["force"]]
            if not f:
                bad.append(f"{w}: bước 3D không có lực {q['force']}")
            else:
                gap = min((e["t0"] - x["peak"] for x in f), key=abs)
                if not -.05 <= gap <= .15:
                    doubt.append(f"{w}: bắt đầu {'trễ' if gap > 0 else 'sớm'} {abs(gap):.2f} s so với đỉnh của lực {q['force']}")
        elif k["run"] in ("post", "camera") and F:
            doubt.append(f"{w}: chưa nói lực nào gây ra (force)")
    if not timed:
        doubt.append("bước 3D chưa có đồng hồ giây: curve đang tính theo số thứ tự ảnh, chưa soát được thời lượng và nhịp chớp")
    marks = sorted(e["t0"] for e in out if timed and e["kind"] in FLASH and e["params"].get("amount", 1) > .1)
    for i, t in enumerate(marks):
        group = [x for x in marks[i:] if x < t + 1]
        if len(group) > 3:
            bad.append(f"{len(group)} lần chớp trong một giây từ {t:.2f} s. Ngưỡng an toàn cho người nhạy cảm ánh sáng là ba lần")
            break
    for e in out:
        same = [x for x in out if x is not e and x["run"] == "post" and e["run"] == "post" and value(x, e["peak"]) > .6]
        if len(same) >= 4:
            doubt.append(f"quanh {e['peak']:.2f} s có {len(same) + 1} hiệu ứng cùng gần đỉnh, khó đọc cái nào")
            break
    L, F0 = plan.get("look") or {}, frame(b)
    if not all(str(L.get(k) or "").strip() for k in ("soft", "glow")):
        bad.append(f"look: chưa trả lời hai câu về cả khung hình. Đo được lúc mạnh nhất: mép rộng {F0['edge']} px, sương và quầng phủ {F0['haze']:.0%} khung. soft: độ mềm đó do texture, nhòe chuyển động hay hậu kỳ. glow: quầng đó bao nhiêu là bloom, bao nhiêu là lớp riêng, part nào")
    used, skip = {e["kind"] for e in out}, plan.get("skip") or {}
    for k, v in KINDS.items():
        if k in used and str(skip.get(k) or "").strip():
            bad.append(f"{k}: vừa dùng vừa bỏ")
        if v["asks"] and k not in used and not str(skip.get(k) or "").strip():
            bad.append(f"skip.{k}: chưa trả lời. {v['name']}: dùng thì khai trong effects, không thì ghi lý do bỏ")
    for k in skip:
        if k not in KINDS:
            bad.append(f"skip.{k}: không có loại này")
    mine = {i for e in out for i in e.get("parts") or []}
    for i, name in screens(b).items():
        if i not in mine and not str((plan.get("leave") or {}).get(i) or "").strip():
            bad.append(f"part {i} {name}: bước 3D nói đây là ánh sáng hoặc hiệu ứng màn hình. Ghi vào parts của một hiệu ứng, hoặc nói vì sao không trong leave")
    m = json.loads((base / plan["measure"]).read_text(encoding="utf-8")) if isinstance(plan.get("measure"), str) else plan.get("measure") or pictures(b)
    sig = m.get("signals") or signals(m)
    for q in sig:
        if q["kind"] not in used:
            doubt.append(f"đo thấy {KINDS[q['kind']]['name'].lower()} mà không khai: {q['text']}")
    if not bad and not out and not str(plan.get("note") or "").strip():
        bad.append("không có hiệu ứng nào thì note phải nói vì sao")
    keep = ("t", "name", "lum", "corner", "sat", "sepIn", "sepMid", "sepOut", "noise", "near", "source", "fps")
    from clean import judge
    size, times = pictures_size(b), seconds(b, n)[0]
    state = [judge(out, t, size) for t in times]
    marks_ = [{"image": i + 1, "t": R(t), "state": max((x["how"] for x in fx), key=("sach", "go", "giua", "tranh").index, default="sach"), "rim": rim, "fx": fx} for i, (t, (fx, rim)) in enumerate(zip(times, state))]
    data = {"note": plan.get("note", ""), "frames": marks_, "effects": out, "skip": skip, "leave": plan.get("leave") or {}, "look": {**L, **F0}, "measure": {**{k: m[k] for k in keep if k in m}, "signals": sig}}
    return bad, doubt, data


def compare(folder, out, only):
    import cv2, numpy as np
    from measure import decode, row, shrink
    from pipeline import Browser
    b = Book(folder)
    plan = b.need("post")
    br = Browser(b.path)
    rows = []
    for q in plan["effects"]:
        if only and q["id"] not in only or q["run"] != "post" or not q.get("seen"):
            continue
        got = br.p.evaluate("id=>postPair(id)", q["id"])
        ims = [decode(got[k]) for k in ("clean", "sample", "ref")]
        print(f"\n{q['id']} {q['name']} | giây {got['t']:.3f}, ảnh sạch {q['clean']}, ref ảnh {got['seen']}")
        num = [row(shrink(i))[0] for i in ims]
        for k, name, s in (("lum", "sáng cả khung", 100), ("corner", "sáng ở góc", 100), ("sat", "đậm màu", 100), ("sepMid", "lam ngoài đỏ, giữa", 100), ("sepOut", "lam ngoài đỏ, rìa", 100), ("noise", "nhiễu màu ở rìa", 100)):
            v = ["   –  " if x[k] is None else f"{x[k] * s:6.2f}" for x in num]
            print(f"   {name:20} sạch {v[0]}  mẫu {v[1]}  ref {v[2]}")
        for i, t in zip(ims, ("sach " + str(q["clean"]), "mau " + q["id"], f"ref {got['seen']}")):
            cv2.putText(i, t, (10, 26), 0, .8, (0, 0, 0), 4)
            cv2.putText(i, t, (10, 26), 0, .8, (255, 255, 255), 2)
        rows.append(np.hstack(ims))
    log = br.log
    br.close()
    if not rows:
        stop("không có hiệu ứng nào chạy bằng shader hậu kỳ và có ảnh ref để so")
    cv2.imencode(".png", np.vstack(rows))[1].tofile(str(out))
    print(out, "| lỗi console:", log or "không")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("init", "plan", "check", "render", "compare"):
        q = sub.add_parser(n)
        q.add_argument("folder")
        q.add_argument("file", type=Path)
        if n == "init":
            q.add_argument("--measure", type=Path, help="tệp do measure.py --video ghi, thay cho đo trên ảnh ref")
        if n == "compare":
            q.add_argument("--only", default="", help="ID hiệu ứng, cách nhau dấu phẩy")
    a = ap.parse_args()
    if a.cmd == "compare":
        return compare(a.folder, a.file, [i for i in a.only.split(",") if i])
    b = Book(a.folder)
    if a.cmd in ("init", "plan"):
        if a.file.exists():
            stop(f"{a.file} đã có, không ghi đè. Sửa tiếp tệp đó hoặc chọn tên khác")
        if a.cmd == "plan":
            p = b.need("post")
            plan = {**{k: v for k, v in p.items() if k != "frames"}, "effects": [{k: v for k, v in q.items() if k not in ("run", "t0", "t1", "peak", "anchor")} | ({"at": q["anchor"]} if q.get("anchor") else {}) for q in p["effects"]]}
        else:
            from measure import pictures, tell
            b.need("bbox")
            m = json.loads(a.measure.read_text(encoding="utf-8")) if a.measure else pictures(b)
            tell(m)
            plan = draft(b, m)
            if a.measure:
                plan["measure"] = str(a.measure.resolve())
        a.file.parent.mkdir(parents=True, exist_ok=True)
        a.file.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        return print(a.file)
    plan = json.loads(a.file.read_text(encoding="utf-8-sig"))
    bad, doubt, data = audit(b, plan, a.file.resolve().parent)
    if bad:
        stop("\n  ".join([f"{a.file.name} chưa dùng được", *bad]))
    for x in doubt:
        print("XEM LẠI", x)
    from clean import tell
    print("Ảnh ref nào còn tin được khi lấy texture và đọc đời của hạt:")
    tell(data["frames"])
    print(f"{len(data['effects'])} hiệu ứng, bỏ {len(data['skip'])} loại, {len(doubt)} chỗ nên xem lại")
    if a.cmd == "render":
        b.put("post", data)
        b.save()


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
