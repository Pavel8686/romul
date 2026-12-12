"""Удалить sys.path.insert из test_code формул."""
from pathlib import Path

mo = Path(r"G:\Romul\scripts\macro_oracle.py")
lines = mo.read_bytes().decode("utf-8-sig").splitlines()

# Удалить все sys.path.insert в test_code формул
to_delete = []
for i, ln in enumerate(lines):
    if "sys.path.insert(0, '/app')" in ln:
        # Проверить, что это внутри test_code формулы
        in_formula = False
        for j in range(max(0, i-30), i):
            if 'SPECS["formula_' in lines[j]:
                in_formula = True
                break
        if in_formula:
            to_delete.append(i)

# Удалить в обратном порядке
for i in reversed(to_delete):
    print(f"Удалена строка {i+1}: {lines[i].strip()}")
    del lines[i]

if to_delete:
    text = "\n".join(lines) + "\n"
    compile(text, str(mo), "exec")
    mo.write_text(text, encoding="utf-8")
    print(f"compile OK, размер: {mo.stat().st_size}")
else:
    print("sys.path.insert не найдены")

# Проверка
import sys
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import SPECS

print("\n=== GDP test_code ===")
print(SPECS["formula_gdp_expenditure"]["test_code"])
print("\n=== Velocity test_code ===")
print(SPECS["formula_quantity_velocity"]["test_code"])
