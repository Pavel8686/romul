"""V4.12: inbox_watcher.py — вернуть crash_dir В __init__ (потерян в V4.10).

Точная проверка: `self.crash_dir =` (присваивание), не просто упоминание.
Если crash_dir используется в _process_file, но не создан в __init__ —
добавляем в __init__ после self.djvu_dir.
"""
from pathlib import Path

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# 1. Проверить: есть ли ПРИСВАИВАНИЕ self.crash_dir = (в __init__)
if "self.crash_dir =" in src_lf:
    print("SKIP: self.crash_dir = уже есть (присваивание найдено)")
    raise SystemExit(0)

# 2. Проверить: используется ли self.crash_dir где-то (в _process_file)
if "self.crash_dir" not in src_lf:
    print("WARN: self.crash_dir вообще не используется — патч не нужен")
    raise SystemExit(0)

# 3. Найти конец __init__ — после self.djvu_dir.mkdir или self.state_file
#    Вставляем crash_dir ПОСЛЕ self.djvu_dir.mkdir(parents=True, exist_ok=True)
OLD = """        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
"""

NEW = """        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
        # V4.12: crash_dir (используется в _process_file, но потерян в __init__)
        self.crash_dir = self.inbox / "crash"
        self.crash_dir.mkdir(parents=True, exist_ok=True)
"""

if OLD not in src_lf:
    print("FAIL: не нашёл self.djvu_dir (V4.10k) — ищу варианты...")
    import re
    for m in re.finditer(r"self\.djvu_dir[^\n]*", src_lf):
        print(f"  {m.group(0)!r}")
    for m in re.finditer(r"self\.state_file[^\n]*", src_lf):
        print(f"  {m.group(0)!r}")
    raise SystemExit(1)

src_lf = src_lf.replace(OLD, NEW, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — crash_dir добавлен в __init__ (после self.djvu_dir)")