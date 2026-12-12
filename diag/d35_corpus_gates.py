import json
import re
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
TR = ROOT / "data" / "training"
EV = ROOT / "data" / "eval"
from scripts.macro_oracle import MacroOracle
EX = MacroOracle.extract_number

def load(p):
    rows = []
    if not p.exists():
        return rows
    for ln in p.read_text(encoding="utf-8-sig").splitlines():
        ln = ln.strip()
        if ln:
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
    return rows

def nq(s):
    s = str(s).lower()
    s = re.sub(r"[^0-9a-zа-яё]+", " ", s)
    return " ".join(s.split())

def wset(s):
    return set(nq(s).split())

def jac(a, b):
    A = wset(a)
    B = wset(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)

FULL = re.compile(r"^(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)$")

def has_steps(text):
    for line in str(text).replace(",", ".").splitlines():
        if "=" not in line:
            continue
        parts = [p.strip() for p in line.split("=")]
        for i in range(len(parts) - 1):
            if FULL.match(parts[i]):
                return True
    return False

print("=" * 70)
print("D35 CORPUS GATES")
print("=" * 70)

print("\n=== A. EMPTY OUTPUT (bug B5) ===")
names = []
names.append("train_final.jsonl")
names.append("val_final.jsonl")
names.append("traces_clean.jsonl")
names.append("train_cot.jsonl")
for nm in names:
    rows = load(TR / nm)
    cnt = Counter()
    empty = Counter()
    lens = {}
    for r in rows:
        c = str(r.get("category", "?"))
        cnt[c] += 1
        out = str(r.get("output", "") or "")
        if not out.strip():
            empty[c] += 1
        lens.setdefault(c, []).append(len(out))
    print("  %s rows=%d" % (nm, len(rows)))
    for c in sorted(cnt):
        avg = sum(lens[c]) / max(1, len(lens[c]))
        print("     %-9s n=%-4d EMPTY=%-3d avg_len=%.0f"
              % (c, cnt[c], empty[c], avg))

print("\n=== B. FINANCE WITHOUT PARSED STEPS ===")
rows = load(TR / "train_final.jsonl")
fin = [r for r in rows if str(r.get("category")) == "finance"]
no_st = [r for r in fin if not has_steps(r.get("output", ""))]
print("  finance=%d  without_steps=%d" % (len(fin), len(no_st)))
print("  kinds:", dict(Counter(str(r.get("kind")) for r in no_st)))
for r in no_st[:3]:
    print("  --- kind=%s" % r.get("kind"))
    print("      out: %s" % str(r.get("output", ""))[:200])

print("\n=== C. REPLAY: FINAL NUMBER vs EXPECTED ===")
rb = load(ROOT / "data" / "replay_buffer.jsonl")
ok = 0
bad = 0
nonum = 0
noexp = 0
worst = []
for r in rb:
    e = r.get("expected")
    if e is None:
        noexp += 1
        continue
    got = EX(r.get("answer", ""))
    if got is None:
        nonum += 1
        continue
    tol = max(1e-4, 1e-4 * max(abs(float(e)), abs(got)))
    if abs(got - float(e)) <= tol:
        ok += 1
    else:
        bad += 1
        worst.append((r.get("kind"), float(e), got,
                      str(r.get("verified")), r.get("fitness")))
print("  match=%d  MISMATCH=%d  no_number=%d  no_expected=%d"
      % (ok, bad, nonum, noexp))
for w in worst[:10]:
    print("     kind=%s exp=%.4f got=%.4f verified=%s fit=%s" % w)

print("\n=== D. CONTAMINATION ===")
trn = load(TR / "train_final.jsonl")
val = load(TR / "val_final.jsonl")
b1 = load(EV / "frozen_bench_v1.jsonl")
b2 = load(EV / "frozen_bench_v2.jsonl")

def instr(r):
    return str(r.get("instruction", ""))

def cmp_sets(an, A, bn, B):
    sa = {nq(instr(x)) for x in A}
    sb = {nq(instr(x)) for x in B}
    inter = sa & sb
    print("  %s (%d) vs %s (%d): EXACT overlap=%d"
          % (an, len(sa), bn, len(sb), len(inter)))
    for s in list(inter)[:5]:
        print("      LEAK: %s" % s[:90])
    near = 0
    for x in A:
        for y in B:
            if jac(instr(x), instr(y)) >= 0.85:
                near += 1
                break
    print("      near-duplicate (J>=0.85): %d" % near)
    ka = {str(x.get("kind")) for x in A if x.get("kind")}
    kb = {str(x.get("kind")) for x in B if x.get("kind")}
    print("      kind overlap: %d / %s" % (len(ka & kb), sorted(ka & kb)[:8]))

cmp_sets("train_final", trn, "val_final", val)
cmp_sets("train_final", trn, "bench_v2", b2)
cmp_sets("val_final", val, "bench_v2", b2)

print("\n=== E. SLIP DETAILS ===")
dp = EV / "dirty_traces.json"
if dp.exists():
    d = json.loads(dp.read_text(encoding="utf-8-sig"))
    print("  dirty traces: %d" % len(d))
    for x in d[:8]:
        print("  [%s] kind=%s" % (x.get("file"), x.get("kind")))
        for b in x.get("bad", [])[:2]:
            print("      %s -> true=%s (%s)"
                  % (b.get("step"), b.get("true"), b.get("verdict")))

print("\nD35 DONE")
