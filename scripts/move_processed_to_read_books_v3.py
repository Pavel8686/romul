"""V4.13d: одноразово переместить уже прочитанные в read_books/.

Проверка: md5 + name + title (все 3 источника).
Фикс: обход MAX_PATH (\\?\ префикс), сокращение имён, KeyboardInterrupt-safe.
"""
from pathlib import Path
import json
import shutil
import hashlib
import time
import sys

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

# Список прочитанных файлов (name + title + md5)
# Для titles — используем и title, и name (на случай, если title = name)
# Собираем "прочитанные" по name (path.name) и по title (file_title)
processed_titles_set = set(pt.values()) if isinstance(pt, dict) else set(pt)
# Также добавляем имена (keys) — на случай, если title совпадает с именем
if isinstance(pt, dict):
    processed_titles_set.update(pt.keys())


def safe_dest(dest: Path) -> Path:
    """Обход MAX_PATH: \\?\ префикс + сокращение имён > 80 символов."""
    if len(dest.name) > 80:
        stem = dest.stem
        hash_part = hashlib.md5(stem.encode("utf-8", errors="replace")).hexdigest()[:8]
        dest = dest.with_name(f"{stem[:60]}_{hash_part}{dest.suffix}")
    if sys.platform == "win32":
        return Path("\\\\?\\" + str(dest.resolve()))
    return dest


def _file_title(path: Path) -> str:
    """Упрощённое извлечение title (как в InboxWatcher)."""
    # Убираем расширение и суффиксы "_ -- ..." (грубо)
    return path.stem


moved = 0
skipped = 0
errors = 0
t0 = time.time()

try:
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

        title = _file_title(path)

        is_read = (
            md5 in processed_hashes
            or path.name in processed_names
            or path.name in processed_titles_set
            or title in processed_titles_set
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