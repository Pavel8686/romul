import argparse
import json
import re
import shutil
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
TR = ROOT / "data" / "training"
EV = ROOT / "data" / "eval"
FULL = re.compile(r"^(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)$")
LEAD = re.compile(r"^(-?\d+(?:\.\d+)?)")

ap = argparse.ArgumentParser()
ap.add_argument("--apply", action="store_true")
A = ap.parse_args()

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
        hit = False
        for i in range(len(parts) - 1):
            m = FULL.match(parts[i])
            if not m:
                continue
            mr = LEAD.match(parts[i + 1])
            if not mr:
                continue
            out.append((m.group(1), m.group(2), m.group(3), mr.group(1)))
            hit = True
        if hit:
            continue
        if len(parts) != 2:
            continue
        lhs, rhs = parts[0], parts[1]
        mf = FULL.match(rhs)
        if mf:
            pend[lhs] = (mf.group(1), mf.group(2), mf.group(3))
            continue
        mn = LEAD.match(rhs)
        if mn and lhs in pend:
            a, op, b = pend.pop(lhs)
            out.append((a, op, b, mn.group(1)))
    return out

def check(a, op, b, c):
    x, y, z = float(a), float(b), float(c)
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

def save(p, rows):
    b = p.with_suffix(p.suffix + ".bak.d37")
    if not b.exists():
        shutil.copy(p, b)
    with p.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

print("=" * 70)
print("D37 FIXED AUDIT  apply=%s" % A.apply)
print("=" * 70)

names = ["train_final.jsonl", "val_final.jsonl"]
names.append("traces_clean.jsonl")
names.append("train_cot.jsonl")
quar = []
print("\n=== A. AUDIT (fixed parser) ===")
for nm in names:
    rows = load(TR / nm)
    fin = [r for r in rows if str(r.get("category")) == "finance"]
    cnt = Counter()
    nst = 0
    wst = 0
    nostep = []
    for r in fin:
        st = steps(r.get("output", ""))
        if st:
            wst += 1
        else:
            nostep.append(r)
        rowbad = []
        for a, op, b, c in st:
            v, t = check(a, op, b, c)
            if v is None:
                continue
            nst += 1
            cnt[v] += 1
            if v in ("WRONG", "FABRICATED"):
                rowbad.append({"step": a + op + b + "=" + c,
                               "true": t, "verdict": v})
        if rowbad:
            quar.append({"file": nm, "kind": r.get("kind"),
                         "task": str(r.get("instruction", ""))[:150],
                         "bad": rowbad})
    print("  %-22s fin=%d with_steps=%d steps=%d" % (nm, len(fin), wst, nst))
    print("      %s" % dict(cnt))
    if nostep:
        print("      no-step kinds: %s"
              % dict(Counter(str(r.get("kind")) for r in nostep)))
        print("      example: %s"
              % str(nostep[0].get("output", ""))[:160].replace(chr(10), " | "))

print("\n=== B. HARD HELD-OUT SET ===")
b2 = load(EV / "frozen_bench_v2.jsonl")
trn = load(TR / "train_final.jsonl")
kc = Counter(str(x.get("kind")) for x in b2)
hard = [k for k in kc if k.startswith("chain_") or k.startswith("formula_")]
cod = [k for k in kc if k in ("binary_search", "count_vowels",
                              "fizzbuzz", "reverse_string")]
print("  bench rows=%d kinds=%d" % (len(b2), len(kc)))
print("  HARD (chain+formula): %d kinds, %d rows"
      % (len(hard), sum(kc[k] for k in hard)))
for k in sorted(hard):
    print("     %-26s %d" % (k, kc[k]))
print("  coding 'held-out' check by TEXT:")
ctext = " ".join(str(x.get("instruction", "")) for x in trn
                 if str(x.get("category")) == "coding").lower()
for k in sorted(cod):
    inside = k.lower() in ctext
    print("     %-18s in_train_text=%s  bench_rows=%d"
          % (k, inside, kc[k]))

print("\n=== C. DEDUP train/val ===")
for nm in ["train_final.jsonl", "val_final.jsonl"]:
    p = TR / nm
    rows = load(p)
    seen = set()
    keep = []
    for r in rows:
        k = json.dumps(r, sort_keys=True, ensure_ascii=False)
        if k in seen:
            continue
        seen.add(k)
        keep.append(r)
    print("  %-22s %d -> %d (drop %d)"
          % (nm, len(rows), len(keep), len(rows) - len(keep)))
    if A.apply and len(keep) < len(rows):
        save(p, keep)
        print("      written")

print("\n=== D. QUARANTINE replay finals ===")
rp = ROOT / "data" / "replay_buffer.jsonl"
rb = load(rp)
hit = 0
for r in rb:
    e = r.get("expected")
    if e is None:
        continue
    ans = norm(r.get("answer", ""))
    m = re.search(r"ОТВЕТ\s*:\s*(-?\d[\d ]*(?:\.\d+)?)", ans, re.I)
    if m:
        got = float(m.group(1).replace(" ", ""))
    else:
        nums = re.findall(r"-?\d+(?:\.\d+)?", ans)
        got = float(nums[-1]) if nums else None
    if got is None:
        continue
    exp = float(e)
    if abs(got - exp) > max(1e-4, 1e-4 * max(abs(exp), abs(got))):
        hit += 1
        print("  BAD kind=%s exp=%.6f got=%.6f" % (r.get("kind"), exp, got))
        if A.apply:
            r["verified"] = False
            r["quarantine"] = "final!=expected (old tol 0.01)"
print("  flagged: %d" % hit)
if A.apply and hit:
    save(rp, rb)
    print("  replay written")

EV.mkdir(parents=True, exist_ok=True)
qp = EV / "quarantine_d37.json"
qp.write_text(json.dumps(quar, ensure_ascii=False, indent=2),
              encoding="utf-8")
print("\nstep-level quarantine: %d -> %s" % (len(quar), qp))
print("D37 DONE")
