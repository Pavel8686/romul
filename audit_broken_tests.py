import json, re, sys
from pathlib import Path
R = Path(r"G:\Romul")
p = R/"data"/"knowledge_tree"/"coding.json"
t = json.loads(p.read_text(encoding="utf-8-sig"))
BOOL_HINT = ("True","False","?????????? True","?????????? True")
bad = []
for fid in t.get("failed", []):
    n = t["nodes"].get(fid, {})
    txt = str(n.get("text","")); fr = str(n.get("fossil_reason",""))
    asserts = re.findall(r"assert [^\n]+", fr)
    wants_bool = any(h in txt for h in BOOL_HINT)
    mismatch = False
    for a in asserts:
        if wants_bool and re.search(r"==\s*-?\d", a): mismatch = True
        if "list(" in a and "??????" in txt: mismatch = True
    bad.append((fid, txt[:60], mismatch, asserts[:1]))
print("failed nodes:", len(bad))
for fid, txt, mm, a in bad:
    print(("GATE-B " if mm else "other  "), fid, "|", txt, "|", (a[0][:70] if a else ""))
print("gate-B catchable:", sum(1 for x in bad if x[2]))
if "--apply" in sys.argv:
    bk = p.with_suffix(".json.bak_gateB")
    bk.write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
    q = [fid for fid,_,mm,_ in bad if mm]
    t["failed"] = [f for f in t.get("failed",[]) if f not in q]
    t.setdefault("quarantine", []).extend(q)
    p.write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
    print("QUARANTINED", len(q), "backup:", bk)
else:
    print("report only. add --apply to quarantine")
