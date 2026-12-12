import json
from pathlib import Path
p = Path(r"G:\Romul\data\inbox\watcher_state.json")
print("EXISTS:", p.exists(), "SIZE_MB:", round(p.stat().st_size/1024/1024, 2) if p.exists() else 0)
d = json.loads(p.read_text(encoding="utf-8-sig"))
print("TOP TYPE:", type(d).__name__)
if isinstance(d, dict):
    print("TOP KEYS:", list(d.keys())[:12])
    for k, v in list(d.items())[:6]:
        print("  ", k, "->", type(v).__name__, (("len=%d" % len(v)) if isinstance(v,(list,dict)) else str(v)[:60]))
    for k, v in d.items():
        if isinstance(v, dict):
            items = list(v.items())
            print("SECTION", k, "entries:", len(items))
            for kk, vv in items[:3]:
                print("   KEY:", str(kk)[:90])
                print("   VAL:", str(vv)[:160])
            fin = [kk for kk in items if "finance" in str(kk).lower()]
            print("   finance entries:", len(fin))
            for kk in fin[:5]:
                print("     ", str(kk)[:90])
            break
        if isinstance(v, list):
            print("SECTION", k, "list len:", len(v))
            for it in v[:3]:
                print("   ", str(it)[:140])
            break
elif isinstance(d, list):
    print("LEN:", len(d))
    for it in d[:3]:
        print("  ", str(it)[:160])
