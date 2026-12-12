# G:\Romul\scripts\_patch_consolidate_min.py
"""Core.consolidate: минимальный фикс — разморозить веса после merge."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4216min"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# FIX: после "model = model.merge_and_unload()" — разморозить веса
OLD = "            model = model.merge_and_unload()"
NEW = """            model = model.merge_and_unload()
            # V4.21.6min: разморозить веса (иначе loss.backward() — no grad)
            for p in model.parameters():
                p.requires_grad = True"""

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать строки с merge_and_unload:")
    for i, line in enumerate(text.split("\n"), 1):
        if "merge_and_unload" in line:
            print(f"  {i}: {line!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: разморозка после merge_and_unload")