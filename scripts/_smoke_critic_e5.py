# G:\Romul\scripts\_smoke_critic_e5.py
"""Smoke Critic: coding → answer (0.0), finance → answer/learn (e5-пороги 0.13/0.10)."""
import os, sys
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from scripts.critic import Critic

c = Critic()
tests = [
    ("Напиши функцию сложения", "coding"),
    ("Напиши функцию варки кофе на Марсе", "coding"),
    ("Что такое RSI?", "finance"),
    ("Что такое инфляция?", "finance"),
    ("Что такое CAPM?", "finance"),
    ("Что такое варка кофе на Марсе?", "finance"),
    ("Что такое квантовая телепортация денег?", "finance"),
]
print(f"{'question':45} {'cat':8} {'action':16} {'nov':>6}")
print("-" * 80)
for q, cat in tests:
    try:
        r = c.judge(q, cat)
        print(f"{q[:45]:45} {cat:8} {r['action']:16} {r['novelty']:6.3f}")
    except Exception as e:
        print(f"{q[:45]:45} {cat:8} ERROR: {e}")