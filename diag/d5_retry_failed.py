import _tee
import sys, json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine
e = EvolutionEngine()
print("=== retry_failed coding ===")
r = e.retry_failed("coding")
print(json.dumps(r, ensure_ascii=False, indent=2))

tree = json.loads((ROOT / "data/knowledge_tree/coding.json").read_text(encoding="utf-8"))
print("\nverified:", len(tree.get("verified", [])))
print("failed:  ", len(tree.get("failed", [])))
for fid in tree.get("verified", []):
    n = tree["nodes"].get(fid, {})
    print("  VERIFIED", fid, "fitness=%.3f" % n.get("fitness", 0), "|", n.get("text", "")[:60])
