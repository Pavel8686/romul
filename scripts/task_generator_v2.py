"""
task_generator_v2.py
V3.10.13 — TaskGenerator с 8 уровнями. Контейнер coding.

Уровни: basic → control → data → oop → algorithms → ml → dl → quantum.
"""

import random
import json
from pathlib import Path
from datetime import datetime


# 8 уровней задач
LEVELS = {
    1: {
        "name": "basic",
        "description": "Арифметика, строки",
        "tasks": [
            "напиши функцию для сложения двух чисел",
            "напиши функцию для вычитания двух чисел",
            "напиши функцию для умножения двух чисел",
            "напиши функцию для деления двух чисел",
            "напиши функцию приветствия",
            "напиши функцию для проверки чётности",
            "напиши функцию для нахождения максимума",
            "напиши функцию для реверса строки",
            "напиши функцию для длины строки",
            "напиши функцию для возведения в квадрат",
        ],
    },
    2: {
        "name": "control",
        "description": "Циклы, условия",
        "tasks": [
            "напиши цикл for от 0 до 10",
            "напиши цикл while от 10 до 0",
            "напиши функцию с if-else для проверки знака",
            "напиши функцию с вложенными циклами",
            "напиши функцию для суммы чисел от 1 до N",
            "напиши функцию для факториала",
            "напиши функцию для чисел Фибоначчи",
            "напиши функцию для проверки простого числа",
            "напиши функцию для FizzBuzz",
            "напиши функцию для таблицы умножения",
        ],
    },
    3: {
        "name": "data",
        "description": "Списки, словари",
        "tasks": [
            "напиши функцию для сортировки списка",
            "напиши функцию для поиска в списке",
            "напиши функцию для удаления дубликатов",
            "напиши функцию для подсчёта элементов",
            "напиши функцию для объединения словарей",
            "напиши функцию для инвертирования словаря",
            "напиши функцию для группировки по ключу",
            "напиши функцию для фильтрации списка",
            "напиши функцию для преобразования списка в словарь",
            "напиши функцию для работы с JSON",
        ],
    },
    4: {
        "name": "oop",
        "description": "Классы, наследование",
        "tasks": [
            "напиши класс с методами get/set",
            "напиши класс с наследованием",
            "напиши класс с конструктором",
            "напиши класс с приватными полями",
            "напиши класс с декоратором",
            "напиши класс с магическим методом __str__",
            "напиши класс с property",
            "напиши класс с абстрактным методом",
            "напиши класс с композицией",
            "напиши класс с полиморфизмом",
        ],
    },
    5: {
        "name": "algorithms",
        "description": "Сортировка, поиск",
        "tasks": [
            "напиши быструю сортировку",
            "напиши сортировку слиянием",
            "напиши бинарный поиск",
            "напиши поиск в ширину (BFS)",
            "напиши поиск в глубину (DFS)",
            "напиши динамическое программирование",
            "напиши алгоритм Дейкстры",
            "напиши алгоритм Краскала",
            "напиши поиск подстроки",
            "напиши алгоритм сжатия",
        ],
    },
    6: {
        "name": "ml",
        "description": "Обучение моделей",
        "tasks": [
            "напиши линейную регрессию",
            "напиши логистическую регрессию",
            "напиши KNN",
            "напиши дерево решений",
            "напиши K-means",
            "напиши PCA",
            "напиши кросс-валидацию",
            "напиши метрики классификации",
            "напиши обработку пропусков",
            "напиши нормализацию данных",
        ],
    },
    7: {
        "name": "dl",
        "description": "Нейросети",
        "tasks": [
            "напиши MLP на PyTorch",
            "напиши CNN на PyTorch",
            "напиши RNN на PyTorch",
            "напиши LSTM на PyTorch",
            "напиши обучение с dropout",
            "напиши early stopping",
            "напиши сохранение модели",
            "напиши загрузку модели",
            "напиши трансферное обучение",
            "напиши LoRA-адаптер",
        ],
    },
    8: {
        "name": "quantum",
        "description": "Квантовые схемы",
        "tasks": [
            "напиши квантовую схему на Qiskit",
            "напиши VQC на PennyLane",
            "напиши QCNN",
            "напиши квантовый гейт",
            "напиши квантовую телепортацию",
            "напиши алгоритм Гровера",
            "напиши алгоритм Шора",
            "напиши квантовую запутанность",
            "напиши квантовый классификатор",
            "напиши гибридную модель",
        ],
    },
}


TASK_MODIFIERS = [
    ("сумм", "сумма чётных чисел от 1 до N"),
    ("сумм", "сумма квадратов чисел от 1 до N"),
    ("сумм", "сумма чисел, кратных 3, от 1 до N"),
    ("цикл", "цикл for, который выводит только чётные числа от 0 до 20"),
    ("цикл", "цикл while, который считает сумму чисел от 1 до 100"),
    ("функци", "напиши функцию для проверки палиндрома"),
    ("функци", "напиши функцию для подсчёта гласных в строке"),
    ("функци", "напиши функцию для бинарного поиска в отсортированном списке"),
    ("функци", "напиши функцию для нахождения второго по величине элемента"),
]


class TaskGeneratorV2:
    """Генератор задач с 8 уровнями."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.state_path = self.root / "data" / "self_learning" / "level_state.json"
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state = self._load_state()

    def _load_state(self):
        if self.state_path.exists():
            with open(self.state_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"current_level": 1, "success_count": 0, "total_success": 0}

    def _save_state(self):
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    def generate(self, level=None):
        """Генерирует задачу для уровня."""
        if level is None:
            level = self.state["current_level"]

        level = max(1, min(8, level))
        level_data = LEVELS[level]

        # v3.32-fix2: с вероятностью 30% эволюционируем задачу
        if random.random() < 0.3:
            base = random.choice(level_data["tasks"])
            base_low = base.lower()
            candidates = [new for kw, new in TASK_MODIFIERS if kw in base_low]
            if candidates:
                task = random.choice(candidates)
            else:
                task = base
        else:
            task = random.choice(level_data["tasks"])

        return {
            "task": task,
            "level": level,
            "level_name": level_data["name"],
            "description": level_data["description"],
            "generated_at": datetime.now().isoformat(),
        }

    def mark_success(self, level):
        """Отмечает успех. Проверяет переход на новый уровень."""
        if level != self.state["current_level"]:
            return {"leveled_up": False}

        self.state["success_count"] += 1
        self.state["total_success"] += 1

        # Переход на следующий уровень после 10 успехов
        if self.state["success_count"] >= 10 and self.state["current_level"] < 8:
            self.state["current_level"] += 1
            self.state["success_count"] = 0
            self._save_state()
            return {
                "leveled_up": True,
                "new_level": self.state["current_level"],
                "new_level_name": LEVELS[self.state["current_level"]]["name"],
            }

        self._save_state()
        return {"leveled_up": False}

    def stats(self):
        """Статистика."""
        return {
            "current_level": self.state["current_level"],
            "current_level_name": LEVELS[self.state["current_level"]]["name"],
            "success_count": self.state["success_count"],
            "total_success": self.state["total_success"],
        }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест TaskGeneratorV2")
    print("=" * 60)

    gen = TaskGeneratorV2()

    # 1. Все 8 уровней
    print("\n--- 1. Задачи по уровням ---")
    for level in range(1, 9):
        task = gen.generate(level)
        print(f"  Уровень {level} ({task['level_name']}): {task['task']}")

    # 2. Симуляция перехода
    print("\n--- 2. Симуляция перехода ---")
    gen.state = {"current_level": 1, "success_count": 0, "total_success": 0}
    gen._save_state()

    for i in range(12):
        task = gen.generate()
        result = gen.mark_success(task["level"])
        print(f"  Задача {i+1}: {task['task'][:40]}... (уровень {task['level']})")
        if result.get("leveled_up"):
            print(f"    🎉 Переход на уровень {result['new_level']} ({result['new_level_name']})")

    # 3. Статистика
    print("\n--- 3. Статистика ---")
    print(f"  {gen.stats()}")

    print()
    print("=" * 60)
    print("TaskGeneratorV2 работает.")
    print("=" * 60)