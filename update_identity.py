import json
from pathlib import Path
from datetime import date

P = Path("core/identity.json")
d = json.load(open(P, encoding="utf-8"))

links_data = json.load(open("core/links.json", encoding="utf-8"))
links_total = len(links_data.get("links", []))

cm = json.load(open("core/core_map.json", encoding="utf-8"))
containers = len(cm.get("containers", {}))
blocks = sum(
    len(b.get("blocks", {})) if isinstance(b.get("blocks"), dict) else len(b.get("blocks", []))
    for b in cm.get("containers", {}).values()
)

d["version"] = "3.31"
d["stage"] = "student"
d["containers"] = containers
d["blocks"] = blocks
d["links"] = links_total
d["last_updated"] = date.today().isoformat()

# Бэкап исходного identity.json
bak = P.with_name("identity.json.bak.v3.18")
if not bak.exists():
    import shutil
    shutil.copy2(P, bak)
    print(f"Бэкап: {bak}")

P.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"identity.json: version={d['version']}, containers={containers}, blocks={blocks}, links={links_total}")
