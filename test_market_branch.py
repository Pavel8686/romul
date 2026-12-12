import sys
from pathlib import Path
R = Path(r"G:\Romul"); sys.path.insert(0, str(R)); sys.path.insert(0, str(R/"scripts"))
from scripts.evolution_engine import EvolutionEngine
e = EvolutionEngine()
try:
    seeds = e._seed_population("market", 4)
    print("seed OK:", len(seeds), "hypotheses")
    h = seeds[0]
    f, reason = e.fitness_finance(h) if hasattr(e, "fitness_finance") else (0, "no fitness_finance")
    print("fitness:", f, "| reason:", str(reason)[:80])
except Exception as ex:
    print("ERROR:", type(ex).__name__, ex)
