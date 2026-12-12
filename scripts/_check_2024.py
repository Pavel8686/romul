import json
from pathlib import Path

LEVEL1 = Path("containers/memory/unknown/level_1")
f = LEVEL1 / "mem_2024.json"
rec = json.loads(f.read_text(encoding="utf-8"))
print(f"=== {rec['id']}: {rec['content'][:80]!r} ===")
print(f"status: {rec['status']}")
for note in rec.get("notes", []):
    print(f"  {note}")
