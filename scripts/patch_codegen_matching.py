"""V4.1c: CodeGenerator — приоритет matching (длинные/точные > короткие).
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v41c
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v41c")

# Точный ANCHOR — _find_template (пришли фрагмент в чате — подгоню)
# Пока — по описанию (найдём по "def _find_template")
ANCHOR = "def _find_template(self, description):"

NEW_BODY = '''def _find_template(self, description):
    """V4.1c: приоритет — длинные/точные keywords > короткие/подстрока."""
    desc = description.lower()
    # 1. Точное совпадение (keyword == целое слово)
    tokens = set(desc.split())
    for kw, code in self.TEMPLATES.items():
        if kw.lower() in tokens:
            return code
    # 2. Подстрока, длинные first (специфичные > общие)
    matches = [
        (kw, code) for kw, code in self.TEMPLATES.items()
        if kw.lower() in desc
    ]
    if matches:
        matches.sort(key=lambda x: -len(x[0]))  # длинные первые
        return matches[0][1]
    return None
'''

def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.1c: приоритет" in src:
        print("OK: V4.1c уже применён")
        return 0
    if ANCHOR not in src:
        print("FAIL: не нашёл 'def _find_template(self, description):'")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern '_find_template' -Context 0,15")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")

    # Заменяем старую _find_template на новую (от `def _find_template` до следующего `def `)
    import re
    m = re.search(r"^    def _find_template\b.*?(?=^    def |\Z)", src, re.M | re.S)
    if not m:
        print("FAIL: не нашёл тело _find_template (regex)")
        return 3
    src = src[:m.start()] + "    " + NEW_BODY + "\n" + src[m.end():]

    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.1c: приоритет matching)")
    print("Проверка: python .\\scripts\\test_coding_v2.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())