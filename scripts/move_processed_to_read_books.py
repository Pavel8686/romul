"""V4.13: одноразово переместить уже прочитанные книги в read_books/.

Сканирует data/inbox/ рекурсивно, проверяет MD5 + name против watcher_state.json,
перемещает совпавшие в data/inbox/read_books/ (с сохранением относительного пути).
"""
from pathlib import Path
import json
import shutil
import hashlib
import time

ROOT = Path(".").resolve()
INBOX = ROOT / "data" / "inbox"
READ_BOOKS = INBOX / "read_books"
READ_BOOKS.mkdir(parents=True, exist_ok=True)

STATE_FILE = INBOX / "watcher_state.json"
if not STATE_FILE.exists():
    print(f"FAIL: {STATE_FILE} не существует")
    raise SystemExit(1)

state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
ph = state.get("processed_hashes", {})
pt = state.get("processed_titles", {})
pn = state.get("processed_names", [])

processed_hashes = set(ph.values()) if isinstance(ph, dict) else set(ph)
processed_titles = set(pt.values()) if isinstance(pt, dict) else set(pt)
processed_names = set(pn) if isinstance(pn, (list, set)) else set(pn.keys() if isinstance(pn, dict) else [])

print(f"state: hashes={len(processed_hashes)}, titles={len(processed_titles)}, names={len(processed_names)}")

moved = 0
skipped = 0
errors = 0
t0 = time.time()

for path in INBOX.rglob("*.pdf"):
    if any(p.name in ("read_books", "processed", "djvu", "crash", "unknown_books") for p in path.parents):
        continue
    try:
        h = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        md5 = h.hexdigest()
    except Exception:
        errors += 1
        continue

    if md5 in processed_hashes or path.name in processed_names:
        rel = path.relative_to(INBOX)
        dest = READ_BOOKS / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest = dest.with_name(f"{dest.stem}_{int(time.time())}{dest.suffix}")
        try:
            shutil.move(str(path), str(dest))
            moved += 1
            if moved % 50 == 0:
                print(f"  📚 {moved} перемещено... ({rel})")
        except Exception as e:
            print(f"  ⚠️ move error: {rel}: {e}")
            errors += 1
    else:
        skipped += 1

elapsed = time.time() - t0
print(f"\nИтого: moved={moved}, skipped={skipped}, errors={errors}, time={elapsed:.1f}s")