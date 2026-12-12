import json
from pathlib import Path

LEVEL1 = Path("containers/memory/unknown/level_1")
KEEP_RESOLVED = {"mem_2007"}  # реальный ответ (Что такое RSI?)

reset = 0
for f in LEVEL1.glob("mem_*.json"):
    rec = json.loads(f.read_text(encoding="utf-8"))
    if rec.get("status") != "resolved":
        continue
    if rec["id"] in KEEP_RESOLVED:
        continue
    rec["status"] = "pending"
    rec["retries"] = 0
    f.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    reset += 1
print(f"reset resolved -> pending: {reset} (kept {KEEP_RESOLVED})")
