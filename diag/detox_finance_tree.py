"""Архивировать прозаические finance-гипотезы (фиктивные verified 0.8)."""
import json
import shutil
from pathlib import Path

ROOT = Path(r"G:\Romul")
p = ROOT / "data" / "knowledge_tree" / "finance.json"
if not p.exists():
    print("finance.json not found — ничего чистить")
    raise SystemExit(0)

shutil.copy(p, p.with_suffix(".json.bak.macrodetox"))
tree = json.loads(p.read_text(encoding="utf-8-sig"))
nodes = tree.get("nodes", {})

keep, legacy = {}, {}
for nid, n in nodes.items():
    if "[MACRO_TASK]" in str(n.get("text", "")):
        keep[nid] = n
    else:
        legacy[nid] = n

arch = ROOT / "data" / "knowledge_tree" / "finance_legacy_prose.json"
old = {}
if arch.exists():
    try:
        old = json.loads(arch.read_text(encoding="utf-8-sig"))
    except Exception:
        old = {}
old.update(legacy)
arch.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding="utf-8")

tree["nodes"] = keep
tree["verified"] = [i for i in keep if keep[i].get("status") == "verified"]
tree["failed"] = [i for i in keep if keep[i].get("status") != "verified"]
p.write_text(json.dumps(tree, ensure_ascii=False, indent=2), encoding="utf-8")

print("legacy prose archived:", len(legacy))
print("numeric nodes kept:   ", len(keep))
print("archive:", arch)
print("backup: ", p.with_suffix(".json.bak.macrodetox"))
