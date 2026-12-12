import json, re
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
items = [json.loads(l) for l in (ROOT/"data"/"replay_buffer.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
print("TOTAL", len(items), Counter(x.get("category") for x in items))
uniq = len(set(x.get("task","") for x in items))
print("unique task texts:", uniq, "| duplicates:", len(items)-uniq)
def norm(s): return re.sub(r"\s+"," ", re.sub(r"[\d.,]+","#",(s or "").lower())).strip()
print("unique templates (numbers masked):", len(set(norm(x.get("task","")) for x in items)))
fin = [x for x in items if x.get("category")=="finance"]
print("finance by kind:", Counter(x.get("kind") for x in fin).most_common())
seen=set(); leak=0
for x in fin:
    k=(x.get("kind"), x.get("task"))
    if k in seen: leak+=1
    seen.add(k)
print("FINANCE with earlier identical (kind,task):", leak, "of", len(fin))
cod=[x for x in items if x.get("category")=="coding"]
print("coding with code:", sum(1 for x in cod if x.get("code")), "of", len(cod))
t=json.loads((ROOT/"data"/"knowledge_tree"/"coding.json").read_text(encoding="utf-8-sig"))
failed=t.get("failed",[])
print("FAILED coding nodes:", len(failed))
groups=Counter()
for fid in failed:
    n=t["nodes"].get(fid,{})
    fr=str(n.get("fossil_reason",""))
    groups[fr[:60]]+=1
    print("  fit=%.3f %s" % (n.get("fitness",0), str(n.get("text",""))[:70]))
    print("     why:", fr[:140])
print("REASON GROUPS:", groups.most_common(8))
