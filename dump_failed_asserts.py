import json, re
from pathlib import Path
t = json.loads((Path(r"G:\Romul")/"data"/"knowledge_tree"/"coding.json").read_text(encoding="utf-8-sig"))
for fid in t.get("failed", []):
    n = t["nodes"].get(fid, {})
    txt = str(n.get("text",""))
    m = re.search(r"([a-z_][a-z0-9_]*)\(", txt)
    name = m.group(1) if m else "?"
    fr = str(n.get("fossil_reason",""))
    asserts = re.findall(r"assert [^\n]+", fr)
    print("%-18s %s" % (name, " ; ".join(asserts[:2])[:150]))
