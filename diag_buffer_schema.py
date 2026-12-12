import json, re
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
items = [json.loads(l) for l in (ROOT/"data"/"replay_buffer.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
print("TOTAL", len(items))
kc = Counter()
for x in items: kc.update(x.keys())
print("KEYS:", kc.most_common())
for k in ["task","question","text","code","answer","kind","source","verified"]:
    n = sum(1 for x in items if str(x.get(k,"")).strip())
    print("nonempty %-9s %d" % (k, n))
print("by source:", Counter(x.get("source") for x in items))
bad = [x for x in items if not str(x.get("task","")).strip()]
print("EMPTY task:", len(bad), "sources:", Counter(x.get("source") for x in bad))
last = items[-1]
print("LAST keys:", sorted(last.keys()))
print("LAST preview:", {k: str(v)[:50] for k,v in last.items()})
def sig(s): return frozenset(re.findall(r"[^\W\d_]\w{2,}", (s or "").lower()))
q = last.get("task","")
print("LAST task len:", len(q))
if q:
    s = sig(q)
    same = sum(1 for x in items if x.get("category")==last.get("category") and sig(x.get("task",""))==s)
    print("identical letter-token signature:", same)
