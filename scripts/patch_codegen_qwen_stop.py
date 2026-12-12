"""V4.2b: CodeGenerator._generate_llm — stop-tokens для Qwen (1 вариант).
Фикс: temperature=0.0, stop=["\\n\\n\\n", "\\ndef ", "\\nclass "], max_tokens=300.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42b
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42b")

OLD = '''            from llm_instruct import generate as _qwen_generate
            prompt = (
                f"Ты — Python-разработчик. Напиши функцию или класс для задачи: "
                f"{description}.\\nТолько код, без объяснений и markdown. "
                f"Используй `def` или `class`. Код должен быть валидным Python 3.11+."
            )
            print(f"  [Qwen2.5-7B fallback...]")
            result = _qwen_generate(prompt, max_tokens=400, temperature=0.2)'''

NEW = '''            from llm_instruct import generate as _qwen_generate
            prompt = (
                f"Ты — Python-разработчик. Напиши ОДИН вариант функции или класса для задачи: "
                f"{description}.\\nТолько код, без объяснений и markdown. "
                f"Используй `def` или `class`. Код должен быть валидным Python 3.11+.\\n"
                f"Не пиши альтернативы, не повторяйся, не добавляй примеры использования.\\n"
                f"Только один блок кода.\\n"
            )
            print(f"  [Qwen2.5-7B fallback...]")
            result = _qwen_generate(
                prompt, max_tokens=300, temperature=0.0,
                stop=["\\n\\n\\n", "\\ndef ", "\\nclass "],
            )'''


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2b: stop-tokens" in src:
        print("OK: V4.2b уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл блок '_qwen_generate(prompt, max_tokens=400...)'")
        print("Пришли: Get-Content .\\scripts\\code_generator.py | Select-Object -Skip 190 -First 25")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2b: stop-tokens, 1 вариант)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())