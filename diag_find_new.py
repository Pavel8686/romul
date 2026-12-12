import sys
from pathlib import Path
sys.path.insert(0, r"G:\Romul")
from scripts.inbox_watcher import InboxWatcher

w = InboxWatcher()
new = w.find_new()
print("NEW FILES:", len(new))
for p in new[:40]:
    print("  ", p.name[:80])
