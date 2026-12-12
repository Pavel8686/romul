import json
import re
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
TR = ROOT / "data" / "training"
EV = ROOT / "data" / "eval"
FULL = re.compile(r"^(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)$")
NUM = re.compile(r"^(-?\d+(?:\.\d+)?)$")
LEAD = re.compile(r"^(-?\d+(?:\.\d+)?)")
ASG = re.compile(r"^([^=]+)=([^=]+)$")

def norm(s):
    s = str(s).replace(chr(160), " ").replace(chr(8239), " ")
    s = s.replace(chr(215), "*").replace(chr(247), "/")
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", s)
    return s.replace(",", ".")

def steps(text):
    out = []
    pend = {}
    for line in norm(text).splitlines():
        line = line.strip()
        if not line or "=" not in line:
            continue
        parts = [p.strip() for p in line.split("=")]
        if len(parts) >= 3:
            for i in range(len(parts) - 1):
                m = FULL.match(parts[i])
                if not m:
                    continue
                mr = LEAD.match(parts[i + 1])
                if mr:
                    out.append((m.group(1), m.group(2),
                                m.group(3), mr.group(1)))
            continue
        m = ASG.match(line)
        if not m:
            continue
        lhs = m.group(1).strip()
        rhs = m.group(2).strip()
        mf = FULL.match(rhs)
        if mf:
            pend[lhs] = (mf.group(1), mf.group(2), mf.group(3))
            continue
        mn = NUM.match(rhs)
        if mn and lhs in pend:
            a, op, b = pend.pop(lhs)
            out.append((a, op, b, mn.group(1)))
    return out

def check(a, op, b, c):
    x = float(a)
    y = float(b)
    z = float(c)
    if op == "+":
        t = x + y
    elif op == "-":
        t = x - y
    elif op == "*":
        t = x * y
    else:
        if y == 0:
            return None, None
        t = x / y
    k = len(c.split(".")[1]) if "." in c else 0
    d = abs(t - z)
    exact = (op in "+-*") and ("." not in a) and ("." not in b)
    if exact:
        return ("OK" if d <= 1e-9 else "WRONG"), t
    if d <= 0.5 * (10.0 ** (-k)) + 1e-9:
        return "OK", t
    rel = d / max(abs(t), 1e-12)
    if k >= 8 and rel > 1e-6:
        return "FABRICATED", t
    if rel < 5e-3:
        return "ROUND", t
    return "WRONG", t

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

def jac(a, b):
    A = set(nq(a).split())
    B = set(nq(b).split())
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)

EV.mkdir(parents=True, exist_ok=True)
quar = []
print("=" * 70)
print("D36 EXTENDED AUDIT + QUARANTINE")
print("=" * 70)

names = ["train_final.jsonl", "val_final.jsonl"]
names.append("traces_clean.jsonl")
names.append("train_cot.jsonl")
print("\n=== A. RE-AUDIT WITH TWO-LINE PARSER ===")
for nm in names:
    rows = load(TR / nm)
    fin = [r for r in rows if str(r.get("category")) == "finance"]
    kinds = Counter()
    nst = 0
    with_st = 0
    bad = 0
    for i, r in enumerate(fin):
        st = steps(r.get("output", ""))
        if st:
            with_st += 1
        rowbad = []
        for a, op, b, c in st:
            v, t = check(a, op, b, c)
            if v is None:
                continue
            nst += 1
            kinds[v] += 1
            if v in ("WRONG", "FABRICATED"):
                rowbad.append({"step": a + op + b + "=" + c,
                               "true": t, "verdict": v})
        if rowbad:
            bad += 1
            quar.append({"file": nm, "kind": r.get("kind"),
                         "task": str(r.get("instruction", ""))[:160],
                         "bad": rowbad})
    print("  %-22s fin=%d with_steps=%d steps=%d bad_rows=%d"
          % (nm, len(fin), with_st, nst, bad))
    print("      %s" % dict(kinds))

print("\n=== B. REPLAY FINAL vs EXPECTED (tol 1e-4) ===")
rb = load(ROOT / "data" / "replay_buffer.jsonl")
ok = 0
mis = 0
noexp = 0
for i, r in enumerate(rb):
    e = r.get("expected")
    if e is None:
        noexp += 1
        continue
    ans = str(r.get("answer", ""))
    m = re.search(r"ОТВЕТ\s*:\s*(-?\d[\d ]*(?:\.\d+)?)",
                  norm(ans), re.I)
    if m:
        got = float(m.group(1).replace(" ", ""))
    else:
        nums = re.findall(r"-?\d+(?:\.\d+)?", norm(ans))
        got = float(nums[-1]) if nums else None
    if got is None:
        continue
    exp = float(e)
    tol = max(1e-4, 1e-4 * max(abs(exp), abs(got)))
    if abs(got - exp) <= tol:
        ok += 1
    else:
        mis += 1
        quar.append({"file": "replay_buffer.jsonl", "idx": i,
                     "kind": r.get("kind"), "reason": "final!=expected",
                     "expected": exp, "got": got})
        print("  MISMATCH idx=%d kind=%s exp=%.6f got=%.6f"
              % (i, r.get("kind"), exp, got))
print("  match=%d mismatch=%d no_expected=%d" % (ok, mis, noexp))

print("\n=== C. REPLAY SCHEMA CENSUS ===")
c = Counter()
for r in rb:
    for k in ("expected", "verified", "kind", "source", "fitness"):
        if k in r:
            c[k] += 1
print("  total=%d  %s" % (len(rb), dict(c)))
print("  verified is True: %d"
      % sum(1 for r in rb if r.get("verified") is True))

print("\n=== D. NEAR-DUPLICATE PAIRS ===")
trn = load(TR / "train_final.jsonl")
val = load(TR / "val_final.jsonl")
b2 = load(EV / "frozen_bench_v2.jsonl")

def pairs(an, A, bn, B, limit):
    print("  --- %s vs %s ---" % (an, bn))
    shown = 0
    for x in A:
        for y in B:
            j = jac(x.get("instruction", ""), y.get("instruction", ""))
            if j < 0.85:
                continue
            print("    J=%.3f kind=%s/%s"
                  % (j, x.get("kind"), y.get("kind")))
            print("      A: %s" % str(x.get("instruction", ""))[:110])
            print("      B: %s" % str(y.get("instruction", ""))[:110])
            shown += 1
            if shown >= limit:
                return
    if shown == 0:
        print("    (none)")

pairs("train", trn, "bench_v2", b2, 8)
pairs("train", trn, "val", val, 4)

print("\n=== E. KIND COVERAGE ===")
kt = {str(x.get("kind")) for x in trn if x.get("kind")}
kb = {str(x.get("kind")) for x in b2 if x.get("kind")}
print("  train kinds=%d bench kinds=%d" % (len(kt), len(kb)))
print("  bench-only (held-out kinds): %s" % sorted(kb - kt))
print("  train-only: %s" % sorted(kt - kb))

print("\n=== F. INTERNAL DUPES ===")
cn = Counter(nq(x.get("instruction", "")) for x in trn)
dups = {k: v for k, v in cn.items() if v > 1}
print("  train_final rows=%d unique=%d dupes=%d"
      % (len(trn), len(cn), sum(v - 1 for v in dups.values())))
for k, v in list(dups.items())[:5]:
    print("    x%d %s" % (v, k[:90]))

out = EV / "quarantine.json"
out.write_text(json.dumps(quar, ensure_ascii=False, indent=2),
               encoding="utf-8")
print("\nquarantine: %d entries -> %s" % (len(quar), out))
print("D36 DONE")
