# G:\Romul\scripts\patch_meta_critic_e5_v2.py
"""Калибровка порогов MetaCritic для e5-base (реально: MiniLM, но модель та же).
Пороги: было 0.3/0.9 → стало 0.25/0.55 (по замеру _test_meta_critic_e5.py).
"""
import sys, os
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

path = os.path.join(_ROOT, "scripts", "meta_critic.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# Бэкап
bak = path + ".bak.v420b"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Точные замены (пороги в assess)
replacements = [
    ("if sim < 0.3:", "if sim < 0.25:"),
    ("if sim > 0.9:", "if sim > 0.55:"),
    # Обновить docstring (не критично, но для согласованности)
    ("Сходство 0.3-0.7 = «связаны, но разные» → перспективно.",
     "Сходство 0.25-0.55 = «связаны, но разные» → перспективно."),
    ("Сходство < 0.3 = «про разное» → бессмысленно.",
     "Сходство < 0.25 = «про разное» → бессмысленно."),
    ("Сходство > 0.9 = «одно и то же» → тривиально.",
     "Сходство > 0.55 = «одно и то же» → тривиально."),
]

changes = 0
for old, new in replacements:
    if old in text:
        text = text.replace(old, new)
        changes += 1
        print(f"  {old!r} -> {new!r}")

if changes == 0:
    print("НЕТ ИЗМЕНЕНИЙ")
    sys.exit(1)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print(f"OK: {changes} замен применено")