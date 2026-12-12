"""V4.14: быстрый OCR-тест (первые N страниц)."""
import sys
from pathlib import Path

TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\Users\Romul\AppData\Local\Microsoft\WinGet\Packages\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\poppler-25.07.0\Library\bin"

import pytesseract
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
from pdf2image import convert_from_path


def main():
    if len(sys.argv) < 2:
        print("Использование: python scripts/ocr_test_pages.py <pdf> [lang] [first] [last]")
        sys.exit(1)
    pdf_path = Path(sys.argv[1])
    lang = sys.argv[2] if len(sys.argv) > 2 else "rus+eng"
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    last = int(sys.argv[4]) if len(sys.argv) > 4 else 5

    if not pdf_path.exists():
        print(f"FAIL: {pdf_path} не существует")
        sys.exit(1)

    print(f"=== OCR test: {pdf_path.name} ===", flush=True)
    print(f"  lang={lang}, pages={first}..{last}", flush=True)
    images = convert_from_path(str(pdf_path), dpi=200, poppler_path=POPPLER_PATH,
                               first_page=first, last_page=last)
    print(f"  Страниц: {len(images)}", flush=True)
    for i, img in enumerate(images, first):
        try:
            txt = pytesseract.image_to_string(img, lang=lang)
            print(f"\n--- стр.{i} ({len(txt)} символов) ---", flush=True)
            print(txt[:500], flush=True)  # первые 500 символов
        except Exception as e:
            print(f"  OCR стр.{i}: {e}", flush=True)


if __name__ == "__main__":
    main()