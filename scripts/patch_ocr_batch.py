"""V4.14b: ocr_scan_pdf.py — батчи по 50 страниц (фикс MemoryError)."""
from pathlib import Path

PATH = Path("scripts/ocr_scan_pdf.py")
src = PATH.read_text(encoding="utf-8")

if "V4.14b" in src:
    print("SKIP: V4.14b уже есть")
    raise SystemExit(0)

# Заменить блок convert_from_path на батчи по 50
OLD = '''    try:
        images = convert_from_path(str(pdf_path), dpi=dpi, poppler_path=POPPLER_PATH)
    except Exception as e:
        print(f"  FAIL pdf2image: {e}", flush=True)
        return ""
    print(f"  Страниц: {len(images)}", flush=True)
    texts = []
    for i, img in enumerate(images, 1):
        try:
            texts.append(pytesseract.image_to_string(img, lang=lang))
            if i % 10 == 0:
                print(f"    OCR: {i}/{len(images)}", flush=True)
        except Exception as e:
            print(f"    OCR стр.{i}: {e}", flush=True)
    return "\\n".join(texts)
'''

NEW = '''    # V4.14b: батчи по 50 страниц (фикс MemoryError на 500+ стр.)
    from pdf2image import pdfinfo_from_path
    try:
        info = pdfinfo_from_path(str(pdf_path), poppler_path=POPPLER_PATH)
        total = info["Pages"]
    except Exception as e:
        print(f"  FAIL pdfinfo: {e}", flush=True)
        return ""
    print(f"  Страниц: {total}", flush=True)
    texts = []
    BATCH = 50
    for start in range(1, total + 1, BATCH):
        end = min(start + BATCH - 1, total)
        print(f"    Батч {start}..{end}...", flush=True)
        try:
            images = convert_from_path(str(pdf_path), dpi=dpi, poppler_path=POPPLER_PATH,
                                       first_page=start, last_page=end, thread_count=1)
        except Exception as e:
            print(f"    FAIL pdf2image {start}..{end}: {e}", flush=True)
            continue
        for i, img in enumerate(images, start):
            try:
                texts.append(pytesseract.image_to_string(img, lang=lang))
            except Exception as e:
                print(f"    OCR стр.{i}: {e}", flush=True)
        print(f"    OCR: {end}/{total}", flush=True)
        del images  # освободить память
    return "\\n".join(texts)
'''

if OLD not in src:
    print("FAIL: не нашёл старый блок convert_from_path")
    for line in src.split("\n"):
        if "convert_from_path" in line:
            print(f"  {line!r}")
    raise SystemExit(1)

src = src.replace(OLD, NEW, 1)
PATH.write_text(src, encoding="utf-8")
print(f"OK: {PATH} — батчи по 50 страниц (V4.14b)")