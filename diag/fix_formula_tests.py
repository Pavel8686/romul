"""Исправить формулы: явное имя функции + убрать импорт из теста."""
from pathlib import Path

mo = Path(r"G:\Romul\scripts\macro_oracle.py")
t = mo.read_bytes().decode("utf-8-sig")

# Формула ВВП
old_gdp = '''SPECS["formula_gdp_expenditure"] = {
    "alias": r"formula_gdp|formula.*gdp|формула.*ввп.*расходам",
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
}'''
new_gdp = '''SPECS["formula_gdp_expenditure"] = {
    "alias": r"formula_gdp|formula.*gdp|формула.*ввп.*расходам",
    "question": "Напиши функцию с именем gdp_expenditure(C, I, G, X, M), которая возвращает ВВП по расходам: Y = C + I + G + (X - M).",
    "test_code": """
def test_gdp_formula():
    assert gdp_expenditure(100, 20, 15, 10, 5) == 120
    assert gdp_expenditure(50, 10, 10, 5, 15) == 60
""",
    "check": lambda code: "def gdp_expenditure" in code and "C + I + G" in code,
}'''

if old_gdp in t:
    t = t.replace(old_gdp, new_gdp, 1)
    print("formula_gdp_expenditure исправлена")
else:
    print("WARN: formula_gdp_expenditure не найдена")

# Формула скорости денег
old_vel = '''SPECS["formula_quantity_velocity"] = {
    "alias": r"formula_velocity|formula.*velocity|формула.*скорость.*денег",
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
}'''
new_vel = '''SPECS["formula_quantity_velocity"] = {
    "alias": r"formula_velocity|formula.*velocity|формула.*скорость.*денег",
    "question": "Напиши функцию с именем quantity_velocity(M, P, Y), которая возвращает скорость обращения денег: V = (P/100) * Y / M.",
    "test_code": """
def test_velocity_formula():
    v = quantity_velocity(100, 120, 200)
    assert abs(v - 2.4) < 1e-6
""",
    "check": lambda code: "def quantity_velocity" in code and "P" in code and "Y" in code,
}'''

if old_vel in t:
    t = t.replace(old_vel, new_vel, 1)
    print("formula_quantity_velocity исправлена")
else:
    print("WARN: formula_quantity_velocity не найдена")

compile(t, str(mo), "exec")
mo.write_text(t, encoding="utf-8")
print("compile OK, размер:", mo.stat().st_size)
