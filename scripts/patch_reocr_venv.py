"""V4.14h2: reocr_15_books.py — использовать sys.executable (текущий Python)."""
import sys
from pathlib import Path

PATH = Path("scripts/reocr_15_books.py")
src = PATH.read_text(encoding="utf-8")

if "V4.14h2" in src:
    print("SKIP: V4.14h2 уже есть")
    raise SystemExit(0)

OLD = '["python", "-X", "utf8", "scripts/ocr_scan_pdf.py", str(pdf), coll, "rus+eng"]'
NEW = '[sys.executable, "-X", "utf8", "scripts/ocr_scan_pdf.py", str(pdf), coll, "rus+eng"]'

if OLD not in src:
    print("FAIL: не нашёл '[\"python\", ...]'")
    for line in src.split("\n"):
        if '"python"' in line or "sys.executable" in line:
            print(f"  {line!r}")
    raise SystemExit(1)

src = src.replace(OLD, NEW, 1)

# Добавить import sys в начало (если нет)
if "\nimport sys" not in src and not src.startswith("import sys"):
    src = src.replace("import subprocess", "import sys\nimport subprocess", 1)
    print("OK: добавлен 'import sys'")

PATH.write_text(src, encoding="utf-8")
print("OK: reocr_15_books.py — sys.executable (V4.14h2)")