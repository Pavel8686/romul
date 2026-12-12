"""Запуск InboxWatcher.scan() вручную."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from inbox_watcher import InboxWatcher

watcher = InboxWatcher()
result = watcher.scan(auto_learn=True)
print(f"\nРезультат: {result}")