import _tee
import sys, subprocess, tempfile, traceback
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("D3 VERIFICATION TRUTH TEST")
print("=" * 70)

from scripts.test_generator import TestGenerator, TEMPLATES, DESCRIPTION_SYNONYMS
tg = TestGenerator()
print("TEMPLATES:", len(TEMPLATES), "| SYNONYMS:", len(DESCRIPTION_SYNONYMS))

def run_pytest(code, tests, timeout=60):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "test_x.py"
        p.write_text(code + "\n\n" + tests, encoding="utf-8")
        r = subprocess.run(
            [sys.executable, "-m", "pytest", str(p), "-q", "--tb=no",
             "-p", "no:cacheprovider"],
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace")
        return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()[-160:]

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

print("\n=== PART A: real pytest on WRONG code (via TestGenerator) ===")
false_pass = 0
for name, code in WRONG:
    tests = tg.generate(code, "напиши функцию " + name)
    if not tests or "def test_" not in tests:
        print("  %-18s NO_TESTS -> prod path всё равно скажет pass (fail-open)" % name)
        false_pass += 1
        continue
    rc, tail = run_pytest(code, tests)
    if rc == 0:
        false_pass += 1
        print("  %-18s rc=0 -> FALSE-PASS (неверный код принят)" % name)
    else:
        print("  %-18s rc=%d -> отвергнут верно | %s" % (name, rc, tail[:60]))
print("PART A: %d/%d неверных программ получают pass" % (false_pass, len(WRONG)))

print("\n=== PART B: exec vs pytest ===")
code = "def add(a, b):\n    return a - b"
tests = "def test_add():\n    assert add(2, 3) == 5"
ns = {}
exec(code + "\n\n" + tests, ns)
print("exec(code+tests) НЕ выбросил исключение -> sandbox.run вернёт ok=True")
try:
    ns["test_add"]()
    print("вызов test_add() -> PASS (неожиданно)")
except AssertionError:
    print("вызов test_add() -> AssertionError (это и есть то, что должен ловить pytest)")

print("\n=== PART C: sandbox isolation probe ===")
try:
    from scripts.sandbox import run as srun
    r1 = srun("import os\nprint('OS_IMPORTABLE:', True)\nprint('CWD:', os.getcwd())", timeout=10)
    print("import os ->", r1.get("ok"), "|", str(r1.get("stdout"))[:80])
    r2 = srun("print('OPEN_CALLABLE:', callable(open))", timeout=10)
    print("open callable ->", r2.get("ok"), "|", str(r2.get("stdout"))[:40])
    print("=> если оба True, SAFE_BUILTINS НЕ даёт изоляции")
except Exception as e:
    print("sandbox probe ERR", type(e).__name__, e)

print("\n=== PART D: production GeneratorVerifier._verify_code ===")
try:
    from scripts.generator_verifier import GeneratorVerifier
    gv = GeneratorVerifier.__new__(GeneratorVerifier)
    ok = 0
    for name, code in WRONG:
        v = gv._verify_code(code, [], "напиши функцию " + name)
        if v.get("pass"):
            ok += 1
        print("  %-18s pass=%-5s reason=%s" % (name, v.get("pass"), str(v.get("reason"))[:60]))
    print("PART D: %d/%d неверных программ помечены VERIFIED боевым кодом" % (ok, len(WRONG)))
except Exception as e:
    print("PART D skipped:", type(e).__name__, e)
    print(traceback.format_exc()[-500:])

print("\nD3 DONE")
