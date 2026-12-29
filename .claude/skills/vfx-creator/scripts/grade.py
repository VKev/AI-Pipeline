"""Chạy mọi phép chấm cùng lúc rồi gộp kết quả vào effect.json: khoảng một phút thay vì bốn.

  python grade.py TAM/effect.json TAM/RA.html INPUT_DIR TAM/cham      ảnh và nhật ký nằm trong thư mục TAM/cham

Năm phép: likeness.py sizes, likeness.py sheet, likeness.py frames, feel.py power, angles.py measure. Mỗi phép đọc và ghi effect.json, nên chạy thẳng
song song thì phép xong sau đè phép xong trước. Ở đây mỗi phép làm trên một bản chép, xong mới gộp đúng phần của nó.
Chạy sau `page.py build` và sau `angles.py take`. Không tự chấm hộ: `ok`, `off`, `same` vẫn phải nhìn ảnh rồi mới ghi.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = [                                                                         # tên, lệnh, phần của effect.json mà phép đó làm chủ
    ("co", ["likeness.py", "sizes", "{e}", "{page}", "{ref}"], ["sizes"]),
    ("vung", ["likeness.py", "sheet", "{e}", "{page}", "{ref}", "{out}/vung.png"], ["regions"]),
    ("khung", ["likeness.py", "frames", "{e}", "{page}", "{ref}", "{out}/khung.png"], ["frames_vs_ref"]),
    ("luc", ["feel.py", "power", "{e}", "{page}", "{ref}"], ["power"]),
    ("goc", ["angles.py", "measure", "{e}", "{page}", "{out}/goc.png"], ["angles", "round", "solo"]),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("effect", type=Path), ap.add_argument("page"), ap.add_argument("ref"), ap.add_argument("out", type=Path)
    ap.add_argument("--timeout", type=int, default=240)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    run = []
    for name, cmd, keys in JOBS:
        copy = a.effect.with_name(f"{a.effect.stem}.{name}.json")                # cạnh bản gốc, vì tex/ và mesh/ tính từ thư mục này
        shutil.copy(a.effect, copy)
        line = [q.format(e=copy, page=a.page, ref=a.ref, out=a.out) for q in cmd]
        log = open(a.out / f"{name}.txt", "w", encoding="utf-8")
        run.append((name, copy, keys, log, subprocess.Popen([sys.executable, "-X", "utf8", str(HERE / line[0]), *line[1:]], stdout=log, stderr=subprocess.STDOUT)))
    failed, got = [], {}
    for name, copy, keys, log, job in run:
        try:
            code = job.wait(a.timeout)
        except subprocess.TimeoutExpired:
            job.kill()
            code = "quá giờ"
        log.close()
        if code == 0:
            d = json.loads(copy.read_text(encoding="utf-8"))
            got.update({k: d[k] for k in keys if k in d})
        else:
            failed.append(f"{name} hỏng ({code}), xem {a.out / (name + '.txt')}")
        copy.unlink()
    d = json.loads(a.effect.read_text(encoding="utf-8"))
    d.update(got)
    a.effect.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    R, F = d.get("regions") or [], d.get("frames_vs_ref") or {}
    bad = [f"{r.get('id')} {r.get('name', '')}".strip() for r in R if not (r.get("machine") or {}).get("ok")]
    Z = d.get("sizes") or {}
    print(f"cỡ, chỗ, giờ: {len(Z.get('bad') or [])}/{Z.get('of')} part lệch, sửa trước tiên, danh sách ở {a.out / 'co.txt'}")
    print(f"vùng đạt {len(R) - len(bad)}/{len(R)}" + (f", trượt: {', '.join(bad)}" if bad else ""))
    print(f"khung đạt {F.get('pass')}/{F.get('of')}" + (f", trượt vì {F['why']}" if F.get("why") else ""))
    print("nhịp sáng:", (d.get("power") or {}).get("say", "chưa có"))
    tail = (a.out / "goc.txt").read_text(encoding="utf-8").splitlines()
    print("\n".join(q for q in tail if any(k in q for k in ("Đi một vòng", "HỎNG", "NGHI", "KÉM ĐI"))))
    print(f"Nhìn: {a.out}/goc-lop.jpg (từng lớp đứng một mình), goc-vong1.jpg, goc-vong2.jpg, vung.png, khung.png. Rồi chấm angles[].ok/off, solo.ok/off.")
    if failed:
        sys.exit("\n".join(failed))


if __name__ == "__main__":
    try:  # lệnh, kết quả in ra và ảnh của lần chạy này hiện ở trang chung (journal.py của vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
