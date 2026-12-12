try:
    import _tee
except Exception:
    pass
import sys
import re
import inspect
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import importlib
stg_mod = importlib.import_module("scripts.strong_test_generator")
SPECS = stg_mod.SPECS
TASKS = getattr(stg_mod, "TASKS", None)
print("=" * 70)
print("CPU-1 ROUTING + ORACLE AUDIT")
print("=" * 70)


def route(desc):
    text = desc.lower()
    hits = []
    for k, spec in SPECS.items():
        try:
            if re.search(spec["alias"], text):
                hits.append(k)
        except Exception:
            pass
    return hits


print("SPECS total:", len(SPECS))
print("TASKS:", (len(TASKS) if TASKS else "NONE"))
print("")
print("=== A. routing collisions ===")
names = list(SPECS.keys())
collision = 0
for k in names:
    hits = route(k)
    first = hits[0] if hits else None
    stolen = first is not None and first != k
    multi = len(hits) > 1
    if stolen or multi:
        collision += 1
        flag = "STOLEN" if stolen else "MULTI"
        print("  %-26s %-7s -> %s" % (k, flag, hits))
print("collisions:", collision)
print("")
print("=== B. focus: palindrome family ===")
for k in names:
    if "palindrome" in k or "anagram" in k:
        sp = SPECS[k]
        print("  %-26s alias=%s" % (k, sp.get("alias", "")))
        tests = sp.get("tests", "")
        print("      tests:")
        for ln in tests.splitlines()[:8]:
            print("        " + ln)
print("")
print("=== C. focus: quicksort / merge_sort tests ===")
for k in ["quicksort", "merge_sort", "bubble_sort"]:
    sp = SPECS.get(k)
    if sp is None:
        print("  %-16s MISSING" % k)
        continue
    print("  %-16s alias=%s" % (k, sp.get("alias", "")))
    for ln in sp.get("tests", "").splitlines():
        print("      " + ln)
print("")
print("=== D. SPECS not in TASKS (never seeded) ===")
if TASKS:
    for k in names:
        if k not in TASKS:
            print("  ", k)
print("")
print("CPU-1 AUDIT DONE")
