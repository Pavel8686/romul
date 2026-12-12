import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

print("=" * 70)
print("D20 КОРОТКИЙ ЦИКЛ ЭВОЛЮЦИИ С ФОРМУЛАМИ")
print("=" * 70)

# Проверяем формулы в SPECS
from scripts.macro_oracle import SPECS
formula_kinds = [k for k in SPECS if k.startswith("formula_")]
print(f"Формул в SPECS: {len(formula_kinds)}")
for k in formula_kinds:
    print(f"  - {k}")

# Генерируем задачи-формулы
from scripts.macro_oracle import MacroOracle
mo = MacroOracle()

for kind in formula_kinds:
    print(f"\n=== {kind} ===")
    task = mo.generate_task(kind=kind, seed=42)
    print(f"kind: {task['kind']}")
    print(f"question: {task['question'][:120]}...")
    print(f"text (первые 200): {task['text'][:200]}...")

# Проверяем, что _seed_population генерирует формулы
from scripts.evolution_engine import EvolutionEngine
ee = EvolutionEngine()

print("\n=== Генерация популяции ===")
population = ee._seed_population("finance", 4)
print(f"Сгенерировано: {len(population)} гипотез")

formula_count = 0
for h in population:
    if "FORMULA_TASK" in h.text or "[FORMULA]" in h.text:
        formula_count += 1
        print(f"  Формула: {h.id} -> {h.text[:80]}...")
    else:
        print(f"  Числовая: {h.id} -> {h.text[:80]}...")

print(f"\nФормул в популяции: {formula_count}/{len(population)}")

# Оцениваем популяцию
print("\n=== Оценка популяции ===")
passed = 0
for h in population:
    f, r = ee.fitness_finance(h)
    status = "PASS" if f >= 0.5 else "FAIL"
    print(f"  {h.id}: {status} fitness={f:.3f} reason={r[:80]}")
    if f >= 0.5:
        passed += 1

print(f"\nПрошло: {passed}/{len(population)}")
print("D20 DONE")
