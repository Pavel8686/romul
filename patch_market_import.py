import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "evolution_engine.py"
BK = ROOT / "_backup_patch" / ("mktimp_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)

src = F.read_text(encoding="utf-8-sig")

print("top-level market import present:", "from scripts.market_oracle import MarketOracle" in src)

TARGET = "mo = MarketOracle()"
count = src.count(TARGET)
print("occurrences of 'mo = MarketOracle()':", count)
if count != 1:
    print("FAIL: expected exactly 1, got", count, "- NOT modified"); sys.exit(1)

idx = src.index(TARGET)
line_start = src.rfind("\n", 0, idx) + 1
leading = src[line_start:idx]
guard = "from scripts.market_oracle import MarketOracle"
src = src[:idx] + leading + guard + "\n" + src[idx:]

F.write_text(src, encoding="utf-8")
py_compile.compile(str(F), doraise=True)
print("PATCHED: local import added inside market branch")
