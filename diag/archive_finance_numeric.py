"""Архивировать 5 сломанных числовых узлов из finance.json."""
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
fp = ROOT / "data" / "knowledge_tree" / "finance.json"
if fp.exists():
    tr = json.loads(fp.read_text(encoding="utf-8-sig"))
    nodes = tr.get("nodes", {})
    failed = tr.get("failed", [])
    
    to_archive = []
    for fid in failed:
        node = nodes.get(fid, {})
        text = node.get("text", "")
        if "[MACRO_TASK]" in text:
            try:
                import json as j
                payload = j.loads(text.split("[MACRO_TASK]")[1].splitlines()[0])
                kind = payload.get("kind", "")
                if kind in ("quantity_velocity", "gdp_deflator", "gdp_expenditure", "sectoral_nx"):
                    to_archive.append(fid)
            except Exception:
                pass
                
    if to_archive:
        ap = ROOT / "data" / "knowledge_tree" / "finance_legacy_numeric.json"
        old = {}
        if ap.exists():
            old = json.loads(ap.read_text(encoding="utf-8-sig"))
        for fid in to_archive:
            old[fid] = nodes.pop(fid, {})
        ap.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding="utf-8")
        
        tr["failed"] = [f for f in failed if f not in to_archive]
        tr["verified"] = [v for v in tr.get("verified", []) if v in nodes]
        fp.write_text(json.dumps(tr, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Архивировано {len(to_archive)} числовых failed узлов.")
    else:
        print("Нечего архивировать.")
else:
    print("finance.json не найден")
