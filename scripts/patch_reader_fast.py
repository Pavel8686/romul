"""V4.10i: knowledge_reader.py — dpi=150 + lang=rus (для русских DJVU).
Идемпотентно. Бэкап: scripts/knowledge_reader.py.bak.v410i
"""
import shutil
from pathlib import Path

KR = Path("scripts/knowledge_reader.py")
BAK = Path("scripts/knowledge_reader.py.bak.v410i")

OLD_DPI = '''pages = convert_from_path(str(pdf_path), dpi=200, poppler_path=POPPLER)'''
NEW_DPI = '''pages = convert_from_path(str(pdf_path), dpi=150, poppler_path=POPPLER)  # V4.10i: 200→150'''

OLD_LANG = '''txt = pytesseract.image_to_string(page, lang="rus+eng")'''
NEW_LANG = '''txt = pytesseract.image_to_string(page, lang="rus")  # V4.10i: rus (быстрее)'''

def main():
    if not KR.exists():
        print(f"FAIL: {KR} не найден")
        return 1
    src = KR.read_text(encoding="utf-8")
    applied = []

    if OLD_DPI in src:
        src = src.replace(OLD_DPI, NEW_DPI, 1)
        applied.append("1. dpi 200 → 150")
    elif "V4.10i: 200→150" in src:
        applied.append("1. dpi 150 уже есть")
    else:
        applied.append("1. WARN: не нашёл dpi=200")

    if OLD_LANG in src:
        src = src.replace(OLD_LANG, NEW_LANG, 1)
        applied.append("2. lang rus+eng → rus")
    elif "V4.10i: rus" in src:
        applied.append("2. lang rus уже есть")
    else:
        applied.append("2. WARN: не нашёл lang='rus+eng'")

    for a in applied:
        print("  " + a)

    if any("WARN" in a for a in applied):
        print("\n⚠️ Часть не применена.")
        return 2

    if not BAK.exists():
        shutil.copy2(KR, BAK)
        print(f"\nБэкап: {BAK}")

    KR.write_text(src, encoding="utf-8")
    print(f"\nOK: {KR} обновлён (dpi=150, lang=rus)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())