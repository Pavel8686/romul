import sys
from pathlib import Path
R = Path(r"G:\Romul"); sys.path.insert(0, str(R))
from scripts.evolution_engine import EvolutionEngine
e = EvolutionEngine()
seeds = e._seed_population("market", 8)
print("MARKET SEEDS:", len(seeds), [h.category for h in seeds[:3]])
if seeds:
    print("First seed text preview:", seeds[0].text[:100])
