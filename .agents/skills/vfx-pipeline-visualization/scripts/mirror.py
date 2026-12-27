"""Chép bộ skill vfx-* sang các nơi khác cho giống hệt nhau. Chạy sau MỖI đợt sửa skill.

  python mirror.py            chép từ thư mục chứa script này sang .agents/skills, .claude/skills của project và ~/.codex/skills, nơi nào đang có
  python mirror.py --check    chỉ so, không chép
  python mirror.py --to THƯ_MỤC [--to …]    nơi khác

Chỉ chép đè tệp cùng tên và thêm tệp mới. Tệp chỉ có ở nơi nhận thì in ra chứ không xóa: có thể ai đó đang để riêng.
"""
import argparse
import filecmp
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]


def files(root):
    return {f.relative_to(root) for d in root.glob("vfx-*") if d.is_dir() for f in d.rglob("*") if f.is_file() and "__pycache__" not in f.parts}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true"), ap.add_argument("--to", action="append", type=Path, default=[])
    a = ap.parse_args()
    project = HERE.parents[1]
    places = a.to or [p for p in (project / ".claude/skills", project / ".agents/skills", Path.home() / ".codex/skills") if any(p.glob("vfx-*"))]
    src, off = files(HERE), 0
    for t in places:
        if t.resolve() == HERE:
            continue
        diff = [f for f in src if not (t / f).exists() or not filecmp.cmp(HERE / f, t / f, shallow=False)]
        if not a.check:
            for f in diff:
                (t / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(HERE / f, t / f)
        extra = sorted(files(t) - src)
        off += len(diff) if a.check else 0
        print(f"{t}: {len(diff)} tệp {'khác' if a.check else 'vừa chép'}, {len(src) - (len(diff) if a.check else 0)} tệp giống" + (f", {len(extra)} tệp chỉ có ở đây: {', '.join(map(str, extra[:6]))}" if extra else ""))
        if a.check and diff:
            print("  " + ", ".join(map(str, sorted(diff)[:12])))
    sys.exit(1 if off else 0)


if __name__ == "__main__":
    main()
