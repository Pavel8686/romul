# G:\Romul\scripts\_patch_seed_prompt.py
"""Фикс _seed_population: конкретные Python-задачи (не абстрактные гипотезы)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v420h"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '''            prompt = (
                f"На основе контекста сформулируй одну проверяемую гипотезу-задачу "
                f"категории {category}.\\nКонтекст:\\n{ctx}\\n\\nОтвет — только гипотеза."
            )'''

NEW = '''            if category == "coding":
                prompt = (
                    f"Сформулируй ОДНУ конкретную задачу по программированию на Python "
                    f"(1 предложение, коротко). Примеры: 'напиши функцию сложения двух чисел', "
                    f"'напиши функцию проверки чётности числа', 'напиши функцию бинарного поиска', "
                    f"'напиши функцию сортировки пузырьком', 'напиши функцию проверки палиндрома'.\\n"
                    f"Контекст (для вдохновения):\\n{ctx}\\n\\n"
                    f"Ответ — ТОЛЬКО формулировка задачи, без пояснений и без слова 'Гипотеза:'."
                )
            else:
                prompt = (
                    f"На основе контекста сформулируй одну проверяемую гипотезу "
                    f"категории {category}.\\nКонтекст:\\n{ctx}\\n\\nОтвет — только гипотеза."
                )'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий блок _seed_population:")
    import re
    m = re.search(r"_seed_population.*?return population", text, re.DOTALL)
    if m:
        print(m.group(0)[:1200])
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: _seed_population усилен (конкретные Python-задачи)")