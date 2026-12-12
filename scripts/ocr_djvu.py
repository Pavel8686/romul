r"""V4.15c: OCR для DJVU через ddjvu + pytesseract.

V4.15c: TIFF пишется в G:\Romul\tmp\djvu_ocr\ (не в tempfile),
чтобы антивирус/Defender не держали handle в системном Temp.
"""
import sys
import subprocess
import time
from pathlib import Path

DDJVU = r"C:\Program Files (x86)\DjVuLibre\ddjvu.exe"
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

import pytesseract
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
from PIL import Image, ImageSequence

sys.path.insert(0, "scripts")
from vector_store import VectorStore
from knowledge_reader import KnowledgeReader

# V4.15c: рабочая папка внутри проекта (не системный Temp)
TMP_DIR = Path(__file__).resolve().parent.parent / "tmp" / "djvu_ocr"


def ocr_djvu(djvu_path, lang="rus+eng", dpi=200):
    """DJVU → TIFF (ddjvu) → текст (pytesseract)."""
    print(f"  DJVU OCR: {djvu_path.name} (lang={lang}, dpi={dpi})...", flush=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    out_tif = TMP_DIR / f"{djvu_path.stem[:50]}_{int(time.time())}.tif"
    try:
        result = subprocess.run(
            [DDJVU, "-format=tiff", f"-scale={dpi}", str(djvu_path), str(out_tif)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=1800,
        )
    except FileNotFoundError:
        raise RuntimeError(f"ddjvu не найден: {DDJVU}")
    if result.returncode != 0:
        raise RuntimeError(f"ddjvu: {result.stderr[:300]}")
    if not out_tif.exists():
        raise RuntimeError("ddjvu не создал TIFF")
    print(f"  TIFF создан: {out_tif.stat().st_size / 1_048_576:.1f} MB", flush=True)
    texts = []
    img = None
    try:
        img = Image.open(out_tif)
        total = getattr(img, "n_frames", 1)
        print(f"  Страниц: {total}", flush=True)
        for i, frame in enumerate(ImageSequence.Iterator(img), 1):
            try:
                texts.append(pytesseract.image_to_string(frame, lang=lang))
                if i % 10 == 0 or i == total:
                    print(f"    OCR: {i}/{total}", flush=True)
            except Exception as e:
                print(f"    OCR стр.{i}: {e}", flush=True)
    except Exception as e:
        raise RuntimeError(f"PIL/pytesseract: {type(e).__name__}: {e}")
    finally:
        if img is not None:
            try:
                img.close()
            except Exception:
                pass
    # V4.15c: пытаемся удалить TIFF (не критично, если не получится)
    try:
        out_tif.unlink()
    except Exception:
        pass
    return "\n".join(texts)


def main():
    if len(sys.argv) < 2:
        print("Использование: python scripts/ocr_djvu.py <djvu> [collection] [lang]")
        sys.exit(1)
    djvu_path = Path(sys.argv[1])
    collection = sys.argv[2] if len(sys.argv) > 2 else "knowledge_coding"
    lang = sys.argv[3] if len(sys.argv) > 3 else "rus+eng"
    if not djvu_path.exists():
        print(f"FAIL: {djvu_path} не существует")
        sys.exit(1)
    print(f"=== DJVU OCR: {djvu_path.name} ===", flush=True)
    text = ocr_djvu(djvu_path, lang=lang)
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
        metadatas=[{"source": djvu_path.name, "ocr": True} for _ in chunks],
    )
    print(f"  OK: загружено {len(ids)} chunks в {collection}", flush=True)


if __name__ == "__main__":
    main()