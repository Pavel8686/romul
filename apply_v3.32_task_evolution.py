from pathlib import Path

P = Path("scripts/task_generator_v2.py")
src = P.read_text(encoding="utf-8")

# 1) Добавить TASK_MODIFIERS после LEVELS (найдём "LEVELS = {" и вставим перед классом)
MARKER_CLASS = "class TaskGeneratorV2"
if MARKER_CLASS not in src:
    print("NOT FOUND class TaskGeneratorV2")
    raise SystemExit(1)

if "TASK_MODIFIERS" in src:
    print("TASK_MODIFIERS already present")
else:
    BLOCK = '''TASK_MODIFIERS = [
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


'''
    src = src.replace(MARKER_CLASS, BLOCK + MARKER_CLASS, 1)
    print("TASK_MODIFIERS added")

# 2) В generate() — с вероятностью 0.3 эволюционировать задачу
OLD_GEN = '''        level = max(1, min(8, level))
        level_data = LEVELS[level]
        task = random.choice(level_data["tasks"])

        return {
            "task": task,
'''
NEW_GEN = '''        level = max(1, min(8, level))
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
'''

if OLD_GEN not in src:
    print("NOT FOUND generate block")
    raise SystemExit(1)
src = src.replace(OLD_GEN, NEW_GEN, 1)

P.write_text(src, encoding="utf-8")
print("EVOLUTION PATCH APPLIED")
