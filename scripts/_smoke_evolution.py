# G:\Romul\scripts\_smoke_evolution.py
import os, sys
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from scripts.evolution_engine import EvolutionEngine, Hypothesis

print("=== init ===")
e = EvolutionEngine()
print("  vs:", e.vs is not None)
print("  gen:", e.gen is not None)
print("  tg:", e.tg is not None)
print("  cg:", e.cg is not None)
print("  cr:", e.cr is not None)
print("  meta:", e.meta is not None)
print("  wm:", e.wm is not None)
print("  replay:", e.replay is not None)

print("\n=== mutate (без LLM — fallback) ===")
h = Hypothesis("h1", "coding", "def add(a,b): return a+b")
m = e.mutate(h, "нет тестов")
print("  mutate id:", m.id, "parent:", m.parent == h.id, "gen:", m.generation)

print("\n=== crossover ===")
h2 = Hypothesis("h2", "coding", "def mul(a,b): return a*b")
cx = e.crossover(h, h2)
print("  crossover id:", cx.id, "parent:", cx.parent)

print("\n=== select ===")
pop = [h, h2, Hypothesis("h3", "coding", "def sub(a,b): return a-b")]
sel = e.select(pop, lambda x: (0.9 if "add" in x.text else 0.3, ""), top_n=1)
print("  select top1:", [x.id for x in sel], "fitness:", sel[0].fitness)

print("\n=== fitness_coding (без LLM, через TestGenerator + pytest) ===")
# Гипотеза уже содержит код
h_code = Hypothesis(
    "h4", "coding",
    "def add(a, b):\n    return a + b",
)
f, fb = e.fitness_coding(h_code)
print("  add → fitness:", f, "feedback:", fb[:80])

print("\n=== fitness_finance (без LLM, через WorldModel + MetaCritic) ===")
h_fin = Hypothesis(
    "h5", "finance",
    "Если ключевая ставка растёт, то инфляция замедляется",
    lineage=["c1", "c2"],
)
f2, fb2 = e.fitness_finance(h_fin)
print("  finance → fitness:", f2, "feedback:", fb2[:80])

print("\n=== ok ===")