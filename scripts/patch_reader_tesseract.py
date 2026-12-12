"""V4.10g: knowledge_reader.py — путь к tesseract.exe + poppler.
Идемпотентно. Бэкап: scripts/knowledge_reader.py.bak.v410g
"""
import shutil
from pathlib import Path

KR = Path("scripts/knowledge_reader.py")
BAK = Path("scripts/knowledge_reader.py.bak.v410g")

OLD = '''            import subprocess, tempfile
            import pytesseract
            from pdf2image import convert_from_path
'''

NEW = '''            import subprocess, tempfile
            import pytesseract
            # V4.10g: путь к tesseract.exe + poppler
            pytesseract.pytesseract.tesseract_cmd = r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
            from pdf2image import convert_from_path
'''

def main():
    if not KR.exists():
        print(f"FAIL: {KR} не найден")
        return 1
    src = KR.read_text(encoding="utf-8")
    if "V4.10g" in src:
        print("OK: V4.10g уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'import pytesseract'")
        print("Пришли: Get-Content .\\scripts\\knowledge_reader.py | Select-Object -Skip 84 -First 25")
        return 2
    if not BAK.exists():
        shutil.copy2(KR, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    KR.write_text(src, encoding="utf-8")
    print(f"OK: {KR} обновлён (путь к tesseract)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())