import re
import shutil
from pathlib import Path
ROOT = Path(r"G:\Romul")
SRC = ROOT / "scripts"
DST = ROOT / "deploy_h100"
print("=" * 70)
print("DEPENDENCY ANALYSIS + PACKAGING")
print("=" * 70)
need = ["sandbox_docker.py", "strong_test_generator.py",
        "macro_oracle.py", "replay_buffer.py"]
for name in need:
    p = SRC / name
    if not p.exists():
        print("MISSING SOURCE:", name)
        continue
    txt = p.read_text(encoding="utf-8-sig")
    imps = set()
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith("import ") or s.startswith("from "):
            imps.add(s)
    print("")
    print("--- %s (%d lines) ---" % (name, len(txt.splitlines())))
    for i in sorted(imps):
        print("   ", i)
print("")
print("=== copying to deploy_h100/scripts ===")
d2 = DST / "scripts"
d2.mkdir(parents=True, exist_ok=True)
for name in need:
    p = SRC / name
    if p.exists():
        shutil.copy2(p, d2 / name)
        print("  copied", name, p.stat().st_size, "bytes")
init = d2 / "__init__.py"
init.write_text("", encoding="utf-8")
print("  created __init__.py")
pc = DST / "__pycache__"
if pc.exists():
    shutil.rmtree(pc)
    print("  removed __pycache__ from package")
print("")
print("=== does sft_train_v2 need scripts.*? ===")
t = (DST / "sft_train_v2.py").read_text(encoding="utf-8-sig")
print("  imports from scripts:", "from scripts" in t or "import scripts" in t)
print("  hardcoded G:/Romul default:", "G:/Romul" in t)
print("")
print("=== does eval_student need scripts.*? ===")
t2 = (DST / "eval_student.py").read_text(encoding="utf-8-sig")
print("  imports from scripts:", "from scripts" in t2)
print("  hardcoded G:/Romul:", "G:\\Romul" in t2 or "G:/Romul" in t2)
print("")
print("=== package inventory ===")
for p in sorted(DST.rglob("*")):
    if p.is_file():
        print("  %-42s %8d" % (str(p.relative_to(DST)), p.stat().st_size))
print("")
print("DONE")
