import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle
mo = MacroOracle()
kinds = mo.kinds()
formula_kinds = [k for k in kinds if k.startswith("formula_")]
numeric_kinds = [k for k in kinds if not k.startswith("formula_")]
print(f"Всего видов: {len(kinds)}")
print(f"Формул: {len(formula_kinds)} -> {formula_kinds}")
print(f"Числовых: {len(numeric_kinds)}")
# Генерация формулы
t = mo.generate_task(kind="formula_gdp_expenditure", seed=1)
print(f"\nСгенерировано: kind={t['kind']}")
print(f"Текст (100): {t['text'][:100]}")
print(f"Маркер: {mo.MARKER in t['text']}")
