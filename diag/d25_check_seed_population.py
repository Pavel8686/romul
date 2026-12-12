"""D25: проверка _seed_population на наличие формул."""
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.macro_oracle import MacroOracle
from scripts.evolution_engine import EvolutionEngine

print("=" * 70)
print("D25 ПРОВЕРКА _seed_population")
print("=" * 70)

# 1. Проверяем, что MacroOracle.kinds() содержит формулы
mo = MacroOracle()
all_kinds = mo.kinds()
formula_kinds = [k for k in all_kinds if k.startswith("formula_")]
numeric_kinds = [k for k in all_kinds if not k.startswith("formula_")]

print(f"\nВсего видов задач: {len(all_kinds)}")
print(f"Числовых: {len(numeric_kinds)}")
print(f"Формул: {len(formula_kinds)}")
print(f"Формулы: {formula_kinds}")

# 2. Проверяем generate_task для формул
print("\n=== Генерация задач-формул ===")
for kind in formula_kinds:
    task = mo.generate_task(kind=kind, seed=42)
    print(f"\n{kind}:")
    print(f"  question: {task['question'][:80]}...")
    print(f"  has marker: {mo.MARKER in task['text']}")
    print(f"  text preview: {task['text'][:120]}...")

# 3. Проверяем _seed_population
print("\n=== _seed_population (finance, size=16) ===")
ee = EvolutionEngine()
population = ee._seed_population("finance", 16)

formula_count = 0
numeric_count = 0
for h in population:
    if mo.MARKER in h.text:
        import json
        try:
            payload_str = h.text.split(mo.MARKER)[1].strip()
            payload = json.loads(payload_str.splitlines()[0])
            if payload.get('type') == 'formula':
                formula_count += 1
                print(f"  ФОРМУЛА: {h.id} -> {payload.get('kind')}")
            else:
                numeric_count += 1
        except:
            numeric_count += 1
    else:
        numeric_count += 1

print(f"\nИтого в популяции:")
print(f"  Формул: {formula_count}")
print(f"  Числовых: {numeric_count}")
print(f"  Всего: {len(population)}")

# 4. Проверяем исходник _seed_population
print("\n=== Исходник _seed_population (первые 30 строк) ===")
import inspect
source = inspect.getsource(ee._seed_population)
lines = source.split('\n')[:30]
for i, line in enumerate(lines, 1):
    print(f"{i:3}: {line}")

print("\nD25 DONE")
