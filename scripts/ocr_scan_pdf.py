"""V4.14: OCR для data/inbox/scans/*.pdf (pytesseract + pdf2image).

Использование:
    python scripts/ocr_scan_pdf.py <pdf_path> [collection] [lang]

Примеры:
    python scripts/ocr_scan_pdf.py data/inbox/scans/book.pdf knowledge_coding rus+eng
    python scripts/ocr_scan_pdf.py data/inbox/scans/cn_book.pdf knowledge_coding chi_sim+chi_tra+eng
"""
import sys
from pathlib import Path

# Явные пути (не зависим от PATH сессии)
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\Users\Romul\AppData\Local\Microsoft\WinGet\Packages\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\poppler-25.07.0\Library\bin"

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pytesseract
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

from pdf2image import convert_from_path
from vector_store import VectorStore
from knowledge_reader import KnowledgeReader


def ocr_pdf(pdf_path, lang="rus+eng", dpi=200):
    print(f"  OCR: {pdf_path.name} (lang={lang}, dpi={dpi})...", flush=True)
    # V4.14b: батчи по 50 страниц (фикс MemoryError на 500+ стр.)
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
    return "\n".join(texts)


def main():
    if len(sys.argv) < 2:
        print("Использование: python scripts/ocr_scan_pdf.py <pdf> [collection] [lang]")
        sys.exit(1)
    pdf_path = Path(sys.argv[1])
    collection = sys.argv[2] if len(sys.argv) > 2 else "knowledge_coding"
    lang = sys.argv[3] if len(sys.argv) > 3 else "rus+eng"

    if not pdf_path.exists():
        print(f"FAIL: {pdf_path} не существует")
        sys.exit(1)

    print(f"=== OCR: {pdf_path.name} ===", flush=True)
    text = ocr_pdf(pdf_path, lang=lang)
    print(f"  Символов после OCR: {len(text)}", flush=True)

    if not text.strip():
        print("  ПУСТО — OCR не дал текста")
        sys.exit(2)

    reader = KnowledgeReader(Path(".").resolve())
    cleaned = reader.clean_text(text)
    chunks = reader.chunk_text(cleaned)
    print(f"  Chunks: {len(chunks)}", flush=True)

    if not chunks:
        print("  ПУСТО — chunks 0")
        sys.exit(3)

    vstore = VectorStore(Path(".").resolve())
    ids = vstore.add_documents(
        chunks,
        collection=collection,
        metadatas=[{"source": pdf_path.name, "ocr": True} for _ in chunks],
    )
    print(f"  OK: загружено {len(ids)} chunks в {collection}", flush=True)
    # V4.14e: перемещаем PDF в scans/processed/ (чтобы не читать повторно)
    try:
        import shutil
        processed_dir = pdf_path.parent / "processed"
        processed_dir.mkdir(parents=True, exist_ok=True)
        dest = processed_dir / pdf_path.name
        if dest.exists():
            import time as _t
            dest = processed_dir / f"{pdf_path.stem}_{int(_t.time())}{pdf_path.suffix}"
        shutil.move(str(pdf_path), str(dest))
        print(f"  [MOVED] PDF -> scans/processed/{dest.name[:60]}", flush=True)
    except Exception as e:
        print(f"  [WARN] move error: {e}", flush=True)


if __name__ == "__main__":
    main()