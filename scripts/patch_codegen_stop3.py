"""V4.2e: CodeGenerator._generate_llm — post-processing (первый вариант).
Проблема: stop=["\n\n\n"] не работает в llama_cpp create_chat_completion.
Фикс: result.split("\n\n\n")[0] после генерации.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42e
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42e")

OLD = '''            result = _qwen_generate(
                prompt, max_tokens=400, temperature=0.0,
                stop=["\\n\\n\\n"],
            )
            # Очистка markdown
            result = result.replace("```python", "").replace("```", "").strip()
            return result or None
'''

NEW = '''            result = _qwen_generate(
                prompt, max_tokens=400, temperature=0.0,
                stop=["\\n\\n\\n"],
            )
            # V4.2e: обрезать до первого варианта (stop не работает в chat_completion)
            if "\\n\\n\\n" in result:
                result = result.split("\\n\\n\\n")[0]
            # Очистка markdown
            result = result.replace("```python", "").replace("```", "").strip()
            return result or None
'''


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2e: обрезать" in src:
        print("OK: V4.2e уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл блок с 'stop=[\"\\n\\n\\n\"]' + 'return result or None'")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern 'stop=|return result' -Context 1,3")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2e: post-processing)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())