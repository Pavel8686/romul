import _tee
import sys
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine, Hypothesis
from scripts.macro_oracle import MacroOracle, SPECS

print("=" * 70)
print("D15 TARGETED REGRESSION (previously failing instances)")
print("=" * 70)
mo = MacroOracle()
e = EvolutionEngine()

CASES = [
    ("gdp_expenditure", {"C": 51, "I": 13, "G": 17, "X": 5, "M": 16}, 70.0, 50.0),
    ("gdp_expenditure", {"C": 44, "I": 24, "G": 11, "X": 10, "M": 18}, 71.0, 51.0),
    ("sectoral_nx", {"S": 38, "I": 20, "T": 16, "G": 23}, 11.0, -11.0),
    ("unemployment_rate", {"E": 82, "U": 17}, 17.171717, 18.181818),
    ("quantity_velocity", {"M": 131, "P": 119, "Y": 293}, 2.661603, 2.374046),
]

ok = 0
for i, (kind, params, exp, old_wrong) in enumerate(CASES):
    q = SPECS[kind]["q"].format(**params)
    payload = {"kind": kind, "params": params, "answer": exp}
    text = q + "\n" + mo.MARKER + json.dumps(payload, ensure_ascii=False)
    h = Hypothesis("regr%d" % i, "finance", text)
    f, r = e.fitness_finance(h)
    passed = f >= 0.5
    ok += int(passed)
    print("\n--- %s %s ---" % (kind, params))
    print("  expected=%.6f  previously=%.6f" % (exp, old_wrong))
    print("  now: fitness=%.3f  %s" % (f, r[:110]))
    ans = str(getattr(h, "answer", ""))
    print("  model output (last 200): %s" % ans[-200:].replace(chr(10), " | "))

print("\nRESULT: %d/%d previously-failing cases now correct" % (ok, len(CASES)))
print("D15 DONE")
