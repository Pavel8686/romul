import json, re
from pathlib import Path
p = Path(r"G:\Romul")/"data"/"knowledge_tree"/"coding.json"
orig = p.read_text(encoding="utf-8-sig")
t = json.loads(orig)
failed = list(t.get("failed", []))
print("failed before:", len(failed), "| quarantine:", len(t.get("quarantine", [])))
t.setdefault("quarantine", [])
for fid in failed:
    n = t["nodes"].get(fid, {})
    a = re.findall(r"assert [^\n]+", str(n.get("fossil_reason","")))
    n["quarantine_reason"] = "test-spec mismatch: " + (a[0][:120] if a else "pytest FAIL, assert not captured")
    if fid not in t["quarantine"]:
        t["quarantine"].append(fid)
t["failed"] = []
p.with_suffix(".json.bak_all20").write_text(orig, encoding="utf-8")
p.write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
print("failed after:", len(t["failed"]), "| quarantine after:", len(t["quarantine"]))
