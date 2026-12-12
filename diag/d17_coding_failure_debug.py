import _tee
import sys
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine, Hypothesis
from scripts.strong_test_generator import StrongTestGenerator, TASKS
from scripts.sandbox_docker import run_in_docker

print("=" * 70)
print("D17 CANONICAL CODING FAILURE DEBUG")
print("=" * 70)
e = EvolutionEngine()
stg = StrongTestGenerator()

cp = ROOT / "data" / "knowledge_tree" / "coding.json"
tr = json.loads(cp.read_text(encoding="utf-8-sig"))
failed = tr.get("failed", [])
print("canonical failed:", len(failed))

for fid in failed:
    node = tr["nodes"].get(fid, {})
    desc = str(node.get("text", ""))
    print("\n=== %s ===" % fid)
    print("task: %s" % desc[:110])
    h = Hypothesis.from_dict(node)
    h.fossil_reason = ""          # temp 0.3, как при первой попытке
    code = e._extract_code(h)
    print("\n--- generated code ---")
    print(code)
    tests = stg.generate(code, desc)
    print("\n--- tests (%d) ---" % tests.count("def test_"))
    print(tests)
    r = run_in_docker(code, tests, timeout=90)
    print("\n--- docker result: ok=%s (%.1fs) ---" % (r["ok"], r["elapsed"]))
    print((r.get("stdout") or "")[-1500:])
    print((r.get("stderr") or "")[-500:])

print("\n=== control: correct implementation ===")
good = "def count_words(s):\n    return len(s.split())\n"
tests = stg.generate(good, TASKS["count_words"])
r = run_in_docker(good, tests, timeout=90)
print("correct count_words -> ok=%s" % r["ok"])
if not r["ok"]:
    print((r.get("stdout") or "")[-800:])

print("\nD17 DONE")
