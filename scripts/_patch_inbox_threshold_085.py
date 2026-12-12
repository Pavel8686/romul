# G:\Romul\scripts\_patch_inbox_threshold_085.py
"""_check_requests: порог similarity 0.7 → 0.85 (e5 сжимает cosine)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "inbox_watcher.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4224thr"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = 'if sim > 0.7:'
NEW = 'if sim > 0.85:'

if OLD not in text:
    print(f"НЕТ СОВПАДЕНИЙ: {OLD!r}")
    # Показать строки с sim
    for line in text.split("\n"):
        if "sim >" in line or "sim <" in line:
            print(f"  {line!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: порог similarity 0.7 → 0.85")