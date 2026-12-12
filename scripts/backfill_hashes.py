"""V4.9c: backfill MD5 + title для существующих файлов в processed/.
Идемпотентно. Бэкап: data/inbox/watcher_state.json.bak.v49c
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from inbox_watcher import InboxWatcher

ROOT = Path(".").resolve()
w = InboxWatcher(ROOT)

# 1. собрать все файлы из processed/
processed_dirs = [
    ROOT / "data" / "inbox" / "books" / "processed",
    ROOT / "data" / "inbox" / "books" / "coding" / "processed",
    ROOT / "data" / "inbox" / "books" / "python" / "processed",
    ROOT / "data" / "inbox" / "books" / "finance" / "processed",
    ROOT / "data" / "inbox" / "articles" / "processed",
]

count_hash = 0
count_title = 0
seen_hashes = set(w.state.get("processed_hashes", []))
seen_titles = set(w.state.get("processed_titles", []))

for d in processed_dirs:
    if not d.exists():
        continue
    for path in d.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in (".pdf", ".txt", ".md", ".djvu", ".epub"):
            continue
        # MD5
        h = InboxWatcher._file_hash(path)
        if h and h not in seen_hashes:
            w.state.setdefault("processed_hashes", []).append(h)
            seen_hashes.add(h)
            count_hash += 1
        # title
        t = InboxWatcher._file_title(path)
        if t and t not in seen_titles:
            w.state.setdefault("processed_titles", []).append(t)
            seen_titles.add(t)
            count_title += 1
        # name (если ещё нет)
        if path.name not in w.state.get("processed", []):
            w.state.setdefault("processed", []).append(path.name)

# 2. сохранить
w._save_state()
print(f"OK: hashes +{count_hash}, titles +{count_title}")
print(f"state: names={len(w.state.get('processed', []))}, "
      f"hashes={len(w.state.get('processed_hashes', []))}, "
      f"titles={len(w.state.get('processed_titles', []))}")