"""Добавить формулы для дефлятора и NX + заблокировать их числовые версии."""
from pathlib import Path
import sys

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

# === 1. Добавить новые формулы в macro_oracle.py ===
mo = ROOT / "scripts" / "macro_oracle.py"
lines = mo.read_bytes().decode("utf-8-sig").splitlines()

new_specs = '''
SPECS["formula_gdp_deflator"] = {
    "alias": r"formula_gdp_deflator|formula.*deflator|формула.*дефлятор",
    "question": "Напиши функцию с именем gdp_deflator(nom, real), которая возвращает дефлятор ВВП (%): (nom / real) * 100.",
    "test_code": """
def test_gdp_deflator():
    assert abs(gdp_deflator(207, 131) - 158.015267) < 1e-4
    assert abs(gdp_deflator(100, 100) - 100.0) < 1e-4
""",
    "check": lambda code: "def gdp_deflator" in code and "nom" in code and "real" in code,
}

SPECS["formula_sectoral_nx"] = {
    "alias": r"formula_sectoral_nx|formula.*nx|формула.*чистый.*экспорт",
    "question": "Напиши функцию с именем sectoral_nx(S, I, T, G), которая возвращает чистый экспорт (NX) из тождества секторальных балансов: NX = (S - I) + (T - G).",
    "test_code": """
def test_sectoral_nx():
    assert sectoral_nx(38, 20, 16, 23) == 11
    assert sectoral_nx(100, 50, 40, 60) == 20
""",
    "check": lambda code: "def sectoral_nx" in code,
}
'''

idx = -1
for i, ln in enumerate(lines):
    if ln.startswith("class MacroOracle"):
        idx = i
        break

if idx != -1:
    lines.insert(idx, new_specs)
    print("Новые формулы добавлены в macro_oracle.py")
else:
    print("WARN: class MacroOracle не найден")

text_mo = "\n".join(lines) + "\n"
compile(text_mo, str(mo), "exec")
mo.write_text(text_mo, encoding="utf-8")

# === 2. Заблокировать числовые версии в evolution_engine.py ===
ee = ROOT / "scripts" / "evolution_engine.py"
lines_ee = ee.read_bytes().decode("utf-8-sig").splitlines()

hit = False
for i, ln in enumerate(lines_ee):
    if "numeric_kinds =" in ln and "formula_" in ln:
        lines_ee[i] = "        numeric_kinds = [k for k in all_kinds if not k.startswith('formula_') and k not in ('quantity_velocity', 'gdp_deflator', 'gdp_expenditure', 'sectoral_nx')]"
        hit = True
        print("numeric_kinds отфильтрованы в _seed_population")
        break

if not hit:
    for i, ln in enumerate(lines_ee):
        if "kinds = formula_kinds + numeric_kinds" in ln:
            lines_ee.insert(i, "        numeric_kinds = [k for k in numeric_kinds if k not in ('quantity_velocity', 'gdp_deflator', 'gdp_expenditure', 'sectoral_nx')]")
            hit = True
            print("Blacklist добавлен перед kinds = ...")
            break

text_ee = "\n".join(lines_ee) + "\n"
compile(text_ee, str(ee), "exec")
ee.write_text(text_ee, encoding="utf-8")

print("compile OK")
