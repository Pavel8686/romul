import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.macro_oracle import MacroOracle

mo = MacroOracle()

# Проверяем, что kinds() включает формулы
all_kinds = mo.kinds()
formula_kinds = [k for k in all_kinds if k.startswith("formula_")]
print(f"Всего видов: {len(all_kinds)}")
print(f"Формул: {len(formula_kinds)}")
for k in formula_kinds:
    print(f"  - {k}")

# Пробуем сгенерировать задачу-формулу
print("\n=== Генерация задачи-формулы ===")
task = mo.generate_task(kind="formula_gdp_expenditure", seed=123)
print(f"kind: {task.get('kind')}")
print(f"has formula marker: {'FORMULA_TASK' in task['text'] or '[FORMULA]' in task['text']}")
print(f"text (первые 150): {task['text'][:150]}...")

# Проверяем _seed_population
from scripts.evolution_engine import EvolutionEngine
import inspect

ee = EvolutionEngine()
source = inspect.getsource(ee._seed_population)
print("\n=== _seed_population код ===")
print("Использует formula_kinds:", "formula_kinds" in source)
print("Фильтрует формулы:", "startswith('formula_')" in source)

# Покажем первые 30 строк _seed_population
lines = source.split('\n')[:30]
print("\nПервые 30 строк:")
for i, line in enumerate(lines, 1):
    print(f"{i:3}: {line}")
