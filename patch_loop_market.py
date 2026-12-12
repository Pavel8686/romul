import sys, shutil, py_compile, re
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "auto_learn_loop.py"

BK = ROOT / "_backup_patch" / ("loop_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)

src = F.read_text(encoding="utf-8-sig")

pairs = [
    ('["finance", "coding"]', '["finance", "coding", "market"]'),
    ("['finance', 'coding']", "['finance', 'coding', 'market']"),
    ('("finance", "coding")', '("finance", "coding", "market")'),
    ("('finance', 'coding')", "('finance', 'coding', 'market')"),
]

patched = False
for old, new in pairs:
    if old in src:
        src = src.replace(old, new)
        patched = True
        print("REPLACED:", old)
        break

if not patched:
    new_src, n = re.subn(r'\[\s*"finance"\s*,\s*"coding"\s*\]', '["finance", "coding", "market"]', src)
    if n > 0:
        src = new_src
        patched = True
        print("REPLACED via regex")

if patched:
    F.write_text(src, encoding="utf-8")
    py_compile.compile(str(F), doraise=True)
    print("PATCHED auto_learn_loop.py - market category added")
else:
    print("WARN: pattern not found, check file manually")
