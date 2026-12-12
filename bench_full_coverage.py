import sys, json, time
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))

ROT = ROOT / "data" / "market_kind_rotation.json"
ROT.write_text(json.dumps({"offset": 0, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")

import scripts.market_oracle as mom
from scripts.evolution_engine import EvolutionEngine

expected = set(mom.MarketOracle().SPECS.keys())
eng = EvolutionEngine()

t0 = time.time()
res = eng.evolve_branch(category="market", generations=1, population_size=10, top_n=2)
el = time.time() - t0

print("\nresult:", json.dumps(res, ensure_ascii=False))
print("elapsed: %.1fs" % el)

pop_kinds = json.loads(ROT.read_text(encoding="utf-8")).get("last_kinds", [])
print("kinds в засеве:", pop_kinds)

gates = {
  "ten_seeded": len(pop_kinds) == 10,
  "full_coverage": set(pop_kinds) == expected,
  "verified_10": res.get("verified") == 10,
  "failed_0": res.get("failed") == 0,
  "fast_enough": el < 400,
}
print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)
print("\nпрогноз на 20 циклов: %d трейсов, ~%.0f мин" % (20*res.get("verified",0), 20*(el+60)/60))
