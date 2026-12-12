import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.macro_oracle import MacroOracle
import inspect

mo = MacroOracle()

# Покажем generate_task
print("=== generate_task код ===")
source = inspect.getsource(mo.generate_task)
lines = source.split('\n')
for i, line in enumerate(lines[:40], 1):
    print(f"{i:3}: {line}")

# Проверим parse_task
print("\n=== parse_task код ===")
source2 = inspect.getsource(mo.parse_task)
print(source2)

# Тест: генерируем и парсим
print("\n=== Тест генерации и парсинга ===")
task = mo.generate_task(kind="formula_gdp_expenditure", seed=999)
print(f"text: {task['text'][:200]}...")
print(f"has [MACRO_TASK]: {'[MACRO_TASK]' in task['text']}")

parsed = mo.parse_task(task['text'])
print(f"parsed: {parsed}")

# Проверим обычный числовой вид
print("\n=== Тест числовой задачи ===")
task2 = mo.generate_task(kind="budget_deficit", seed=999)
print(f"text: {task2['text'][:200]}...")
print(f"has [MACRO_TASK]: {'[MACRO_TASK]' in task2['text']}")

parsed2 = mo.parse_task(task2['text'])
print(f"parsed: {parsed2}")
