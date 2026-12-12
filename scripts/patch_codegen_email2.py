"""V4.2c: CodeGenerator._find_template — exact match first (token == keyword).
Проблема: "проверки email" -> "проверк" матчится -> check_sign.
Фикс: сначала ТОЧНОЕ совпадение (keyword == token), потом длинные.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42c-email
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42c-email")

OLD = '''    def _find_template(self, description):
        """V4.2b: приоритет — длинные keywords first (специфичные > общие).

        "проверки знака" (13) > "проверк" (7) -> check_sign для "проверки знака".
        "проверки email" -> "проверк" НЕ матчится (нет "проверки знака").
        """
        desc_lower = description.lower()
        # 1) Подстрока, длинные first
        matches = [
            (kw, tpl) for kw, tpl in TEMPLATES.items()
            if kw.lower() in desc_lower
        ]
        if matches:
            matches.sort(key=lambda x: -len(x[0]))
            return matches[0][1]
        # 2) Fallback: корень keyword (первые 5 символов)
        for keyword, template in TEMPLATES.items():
            root = keyword[:5] if len(keyword) >= 5 else keyword
            if root in desc_lower:
                return template
        return None
'''

NEW = '''    def _find_template(self, description):
        """V4.2c: приоритет — exact token > длинные > подстрока > корень.

        "проверки email" -> НЕТ exact match -> НЕТ "проверки знака" -> Qwen.
        "проверки знака" -> "знак" exact token -> check_sign.
        """
        import re as _re
        desc_lower = description.lower()
        tokens = set(_re.findall(r"\\w+", desc_lower))

        # 1) Exact: keyword == целое слово
        for kw, tpl in TEMPLATES.items():
            if kw.lower() in tokens:
                return tpl

        # 2) Подстрока, длинные first
        matches = [
            (kw, tpl) for kw, tpl in TEMPLATES.items()
            if kw.lower() in desc_lower
        ]
        if matches:
            matches.sort(key=lambda x: -len(x[0]))
            return matches[0][1]

        # 3) Fallback: корень (первые 5)
        for kw, tpl in TEMPLATES.items():
            root = kw[:5] if len(kw) >= 5 else kw
            if root in desc_lower:
                return tpl
        return None
'''


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2c: приоритет — exact token" in src:
        print("OK: v4.2c-email уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл '_find_template' V4.2b")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern '_find_template' -Context 0,15")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2c: exact match first)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())