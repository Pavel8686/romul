"""V4.2i: CodeGenerator._generate_llm — dedup imports.
Проблема: import re x3 (Qwen повторяется).
Фикс: unique imports (dict.fromkeys).
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42i
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42i")

OLD = '''            imports = [b.strip() for b in blocks if b.strip().startswith(("import ", "from "))]
            first_def = next(
                (b.strip() for b in blocks if b.strip().startswith(("def ", "class "))),
                None,
            )
            if first_def:
                result = "\\n".join(imports + [first_def]) if imports else first_def
            elif imports:
                result = "\\n".join(imports)
'''

NEW = '''            imports = [b.strip() for b in blocks if b.strip().startswith(("import ", "from "))]
            # V4.2i: dedup (import re x3 -> import re)
            imports = list(dict.fromkeys(imports))
            first_def = next(
                (b.strip() for b in blocks if b.strip().startswith(("def ", "class "))),
                None,
            )
            if first_def:
                result = "\\n".join(imports + [first_def]) if imports else first_def
            elif imports:
                result = "\\n".join(imports)
'''

def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2i: dedup" in src:
        print("OK: V4.2i уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл V4.2h блок")
        print("Пришли: Get-Content .\\scripts\\code_generator.py | Select-Object -Skip 210 -First 30")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2i: dedup imports)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())