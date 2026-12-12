"""V4.9c: backfill MD5 + title рекурсивно по data/inbox/books/.
Идемпотентно. Бэкап: data/inbox/watcher_state.json.bak.v49c
"""
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from inbox_watcher import InboxWatcher

ROOT = Path(".").resolve()
w = InboxWatcher(ROOT)

# 1. собрать все файлы из data/inbox/books/ (рекурсивно)
books_root = ROOT / "data" / "inbox" / "books"
articles_root = ROOT / "data" / "inbox" / "articles"

count_hash = 0
count_title = 0
count_name = 0
seen_hashes = set(w.state.get("processed_hashes", []))
seen_titles = set(w.state.get("processed_titles", []))
seen_names = set(w.state.get("processed", []))

for root in (books_root, articles_root):
    if not root.exists():
        continue
    for path in root.rglob("*"):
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
        if path.name not in seen_names:
            w.state.setdefault("processed", []).append(path.name)
            seen_names.add(path.name)
            count_name += 1

# 2. сохранить
w._save_state()
print(f"OK: names +{count_name}, hashes +{count_hash}, titles +{count_title}")
print(f"state: names={len(w.state.get('processed', []))}, "
      f"hashes={len(w.state.get('processed_hashes', []))}, "
      f"titles={len(w.state.get('processed_titles', []))}")