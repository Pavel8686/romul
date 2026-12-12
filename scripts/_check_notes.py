import json
from pathlib import Path

LEVEL1 = Path("containers/memory/unknown/level_1")
for f in sorted(LEVEL1.glob("mem_*.json"))[:5]:
    rec = json.loads(f.read_text(encoding="utf-8"))
    print(f"=== {rec['id']}: {rec['content'][:60]!r} ===")
    print(f"  status: {rec['status']}")
    for note in rec.get("notes", []):
        print(f"  note: {note}")
    print()
