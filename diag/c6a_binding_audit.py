try:
    import _tee
except Exception:
    pass
import sys
import json
import re
import textwrap
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("C6a FN BINDING FIX + REGRESSION + SFT AUDIT")
print("=" * 70)
p = ROOT / "scripts" / "strong_test_generator.py"
lines = p.read_bytes().decode("utf-8-sig").splitlines()
if "import textwrap" not in "\n".join(lines[:20]):
    for i, ln in enumerate(lines):
        if ln.startswith("import re"):
            lines.insert(i + 1, "import textwrap")
            break
start = None
base = 4
for i, ln in enumerate(lines):
    if ln.lstrip().startswith("def generate(self"):
        start = i
        base = len(ln) - len(ln.lstrip())
        break
if start is None:
    print("ERROR: generate not found")
    raise SystemExit(2)
end = len(lines)
for j in range(start + 1, len(lines)):
    ln = lines[j]
    if not ln.strip():
        continue
    if len(ln) - len(ln.lstrip()) <= base:
        end = j
        break
ind = " " * base
B = []
B.append(ind + 'def generate(self, code, description=""):')
B.append(ind + '    text = (description or "").lower()')
B.append(ind + "    key = None")
B.append(ind + "    for k, spec in SPECS.items():")
B.append(ind + '        if re.search(spec["alias"], text):')
B.append(ind + "            key = k")
B.append(ind + "            break")
B.append(ind + "    if key is None:")
B.append(ind + '        return ""')
B.append(ind + "    src = textwrap.dedent(code or '')")
B.append(ind + '    names = re.findall(r"^(?:def|class)\\s+(\\w+)", src, re.M)')
B.append(ind + "    if not names:")
B.append(ind + '        names = re.findall(r"(?:def|class)\\s+(\\w+)", src)')
B.append(ind + "    if not names:")
B.append(ind + '        return ""')
B.append(ind + "    fn = None")
B.append(ind + "    if key in names:")
B.append(ind + "        fn = key")
B.append(ind + "    if fn is None:")
B.append(ind + "        for n in names:")
B.append(ind + "            if n.lower() in text:")
B.append(ind + "                fn = n")
B.append(ind + "                break")
B.append(ind + "    if fn is None:")
B.append(ind + "        fn = names[-1]")
B.append(ind + '    return SPECS[key]["tests"].replace("{fn}", fn).strip()')
B.append("")
lines[start:end] = B
txt = "\n".join(lines) + "\n"
compile(txt, str(p), "exec")
p.write_text(txt, encoding="utf-8")
print("generate() rewritten, compile OK, size:", p.stat().st_size)
from scripts.strong_test_generator import StrongTestGenerator, SPECS, TASKS
from scripts.sandbox_docker import run_in_docker
stg = StrongTestGenerator()
print("")
print("=== R1: routing 40 TASKS ===")
bad = 0
for k, desc in TASKS.items():
    stub = ("class %s:\n    pass" % k) if k[0].isupper() else ("def %s():\n    pass" % k)
    t = stg.generate(stub, desc)
    if not t or ("test_" + k) not in t:
        bad += 1
        print("  MISMATCH", k)
print("mismatches:", bad, "(target 0)")
print("")
print("=== R2: real inorder codes from baseline ===")
ev = json.loads((ROOT / "data" / "eval" / "teacher_nofs.json").read_text(encoding="utf-8-sig"))
task_in = None
es = json.loads((ROOT / "data" / "eval" / "eval_set_v1.json").read_text(encoding="utf-8-sig"))
for r in es["rows"]:
    if r.get("spec") == "inorder":
        task_in = r["prompt"]
codes = [x["code"] for x in ev["results"] if x.get("spec") == "inorder"]
oks = []
for i, c in enumerate(codes):
    t = stg.generate(c, task_in)
    r = run_in_docker(c, t, timeout=90)
    oks.append(bool(r["ok"]))
    print("  attempt %d: ok=%s" % (i, r["ok"]))
print("inorder now:", sum(oks), "/", len(oks), "(target 3/3)")
print("")
print("=== R3: helper-first controls ===")
CTRL = []
CTRL.append(("binary_search", "def _mid(a, b):\n    return (a + b) // 2\n\ndef binary_search(arr, t):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        m = _mid(lo, hi)\n        if arr[m] == t:\n            return m\n        if arr[m] < t:\n            lo = m + 1\n        else:\n            hi = m - 1\n    return -1\n"))
CTRL.append(("count_words", "class Meta:\n    pass\n\ndef count_words(s):\n    return len(s.split())\n"))
CTRL.append(("Stack", "class Node:\n    pass\n\nclass Stack:\n    def __init__(self):\n        self._d = []\n    def push(self, x):\n        self._d.append(x)\n    def pop(self):\n        return self._d.pop()\n    def peek(self):\n        return self._d[-1]\n    def is_empty(self):\n        return not self._d\n"))
for k, c in CTRL:
    t = stg.generate(c, TASKS[k])
    r = run_in_docker(c, t, timeout=90)
    print("  %-16s ok=%s" % (k, r["ok"]))
print("")
print("=== R4: SFT finance arithmetic audit ===")
from scripts.macro_oracle import MacroOracle
mo = MacroOracle()
SFT = ROOT / "data" / "sft"
for split in ["train", "eval"]:
    src = SFT / (split + ".jsonl")
    if not src.exists():
        print(split, "MISSING")
        continue
    rows = []
    for ln in src.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            rows.append(json.loads(ln))
    keep = []
    drop_final = 0
    drop_step = 0
    for r in rows:
        if r.get("category") != "finance":
            keep.append(r)
            continue
        exp = r.get("expected")
        ans = str(r.get("answer", ""))
        got = mo.extract_number(ans)
        ok = True
        if exp is None or got is None:
            ok = False
        elif abs(got - float(exp)) > max(1e-4, 1e-4 * abs(float(exp))):
            ok = False
        if not ok:
            drop_final += 1
            continue
        for a, b, c in re.findall(r"(\d+)\s*\*\s*(\d+)\s*=\s*(\d+)", ans):
            if int(a) * int(b) != int(c):
                ok = False
                break
        if not ok:
            drop_step += 1
            continue
        keep.append(r)
    dst = SFT / (split + "_v2.jsonl")
    with dst.open("w", encoding="utf-8") as f:
        for r in keep:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("%-6s total=%d kept=%d drop_final=%d drop_step=%d -> %s"
          % (split, len(rows), len(keep), drop_final, drop_step, dst.name))
print("")
print("C6a DONE")
