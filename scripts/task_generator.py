"""
task_generator.py
v3.4 — TaskGenerator. Контейнер coding. Версия Romul v3.4.

Генерация задач по программированию.
"""

import random
from pathlib import Path
from datetime import datetime


# Шаблоны задач по сложности
TASK_TEMPLATES = {
    "easy": [
        "напиши функцию для сложения двух чисел",
        "напиши функцию для вычитания двух чисел",
        "напиши функцию для умножения двух чисел",
        "напиши функцию для деления двух чисел",
        "напиши функцию приветствия",
        "напиши цикл for от 0 до 10",
        "напиши функцию для чтения файла",
        "напиши функцию для записи в файл",
        "напиши функцию для проверки чётности числа",
        "напиши функцию для нахождения максимума из двух чисел",
    ],
    "medium": [
        "напиши функцию для сортировки списка",
        "напиши функцию для поиска элемента в списке",
        "напиши класс с методами get и set",
        "напиши функцию с обработкой исключений",
        "напиши функцию для работы с JSON",
        "напиши функцию для подсчёта слов в строке",
        "напиши функцию для реверса строки",
        "напиши функцию для проверки палиндрома",
        "напиши функцию для генерации случайных чисел",
        "напиши функцию для работы с датами",
    ],
    "hard": [
        "напиши декоратор для кеширования",
        "напиши генератор для чтения большого файла",
        "напиши класс с наследованием",
        "напиши функцию с замыканием",
        "напиши функцию для многопоточности",
        "напиши функцию для асинхронной работы",
        "напиши метакласс",
        "напиши контекстный менеджер",
        "напиши функцию для рекурсивного обхода дерева",
        "напиши функцию для динамического программирования",
    ],
}


class TaskGenerator:
    """Генератор задач по программированию."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.history_path = self.root / "data" / "self_learning" / "task_history.json"
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        self.history = self._load_history()

    def _load_history(self):
        import json
        if self.history_path.exists():
            with open(self.history_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"tasks": []}

    def _save_history(self):
        import json
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)

    # =========================================================
    # Генерация
    # =========================================================

    def generate(self, difficulty="easy", avoid_repeats=True):
        """Генерирует задачу."""
        templates = TASK_TEMPLATES.get(difficulty, TASK_TEMPLATES["easy"])

        # Избегаем повторов
        if avoid_repeats:
            used = {t["task"] for t in self.history["tasks"][-20:]}
            available = [t for t in templates if t not in used]
            if not available:
                available = templates  # если все использованы — сброс
            task = random.choice(available)
        else:
            task = random.choice(templates)

        result = {
            "task": task,
            "difficulty": difficulty,
            "generated_at": datetime.now().isoformat(),
        }

        # Сохраняем в историю
        self.history["tasks"].append(result)
        self._save_history()

        return result

    def generate_batch(self, n=10, difficulty="easy"):
        """Генерирует пакет задач."""
        return [self.generate(difficulty) for _ in range(n)]

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика генерации."""
        tasks = self.history["tasks"]
        by_difficulty = {}
        for t in tasks:
            d = t["difficulty"]
            by_difficulty[d] = by_difficulty.get(d, 0) + 1

        return {
            "total": len(tasks),
            "by_difficulty": by_difficulty,
            "unique": len({t["task"] for t in tasks}),
        }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест TaskGenerator")
    print("=" * 60)

    gen = TaskGenerator()

    # Генерация
    print("\n--- Генерация задач ---")
    for difficulty in ["easy", "medium", "hard"]:
        print(f"\n{difficulty.upper()}:")
        for _ in range(3):
            task = gen.generate(difficulty)
            print(f"  - {task['task']}")

    # Статистика
    print("\n--- Статистика ---")
    print(f"  {gen.stats()}")

    print()
    print("=" * 60)
    print("TaskGenerator работает.")
    print("=" * 60)