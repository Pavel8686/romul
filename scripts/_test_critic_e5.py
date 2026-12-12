import sys
sys.path.insert(0, "G:/Romul/scripts")
from critic import Critic

c = Critic()

tests = [
    ("Напиши функцию сложения двух чисел", "coding"),
    ("Напиши функцию для варки кофе на Марсе", "coding"),
    ("Напиши функцию для квантовой телепортации", "coding"),
    ("Напиши функцию для чтения CSV", "coding"),
    ("Напиши функцию для управления дроном", "coding"),
    ("Напиши функцию для проверки чётности", "coding"),
    ("Напиши функцию для сортировки слиянием", "coding"),
]

for q, cat in tests:
    r = c.judge(q, cat)
    nov = r["novelty"]
    act = r["action"]
    print(f"{nov:.3f}  {act:20s}  {q}")