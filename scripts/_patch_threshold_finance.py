# G:\Romul\scripts\_patch_threshold_finance.py
"""Минимальный порог: coding 0.7, finance 0.5 (только select)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v420m"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '            h.status = "verified" if h.fitness >= 0.7 else "failed"'
NEW = '            _thr = 0.7 if h.category == "coding" else 0.5\n            h.status = "verified" if h.fitness >= _thr else "failed"'

if OLD not in text:
    print(f"НЕТ СОВПАДЕНИЙ: {OLD!r}")
    print("Ищу похожие строки:")
    for line in text.split("\n"):
        if "h.status" in line and "verified" in line:
            print(f"  {line!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: порог по категории в select (coding 0.7, finance 0.5)")