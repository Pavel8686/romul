"""Построчное исправление формул."""
from pathlib import Path

mo = Path(r"G:\Romul\scripts\macro_oracle.py")
lines = mo.read_bytes().decode("utf-8-sig").splitlines()

# Показать текущее состояние
print("=== Поиск формул ===")
for i, ln in enumerate(lines):
    if 'SPECS["formula_gdp_expenditure"]' in ln or 'SPECS["formula_quantity_velocity"]' in ln:
        print(f"Line {i+1}: {ln}")
        # Показать следующие 10 строк
        for j in range(i+1, min(len(lines), i+11)):
            print(f"  {j+1}: {lines[j]}")

# Исправить построчно
hit1 = False
hit2 = False
for i, ln in enumerate(lines):
    # GDP: исправить question
    if '"question": "Напиши функцию на Python, которая вычисляет ВВП' in ln:
        lines[i] = '    "question": "Напиши функцию с именем gdp_expenditure(C, I, G, X, M), которая возвращает ВВП по расходам: Y = C + I + G + (X - M).",'
        hit1 = True
        print(f"Line {i+1}: question исправлена")
    
    # GDP: убрать импорт из test_code
    if 'from test_code import gdp_expenditure' in ln:
        # Найти начало test_code и удалить строку импорта
        for j in range(max(0, i-5), i):
            if 'import sys' in lines[j]:
                del lines[j]
                print(f"Line {j+1}: удалена import sys")
                break
        del lines[i-1]  # удалить from test_code
        print(f"Line {i}: удалена from test_code import")
        hit1 = True
    
    # Velocity: исправить question
    if '"question": "Напиши функцию на Python для скорости обращения денег' in ln:
        lines[i] = '    "question": "Напиши функцию с именем quantity_velocity(M, P, Y), которая возвращает скорость обращения денег: V = (P/100) * Y / M.",'
        hit2 = True
        print(f"Line {i+1}: question исправлена")
    
    # Velocity: убрать импорт из test_code
    if 'from test_code import quantity_velocity' in ln:
        for j in range(max(0, i-5), i):
            if 'import sys' in lines[j]:
                del lines[j]
                print(f"Line {j+1}: удалена import sys")
                break
        del lines[i-1]
        print(f"Line {i}: удалена from test_code import")
        hit2 = True

if hit1 or hit2:
    text = "\n".join(lines) + "\n"
    compile(text, str(mo), "exec")
    mo.write_text(text, encoding="utf-8")
    print(f"compile OK, размер: {mo.stat().st_size}")
else:
    print("Ничего не исправлено — формулы уже в правильном виде")

# Проверка
import sys
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import SPECS

print("\n=== После исправления ===")
print("GDP question:", SPECS["formula_gdp_expenditure"]["question"][:100])
print("GDP test_code:", SPECS["formula_gdp_expenditure"]["test_code"][:100])
print("Velocity question:", SPECS["formula_quantity_velocity"]["question"][:100])
print("Velocity test_code:", SPECS["formula_quantity_velocity"]["test_code"][:100])
