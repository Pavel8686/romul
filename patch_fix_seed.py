import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "evolution_engine.py"

BK = ROOT / "_backup_patch" / ("fix_seed_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)

src = F.read_text(encoding="utf-8-sig")

OLD_BLOCK = """                for i, kind in enumerate(kinds * (size // len(kinds) + 1))[:size]:
                    task = mo.generate_task(kind, seed=10000 + i)"""

NEW_BLOCK = """                for i in range(size):
                    kind = kinds[i % len(kinds)]
                    task = mo.generate_task(kind, seed=10000 + i)"""

if OLD_BLOCK not in src:
    print("FAIL: old block not found.")
    sys.exit(1)

src = src.replace(OLD_BLOCK, NEW_BLOCK)
F.write_text(src, encoding="utf-8")

py_compile.compile(str(F), doraise=True)
print("PATCHED evolution_engine.py - fixed market seed loop")
