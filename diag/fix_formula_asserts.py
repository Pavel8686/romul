"""Исправить тесты формул: неверные ожидания."""
from pathlib import Path

mo = Path(r"G:\Romul\scripts\macro_oracle.py")
lines = mo.read_bytes().decode("utf-8-sig").splitlines()

hit = False
for i, ln in enumerate(lines):
    # GDP: первое ожидание неверно (120 -> 140)
    if 'assert gdp_expenditure(100, 20, 15, 10, 5) == 120' in ln:
        lines[i] = ln.replace('== 120', '== 140')
        hit = True
        print(f"Line {i+1}: gdp_expenditure(100,20,15,10,5) == 120 -> == 140")
        break

if hit:
    text = "\n".join(lines) + "\n"
    compile(text, str(mo), "exec")
    mo.write_text(text, encoding="utf-8")
    print(f"compile OK, размер: {mo.stat().st_size}")
else:
    print("Не найдено ожидание 120")

# Проверка арифметики
print("\n=== Проверка арифметики ===")
print("ВВП: 100+20+15+(10-5) =", 100+20+15+(10-5))
print("ВВП: 50+10+10+(5-15) =", 50+10+10+(5-15))
print("Velocity: (120/100)*200/100 =", (120/100)*200/100)
