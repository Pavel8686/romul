"""V4.10d: удалить title 8 DJVU из processed_titles (чтобы ингестировать).
Идемпотентно. Бэкап: data/inbox/watcher_state.json.bak.v410d3
"""
import json
import shutil
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from inbox_watcher import InboxWatcher

STATE = Path("data/inbox/watcher_state.json")
BAK = Path("data/inbox/watcher_state.json.bak.v410d3")

if not STATE.exists():
    print(f"FAIL: {STATE} не найден")
    raise SystemExit(1)

if not BAK.exists():
    shutil.copy2(STATE, BAK)
    print(f"Бэкап: {BAK}")

s = json.loads(STATE.read_text(encoding="utf-8"))

# 1. собрать title 8 DJVU
djvu_titles = set()
for d in [
    Path("data/inbox/books/coding"),
    Path("data/inbox/books/finance"),
    Path("data/inbox/books/python"),
    Path("data/inbox/books/processed"),
]:
    if not d.exists():
        continue
    for p in d.rglob("*.djvu"):
        t = InboxWatcher._file_title(p)
        if t:
            djvu_titles.add(t)

print(f"titles 8 DJVU: {len(djvu_titles)}")

# 2. удалить из processed_titles
before = len(s.get("processed_titles", []))
s["processed_titles"] = [t for t in s.get("processed_titles", []) if t not in djvu_titles]
after = len(s["processed_titles"])

print(f"titles: {before} → {after}")

STATE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK: сохранено")