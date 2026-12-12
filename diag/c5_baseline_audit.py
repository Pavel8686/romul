try:
    import _tee
except Exception:
    pass
import sys
import json
import re
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import SPECS
from scripts.sandbox_docker import run_in_docker
EV = ROOT / "data" / "eval"
print("=" * 70)
print("C5 BASELINE FAILURE AUDIT")
print("=" * 70)
blob = json.loads((EV / "teacher_nofs.json").read_text(encoding="utf-8-sig"))
res = blob["results"]
es = json.loads((EV / "eval_set_v1.json").read_text(encoding="utf-8-sig"))
task_in = None
for r in es["rows"]:
    if r.get("spec") == "inorder":
        task_in = r["prompt"]
print("inorder task:", task_in)
cod = [x for x in res if x.get("spec") == "inorder"]
print("")
print("=== INORDER: %d attempts ===" % len(cod))
for i, x in enumerate(cod):
    code = x.get("code", "")
    print("")
    print("--- attempt %d ---" % i)
    print(code)
    defs = re.findall(r"^\s*(?:def|class)\s+(\w+)", code, re.M)
    print("top-level defs in order:", defs)
    m = re.search(r"(?:def|class)\s+(\w+)", code)
    print("harness picked fn:", m.group(1) if m else None)
    print("why:", str(x.get("why", ""))[:200])
print("")
print("=== RETEST with fn forced to 'inorder' ===")
tests = SPECS["inorder"]["tests"].replace("{fn}", "inorder")
for i, x in enumerate(cod):
    code = x.get("code", "")
    if "def inorder" not in code:
        print("  attempt %d: NO 'def inorder' -> naming mismatch" % i)
        continue
    r = run_in_docker(code, tests, timeout=60)
    print("  attempt %d: forced-fn ok=%s" % (i, r["ok"]))
    if not r["ok"]:
        print("     %s" % (r.get("stdout") or "")[-350:].replace(chr(10), " "))
print("")
print("=== FINANCE failures ===")
fin = [x for x in res if x.get("category") == "finance" and not x.get("ok")]
print("total:", len(fin), "| by kind:", dict(Counter(x["spec"] for x in fin)))
for x in fin:
    print("")
    print("--- %s expected=%s ---" % (x["spec"], x.get("expected")))
    print("  why: %s" % str(x.get("why", ""))[:130])
    ans = str(x.get("answer", ""))
    print("  tail: %s" % ans[-240:].replace(chr(10), " | "))
print("")
print("=== variance check (coding) ===")
byspec = {}
for x in res:
    if x["category"] == "coding":
        byspec.setdefault(x["spec"], []).append(x["ok"])
mixed = [k for k, v in byspec.items() if any(v) and not all(v)]
print("specs with mixed results:", mixed, "(empty = samples correlated)")
solved = sum(1 for v in byspec.values() if all(v))
n = len(byspec)
z = 1.96
p = solved / n
d = 1 + z * z / n
c = (p + z * z / (2 * n)) / d
h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
print("spec-level: %d/%d = %.1f%%  CI95 [%.1f%%, %.1f%%]"
      % (solved, n, 100 * p, 100 * max(0, c - h), 100 * min(1, c + h)))
print("")
print("C5 DONE")
