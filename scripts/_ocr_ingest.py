"""
V3.31.4: OCR-ингест для PDF-сканов (без текстового слоя).
Использование:
    python scripts/_ocr_ingest.py <pdf_path> <collection> [lang]
"""
from __future__ import annotations

import re
import sys
import shutil
from pathlib import Path

import pytesseract
from pdf2image import convert_from_path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\Users\Romul\AppData\Local\Microsoft\WinGet\Packages\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\poppler-25.07.0\Library\bin"

from vector_store import VectorStore


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\S\r\n]{2,}", " ", text)
    return text.strip()


def chunk_text(text: str, size: int = 800, overlap: int = 100):
    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + size, n)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap if end < n else n
    return chunks


def main():
    if len(sys.argv) < 3:
        print("Usage: python _ocr_ingest.py <pdf_path> <collection> [lang]")
        return 1
    pdf = Path(sys.argv[1])
    collection = sys.argv[2]
    lang = sys.argv[3] if len(sys.argv) > 3 else "rus+eng"

    if not pdf.exists():
        print(f"NOT FOUND: {pdf}")
        return 1

    print(f"=== OCR: {pdf.name} -> {collection} (lang={lang}) ===")
    print("Конвертация PDF в изображения (dpi=200)...")
    pages = convert_from_path(str(pdf), dpi=200, poppler_path=POPPLER_PATH)
    total = len(pages)
    print(f"Страниц: {total}")

    all_text = []
    for i, page in enumerate(pages, 1):
        txt = pytesseract.image_to_string(page, lang=lang)
        txt = clean_text(txt)
        if txt:
            all_text.append(txt)
        if i % 20 == 0 or i == total:
            print(f"  OCR {i}/{total}", flush=True)

    full_text = "\n".join(all_text)
    print(f"Символов: {len(full_text)}")
    if len(full_text) < 100:
        print("ПУСТО — OCR не дал текста")
        return 1

    chunks = chunk_text(full_text, size=800, overlap=100)
    print(f"Chunks: {len(chunks)}")

    vs = VectorStore()
    meta = [{"source": pdf.stem, "ocr": True, "lang": lang} for _ in chunks]
    ids = vs.add_documents(chunks, metadatas=meta, collection=collection)
    print(f"OK: загружено {len(ids)} chunks в {collection}")

    # V4.8: если pdf уже в processed/ — не создавать processed/processed/
    if pdf.parent.name == "processed":
        print(f"Уже в processed/: {pdf}")
    else:
        dest_dir = pdf.parent / "processed"
        dest_dir.mkdir(exist_ok=True)
        shutil.move(str(pdf), str(dest_dir / pdf.name))
        print(f"Перемещено в {dest_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
