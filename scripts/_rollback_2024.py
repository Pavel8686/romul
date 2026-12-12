import json
from pathlib import Path

f = Path("containers/memory/unknown/level_1/mem_2024.json")
rec = json.loads(f.read_text(encoding="utf-8"))
rec["status"] = "pending"
rec["retries"] = 0
f.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"reset mem_2024 -> pending")
