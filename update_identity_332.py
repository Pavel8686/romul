import json
from pathlib import Path

P = Path("core/identity.json")
d = json.load(open(P, encoding="utf-8"))
d["version"] = "3.32"
d["last_updated"] = "2026-10-25"
P.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"identity.json: version={d['version']}, containers={d['containers']}, blocks={d['blocks']}, links={d['links']}")
