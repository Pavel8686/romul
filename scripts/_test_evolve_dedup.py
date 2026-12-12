# G:\Romul\scripts\_test_evolve_dedup.py
"""Smoke: evolve_branch с заглушкой LLM — проверить дедупликацию."""
import sys, os, tempfile
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.evolution_engine import EvolutionEngine

tmp = tempfile.mkdtemp(prefix="evolve_test_")
e = EvolutionEngine(tree_dir=tmp)

# Заглушка LLM: возвращает "def add(a, b):\n    return a + b"
e._llm = lambda *a, **k: "def add(a, b):\n    return a + b"

# Заглушка vs: 2 hits
class FakeVS:
    def search(self, q, n_results=2, collection=None, **k):
        return [
            {"id": f"chunk_{hash(q) % 1000}_1", "text": "def add(a, b): return a + b"},
            {"id": f"chunk_{hash(q) % 1000}_2", "text": "def is_even(n): return n % 2 == 0"},
        ]
e._vs = FakeVS()

result = e.evolve_branch("coding", generations=1, population_size=2)
print("result:", result)

assert result["verified"] <= 2, f"verified={result['verified']} > 2 (dedup НЕ работает)"
print(f"\nOK: verified={result['verified']} <= 2 (dedup работает)")