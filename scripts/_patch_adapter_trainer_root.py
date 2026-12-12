# G:\Romul\scripts\_patch_adapter_trainer_root.py
"""adapter_trainer: определить _ROOT (если используется, но не определён)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "adapter_trainer.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4212r"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: есть ли уже "определение" _ROOT (не использование)
# Использование: Path(_ROOT), _ROOT / ...  Определение: _ROOT = ...
if re.search(r"^_ROOT\s*=\s*", text, re.MULTILINE):
    print("SKIP: _ROOT уже определён")
    sys.exit(0)

# Найти конец импортов — последнюю строку "from X import ..." или "import X"
lines = text.split("\n")
insert_idx = 0
for i, line in enumerate(lines):
    stripped = line.strip()
    if stripped.startswith("import ") or stripped.startswith("from "):
        insert_idx = i + 1
    elif stripped and not stripped.startswith("#") and insert_idx > 0:
        # Первая не-import строка после импортов — стоп
        break

# Вставить после импортов (с пустой строкой)
ROOT_LINES = [
    "",
    "# V4.21.2r: _ROOT для subprocess (train_lora_ewc)",
    '_ROOT = r"G:\\Romul"',
    "",
]

new_lines = lines[:insert_idx] + ROOT_LINES + lines[insert_idx:]
new_text = "\n".join(new_lines)

with open(path, "w", encoding="utf-8") as f:
    f.write(new_text)
print(f"OK: _ROOT добавлен после строки {insert_idx}")