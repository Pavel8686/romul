"""MacroOracle: задачи-формулы (модель пишет код, песочница считает)."""
from pathlib import Path
import re
import json
import random

mo = Path(r"G:\Romul\scripts\macro_oracle.py")
t = mo.read_bytes().decode("utf-8-sig")

# Добавить SPECS для формул
FORMULA_SPECS = '''
SPECS["formula_gdp_expenditure"] = {
    "alias": r"formula.*gdp|формула.*ввп.*расходам",
    "question": "Напиши функцию на Python, которая вычисляет ВВП по расходам: Y = C + I + G + (X - M). Функция должна принимать C, I, G, X, M и возвращать Y.",
    "test_code": """
def test_gdp_formula():
    import sys
    sys.path.insert(0, '/app')
    from test_code import gdp_expenditure
    assert gdp_expenditure(100, 20, 15, 10, 5) == 120
    assert gdp_expenditure(50, 10, 10, 5, 15) == 60
""",
    "check": lambda code: "def gdp_expenditure" in code and "C + I + G" in code,
}

SPECS["formula_quantity_velocity"] = {
    "alias": r"formula.*velocity|формула.*скорость.*денег",
    "question": "Напиши функцию на Python для скорости обращения денег: V = (P/100) * Y / M. Функция принимает M, P, Y и возвращает V.",
    "test_code": """
def test_velocity_formula():
    import sys
    sys.path.insert(0, '/app')
    from test_code import quantity_velocity
    v = quantity_velocity(100, 120, 200)
    assert abs(v - 2.4) < 1e-6
""",
    "check": lambda code: "def quantity_velocity" in code and "P" in code and "Y" in code,
}
'''

# Найти место перед "class MacroOracle"
idx = t.find("class MacroOracle:")
if idx != -1:
    t = t[:idx] + FORMULA_SPECS + "\n\n" + t[idx:]
    print("FORMULA_SPECS добавлены")
else:
    print("ERROR: class MacroOracle не найден")
    raise SystemExit(2)

compile(t, str(mo), "exec")
mo.write_text(t, encoding="utf-8")
print("compile OK, размер:", mo.stat().st_size)
