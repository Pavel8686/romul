"""V4.1: диагностика Router — какие coding-задачи попадают в coding."""
import sys
sys.path.insert(0, "scripts")
from pathlib import Path

root = Path(__file__).resolve().parent.parent
from router import Router

router = Router(root)
tasks = [
    "сложение двух чисел", "напиши функцию сложения", "цикл for",
    "проверка чётности", "бинарный поиск", "палиндром",
    "сортировка пузырьком", "класс Stack", "мемоизация",
    "обход дерева", "python функция", "напиши код",
    "напиши функцию для нахождения максимума",
    "напиши функцию для подсчёта гласных",
]
for t in tasks:
    r = router.classify(t)
    mark = "OK" if r["category"] == "coding" else "  "
    print(f"{mark} {t!r:50s} → {r['category']:10s} (conf={r['confidence']:.3f}, {r['method']})")