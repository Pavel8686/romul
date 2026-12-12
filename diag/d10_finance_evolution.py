import _tee
import sys
import json
import time
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine
from scripts.macro_oracle import MacroOracle
from scripts.replay_buffer import ReplayBuffer
from scripts.request_queue import RequestQueue

print("=" * 70)
print("D10 FINANCE EVOLUTION END-TO-END")
print("=" * 70)
mo = MacroOracle()
tp = ROOT / "data" / "knowledge_tree" / "finance.json"


def state():
    if not tp.exists():
        return {}, 0, 0
    t = json.loads(tp.read_text(encoding="utf-8-sig"))
    return t.get("nodes", {}), len(t.get("verified", [])), len(t.get("failed", []))


def rq_total():
    try:
        return RequestQueue().stats().get("total", 0)
    except Exception:
        return -1


n0, v0, f0 = state()
print("BEFORE nodes=%d verified=%d failed=%d replay=%s rq=%d"
      % (len(n0), v0, f0, ReplayBuffer().stats(), rq_total()))

e = EvolutionEngine()
t0 = time.time()
res = e.evolve_branch(category="finance", generations=2,
                      population_size=4, top_n=2)
print("elapsed %.1f sec" % (time.time() - t0))
print(json.dumps(res, ensure_ascii=False, indent=2))

n1, v1, f1 = state()
print("\nAFTER nodes=%d verified=%d failed=%d replay=%s rq=%d"
      % (len(n1), v1, f1, ReplayBuffer().stats(), rq_total()))

print("\n--- new nodes ---")
for nid in n1:
    if nid in n0:
        continue
    nd = n1[nid]
    task = mo.parse_task(nd.get("text", ""))
    kind = (task or {}).get("kind", "NO_PAYLOAD")
    print("  %-24s %-20s fit=%.3f %s"
          % (nid[:24], kind, nd.get("fitness", 0), nd.get("status")))
    if nd.get("status") != "verified":
        print("      reason:", str(nd.get("fossil_reason", ""))[:130])

print("\n--- payload integrity ---")
bad = [i for i in n1 if mo.parse_task(n1[i].get("text", "")) is None]
print("nodes without valid payload:", len(bad), "(target 0)")
print("\nD10 DONE")
