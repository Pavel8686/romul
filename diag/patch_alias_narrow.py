"""Сузить alias two_sum и sum_digits, чтобы не перехватывали add/is_armstrong."""
from pathlib import Path
import sys
import inspect

stg = Path(r"G:\Romul\scripts\strong_test_generator.py")
t = stg.read_bytes().decode("utf-8-sig")
n = 0

o1 = '"alias": r"two[_ ]?sum|pair[_ ]?sum|сумм.*двух|два числа.*сумм|индекс.*сумм",'
n1 = '"alias": r"\\btwo[_ ]?sum\\b|\\bpair[_ ]?sum\\b|индексы двух чисел",'
if o1 in t:
    t = t.replace(o1, n1, 1); n += 1; print("two_sum alias narrowed")
else:
    print("two_sum: pattern absent (already narrowed?)")

o2 = '"alias": r"sum[_ ]?digits|digit[_ ]?sum|сумм.*цифр",'
n2 = '"alias": r"\\bsum[_ ]?digits\\b|\\bdigit[_ ]?sum\\b|сумма цифр числа|сумму цифр",'
if o2 in t:
    t = t.replace(o2, n2, 1); n += 1; print("sum_digits alias narrowed")
else:
    print("sum_digits: pattern absent (already narrowed?)")

compile(t, str(stg), "exec")
stg.write_text(t, encoding="utf-8")
print("fixes:", n, "| written:", stg.stat().st_size, "bytes")

# --- структурный аудит evolution_engine (после истории с дубликатами) ---
import re
from collections import Counter
ee = Path(r"G:\Romul\scripts\evolution_engine.py")
src = ee.read_bytes().decode("utf-8-sig")
names = re.findall(r"^\s*def (\w+)\(", src, re.M)
dups = {k: v for k, v in Counter(names).items() if v > 1}
print("\nevolution_engine defs:", len(names), "| duplicates:", dups)

sys.path.insert(0, r"G:\Romul")
from scripts.evolution_engine import EvolutionEngine as E
s = inspect.getsource(E._seed_population)
print("_seed_population uses TASKS:", "TASKS" in s)
print("_seed_population uses MacroOracle:", "MacroOracle" in s)
print("no ChromaDB in seed:", "self.vs.search" not in s)
print("\nALIAS FIX DONE")
