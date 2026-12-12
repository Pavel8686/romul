"""V4.2h: CodeGenerator._generate_llm — собрать import + def/class.
Проблема: V4.2g теряет import (re, csv) -> NameError.
Фикс: imports из всех блоков + первый def/class.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42h
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42h")

OLD = '''            # V4.2g: post-processing — def/class first (не "import re")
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

NEW = '''            # V4.2h: import + def/class (V4.2g терял import -> NameError)
            result = result.replace("```python", "").replace("```", "").strip()
            import re as _re
            blocks = _re.split(r"\\n\\n(?=(?:import |from |def |class ))", result)
            imports = [b.strip() for b in blocks if b.strip().startswith(("import ", "from "))]
            first_def = next(
                (b.strip() for b in blocks if b.strip().startswith(("def ", "class "))),
                None,
            )
            if first_def:
                result = "\\n".join(imports + [first_def]) if imports else first_def
            elif imports:
                result = "\\n".join(imports)
            # Проверка ast.parse
            try:
                import ast as _ast
                _ast.parse(result)
            except SyntaxError:
                pass
            return result or None
'''

def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2h: import + def/class" in src:
        print("OK: V4.2h уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл V4.2g блок")
        print("Пришли: Get-Content .\\scripts\\code_generator.py | Select-Object -Skip 210 -First 30")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2h: import + def/class)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())