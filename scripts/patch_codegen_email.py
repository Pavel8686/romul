"""V4.2b: CodeGenerator._find_template — приоритет длинных keywords.
Проблема: "проверк" матчится на "проверки email" -> check_sign.
Фикс: длинные keywords first (более специфичные).
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42b-email
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42b-email")

OLD = '''    def _find_template(self, description):
        """Ищет шаблон по ключевым словам (по корню слова)."""
        desc_lower = description.lower()
        # Сначала точное совпадение
        for keyword, template in TEMPLATES.items():
            if keyword in desc_lower:
                return template
        # Потом — по корню (первые 4-5 символов)
        for keyword, template in TEMPLATES.items():
            root = keyword[:5] if len(keyword) >= 5 else keyword
            if root in desc_lower:
                return template
        return None
'''

NEW = '''    def _find_template(self, description):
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


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2b: приоритет" in src:
        print("OK: V4.2b-email уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл '_find_template'")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern '_find_template' -Context 0,15")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2b: приоритет длинных keywords)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())