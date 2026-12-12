# G:\Romul\scripts\_patch_unknown_requests_v2.py
"""UnknownMemory.add: + RequestQueue.add (когда непонятно)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "unknown_memory.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215u"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "request_queue" in text:
    print("SKIP: request_queue уже есть")
    sys.exit(0)

# Показать все методы
print("=== методы unknown_memory.py ===")
for line in text.split("\n"):
    if line.strip().startswith("def "):
        print(f"  {line.strip()[:80]}")

# Найти "def add(" и показать его
m = re.search(r"(    def add\([^)]*\):.*?)(\n    def |\Z)", text, re.DOTALL)
if not m:
    print("ERROR: add() не найден")
    sys.exit(1)

print("\n=== текущий add() ===")
print(repr(m.group(1)[:600]))