"""Восстанавливает core/links.json из core/core_map.json."""
import json
from pathlib import Path
from datetime import datetime

root = Path(__file__).resolve().parent.parent
core_map_path = root / "core" / "core_map.json"
links_path = root / "core" / "links.json"

with open(core_map_path, "r", encoding="utf-8") as f:
    core_map = json.load(f)

links_dict = core_map.get("links", {})

links = []
for key, value in links_dict.items():
    parts = key.split(" -> ")
    if len(parts) != 2:
        continue
    source, target = parts
    links.append({
        "source": source,
        "target": target,
        "weight": value.get("weight", 0.5),
        "type": value.get("type", "excitatory"),
        "last_used": value.get("since", datetime.now().strftime("%Y-%m-%d")),
    })

data = {
    "links": links,
    "meta": {
        "total": len(links),
        "last_updated": datetime.now().strftime("%Y-%m-%d"),
    }
}

with open(links_path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Восстановлено: {len(links)} связей")