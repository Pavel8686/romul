import _tee
import sys, subprocess, tempfile
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import StrongTestGenerator
stg = StrongTestGenerator()
print("=" * 70)
print("D3b STRONG ORACLE TEST")
print("=" * 70)

def run_pytest(code, tests, timeout=60):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "test_x.py"
        p.write_text(code + "\n\n" + tests, encoding="utf-8")
        r = subprocess.run(
            [sys.executable, "-m", "pytest", str(p), "-q", "--tb=no",
             "-p", "no:cacheprovider"],
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace")
        return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()[-120:]

WRONG = [
    ("two_sum", "def two_sum(nums, target):\n    return [0, 1]"),
    ("validate_email", "def validate_email(s):\n    return '@' in s"),
    ("is_palindrome", "def is_palindrome(s):\n    return len(s) != 3"),
    ("binary_search", "def binary_search(arr, t):\n    try:\n        return arr.index(t)\n    except ValueError:\n        return -1"),
    ("remove_duplicates", "def remove_duplicates(xs):\n    return list(set(xs))"),
    ("count_char", "def count_char(s):\n    return {'h': 1, 'l': 2}"),
    ("factorial", "def factorial(n):\n    return 1 if n < 2 else (120 if n == 5 else 0)"),
    ("sum_digits", "def sum_digits(n):\n    return {123: 6, 0: 0, 999: 27}.get(n, 0)"),
    ("is_leap_year", "def is_leap_year(y):\n    return y in (2024, 2000)"),
    ("count_vowels", "def count_vowels(s):\n    return {'hello': 2, 'AEIOU': 5, 'xyz': 0}.get(s, 0)"),
    ("gcd", "def gcd(a, b):\n    return {(12,8):4, (100,75):25, (7,13):1}.get((a,b), 1)"),
    ("is_armstrong", "def is_armstrong(n):\n    return n in (153, 370)"),
    ("max_subarray", "def max_subarray(a):\n    return -1 if all(x < 0 for x in a) else 6"),
    ("flatten", "def flatten(x):\n    return [1, 2, 3, 4, 5]"),
]

RIGHT = [
    ("two_sum", "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        need = target - x\n        if need in seen:\n            return [seen[need], i]\n        seen[x] = i\n    raise ValueError('no pair')"),
    ("validate_email", "import re\ndef validate_email(s):\n    pat = r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}'\n    return bool(re.fullmatch(pat, s))"),
    ("is_palindrome", "def is_palindrome(s):\n    return s == s[::-1]"),
    ("binary_search", "def binary_search(arr, t):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        v = arr[mid]\n        if v == t:\n            return mid\n        if v < t:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1"),
    ("remove_duplicates", "def remove_duplicates(xs):\n    return list(dict.fromkeys(xs))"),
    ("count_char", "def count_char(s):\n    out = {}\n    for c in s:\n        out[c] = out.get(c, 0) + 1\n    return out"),
    ("factorial", "import math\ndef factorial(n):\n    return math.factorial(n)"),
    ("sum_digits", "def sum_digits(n):\n    return sum(int(c) for c in str(abs(n)))"),
    ("is_leap_year", "def is_leap_year(y):\n    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)"),
    ("count_vowels", "def count_vowels(s):\n    return sum(c.lower() in 'aeiou' for c in s)"),
    ("gcd", "import math\ndef gcd(a, b):\n    return math.gcd(a, b)"),
    ("is_armstrong", "def is_armstrong(n):\n    s = str(n)\n    k = len(s)\n    return sum(int(c) ** k for c in s) == n"),
    ("max_subarray", "def max_subarray(a):\n    if not a:\n        raise ValueError('empty')\n    best = cur = a[0]\n    for x in a[1:]:\n        cur = max(x, cur + x)\n        best = max(best, cur)\n    return best"),
    ("flatten", "def flatten(x):\n    out = []\n    for it in x:\n        if isinstance(it, list):\n            out.extend(flatten(it))\n        else:\n            out.append(it)\n    return out"),
]

print("\n=== WRONG implementations (expect 0 accepted) ===")
w_acc = 0
for name, code in WRONG:
    tests = stg.generate(code, "напиши функцию " + name)
    if not tests:
        print("  %-18s NO_SPEC -> rejected (fail-closed)" % name)
        continue
    rc, tail = run_pytest(code, tests)
    if rc == 0:
        w_acc += 1
        print("  %-18s ACCEPTED (BAD)" % name)
    else:
        print("  %-18s rejected (good)" % name)
print("WRONG accepted: %d/%d  (target 0)" % (w_acc, len(WRONG)))

print("\n=== RIGHT implementations (expect 14 accepted) ===")
r_acc = 0
for name, code in RIGHT:
    tests = stg.generate(code, "напиши функцию " + name)
    if not tests:
        print("  %-18s NO_SPEC (BAD)" % name)
        continue
    rc, tail = run_pytest(code, tests)
    if rc == 0:
        r_acc += 1
        print("  %-18s accepted (good)" % name)
    else:
        print("  %-18s REJECTED (BAD) | %s" % (name, tail[:70]))
print("RIGHT accepted: %d/%d  (target 14)" % (r_acc, len(RIGHT)))

print("\n=== fail-closed on unknown task ===")
unk = stg.generate("def f():\n    pass", "непонятная задача")
print("unknown spec returns empty:", unk == "")

print("\nD3b DONE")
