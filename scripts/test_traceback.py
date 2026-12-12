"""V3.33.3b: тест traceback — _process_file на "битом" файле."""
import sys
sys.path.insert(0, "scripts")
from pathlib import Path

root = Path(__file__).resolve().parent.parent
bad_file = root / "data" / "inbox" / "articles" / "test_traceback.pdf"
bad_file.parent.mkdir(parents=True, exist_ok=True)
bad_file.write_bytes(b"%PDF-1.4\n% broken")
print(f"created: {bad_file}")

from inbox_watcher import InboxWatcher
w = InboxWatcher(root)
result = w._process_file("articles", bad_file)
print(f"\n_process_file result: {result}")
print(f"source exists: {bad_file.exists()}")

if bad_file.exists():
    bad_file.unlink()
print("\nOK: тест завершён (traceback должен быть в выводе выше)")