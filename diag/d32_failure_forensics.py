import json
import re
import sys
from pathlib import Path

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.macro_oracle import MacroOracle, TOL_ABS, TOL_REL

ED = ROOT / "data" / "eval"
p = ED / "baseline_qwen2.5-coder_32b.json"
d = json.loads(p.read_text(encoding="utf-8-sig"))
items = d.get("items", [])
mo = MacroOracle()

PAT = re.compile(r"ОТВЕТ\s*:\s*(-?\d[\d ]*(?:\.\d+)?)", re.I)

def last_answer(s):
    ms = list(PAT.finditer(str(s)))
    if not ms:
        return None
    return float(ms[-1].group(1).replace(" ", ""))

print("=" * 70)
print("D32 BASELINE FAILURE FORENSICS")
print("=" * 70)
print("TOL_ABS=%s TOL_REL=%s" % (TOL_ABS, TOL_REL))

tiers = {}
for r in items:
    t = r.get("tier")
    a, b = tiers.get(t, (0, 0))
    tiers[t] = (a + int(bool(r.get("pass"))), b + 1)
for t in sorted(tiers):
    ok, n = tiers[t]
    print("  %s: %2d/%2d = %5.1f%%" % (t, ok, n, 100.0 * ok / n))

bad = [r for r in items if not r.get("pass")]
print("\ntotal failures:", len(bad))

kinds = {}
for r in bad:
    e = r.get("expected")
    g = r.get("got")
    raw = str(r.get("raw", ""))
    tag = "OTHER"
    ratio = None
    if e is not None and g is not None and e != 0:
        ratio = g / e
        tol = max(TOL_ABS, TOL_REL * max(abs(e), abs(g)))
        rel = abs(g - e) / abs(e)
        if abs(ratio - 100) < 0.01 or abs(ratio - 0.01) < 1e-4:
            tag = "SCALE_x100"
        elif rel <= 1e-3:
            tag = "NEAR_MISS"
        else:
            tag = "ARITHMETIC"
    elif g is None:
        tag = "NO_NUMBER"
    la = last_answer(raw)
    n_ans = len(PAT.findall(raw))
    if la is not None and g is not None and abs(la - g) > 1e-9:
        tag = "EXTRACTOR_FIRST_MATCH"
    kinds[tag] = kinds.get(tag, 0) + 1
    print("\n--- %s %-22s [%s] ---" % (r.get("tier"), r.get("kind"), tag))
    print("  expected=%s got=%s ratio=%s" % (e, g, ratio))
    print("  'ОТВЕТ' occurrences in tail: %d | last=%s" % (n_ans, la))
    if r.get("note"):
        print("  note:", str(r.get("note"))[:120])
    if raw:
        print("  raw tail:")
        for ln in raw.splitlines()[-12:]:
            print("    ", ln)

print("\n=== CLASS SUMMARY ===")
for k in sorted(kinds):
    print("  %-24s %d" % (k, kinds[k]))
print("\nD32 DONE")
