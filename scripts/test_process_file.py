"""V3.33.3: тест _process_file — файл → processed/, state обновлён."""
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
# _process_file НАПРЯМУЮ (без scan, чтобы не зависеть от books/)
result = w._process_file("articles", test_file)
print(f"\n_process_file result: {result}")

processed_dir = root / "data" / "inbox" / "processed"
processed_files = list(processed_dir.glob("test_v333*"))
print(f"\nprocessed files: {[f.name for f in processed_files]}")
print(f"source exists: {test_file.exists()}")

if result is not None and processed_files and not test_file.exists():
    print("\nOK: _process_file работает (файл в processed/)")
    for f in processed_files:
        f.unlink()
else:
    print("\nFAIL: _process_file не работает")