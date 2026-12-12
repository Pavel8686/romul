"""V4.9b: тест find_new — MD5 дедупликация."""
import sys
sys.path.insert(0, "scripts")
from pathlib import Path
from inbox_watcher import InboxWatcher

root = Path(".").resolve()
w = InboxWatcher(root)
print("state keys:", list(w.state.keys()))
print("processed names:", len(w.state.get("processed", [])))
print("processed hashes:", len(w.state.get("processed_hashes", [])))
print("processed titles:", len(w.state.get("processed_titles", [])))

new = w.find_new()
print(f"\nnew files: {len(new)}")
for fn, p in new[:5]:
    print(f"  {fn}/{p.name}")