import json
import re
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
DATA = ROOT / "data"
ED = DATA / "eval"
SKIP = ("romul-env", "site-packages", "__pycache__", ".git", "models")
FULL = re.compile(r"^(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)$")
LEAD = re.compile(r"^(-?\d+(?:\.\d+)?)")

def norm(s):
    s = str(s).replace(chr(160), " ").replace(chr(8239), " ")
    s = s.replace(chr(215), "*").replace(chr(247), "/")
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", s)
    return s.replace(",", ".")

def stated_tol(t):
    k = len(t.split(".")[1]) if "." in t else 0
    return 0.5 * (10.0 ** (-k)) + 1e-9

def steps(text):
    out = []
    for line in norm(text).splitlines():
        if "=" not in line:
            continue
        parts = [p.strip() for p in line.split("=")]
        for i in range(len(parts) - 1):
            m = FULL.match(parts[i])
            if not m:
                continue
            mr = LEAD.match(parts[i + 1])
            if not mr:
                continue
            out.append((m.group(1), m.group(2), m.group(3), mr.group(1)))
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
    exact = (op in "+-*") and ("." not in a) and ("." not in b)
    tol = 1e-9 if exact else stated_tol(c)
    d = abs(t - z)
    if d <= tol:
        return "OK", t
    if exact:
        return "WRONG", t
    if d / max(abs(t), 1e-12) < 5e-3:
        return "SLIP", t
    return "WRONG", t

def load(p):
    rows = []
    bad = 0
    if not p.exists():
        return rows, bad
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            bad += 1
    return rows, bad

def audit(name, rows):
    fin = 0
    with_steps = 0
    n_steps = 0
    kinds = Counter()
    ops = Counter()
    bad_rows = 0
    dirty = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        cat = str(r.get("category", ""))
        if cat == "finance":
            fin += 1
        ans = r.get("answer") or r.get("output") or ""
        st = steps(ans)
        if st:
            with_steps += 1
        row_bad = []
        for a, op, b, c in st:
            v, t = check(a, op, b, c)
            if v is None:
                continue
            n_steps += 1
            kinds[v] += 1
            if v != "OK":
                ops[op] += 1
                row_bad.append({"step": a + " " + op + " " + b + " = " + c,
                                "true": t, "verdict": v})
        if row_bad:
            bad_rows += 1
            dirty.append({"file": name, "kind": r.get("kind"),
                          "task": str(r.get("instruction")
                                      or r.get("task", ""))[:160],
                          "bad": row_bad})
    print("  records=%d finance=%d with_steps=%d steps=%d"
          % (len(rows), fin, with_steps, n_steps))
    print("  verdicts=%s  bad_by_op=%s" % (dict(kinds), dict(ops)))
    print("  DIRTY TRACES: %d" % bad_rows)
    return dirty

print("=" * 70)
print("D34 CORPUS DISCOVERY + ARITHMETIC AUDIT")
print("=" * 70)

print("\n--- expected names (explicit) ---")
for nm in ("train_final.jsonl", "val_final.jsonl"):
    p = ED / nm
    if not p.exists():
        print("  %-22s MISSING" % nm)
    else:
        print("  %-22s EXISTS %d B" % (nm, p.stat().st_size))

print("\n--- data/eval contents ---")
if ED.exists():
    for p in sorted(ED.iterdir()):
        if p.is_file():
            print("  %-46s %9d B" % (p.name, p.stat().st_size))
else:
    print("  data/eval MISSING")

print("\n--- all *.jsonl under data/ ---")
cands = []
for p in sorted(DATA.rglob("*.jsonl")):
    if any(s in p.parts for s in SKIP):
        continue
    if ".bak" in p.name or ".merged" in p.name:
        continue
    rows, bad = load(p)
    keys = Counter()
    for r in rows[:200]:
        if isinstance(r, dict):
            keys[tuple(sorted(r.keys()))] += 1
    top = keys.most_common(1)
    ks = list(top[0][0]) if top else []
    print("  %-52s %8d B rows=%-5d bad=%d"
          % (str(p.relative_to(ROOT)), p.stat().st_size, len(rows), bad))
    if ks:
        print("      keys: %s" % ks)
    has_in = ("instruction" in ks) or ("task" in ks) or ("prompt" in ks)
    has_out = ("answer" in ks) or ("output" in ks) or ("code" in ks)
    if rows and has_in and has_out:
        cands.append((p, rows))

print("\n--- corpora selected for audit: %d ---" % len(cands))
all_dirty = []
for p, rows in cands:
    print("\n### %s" % p.relative_to(ROOT))
    all_dirty.extend(audit(str(p.relative_to(ROOT)), rows))

out = ED / "dirty_traces.json"
ED.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(all_dirty, ensure_ascii=False, indent=2),
               encoding="utf-8")
print("\n=== worst examples ===")
shown = 0
for d in all_dirty:
    for b in d["bad"]:
        if b["verdict"] != "WRONG":
            continue
        print("  [%s] %s" % (d["file"], d["kind"]))
        print("     %s   -> TRUE %s" % (b["step"], b["true"]))
        shown += 1
        if shown >= 12:
            break
    if shown >= 12:
        break
print("\ndirty saved: %s (%d traces)" % (out, len(all_dirty)))
print("D34 DONE")
