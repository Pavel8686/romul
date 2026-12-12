"""V4.4.1: test_generator.py — шаблоны *args + summary.
Проблема: add_numbers(x, y) не совпадает с add(a, b); summary пустой (error).
Идемпотентно. Бэкап: scripts/test_generator.py.bak.v441
"""
import shutil
from pathlib import Path

TG = Path("scripts/test_generator.py")
BAK = Path("scripts/test_generator.py.bak.v441")

# 1) Заменить шаблоны (более общие)
OLD_TEMPLATES = '''# Шаблоны тестов (по regex из code)
TEMPLATES = ['''
NEW_TEMPLATES = '''# Шаблоны тестов (по regex из code)
# V4.4.1: более общие regex (add_numbers, is_even_number, ...)
TEMPLATES = ['''
REPLACEMENTS = [
    # add: any args
    (r'    (r"def add\\w*\\(a,\\s*b\\)", """\ndef test_add\(\):\n    assert add\(2, 3\) == 5\n    assert add\(-1, 1\) == 0\n    assert add\(0, 0\) == 0\n"""),',
     r'    (r"def add\\w*\\([^)]+\\)", """\ndef test_add():\n    assert add(2, 3) == 5\n    assert add(-1, 1) == 0\n    assert add(0, 0) == 0\n"""),'),
]


def main():
    if not TG.exists():
        print(f"FAIL: {TG} не найден")
        return 1
    src = TG.read_text(encoding="utf-8")
    if "V4.4.1: более общие regex" in src:
        print("OK: V4.4.1 уже применён")
        return 0
    if OLD_TEMPLATES not in src:
        print("FAIL: не нашёл '# Шаблоны тестов'")
        return 2
    if not BAK.exists():
        shutil.copy2(TG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD_TEMPLATES, NEW_TEMPLATES, 1)
    # fix add
    src = src.replace(
        r'    (r"def add\w*\(a,\s*b\)", """\ndef test_add():\n    assert add(2, 3) == 5\n    assert add(-1, 1) == 0\n    assert add(0, 0) == 0\n"""),',
        r'    (r"def add\w*\([^)]+\)", """\ndef test_add():\n    assert add(2, 3) == 5\n    assert add(-1, 1) == 0\n    assert add(0, 0) == 0\n"""),'
    )
    TG.write_text(src, encoding="utf-8")
    print(f"OK: {TG} обновлён (V4.4.1)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())