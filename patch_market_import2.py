import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "evolution_engine.py"
BK = ROOT / "_backup_patch" / ("mktimp2_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)

IMPORT = "from scripts.market_oracle import MarketOracle"
lines = F.read_text(encoding="utf-8-sig").split("\n")

out = []
inserted = 0
for i, line in enumerate(lines):
    if line.strip() == "mo = MarketOracle()":
        prev = None
        for j in range(i - 1, -1, -1):
            if lines[j].strip() != "":
                prev = lines[j].strip()
                break
        if prev != IMPORT:
            indent = line[: len(line) - len(line.lstrip())]
            out.append(indent + IMPORT)
            inserted += 1
            print("INSERT import before line", i + 1, "| prev was:", repr(prev))
    out.append(line)

if inserted == 0:
    print("nothing to insert"); sys.exit(0)

F.write_text("\n".join(out), encoding="utf-8")
py_compile.compile(str(F), doraise=True)
print("PATCHED: inserted", inserted, "import(s), compiles OK")
