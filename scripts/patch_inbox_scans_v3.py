"""V4.13h3: inbox_watcher.py — scans/ (UTF-8-safe, проверка до записи).

Патч v1 не сохранился: read_text(encoding="utf-8") упал на кракозябрах,
или SKIP сработал до write_text.
v3 — read_text(errors="replace") (кракозябры не ломают), write_text(utf-8),
проверка self.scans ДО записи.
"""
from pathlib import Path
import re

PATH = Path("scripts/inbox_watcher.py")

# Читаем с errors="replace" (кракозябры не ломают чтение)
src = PATH.read_text(encoding="utf-8", errors="replace")
src_lf = src.replace("\r\n", "\n")

print(f"До: self.scans={'self.scans' in src_lf}, len={len(src_lf)}")

# 1. Добавить self.scans в __init__ (после self.read_books)
if "self.scans" not in src_lf:
    OLD_INIT = '''        self.read_books = self.inbox / "read_books"
        self.read_books.mkdir(parents=True, exist_ok=True)
'''
    NEW_INIT = '''        self.read_books = self.inbox / "read_books"
        self.read_books.mkdir(parents=True, exist_ok=True)
        # V4.13h: scans (PDF-картинки, 0 текста — для OCR)
        self.scans = self.inbox / "scans"
        self.scans.mkdir(parents=True, exist_ok=True)
'''
    if OLD_INIT not in src_lf:
        print("FAIL: не нашёл self.read_books в __init__")
        raise SystemExit(1)
    src_lf = src_lf.replace(OLD_INIT, NEW_INIT, 1)
    print("OK: self.scans добавлен в __init__")
else:
    print("SKIP: self.scans уже есть в __init__")

# 2. В _process_file — при пустом text → scans/
m_process = re.search(r"(    def _process_file\([^\)]*\):.*?)(?=\n    def |\n    # =|\Z)", src_lf, re.DOTALL)
if not m_process:
    print("FAIL: не нашёл _process_file")
    raise SystemExit(1)

BODY = m_process.group(1)

if "self.scans" in BODY:
    print("SKIP: self.scans уже есть в _process_file")
else:
    # Найти `if not text or len(text) < 50:` — regex с кракозябрами
    m = re.search(
        r"(            if not text or len\(text\) < 50:\s*\n\s+print\([^\n]*\)\s*\n\s+return None\s*\n)",
        BODY,
    )
    if not m:
        print("FAIL: не нашёл 'if not text or len(text) < 50:'")
        for line_m in re.finditer(r"if not text[^\n]*", BODY):
            print(f"  {line_m.group(0)!r}")
        raise SystemExit(1)

    OLD = m.group(1)
    NEW = '''            if not text or len(text) < 50:
                print(f"  [EMPTY] Файл пустой или слишком короткий")
                # V4.13h3: пустой text (скан) → scans/ (для OCR)
                try:
                    dest = self.scans / path.name
                    if dest.exists():
                        import time as _t
                        dest = self.scans / f"{path.stem}_{int(_t.time())}{path.suffix}"
                    shutil.move(str(path), str(dest))
                    print(f"  [SCAN] Перемещено в scans/: {path.name[:60]}")
                except Exception as e:
                    print(f"  [WARN] scans move error: {e}")
                return None
'''
    BODY_NEW = BODY.replace(OLD, NEW, 1)
    src_lf = src_lf.replace(BODY, BODY_NEW, 1)
    print("OK: пустой text (сканы) → scans/ (v3)")

# 3. Проверка ДО записи
print(f"После: self.scans={'self.scans' in src_lf}, len={len(src_lf)}")
if "self.scans" not in src_lf:
    print("FAIL: self.scans не добавлен — не пишу файл")
    raise SystemExit(1)

PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — записан (UTF-8, {len(src_lf)} символов)")