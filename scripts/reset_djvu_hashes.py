"""V4.10d: удалить MD5 8 DJVU из processed_hashes (чтобы повторно ингестировать).
Идемпотентно. Бэкап: data/inbox/watcher_state.json.bak.v410d2
"""
import json
import shutil
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from inbox_watcher import InboxWatcher

STATE = Path("data/inbox/watcher_state.json")
BAK = Path("data/inbox/watcher_state.json.bak.v410d2")

if not STATE.exists():
    print(f"FAIL: {STATE} не найден")
    raise SystemExit(1)

if not BAK.exists():
    shutil.copy2(STATE, BAK)
    print(f"Бэкап: {BAK}")

s = json.loads(STATE.read_text(encoding="utf-8"))

# 1. собрать MD5 8 DJVU
djvu_hashes = set()
for d in [
    Path("data/inbox/books/coding"),
    Path("data/inbox/books/finance"),
    Path("data/inbox/books/python"),
    Path("data/inbox/books/processed"),
]:
    if not d.exists():
        continue
    for p in d.rglob("*.djvu"):
        h = InboxWatcher._file_hash(p)
        if h:
            djvu_hashes.add(h)

print(f"MD5 8 DJVU: {len(djvu_hashes)}")

# 2. удалить из processed_hashes
before_h = len(s.get("processed_hashes", []))
s["processed_hashes"] = [h for h in s.get("processed_hashes", []) if h not in djvu_hashes]
after_h = len(s["processed_hashes"])

# 3. удалить из processed (имя)
before_n = len(s["processed"])
s["processed"] = [n for n in s["processed"] if not n.lower().endswith(".djvu")]
after_n = len(s["processed"])

print(f"hashes: {before_h} → {after_h}")
print(f"names: {before_n} → {after_n}")

STATE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK: сохранено")