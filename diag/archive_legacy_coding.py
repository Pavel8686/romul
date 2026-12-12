"""Архивировать coding-failed вне канонических TASKS (legacy-шум)."""
import json
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import TASKS

canon = set(TASKS.values())
cp = ROOT / "data" / "knowledge_tree" / "coding.json"
tr = json.loads(cp.read_text(encoding="utf-8-sig"))
nodes = tr.get("nodes", {})
failed = set(tr.get("failed", []))

drop = {k: v for k, v in nodes.items()
        if k in failed and str(v.get("text", "")).strip() not in canon}
keep_canon_failed = [k for k in failed if k not in drop]

if drop:
    ap = ROOT / "data" / "knowledge_tree" / "coding_legacy.json"
    old = {}
    if ap.exists():
        old = json.loads(ap.read_text(encoding="utf-8-sig"))
    old.update(drop)
    ap.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding="utf-8")
    for k in drop:
        nodes.pop(k, None)
    tr["nodes"] = nodes
    tr["verified"] = [i for i in nodes if nodes[i].get("status") == "verified"]
    tr["failed"] = [i for i in nodes if nodes[i].get("status") != "verified"]
    cp.write_text(json.dumps(tr, ensure_ascii=False, indent=2), encoding="utf-8")

print("archived legacy:", len(drop))
print("canonical failed kept:", len(keep_canon_failed))
for k in keep_canon_failed:
    print("   ", str(nodes[k].get("text", ""))[:90])
print("tree now: nodes=%d verified=%d failed=%d"
      % (len(nodes), len(tr["verified"]), len(tr["failed"])))
