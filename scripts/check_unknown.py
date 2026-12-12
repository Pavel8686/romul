"""
check_unknown.py
B3.5 — Проверка состояния unknown-записей.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from unknown_memory import UnknownMemory

um = UnknownMemory()
print("=" * 60)
print("Unknown Memory — состояние")
print("=" * 60)
print()

records = um.list_all()
if not records:
    print("Пусто.")
else:
    for r in records:
        print(f"  {r['id']}: retries={r['retries']}, status={r['status']}, "
              f"content='{r['content'][:50]}'")
print()

print("--- Статистика ---")
stats = um.stats()
for k, v in stats.items():
    print(f"  {k}: {v}")
print()
print("=" * 60)