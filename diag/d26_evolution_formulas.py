import _tee
import sys
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine
from scripts.macro_oracle import MacroOracle
from scripts.replay_buffer import ReplayBuffer
print("=" * 70)
print("D26 EVOLUTION WITH FORMULAS")
print("=" * 70)
e = EvolutionEngine()
res = e.evolve_branch(category="finance", generations=2, population_size=4, top_n=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
tp = ROOT / "data" / "knowledge_tree" / "finance.json"
tree = json.loads(tp.read_text(encoding="utf-8-sig"))
print(f"\nnodes: {len(tree.get('nodes', {}))}  verified: {len(tree.get('verified', []))}  failed: {len(tree.get('failed', []))}")
# Посчитать формулы
from scripts.macro_oracle import MacroOracle
mo = MacroOracle()
formula_nodes = 0
for nid, n in tree.get("nodes", {}).items():
    payload = mo.parse_task(n.get("text", ""))
    if payload and payload.get("type") == "formula":
        formula_nodes += 1
print(f"formula nodes in tree: {formula_nodes}")
rb = ReplayBuffer()
fin = [x for x in rb.items if x.get("category") == "finance"]
fcount = sum(1 for x in fin if str(x.get("kind", "")).startswith("formula_"))
print(f"formula traces in replay: {fcount} / {len(fin)}")
print("\nD26 DONE")
