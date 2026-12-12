"""V3.33.3: тест archive_old — создаём pending с датой 2020, архивируем."""
import sys, json
sys.path.insert(0, "scripts")
from pathlib import Path

root = Path(__file__).resolve().parent.parent
test_path = root / "containers" / "memory" / "unknown" / "level_1" / "mem_test_archive.json"
test_path.parent.mkdir(parents=True, exist_ok=True)
test_record = {
    "id": "mem_test_archive",
    "content": "TEST: pending from 2020, should be archived",
    "created": "2020-01-01T00:00:00",
    "status": "pending",
    "level": "level_1",
    "retries": 0,
    "force_attempts": 0,
}
with open(test_path, "w", encoding="utf-8") as f:
    json.dump(test_record, f, ensure_ascii=False, indent=2)
print(f"created: {test_path}")

from unknown_memory import UnknownMemory
um = UnknownMemory(root)
n = um.archive_old(days=30)
print(f"archive_old(30) archived: {n}")

archived_path = root / "containers" / "memory" / "unknown" / "archive" / "mem_test_archive.json"
print(f"archived exists: {archived_path.exists()}")
print(f"source exists:   {test_path.exists()}")

if archived_path.exists() and not test_path.exists():
    print("OK: archive_old работает (файл в archive/, не в level_1/)")
    archived_path.unlink()
else:
    print("FAIL: archive_old не работает")