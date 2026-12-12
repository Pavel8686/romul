try:
    import _tee
except Exception:
    pass
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import SPECS, TASKS, StrongTestGenerator
from scripts.sandbox_docker import run_in_docker
print("=" * 70)
print("CPU-1 VERIFY COLLISION FIX")
print("=" * 70)


def route(desc):
    import re
    text = desc.lower()
    hits = []
    for k, spec in SPECS.items():
        if re.search(spec["alias"], text):
            hits.append(k)
    return hits


print("=== A. order check ===")
keys = list(SPECS.keys())
ia = keys.index("is_anagram_palindrome")
ip = keys.index("is_palindrome")
print("  is_anagram_palindrome pos:", ia, "| is_palindrome pos:", ip)
print("  ordered:", ia < ip)
print("")
print("=== B. routing controls ===")
cases = [
    ("is_anagram_palindrome", "is_anagram_palindrome"),
    ("palindrome_permutation", "is_anagram_palindrome"),
    ("перестановка в палиндром", "is_anagram_palindrome"),
    ("is_palindrome", "is_palindrome"),
    ("palindrome", "is_palindrome"),
    ("палиндром", "is_palindrome"),
    ("anagram", "anagram"),
    ("is_anagram", "anagram"),
]
bad = 0
for desc, want in cases:
    hits = route(desc)
    got = hits[0] if hits else None
    ok = got == want
    if not ok:
        bad += 1
    print("  %-28s want=%-24s got=%-24s %s"
          % (desc[:28], want, str(got), "OK" if ok else "FAIL"))
print("routing failures:", bad)
print("")
print("=== C. regression: 40 TASKS ===")
stg = StrongTestGenerator()
mism = 0
for k, desc in TASKS.items():
    if k not in SPECS:
        continue
    stub = ("class %s:\n    pass" % k) if k[0].isupper() else ("def %s():\n    pass" % k)
    t = stg.generate(stub, desc)
    if not t or ("test_" + k) not in t:
        mism += 1
        print("  MISMATCH", k, "->", route(desc)[:2])
print("mismatches:", mism, "(target 0)")
print("")
print("=== D. is_anagram_palindrome usable (Docker control) ===")
REF = (
    "def is_anagram_palindrome(s):\n"
    "    s = ''.join(ch.lower() for ch in s if ch.isalnum())\n"
    "    freq = {}\n"
    "    for ch in s:\n"
    "        freq[ch] = freq.get(ch, 0) + 1\n"
    "    odd = sum(1 for v in freq.values() if v % 2 == 1)\n"
    "    return odd <= 1\n"
)
tests = stg.generate(REF, "is_anagram_palindrome")
print("  routed tests present:", bool(tests))
if tests:
    try:
        r = run_in_docker(REF, tests, timeout=60)
        print("  reference passes:", bool(r.get("ok")))
        if not r.get("ok"):
            print("  detail:", (r.get("stdout") or r.get("stderr") or "")[-300:])
    except Exception as e:
        print("  docker err:", type(e).__name__, e)
print("")
allok = (ia < ip) and bad == 0 and mism == 0
print("CPU-1 FIX:", "PASS" if allok else "CHECK OUTPUT")
