"""Контроль после фикса count_words."""
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import SPECS
from scripts.sandbox_docker import run_in_docker

print("=== count_words spec после фикса ===")
print(SPECS["count_words"]["tests"])

print("\n=== Контроль: корректная реализация ===")
good = "def count_words(s):\n    return len(s.split())\n"
tests = SPECS["count_words"]["tests"].replace("{fn}", "count_words")
r = run_in_docker(good, tests, timeout=60)
print("correct count_words -> ok=%s (%.1fs)" % (r["ok"], r["elapsed"]))
if not r["ok"]:
    print((r.get("stdout") or "")[-500:])
