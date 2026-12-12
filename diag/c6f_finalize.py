try:
    import _tee
except Exception:
    pass
import sys
import json
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import SPECS
from scripts.sandbox_docker import run_in_docker
SFT = ROOT / "data" / "sft"
print("=" * 70)
print("C6f FINALIZE DATASET")
print("=" * 70)


def load(p):
    out = []
    for ln in p.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def pct(vals, q):
    if not vals:
        return 0
    s = sorted(vals)
    i = min(len(s) - 1, int(q * len(s)))
    return s[i]


train = load(SFT / "train_v4.jsonl")
ev = load(SFT / "eval_v4.jsonl")
print("loaded train=%d eval=%d" % (len(train), len(ev)))
drop = set()
print("")
print("=== A. formula traces: Docker verification ===")
nf = 0
for i, r in enumerate(train):
    k = str(r.get("kind", ""))
    if not k.startswith("formula_"):
        continue
    nf += 1
    tc = SPECS.get(k, {}).get("test_code", "")
    if not tc:
        print("  %-28s NO_TESTS -> drop" % k)
        drop.add(i)
        continue
    d = run_in_docker(str(r.get("completion", "")), tc, timeout=60)
    ok = d.get("ok")
    print("  %-28s ok=%s (%.1fs)" % (k, ok, d.get("elapsed", 0)))
    if not ok:
        drop.add(i)
        print("     %s" % (d.get("stdout") or "")[-200:])
print("formula rows checked:", nf)
print("")
print("=== B. remove train/eval concept overlap ===")
OVER = set(["formula_gdp_deflator", "formula_quantity_velocity"])
n_over = 0
for i, r in enumerate(train):
    if str(r.get("kind", "")) in OVER:
        drop.add(i)
        n_over += 1
        print("  drop %-28s (eval has numeric variant)" % r.get("kind"))
print("overlap rows removed:", n_over, "(target 2)")
out = [r for i, r in enumerate(train) if i not in drop]
print("")
print("=== C. length stats (chars) ===")
for name, rows in [("train", out), ("eval", ev)]:
    pr = [len(str(r.get("prompt", ""))) for r in rows]
    co = [len(str(r.get("completion", ""))) for r in rows]
    tot = [a + b for a, b in zip(pr, co)]
    print("%s prompt   p50=%d p90=%d p99=%d max=%d"
          % (name, pct(pr, .5), pct(pr, .9), pct(pr, .99), max(pr)))
    print("%s complet  p50=%d p90=%d p99=%d max=%d"
          % (name, pct(co, .5), pct(co, .9), pct(co, .99), max(co)))
    print("%s combined p50=%d p90=%d p99=%d max=%d"
          % (name, pct(tot, .5), pct(tot, .9), pct(tot, .99), max(tot)))
print("")
print("=== D. final composition ===")
if len(out) < 370:
    print("ABORT: train dropped below 370, no file written")
    raise SystemExit(3)
dst = SFT / "train_v5.jsonl"
with dst.open("w", encoding="utf-8") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("WROTE %s rows=%d" % (dst.name, len(out)))
for name, rows in [("train_v5", out), ("eval_v4", ev)]:
    cc = Counter(r.get("category") for r in rows)
    fin = [r for r in rows if r.get("category") == "finance"]
    cot = sum(1 for r in fin if r.get("cot"))
    frm = sum(1 for r in fin
              if str(r.get("kind", "")).startswith("formula_"))
    bare = len(fin) - cot - frm
    print("%-9s total=%d %s | CoT=%d bare=%d formula=%d"
          % (name, len(rows), dict(cc), cot, bare, frm))
    print("   kinds:", dict(Counter(r.get("kind") for r in fin)))
print("")
print("C6f DONE")
