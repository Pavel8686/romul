import _tee
import sys
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine, Hypothesis
from scripts.macro_oracle import MacroOracle
from scripts.replay_buffer import ReplayBuffer

print("=" * 70)
print("D12 REPLAY TRACE SCHEMA")
print("=" * 70)
e = EvolutionEngine()
mo = MacroOracle()
rb = ReplayBuffer()
n0 = len(rb.items)

t = mo.generate_task(kind="budget_deficit", seed=777)
h = Hypothesis("trace1", "finance", t["text"])
f, r = e.fitness_finance(h)
print("fitness=%.3f  %s" % (f, r[:100]))
h.fitness = f
h.status = "verified" if f >= 0.5 else "failed"
if h.status == "verified":
    e._persist_verified_to_replay(h)

rb2 = ReplayBuffer()
print("replay: %d -> %d" % (n0, len(rb2.items)))
last = rb2.items[-1]
print("\n--- last trace ---")
print(json.dumps(last, ensure_ascii=False, indent=2)[:900])
print("\ntask has no payload:", mo.MARKER not in last.get("task", ""))
print("answer is model output:", last.get("answer", "").strip() != "")
print("verified flag:", last.get("verified"))
print("\nD12 DONE")
