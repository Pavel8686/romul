import sys
from pathlib import Path
import time
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

print("=" * 70)
print("D24 ТЕСТ ЭВОЛЮЦИИ С ФОРМУЛАМИ")
print("=" * 70)

from scripts.evolution_engine import EvolutionEngine
ee = EvolutionEngine()

print("\nЗапуск 2 поколений finance, популяция 4...")
t0 = time.time()
stats = ee.evolve_branch(category="finance", generations=2, population_size=4)
print(f"Завершено за {time.time() - t0:.1f} сек")
print(f"Результат: {stats}")

# Проверяем, что сгенерировалось
from scripts.macro_oracle import MacroOracle
mo = MacroOracle()
print("\nПроверка сгенерированных задач:")
# Возьмем последние 4 записи из knowledge_tree
import json
kt = ROOT / "data" / "knowledge_tree" / "finance.json"
if kt.exists():
    data = json.loads(kt.read_text(encoding="utf-8-sig"))
    recent = list(data.get("nodes", {}).values())[-4:]
    for node in recent:
        text = node.get("text", "")
        is_formula = "formula_" in str(node.get("fitness")) or "formula_" in text
        print(f"  - {'ФОРМУЛА' if is_formula else 'Числовая'}: {text[:80]}...")

print("\nD24 DONE")
