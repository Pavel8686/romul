# G:\Romul\scripts\_patch_select_pending.py
"""Фикс select: pending -> failed (только verified и failed — финальные)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v420g"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '            h.status = "verified" if h.fitness >= 0.7 else "pending"'
NEW = '            h.status = "verified" if h.fitness >= 0.7 else "failed"'

if OLD not in text:
    print(f"НЕТ СОВПАДЕНИЙ: {OLD!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print(f"OK: {OLD!r} -> {NEW!r}")