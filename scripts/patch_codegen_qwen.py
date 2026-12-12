"""V4.2: CodeGenerator._generate_llm — Qwen2.5-7B вместо rugpt3small.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42")

OLD = '''    def _generate_llm(self, description):
        """Генерирует код через rugpt3small."""
        try:
            from llm_generate import generate as llm_generate
            prompt = (
                f"Напиши функцию на Python для задачи: {description}\\n\\n"
                f"Код:\\n"
            )
            result = llm_generate(prompt, max_length=150, temperature=0.3)
            if result.startswith(prompt):
                result = result[len(prompt):].strip()
            match = re.search(r"```python\\n(.*?)```", result, re.DOTALL)
            if match:
                return match.group(1).strip()
            return result.strip()
        except Exception as e:
            print(f"  LLM ошибка: {e}")
            return None
'''

NEW = '''    def _generate_llm(self, description):
        """V4.2: Генерирует код через Qwen2.5-7B-Instruct (вместо rugpt3small)."""
        try:
            from llm_instruct import generate as _qwen_generate
            prompt = (
                f"Ты — Python-разработчик. Напиши функцию или класс для задачи: "
                f"{description}.\\nТолько код, без объяснений и markdown. "
                f"Используй `def` или `class`. Код должен быть валидным Python 3.11+."
            )
            print(f"  [Qwen2.5-7B fallback...]")
            result = _qwen_generate(prompt, max_tokens=400, temperature=0.2)
            # Очистка markdown
            result = result.replace("```python", "").replace("```", "").strip()
            return result or None
        except Exception as e:
            print(f"  Qwen fallback ошибка: {type(e).__name__}: {e}")
            return None
'''


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2: Генерирует код через Qwen2.5-7B" in src:
        print("OK: V4.2 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл _generate_llm (rugpt3small)")
        print("Пришли: Get-Content .\\scripts\\code_generator.py | Select-Object -Skip 190 -First 20")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (_generate_llm → Qwen2.5-7B)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())