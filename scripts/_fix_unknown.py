import json
from pathlib import Path

UNKNOWN_DIR = Path("containers/memory/unknown")
LEVEL1 = UNKNOWN_DIR / "level_1"
LEVEL1.mkdir(parents=True, exist_ok=True)

# 1. Удалить старые level_2 (version, ls, ...) — мусор
deleted = 0
for f in (UNKNOWN_DIR / "level_2").glob("mem_*.json"):
    f.unlink()
    deleted += 1
print(f"deleted from level_2: {deleted}")

# 2. Переместить 26 из корня в level_1
moved = 0
for f in UNKNOWN_DIR.glob("mem_*.json"):
    if f.parent.name.startswith("level_") or f.parent.name == "archive":
        continue
    try:
        rec = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        continue
    rec["level"] = "level_1"
    target = LEVEL1 / f.name
    target.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    f.unlink()
    moved += 1
print(f"moved to level_1: {moved}")
