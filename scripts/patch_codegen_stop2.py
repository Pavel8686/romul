"""V4.2c: CodeGenerator._generate_llm — stop только \\n\\n\\n (не \\ndef).
Проблема: stop=["\\n\\n\\n", "\\ndef ", "\\nclass "] обрезает import csv.
Фикс: stop=["\\n\\n\\n"] — только двойная пустая строка.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42c
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42c")

OLD = '''            result = _qwen_generate(
                prompt, max_tokens=300, temperature=0.0,
                stop=["\\n\\n\\n", "\\ndef ", "\\nclass "],
            )'''

NEW = '''            result = _qwen_generate(
                prompt, max_tokens=400, temperature=0.0,
                stop=["\\n\\n\\n"],
            )'''


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "stop=[\"\\n\\n\\n\"]" in src and "\\ndef " not in src:
        print("OK: v4.2c уже применён (только \\n\\n\\n)")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл блок stop=[...\\ndef...]")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern 'stop=' -Context 1,3")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (v4.2c: stop только \\n\\n\\n)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())