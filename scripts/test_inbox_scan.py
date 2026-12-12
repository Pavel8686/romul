"""V3.33.3: тест scan() — файл → processed/, state обновлён."""
import sys
sys.path.insert(0, "scripts")
from pathlib import Path

root = Path(__file__).resolve().parent.parent

test_file = root / "data" / "inbox" / "articles" / "test_v333.txt"
test_file.parent.mkdir(parents=True, exist_ok=True)
test_file.write_text(
    "Это тестовый текст для проверки InboxWatcher v3.33.3. "
    "Он должен быть обработан и перемещён в processed/. " * 10,
    encoding="utf-8",
)
print(f"created: {test_file}")

from inbox_watcher import InboxWatcher
w = InboxWatcher(root)
w.reset_state()
result = w.scan(auto_learn=False, limit=1)
print(f"\nscan result: {result}")

processed_dir = root / "data" / "inbox" / "processed"
processed_files = list(processed_dir.glob("test_v333*"))
print(f"\nprocessed files: {[f.name for f in processed_files]}")
print(f"source exists: {test_file.exists()}")
print(f"in state: {'test_v333.txt' in w.state['processed']}")

if processed_files and not test_file.exists() and "test_v333.txt" in w.state["processed"]:
    print("\nOK: scan() работает (файл в processed/, state обновлён)")
    for f in processed_files:
        f.unlink()
else:
    print("\nFAIL: scan() не работает")