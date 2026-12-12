"""V4.8: _ocr_ingest.py — не создавать processed/processed/.
Идемпотентно. Бэкап: scripts/_ocr_ingest.py.bak.v48
"""
import shutil
from pathlib import Path

OCR = Path("scripts/_ocr_ingest.py")
BAK = Path("scripts/_ocr_ingest.py.bak.v48")

OLD = '''    dest_dir = pdf.parent / "processed"
    dest_dir.mkdir(exist_ok=True)
    shutil.move(str(pdf), str(dest_dir / pdf.name))
    print(f"Перемещено в {dest_dir}")
'''

NEW = '''    # V4.8: если pdf уже в processed/ — не создавать processed/processed/
    if pdf.parent.name == "processed":
        print(f"Уже в processed/: {pdf}")
    else:
        dest_dir = pdf.parent / "processed"
        dest_dir.mkdir(exist_ok=True)
        shutil.move(str(pdf), str(dest_dir / pdf.name))
        print(f"Перемещено в {dest_dir}")
'''

def main():
    if not OCR.exists():
        print(f"FAIL: {OCR} не найден")
        return 1
    src = OCR.read_text(encoding="utf-8")
    if "V4.8: если pdf уже в processed/" in src:
        print("OK: V4.8 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл блок 'dest_dir = pdf.parent / \"processed\"'")
        return 2
    if not BAK.exists():
        shutil.copy2(OCR, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    OCR.write_text(src, encoding="utf-8")
    print(f"OK: {OCR} обновлён (processed/processed/ фикс)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())