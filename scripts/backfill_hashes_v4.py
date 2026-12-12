"""V4.9e: backfill MD5 + title — rglob books/ + processed/, отладка.
Идемпотентно. Бэкап: data/inbox/watcher_state.json.bak.v49e
"""
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from inbox_watcher import InboxWatcher

ROOT = Path(".").resolve()
w = InboxWatcher(ROOT)

books_root = ROOT / "data" / "inbox" / "books"

count_hash = 0
count_title = 0
count_name = 0
count_skip = 0
count_err = 0
seen_hashes = set(w.state.get("processed_hashes", []))
seen_titles = set(w.state.get("processed_titles", []))
seen_names = set(w.state.get("processed", []))

print(f"state до: names={len(seen_names)}, hashes={len(seen_hashes)}, titles={len(seen_titles)}")
print(f"books_root exists: {books_root.exists()}")

all_files = []
for path in books_root.rglob("*"):
    if not path.is_file():
        continue
    if path.suffix.lower() not in (".pdf", ".txt", ".md", ".djvu", ".epub"):
        continue
    all_files.append(path)

print(f"найдено файлов: {len(all_files)}")

for path in all_files:
    try:
        h = InboxWatcher._file_hash(path)
        if h and h not in seen_hashes:
            w.state.setdefault("processed_hashes", []).append(h)
            seen_hashes.add(h)
            count_hash += 1
        elif h in seen_hashes:
            count_skip += 1
        elif h is None:
            count_err += 1
            print(f"  ❌ MD5 fail: {path.name}")

        t = InboxWatcher._file_title(path)
        if t and t not in seen_titles:
            w.state.setdefault("processed_titles", []).append(t)
            seen_titles.add(t)
            count_title += 1

        if path.name not in seen_names:
            w.state.setdefault("processed", []).append(path.name)
            seen_names.add(path.name)
            count_name += 1
    except Exception as e:
        print(f"  ❌ {path.name}: {type(e).__name__}: {e}")
        count_err += 1

w._save_state()
print(f"\nOK: names +{count_name}, hashes +{count_hash}, titles +{count_title}, skip (MD5 dup)={count_skip}, err={count_err}")
print(f"state после: names={len(w.state.get('processed', []))}, "
      f"hashes={len(w.state.get('processed_hashes', []))}, "
      f"titles={len(w.state.get('processed_titles', []))}")