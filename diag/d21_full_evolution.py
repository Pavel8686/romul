import sys
from pathlib import Path
import time
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

print("=" * 70)
print("D21 ПОЛНЫЙ ЦИКЛ ЭВОЛЮЦИИ С ФОРМУЛАМИ")
print("=" * 70)

from scripts.evolution_engine import EvolutionEngine
from scripts.replay_buffer import ReplayBuffer

# Проверяем начальное состояние
kt_dir = ROOT / "data" / "knowledge_tree"
finance_tree = kt_dir / "finance.json"

if finance_tree.exists():
    import json
    data = json.loads(finance_tree.read_text(encoding="utf-8-sig"))
    verified_before = len(data.get("verified", []))
    failed_before = len(data.get("failed", []))
    print(f"\nДо цикла:")
    print(f"  verified: {verified_before}")
    print(f"  failed: {failed_before}")
else:
    print("\nfinance.json не найден, будет создан")
    verified_before = 0
    failed_before = 0

# Запускаем эволюцию
print(f"\nЗапуск эволюции finance (5 поколений, популяция 5)...")
ee = EvolutionEngine()
t0 = time.time()

stats = ee.evolve_branch(
    category="finance",
    generations=5,
    population_size=5
)

elapsed = time.time() - t0
print(f"\nЗавершено за {elapsed:.1f} сек")
print(f"Результат: {stats}")

# Проверяем финальное состояние
if finance_tree.exists():
    data = json.loads(finance_tree.read_text(encoding="utf-8-sig"))
    verified_after = len(data.get("verified", []))
    failed_after = len(data.get("failed", []))
    print(f"\nПосле цикла:")
    print(f"  verified: {verified_after} (Δ={verified_after - verified_before:+d})")
    print(f"  failed: {failed_after} (Δ={failed_after - failed_before:+d})")
    
    # Проверяем replay buffer
    rb = ReplayBuffer()
    finance_traces = [t for t in rb.items if t.get("category") == "finance"]
    formula_traces = [t for t in finance_traces
        if str(t.get("kind","")).startswith("formula_")]
    print(f"\nReplay buffer:")
    print(f"  Всего трейсов finance: {len(finance_traces)}")
    print(f"  Из них формул: {len(formula_traces)}")

print("\nD21 DONE")
