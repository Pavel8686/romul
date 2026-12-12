import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime
ROOT = Path(r"G:\Romul")
BK = ROOT / "_backup_patch" / ("leak_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)
F = ROOT / "scripts" / "evolution_engine.py"
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)
OLD = '                         and x.get("answer")]'
NEW = '                         and x.get("answer")\n                         and x.get("task") != question]'
src = F.read_text(encoding="utf-8-sig")
c = src.count(OLD)
if c != 1:
    print("FAIL: occurrences =", c, "- file NOT modified")
    sys.exit(1)
F.write_text(src.replace(OLD, NEW), encoding="utf-8")
py_compile.compile(str(F), doraise=True)
print("PATCHED evolution_engine.py - exact-task leak closed")
