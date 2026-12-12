"""V4.10m: сканирует books/ — битые PDF -> data/inbox/crash/.
Использование:
    python scripts/quarantine_broken_pdfs.py             # все битые
    python scripts/quarantine_broken_pdfs.py --dry-run   # только показать
"""
import shutil
import sys
from pathlib import Path

BOOKS_DIR = Path("data/inbox/books")
CRASH_DIR = Path("data/inbox/crash")

def is_broken_pdf(path):
    """True, если pypdf не может открыть PDF."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        _ = len(reader.pages)  # триггерит парсинг
        return False
    except Exception:
        return True

def main(dry_run=False):
    if not BOOKS_DIR.exists():
        print(f"FAIL: {BOOKS_DIR} не существует")
        return 1
    CRASH_DIR.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(BOOKS_DIR.rglob("*.pdf"))
    print(f"PDF в books/: {len(pdfs)}")
    if dry_run:
        print("  [DRY RUN: только показать]")

    broken = 0
    for p in pdfs:
        if is_broken_pdf(p):
            broken += 1
            dest = CRASH_DIR / p.name
            if dest.exists():
                dest = CRASH_DIR / f"{p.stem}_{int(__import__('time').time())}.pdf"
            print(f"  ❌ {p.name[:70]}")
            if not dry_run:
                try:
                    shutil.move(str(p), str(dest))
                    print(f"     → {dest.name}")
                except Exception as e:
                    print(f"     ⚠️ move error: {e}")

    print(f"\nИтого битых: {broken}")
    if not dry_run and broken > 0:
        print(f"Перемещено в {CRASH_DIR}")
    return 0

if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv
    sys.exit(main(dry_run=dry_run))