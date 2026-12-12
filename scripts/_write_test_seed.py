# G:\Romul\scripts\_write_test_seed.py
from pathlib import Path
CONTENT = r'''# G:\Romul\scripts\_test_seed.py
"""Тест _seed_population: search по правильной коллекции."""
import sys, os
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.evolution_engine import EvolutionEngine

e = EvolutionEngine()

# Проверка vs.search напрямую
print("=== vs.search по коллекциям ===")
for cat, coll in [("coding", "knowledge_coding"),
                  ("finance", "knowledge_finance"),
                  ("general", "knowledge_general")]:
    try:
        hits = e.vs.search("функция сложения" if cat == "coding" else "инфляция",
                           n_results=2, collection=coll)
        print(f"  {cat:10} ({coll}): {len(hits)} hits")
        for h in hits[:2]:
            print(f"    {str(h.get('text', ''))[:70]}")
    except Exception as ex:
        print(f"  {cat:10} FAIL: {ex}")

# Проверка _seed_population (без LLM — только lineage)
print("\n=== _seed_population (vs only, без LLM) ===")
# Вызываем только часть — заменить _llm на заглушку
orig_llm = e._llm
e._llm = lambda *a, **k: ""  # без LLM, fallback на "Гипотеза по {q}"
try:
    pop = e._seed_population("coding", size=3)
    print(f"  создано гипотез: {len(pop)}")
    for h in pop:
        print(f"    {h.id}: lineage={len(h.lineage)} text={h.text[:50]}")
finally:
    e._llm = orig_llm
'''
out = Path(r"G:\Romul\scripts\_test_seed.py")
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")