import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
items = [json.loads(l) for l in (ROOT/"data"/"replay_buffer.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
seen = []; leak = 0; ex = []
for x in items:
    if x.get("category") != "finance":
        continue
    k = x.get("kind")
    pool = [y for y in seen if y.get("kind") == k and y.get("verified") is True and y.get("answer")]
    if any(y.get("task") == x.get("task") for y in pool[-2:]):
        leak += 1
        if len(ex) < 3: ex.append(str(x.get("task",""))[:80])
    seen.append(x)
print("EXACT LEAK:", leak, "of", len(seen))
for e in ex: print("   ", e)
t = json.loads((ROOT/"data"/"knowledge_tree"/"coding.json").read_text(encoding="utf-8-sig"))
for fid in t.get("failed", []):
    n = t["nodes"].get(fid, {})
    if "is_armstrong" in str(n.get("text","")):
        print("NODE", fid, "KEYS:", sorted(n.keys()))
        for key, lim in (("text",400),("code",1200),("answer",1200),("tests",1500),("test_code",1500),("fossil_reason",700)):
            if key in n:
                print("--- %s ---" % key)
                print(str(n[key])[:lim])
        break
