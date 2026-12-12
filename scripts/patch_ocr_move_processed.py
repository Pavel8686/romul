"""V4.14e: ocr_scan_pdf.py — перемещать PDF в scans/processed/ после OCR."""
from pathlib import Path

PATH = Path("scripts/ocr_scan_pdf.py")
src = PATH.read_text(encoding="utf-8")

if "V4.14e" in src:
    print("SKIP: V4.14e уже есть")
    raise SystemExit(0)

OLD = '''    print(f"  OK: загружено {len(ids)} chunks в {collection}", flush=True)'''

NEW = '''    print(f"  OK: загружено {len(ids)} chunks в {collection}", flush=True)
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
        print(f"  [WARN] move error: {e}", flush=True)'''

if OLD not in src:
    print("FAIL: не нашёл 'OK: загружено'")
    raise SystemExit(1)

src = src.replace(OLD, NEW, 1)
PATH.write_text(src, encoding="utf-8")
print("OK: ocr_scan_pdf.py — PDF → scans/processed/ (V4.14e)")