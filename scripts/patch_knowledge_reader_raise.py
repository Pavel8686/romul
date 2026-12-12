"""V4.13g: knowledge_reader.py — raise, если PDF не читается (все страницы пусты)."""
from pathlib import Path
import re

PATH = Path("scripts/knowledge_reader.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# Найти `def read_pdf` целиком
m = re.search(r"(    def read_pdf\([^\)]*\):.*?)(?=\n    def |\n    # =|\Z)", src_lf, re.DOTALL)
if not m:
    print("FAIL: не нашёл read_pdf")
    raise SystemExit(1)

OLD_BODY = m.group(1)

if "V4.13g" in OLD_BODY:
    print("SKIP: V4.13g уже есть в read_pdf")
    raise SystemExit(0)

NEW_BODY = '''    def read_pdf(self, path):
        """Читает PDF-файл, возвращает текст + список страниц.

        V4.13g: если PDF не читается (PdfReadError) или ВСЕ страницы пусты —
        raise, чтобы _process_file переместил в crash/.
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
        result = "\\n".join(full_text)
        if not result or len(result.strip()) < 50:
            raise RuntimeError(f"PDF пустой: {len(result)} символов, {len(pages)} страниц")
        return result, pages
'''

src_lf = src_lf.replace(OLD_BODY, NEW_BODY, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — read_pdf raise, если PDF пустой")