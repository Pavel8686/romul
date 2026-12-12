import _tee
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine, Hypothesis
from scripts.macro_oracle import MacroOracle

print("=" * 70)
print("D9 FINANCE ORACLE INTEGRATION")
print("=" * 70)
e = EvolutionEngine()
mo = MacroOracle()

print("\n=== 1. fail-closed on prose ===")
hp = Hypothesis("p1", "finance",
                "Увеличение доходов населения ведёт к росту спроса на услуги.")
f, r = e.fitness_finance(hp)
print("fitness=%.3f  reason=%s" % (f, r[:90]))
print("expected 0.0 ->", "OK" if f == 0.0 else "BAD")

print("\n=== 2. anti-leak + correct answer (stub) ===")
t = mo.generate_task(kind="gdp_expenditure", seed=11)
h = Hypothesis("m1", "finance", t["text"])
cap = {}


def stub_good(prompt, temperature=0.7):
    cap["p"] = prompt
    return "ОТВЕТ: %.6f" % t["answer"]


e._llm = stub_good
f, r = e.fitness_finance(h)
print("fitness=%.3f  reason=%s" % (f, r[:110]))
print("MARKER leaked into prompt:", mo.MARKER in cap["p"])
print("answer leaked into prompt:", ("%.6f" % t["answer"]) in cap["p"])
print("prompt preview:", cap["p"][:150])

print("\n=== 3. wrong answer (stub) ===")


def stub_bad(prompt, temperature=0.7):
    return "ОТВЕТ: %.6f" % (t["answer"] * 1.5 + 3)


e._llm = stub_bad
f2, r2 = e.fitness_finance(h)
print("fitness=%.3f  reason=%s" % (f2, r2[:110]))
print("expected 0.0 ->", "OK" if f2 == 0.0 else "BAD")

del e._llm

print("\n=== 4. real model, 3 tasks ===")
for i, kind in enumerate(["gdp_expenditure", "unemployment_rate",
                          "budget_deficit"]):
    tt = mo.generate_task(kind=kind, seed=500 + i)
    hh = Hypothesis("real%d" % i, "finance", tt["text"])
    ff, rr = e.fitness_finance(hh)
    print("  %-20s fitness=%.3f  %s" % (kind, ff, rr[:110]))

print("\nD9 DONE")
