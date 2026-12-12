"""V4.10e: knowledge_reader.py — DJVU → PDF → OCR (Tesseract).
Проблема: ddjvu даёт PDF с картинками, pypdf → 0 chunks.
Фикс: OCR (Tesseract).
Идемпотентно. Бэкап: scripts/knowledge_reader.py.bak.v410e
"""
import shutil
from pathlib import Path

KR = Path("scripts/knowledge_reader.py")
BAK = Path("scripts/knowledge_reader.py.bak.v410e")

OLD = '''        elif suffix == ".djvu":
            # V4.10c: DJVU → PDF через ddjvu.exe
            import subprocess, tempfile
            DDJVU = r"C:\\Program Files (x86)\\DjVuLibre\\ddjvu.exe"
            if not Path(DDJVU).exists():
                DDJVU = "ddjvu"
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
                pdf_path = Path(tf.name)
            try:
                subprocess.run(
                    [DDJVU, "-format=pdf", str(path), str(pdf_path)],
                    check=True, capture_output=True, timeout=600,
                )
                return self.read_pdf(pdf_path)
            except Exception as e:
                raise NotImplementedError(f"DJVU: {type(e).__name__}: {e}")
            finally:
                try:
                    pdf_path.unlink(missing_ok=True)
                except Exception:
                    pass
'''

NEW = '''        elif suffix == ".djvu":
            # V4.10e: DJVU → PDF → OCR (Tesseract)
            import subprocess, tempfile
            import pytesseract
            from pdf2image import convert_from_path
            DDJVU = r"C:\\Program Files (x86)\\DjVuLibre\\ddjvu.exe"
            POPPLER = r"C:\\Users\\Romul\\AppData\\Local\\Microsoft\\WinGet\\Packages\\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\\poppler-25.07.0\\Library\\bin"
            if not Path(DDJVU).exists():
                DDJVU = "ddjvu"
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
                pdf_path = Path(tf.name)
            try:
                subprocess.run(
                    [DDJVU, "-format=pdf", str(path), str(pdf_path)],
                    check=True, capture_output=True, timeout=1800,
                )
                # OCR PDF (DJVU часто сканы)
                pages = convert_from_path(str(pdf_path), dpi=200, poppler_path=POPPLER)
                all_text = []
                for page in pages:
                    txt = pytesseract.image_to_string(page, lang="rus+eng")
                    txt = clean_text(txt)
                    if txt:
                        all_text.append(txt)
                return "\\n".join(all_text), []
            except Exception as e:
                raise NotImplementedError(f"DJVU: {type(e).__name__}: {e}")
            finally:
                try:
                    pdf_path.unlink(missing_ok=True)
                except Exception:
                    pass
'''

def main():
    if not KR.exists():
        print(f"FAIL: {KR} не найден")
        return 1
    src = KR.read_text(encoding="utf-8")
    if "V4.10e: DJVU" in src:
        print("OK: V4.10e уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл V4.10c блок")
        return 2
    if not BAK.exists():
        shutil.copy2(KR, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    KR.write_text(src, encoding="utf-8")
    print(f"OK: {KR} обновлён (DJVU → PDF → OCR)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())