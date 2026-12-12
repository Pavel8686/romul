"""V4.13g2: knowledge_reader.py — убрать raise для сканов (оставить только PdfReader).

Сканы (0 текста) возвращают ("", []) — _process_file → scans/.
Битые PDF (PdfReadError на PdfReader) — raise → crash/.
"""
from pathlib import Path
import re

PATH = Path("scripts/knowledge_reader.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

m = re.search(r"(    def read_pdf\([^\)]*\):.*?)(?=\n    def |\n    # =|\Z)", src_lf, re.DOTALL)
if not m:
    print("FAIL: не нашёл read_pdf")
    raise SystemExit(1)

OLD_BODY = m.group(1)

if "V4.13g2" in OLD_BODY:
    print("SKIP: V4.13g2 уже есть")
    raise SystemExit(0)

NEW_BODY = '''    def read_pdf(self, path):
        """Читает PDF-файл, возвращает текст + список страниц.

        V4.13g2: raise ТОЛЬКО если PdfReader упал (битый PDF).
        Сканы (0 текста) — возвращают ("", []) — _process_file → scans/.
        """
        from pypdf import PdfReader
        try:
            reader = PdfReader(str(path))
        except Exception as e:
            raise RuntimeError(f"PdfReader: {type(e).__name__}: {e}") from e
        pages = []
        full_text = []
        for i, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
                pages.append({"page": i + 1, "text": text})
                full_text.append(text)
            except Exception as e:
                print(f"  Ошибка на стр. {i+1}: {e}")
        return "\\n".join(full_text), pages
'''

src_lf = src_lf.replace(OLD_BODY, NEW_BODY, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — read_pdf raise только при PdfReader (V4.13g2)")