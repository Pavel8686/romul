"""V4.2f: CodeGenerator._generate_llm — агрессивный post-processing.
Проблема: split("\\n\\n\\n") не сработал для email (5 дублей).
Фикс: split по "\\n\\n" + фильтр def/class/import.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42f
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42f")

OLD = '''            # V4.2e: обрезать до первого варианта (stop не работает в chat_completion)
            if "\\n\\n\\n" in result:
                result = result.split("\\n\\n\\n")[0]
            # Очистка markdown
            result = result.replace("```python", "").replace("```", "").strip()
            return result or None
'''

NEW = '''            # V4.2f: агрессивный post-processing (5 дублей -> 1)
            # 1) Убрать markdown
            result = result.replace("```python", "").replace("```", "").strip()
            # 2) Если несколько блоков (import/def/class) — оставить первый
            import re as _re
            # Найти все блоки, начинающиеся с import/from/def/class
            blocks = _re.split(r"\\n\\n(?=(?:import |from |def |class ))", result)
            for b in blocks:
                b = b.strip()
                if b.startswith(("import ", "from ", "def ", "class ")):
                    try:
                        import ast as _ast
                        _ast.parse(b)
                        result = b
                        break
                    except SyntaxError:
                        continue
            return result or None
'''

def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2f: агрессивный" in src:
        print("OK: V4.2f уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл V4.2e блок")
        print("Пришли: Get-Content .\\scripts\\code_generator.py | Select-Object -Skip 210 -First 20")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2f: агрессивный post-processing)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())