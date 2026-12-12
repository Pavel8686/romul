import json
import shutil
from pathlib import Path
from datetime import date

CURRENT = Path("core/links.json")
BEST = Path("models/v3.18/links.json")

# Бэкап текущего (22)
if CURRENT.exists():
    bak = CURRENT.with_name("links.json.bak.22")
    shutil.copy2(CURRENT, bak)
    print(f"Текущий сохранён: {bak}")

data = json.load(open(BEST, encoding="utf-8"))
n = len(data.get("links", []))
data.setdefault("meta", {})["total"] = n
data["meta"]["last_updated"] = date.today().isoformat()

CURRENT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Восстановлено {n} связей из {BEST}")
