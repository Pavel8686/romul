"""V4.1: Router — добавить coding-термины в CODING_KEYWORDS (set `{`).
Идемпотентно. Бэкап: scripts/router.py.bak.v41
"""
import shutil
from pathlib import Path

R = Path("scripts/router.py")
BAK = Path("scripts/router.py.bak.v41")

# Точный ANCHOR: `CODING_KEYWORDS = {` + 12 терминов + `}`
OLD = '''CODING_KEYWORDS = {
    "def", "class", "import", "python", "функци", "переменн",
    "список", "словарь", "цикл", "массив", "библиотек", "модул",
    "код", "программ", "компил", "интерпрет", "синтаксис",
    "ооп", "метод", "класс", "модуль", "pandas", "numpy",
}'''

NEW = '''CODING_KEYWORDS = {
    "def", "class", "import", "python", "функци", "переменн",
    "список", "словарь", "цикл", "массив", "библиотек", "модул",
    "код", "программ", "компил", "интерпрет", "синтаксис",
    "ооп", "метод", "класс", "модуль", "pandas", "numpy",
    # V4.1: алгоритмы и coding-маркеры
    "сложени", "вычитани", "умножени", "делени", "чётност", "четност",
    "бинарн", "палиндром", "сортировк", "пузырьк", "мемоизац", "кеш",
    "стек", "stack", "дерев", "обход", "in-order", "inorder",
    "максимум", "минимум", "гласн", "согласн", "поиск", "найти",
    "напиши функцию", "напиши код", "напиши класс", "функция python",
}'''

def main():
    if not R.exists():
        print(f"FAIL: {R} не найден")
        return 1
    src = R.read_text(encoding="utf-8")
    if "V4.1: алгоритмы" in src:
        print("OK: V4.1 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл точный блок CODING_KEYWORDS")
        print("Пришли: Get-Content .\\scripts\\router.py | Select-Object -Skip 43 -First 10")
        return 2
    if not BAK.exists():
        shutil.copy2(R, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    R.write_text(src, encoding="utf-8")
    print(f"OK: {R} обновлён (+30 coding-терминов)")
    print("Проверка: python .\\scripts\\diag_router_coding.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())