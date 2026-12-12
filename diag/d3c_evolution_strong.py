import _tee
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("D3c EVOLUTION STRONG ORACLE TEST")
print("=" * 70)

from scripts.evolution_engine import EvolutionEngine, Hypothesis
e = EvolutionEngine()

desc = "напиши функцию суммы цифр"
wrong_code = "def sum_digits(n):\n    return {123: 6, 0: 0, 999: 27}.get(n, 0)"
right_code = "def sum_digits(n):\n    return sum(int(c) for c in str(abs(n)))"

e._extract_code = lambda h: wrong_code
hw = Hypothesis("w1", "coding", desc)
fw, rw = e.fitness_coding(hw)

e._extract_code = lambda h: right_code
hr = Hypothesis("r1", "coding", desc)
fr, rr = e.fitness_coding(hr)

print("WRONG fitness=%.3f  reason=%s" % (fw, rw[:90]))
print("RIGHT fitness=%.3f  reason=%s" % (fr, rr[:90]))
print()
ok = (fw < 0.5) and (fr >= 0.7)
print("RESULT:", "PASS (неверный отвергнут, верный принят)" if ok else "FAIL")
print("D3c DONE")
