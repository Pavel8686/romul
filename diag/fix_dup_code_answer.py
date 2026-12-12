"""Убрать дублирование h.code/_answer в fitness_finance."""
from pathlib import Path
import sys
import inspect
ee = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = ee.read_bytes().decode("utf-8-sig").splitlines()
# Найти второй дубль (строки ~643-644) и удалить
dup_found = 0
to_del = []
for i, ln in enumerate(lines):
    if ln.strip() == "h.code = _code":
        dup_found += 1
        if dup_found >= 2:
            to_del.append(i)
    elif ln.strip() == "h.answer = _code":
        if dup_found >= 2:
            to_del.append(i)
            dup_found = 0  # reset after pair
for i in reversed(to_del):
    del lines[i]
print(f"удалено {len(to_del)} дублей")
text = "\n".join(lines) + "\n"
compile(text, str(ee), "exec")
ee.write_text(text, encoding="utf-8")
print("compile OK, size:", ee.stat().st_size)
sys.path.insert(0, r"G:\Romul")
from scripts.evolution_engine import EvolutionEngine as E
s = inspect.getsource(E.fitness_finance)
print("h.code count:", s.count("h.code = _code"))
print("h.answer count:", s.count("h.answer = _code"))
