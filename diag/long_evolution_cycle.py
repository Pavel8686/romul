"""Длительный цикл эволюции Romul — накопление знаний."""
import sys
import json
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.evolution_engine import EvolutionEngine

print("=" * 70)
print("ROMUL AUTONOMOUS EVOLUTION CYCLE")
print("=" * 70)
print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

engine = EvolutionEngine()

# Конфигурация цикла
config = {
    "coding": {"generations": 3, "population": 4, "top_n": 2},
    "finance": {"generations": 3, "population": 4, "top_n": 2},
}

results = {}
t_start = time.time()

for category, params in config.items():
    print(f"\n{'='*70}")
    print(f"CATEGORY: {category.upper()}")
    print(f"Parameters: generations={params['generations']}, "
          f"population={params['population']}, top_n={params['top_n']}")
    print(f"{'='*70}")
    
    t_cat = time.time()
    result = engine.evolve_branch(
        category=category,
        generations=params["generations"],
        population_size=params["population"],
        top_n=params["top_n"],
    )
    elapsed_cat = time.time() - t_cat
    
    results[category] = result
    results[category]["elapsed_seconds"] = round(elapsed_cat, 1)
    
    print(f"\n--- {category} RESULTS ---")
    print(f"  verified: {result['verified']}")
    print(f"  failed: {result['failed']}")
    print(f"  top_fitness: {result.get('top_fitness', [])}")
    print(f"  elapsed: {elapsed_cat:.1f} sec")
    print(f"  tree: {result['tree_path']}")

elapsed_total = time.time() - t_start

print(f"\n{'='*70}")
print("SUMMARY")
print(f"{'='*70}")
print(f"Total elapsed: {elapsed_total:.1f} sec ({elapsed_total/60:.1f} min)")
print()

for cat, res in results.items():
    print(f"{cat.upper()}:")
    print(f"  verified: {res['verified']}, failed: {res['failed']}")
    print(f"  top_fitness: {res.get('top_fitness', [])}")
    print(f"  elapsed: {res['elapsed_seconds']} sec")
    print()

# Сохранить отчёт
report_path = ROOT / "data" / "evolution_report.json"
report = {
    "timestamp": datetime.now().isoformat(),
    "config": config,
    "results": results,
    "total_elapsed_seconds": round(elapsed_total, 1),
}
with open(report_path, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f"Report saved: {report_path}")
print("=" * 70)
print("EVOLUTION CYCLE COMPLETED")
print("=" * 70)
