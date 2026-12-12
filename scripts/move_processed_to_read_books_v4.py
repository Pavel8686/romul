"""V4.13f: одноразово переместить уже прочитанные в read_books/.

Использует ТОЧНЫЕ методы InboxWatcher._file_hash() и _file_title(),
чтобы совпасть с state (как find_new()).
"""
from pathlib import Path
import json
import shutil
import hashlib
import time
import sys

sys.path.insert(0, "scripts")
from inbox_watcher import InboxWatcher

ROOT = Path(".").resolve()
INBOX = ROOT / "data" / "inbox"
READ_BOOKS = INBOX / "read_books"
READ_BOOKS.mkdir(parents=True, exist_ok=True)

# Используем ТОЧНЫЕ методы InboxWatcher
watcher = InboxWatcher(ROOT)
state = watcher.state

ph = state.get("processed_hashes", {})
pt = state.get("processed_titles", {})
pn = state.get("processed_names", [])

processed_hashes = set(ph.values()) if isinstance(ph, dict) else set(ph)
processed_titles = set(pt.values()) if isinstance(pt, dict) else set(pt)
processed_names = set(pn) if isinstance(pn, (list, set)) else set(pn.keys() if isinstance(pn, dict) else [])

# Также добавим keys (имена файлов) — на случай, если title = name
if isinstance(pt, dict):
    processed_titles.update(pt.keys())
if isinstance(ph, dict):
    processed_hashes.update(ph.keys())  # keys = имена файлов


def safe_dest(dest: Path) -> Path:
    """Обход MAX_PATH: \\\\?\\ префикс + сокращение имён > 80 символов."""
    if len(dest.name) > 80:
        stem = dest.stem
        hash_part = hashlib.md5(stem.encode("utf-8", errors="replace")).hexdigest()[:8]
        dest = dest.with_name(f"{stem[:60]}_{hash_part}{dest.suffix}")
    if sys.platform == "win32":
        return Path("\\\\?\\" + str(dest.resolve()))
    return dest


print(f"state: hashes={len(processed_hashes)}, titles={len(processed_titles)}, names={len(processed_names)}")

moved = 0
skipped = 0
errors = 0
t0 = time.time()

try:
    for path in INBOX.rglob("*.pdf"):
        if any(p.name in ("read_books", "processed", "djvu", "crash", "unknown_books") for p in path.parents):
            continue
        try:
            # ТОЧНЫЕ методы InboxWatcher
            h = watcher._file_hash(path)
            t = watcher._file_title(path)
        except Exception as e:
            print(f"  ⚠️ hash/title error: {path.name[:60]}: {e}", flush=True)
            errors += 1
            continue

        is_read = (
            (h and h in processed_hashes)
            or path.name in processed_names
            or (t and t in processed_titles)
            or path.name in processed_titles  # на случай, если title = name
        )

        if is_read:
            rel = path.relative_to(INBOX)
            dest = READ_BOOKS / rel
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.exists():
                    dest = dest.with_name(f"{dest.stem}_{int(time.time())}{dest.suffix}")
                dest = safe_dest(dest)
                shutil.move(str(path), str(dest))
                moved += 1
                if moved % 20 == 0:
                    print(f"  📚 {moved} перемещено... ({rel.name[:60]})", flush=True)
            except Exception as e:
                print(f"  ⚠️ move error: {rel.name[:80]}: {e}", flush=True)
                errors += 1
        else:
            skipped += 1

except KeyboardInterrupt:
    print("\n\n⏸️  Прервано (Ctrl+C). Прогресс сохранён.")

elapsed = time.time() - t0
print(f"\nИтого: moved={moved}, skipped={skipped}, errors={errors}, time={elapsed:.1f}s")