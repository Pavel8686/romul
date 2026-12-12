import _tee
import sys
import json
from collections import Counter
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine, Hypothesis
from scripts.macro_oracle import MacroOracle
from scripts.replay_buffer import ReplayBuffer

print("=" * 70)
print("D16 A/B: FEW-SHOT EFFECT ON MACRO ACCURACY")
print("=" * 70)
e = EvolutionEngine()
mo = MacroOracle()
rb = ReplayBuffer()

fin = [x for x in rb.items
       if x.get("category") == "finance" and x.get("verified") is True]
print("verified finance traces:", len(fin))
print("by kind:", dict(Counter(x.get("kind") for x in fin)))

KINDS = ["quantity_velocity", "gdp_deflator", "unemployment_rate", "inflation",
         "real_gdp", "money_multiplier", "lfpr", "sectoral_nx"]
TASKS = [mo.generate_task(kind=k, seed=9000 + i) for i, k in enumerate(KINDS)]

scores = {}
for arm in [False, True]:
    e._use_fewshot = arm
    label = "WITH few-shot" if arm else "NO few-shot"
    print("\n=== %s ===" % label)
    ok = 0
    for i, t in enumerate(TASKS):
        h = Hypothesis("ab%d_%d" % (int(arm), i), "finance", t["text"])
        f, r = e.fitness_finance(h)
        good = f >= 0.5
        ok += int(good)
        print("  %-20s %s  %s" % (t["kind"], "PASS" if good else "FAIL", r[:80]))
    scores[label] = ok
    print("  %s: %d/%d" % (label, ok, len(TASKS)))

print("\n--- SUMMARY ---")
for k, v in scores.items():
    print("  %-16s %d/%d" % (k, v, len(TASKS)))
delta = scores["WITH few-shot"] - scores["NO few-shot"]
print("  delta: %+d" % delta)

print("\n=== coding failed nodes (почему retry 0/16) ===")
cp = ROOT / "data" / "knowledge_tree" / "coding.json"
tr = json.loads(cp.read_text(encoding="utf-8-sig"))
for fid in tr.get("failed", []):
    n = tr["nodes"].get(fid, {})
    print("  fit=%.3f  %s" % (n.get("fitness", 0), str(n.get("text", ""))[:80]))
    print("      why: %s" % str(n.get("fossil_reason", ""))[:120])
print("\nD16 DONE")
