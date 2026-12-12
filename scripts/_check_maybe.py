import json
from pathlib import Path

LEVEL1 = Path("containers/memory/unknown/level_1")
for mid in ["mem_2009", "mem_2023", "mem_2024", "mem_2025"]:
    f = LEVEL1 / f"{mid}.json"
    if not f.exists():
        continue
    rec = json.loads(f.read_text(encoding="utf-8"))
    print(f"=== {mid}: {rec['content'][:60]!r} ===")
    for note in rec.get("notes", []):
        print(f"  {note}")
