import _tee
import sys
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle
mo = MacroOracle()
tp = ROOT / "data" / "knowledge_tree" / "finance.json"
tree = json.loads(tp.read_text(encoding="utf-8-sig"))
failed = tree.get("failed", [])
print("=" * 70)
print("D27 FINANCE FAILED AUDIT")
print("=" * 70)
print("failed count:", len(failed))
for fid in failed:
    n = tree["nodes"].get(fid, {})
    text = str(n.get("text", ""))
    payload = mo.parse_task(text)
    kind = (payload or {}).get("kind", "NO_PAYLOAD")
    fit = n.get("fitness", 0)
    reason = str(n.get("fossil_reason", ""))[:200]
    is_formula = kind.startswith("formula_")
    tag = "FORMULA" if is_formula else "NUMERIC" if payload else "PROSE"
    print(f"\n--- {fid} ---")
    print(f"  type: {tag}  kind: {kind}  fitness: {fit}")
    print(f"  text: {text[:120]}")
    print(f"  why : {reason}")
print("\nD27 DONE")
