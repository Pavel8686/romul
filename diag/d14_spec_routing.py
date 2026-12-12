import _tee
import re
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import SPECS, TASKS, StrongTestGenerator

print("=" * 70)
print("D14 SPEC ROUTING CHECK")
print("=" * 70)
stg = StrongTestGenerator()


def route(desc):
    text = desc.lower()
    for k, spec in SPECS.items():
        if re.search(spec["alias"], text):
            return k
    return None


bad = 0
for k, desc in TASKS.items():
    got = route(desc)
    name = k if k[0].islower() else k
    code = ("class %s:\n    pass" % k) if k[0].isupper() else ("def %s():\n    pass" % k)
    tests = stg.generate(code, desc)
    ok = (got == k) and bool(tests)
    if not ok:
        bad += 1
        print("  MISMATCH %-24s -> %-24s tests=%d" % (k, got, len(tests)))
print("TASKS=%d  mismatches=%d  (target 0)" % (len(TASKS), bad))

print("\n=== бывшие перехваты ===")
for d in ["Напиши функцию, которая возвращает список всех простых чисел в диапазоне",
          "Напиши функцию, которая суммирует все элементы списка чисел через reduce",
          "Напиши функцию для вычисления факториала числа с использованием рекурсии"]:
    print("  %-70s -> %s" % (d[:70], route(d)))

print("\nD14 DONE")
