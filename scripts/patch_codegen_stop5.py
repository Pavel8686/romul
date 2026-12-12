"""V4.2g: CodeGenerator._generate_llm — post-processing (def/class first).
Проблема: V4.2f берёт "import re" (валидный, но бесполезный).
Фикс: первый блок с def/class (+ import из начала, если есть).
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42g
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42g")

OLD = '''            # V4.2f: агрессивный post-processing (5 дублей -> 1)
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

NEW = '''            # V4.2g: post-processing — def/class first (не "import re")
            result = result.replace("```python", "").replace("```", "").strip()
            import re as _re
            blocks = _re.split(r"\\n\\n(?=(?:import |from |def |class ))", result)
            # 1) Найти первый блок с def/class
            for b in blocks:
                b = b.strip()
                if b.startswith(("def ", "class ")):
                    try:
                        import ast as _ast
                        _ast.parse(b)
                        result = b
                        break
                    except SyntaxError:
                        continue
            else:
                # 2) Нет def/class — вернуть как есть (или первый валидный)
                for b in blocks:
                    b = b.strip()
                    if b.startswith(("import ", "from ")):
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
    if "V4.2g: post-processing" in src:
        print("OK: V4.2g уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл V4.2f блок")
        print("Пришли: Get-Content .\\scripts\\code_generator.py | Select-Object -Skip 210 -First 30")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2g: def/class first)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())