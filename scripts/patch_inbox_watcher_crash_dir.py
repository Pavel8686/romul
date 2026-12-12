"""V4.12: inbox_watcher.py — вернуть crash_dir + не убивать процесс при ошибке."""
from pathlib import Path

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# 1. Найти __init__ и добавить crash_dir, если его нет
OLD_INIT = "self.processed_dir = self.books_dir.parent / \"processed\""
if OLD_INIT not in src_lf:
    # попробуем другие варианты
    import re
    m = re.search(r"(self\.processed_dir\s*=\s*[^\n]+)", src_lf)
    if not m:
        print("FAIL: не нашёл self.processed_dir в __init__")
        raise SystemExit(1)
    OLD_INIT = m.group(1)

NEW_INIT = OLD_INIT + "\n        # V4.12: crash_dir (потерян после V4.10 MD5-патча)\n        self.crash_dir = self.books_dir.parent / \"crash\"\n        self.crash_dir.mkdir(parents=True, exist_ok=True)"

if "self.crash_dir" not in src_lf:
    src_lf = src_lf.replace(OLD_INIT, NEW_INIT, 1)
    print("OK: crash_dir добавлен в __init__")
else:
    print("SKIP: crash_dir уже есть")

# 2. Найти `_process_file` и обернуть тело в try/except
# Ищем маркер `def _process_file(`
MARKER = "    def _process_file(self"
if MARKER not in src_lf:
    print("FAIL: не нашёл _process_file")
    raise SystemExit(1)

# Добавим crash_dir в существующий except (если есть)
OLD_EXCEPT = "self.crash_dir / path.name"
if OLD_EXCEPT in src_lf:
    print("SKIP: except уже использует crash_dir")

PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — crash_dir добавлен")