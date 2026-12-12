import json
from pathlib import Path
R = Path(r"G:\Romul")
items=[json.loads(l) for l in (R/"data"/"replay_buffer.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
fin=[x for x in items if x.get("category")=="finance"]
print("finance tasks >=500 chars:", sum(1 for x in fin if len(str(x.get("task","")))>=500))
seen=[]; leak=0; empty=0
for x in fin:
    k=x.get("kind"); q=x.get("task")
    pool=[y for y in seen if y.get("kind")==k and y.get("verified") is True and y.get("answer") and y.get("task")!=q]
    if not pool: empty+=1
    if any(y.get("task")==q for y in pool[-2:]): leak+=1
    seen.append(x)
print("leak after guard:", leak)
print("EMPTY shot pool:", empty, "of", len(fin))
