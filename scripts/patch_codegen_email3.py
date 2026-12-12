"""V4.2d: CodeGenerator._find_template — убрать fallback (3) 'root'.
Проблема: "проверки email" -> root "проверки" (5) матчится -> check_sign.
Фикс: только exact + подстрока (без root).
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42d
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42d")

OLD = '''        # 3) Fallback: корень (первые 5)
        for kw, tpl in TEMPLATES.items():
            root = kw[:5] if len(kw) >= 5 else kw
            if root in desc_lower:
                return tpl
        return None
'''

NEW = '''        # V4.2d: fallback (3) "root" убран — "проверки email" -> None -> Qwen.
        return None
'''


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2d: fallback (3)" in src:
        print("OK: V4.2d уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл '3) Fallback: корень (первые 5)'")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern 'Fallback: корень' -Context 0,5")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (V4.2d: fallback root убран)")
    print("Проверка: python -m py_compile .\\scripts\\code_generator.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())