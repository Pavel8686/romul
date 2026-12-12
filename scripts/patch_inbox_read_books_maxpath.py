"""V4.13i: inbox_watcher.py — обход MAX_PATH в read_books move (V4.13c).

Проблема: `shutil.move(str(path), str(dest))` для read_books → MAX_PATH → WinError 3.
Фикс: safe_dest() с \\?\ префиксом + сокращение имён > 80.
"""
from pathlib import Path
import re

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8", errors="replace")
src_lf = src.replace("\r\n", "\n")

if "V4.13i" in src_lf:
    print("SKIP: V4.13i уже есть")
    raise SystemExit(0)

# 1. Добавить helper safe_dest (после class InboxWatcher:)
HELPER = '''

def _safe_dest(dest: Path, base: Path) -> Path:
    """V4.13i: обход MAX_PATH (\\\\?\\ префикс + сокращение имён > 80)."""
    import sys as _sys
    if len(dest.name) > 80:
        import hashlib as _h
        stem = dest.stem
        hash_part = _h.md5(stem.encode("utf-8", errors="replace")).hexdigest()[:8]
        dest = dest.with_name(f"{stem[:60]}_{hash_part}{dest.suffix}")
    if _sys.platform == "win32":
        return Path("\\\\\\\\?\\\\" + str(dest.resolve()))
    return dest

'''

# Найти `class InboxWatcher:` и вставить helper перед ним
if "class InboxWatcher:" not in src_lf:
    print("FAIL: не нашёл 'class InboxWatcher:'")
    raise SystemExit(1)

src_lf = src_lf.replace("class InboxWatcher:", HELPER + "class InboxWatcher:", 1)
print("OK: helper _safe_dest добавлен")

# 2. Заменить `shutil.move(str(path), str(dest))` → с safe_dest
# Ищем 3 места с `shutil.move(str(path), str(dest))` (в read_books, MD5/title/name)
# Но shutil.move используется и в crash/scans/processed — нужно ТОЛЬКО read_books

# Заменяем блоки `dest = self.read_books / rel` ... `shutil.move`
# Проще: заменить все `shutil.move(str(path), str(dest))` ПОСЛЕ `self.read_books`
# Ищем паттерн: `dest = self.read_books / rel` ... `shutil.move(str(path), str(dest))`
PATTERN = re.compile(
    r'(                        dest = self\.read_books / rel\s*\n'
    r'(?:[^\n]*\n){0,5}?'
    r'                        )shutil\.move\(str\(path\), str\(dest\)\)',
    re.MULTILINE,
)

def _repl(m):
    return m.group(1) + 'shutil.move(str(path), str(_safe_dest(dest, self.read_books)))'

new_src, n = PATTERN.subn(_repl, src_lf)

if n == 0:
    print("WARN: не нашёл 'self.read_books / rel' + shutil.move")
    # fallback: заменить ВСЕ shutil.move(str(path), str(dest)) в блоках с self.read_books
    # Ищем `dest = self.read_books` и рядом shutil.move
    for line_m in re.finditer(r'self\.read_books[^\n]*', src_lf):
        print(f"  {line_m.group(0)!r}")
    raise SystemExit(1)

PATH.write_text(new_src, encoding="utf-8")
print(f"OK: {PATH} — {n} мест read_books с _safe_dest")