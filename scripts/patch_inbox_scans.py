"""V4.13h: inbox_watcher.py — пустой text (сканы) → scans/."""
from pathlib import Path
import re

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# 1. Добавить self.scans в __init__ (после self.read_books)
OLD_INIT = '''        self.read_books = self.inbox / "read_books"
        self.read_books.mkdir(parents=True, exist_ok=True)
'''
NEW_INIT = '''        self.read_books = self.inbox / "read_books"
        self.read_books.mkdir(parents=True, exist_ok=True)
        # V4.13h: scans (PDF-картинки, 0 текста — для OCR)
        self.scans = self.inbox / "scans"
        self.scans.mkdir(parents=True, exist_ok=True)
'''

if "self.scans" not in src_lf:
    if OLD_INIT not in src_lf:
        print("FAIL: не нашёл self.read_books")
        raise SystemExit(1)
    src_lf = src_lf.replace(OLD_INIT, NEW_INIT, 1)
    print("OK: self.scans добавлен в __init__")

# 2. В _process_file — при пустом text → перемещать в scans/
m = re.search(
    r"(            if not text or len\(text\) < 50:\s*\n\s+print\([^\n]*\)\s*\n\s+return None\s*\n)",
    src_lf,
)
if not m:
    print("FAIL: не нашёл 'if not text or len(text) < 50:'")
    for line_m in re.finditer(r"if not text[^\n]*", src_lf):
        print(f"  {line_m.group(0)!r}")
    raise SystemExit(1)

OLD = m.group(1)

NEW = '''            if not text or len(text) < 50:
                print(f"  [EMPTY] Файл пустой или слишком короткий")
                # V4.13h: пустой text (скан) → scans/ (для OCR)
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

if "V4.13h" in src_lf:
    print("SKIP: V4.13h уже есть")
    raise SystemExit(0)

src_lf = src_lf.replace(OLD, NEW, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — пустой text (сканы) → scans/")