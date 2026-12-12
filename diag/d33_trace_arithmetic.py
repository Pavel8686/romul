import json
import re
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

ED = ROOT / "data" / "eval"
TOL_ABS = 1e-4
TOL_REL = 1e-4

FULL = re.compile(r"^(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)$")
LEAD = re.compile(r"^(-?\d+(?:\.\d+)?)")

def norm(s):
    s = str(s).replace(chr(160), " ").replace(chr(8239), " ")
    s = s.replace(chr(215), "*").replace(chr(247), "/")
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", s)
    return s.replace(",", ".")

def stated_tol(txt):
    if "." in txt:
        k = len(txt.split(".")[1])
    else:
        k = 0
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
            out.append((m.group(1), m.group(2), m.group(3),
                        mr.group(1), parts[i] + " = " + parts[i + 1]))
    return out

def check(a, op, b, c):
    try:
        x = float(a); y = float(b); z = float(c)
    except Exception:
        return None, None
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
    d = abs(t - z)
    if d <= stated_tol(c):
        return "OK", t
    rel = d / max(abs(t), 1e-12)
    return ("SLIP" if rel < 5e-3 else "WRONG"), t

def load(p):
    rows = []
    if not p.exists():
        return rows
    with p.open(encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows

print("=" * 70)
print("D33 TRAINING TRACE ARITHMETIC AUDIT")
print("=" * 70)

dirty = []
for name in ["train_final.jsonl", "val_final.jsonl"]:
    rows = load(ED / name)
    print("\n### %s : %d records" % (name, len(rows)))
    fin = [r for r in rows if r.get("category") == "finance"]
    cod = [r for r in rows if r.get("category") == "coding"]
    print("  finance=%d coding=%d" % (len(fin), len(cod)))
    n_steps = 0
    kinds = Counter()
    ops_bad = Counter()
    bad_rows = 0
    with_steps = 0
    for r in fin:
        ans = r.get("answer") or r.get("output") or ""
        st = steps(ans)
        if st:
            with_steps += 1
        row_bad = []
        for a, op, b, c, raw in st:
            verdict, truth = check(a, op, b, c)
            if verdict is None:
                continue
            n_steps += 1
            kinds[verdict] += 1
            if verdict != "OK":
                ops_bad[op] += 1
                row_bad.append({"step": raw[:90], "true": truth,
                                "verdict": verdict})
        if row_bad:
            bad_rows += 1
            dirty.append({"file": name,
                          "instruction": r.get("instruction", "")[:200],
                          "kind": r.get("kind"),
                          "expected": r.get("expected"),
                          "bad_steps": row_bad})
    print("  traces with parsed steps: %d" % with_steps)
    print("  total steps checked: %d" % n_steps)
    print("  verdicts: %s" % dict(kinds))
    print("  bad steps by operator: %s" % dict(ops_bad))
    print("  TRACES WITH BAD ARITHMETIC: %d / %d" % (bad_rows, len(fin)))
    empty_code = sum(1 for r in cod
                     if not str(r.get("answer", "")).strip())
    print("  coding traces with empty answer: %d (target 0)" % empty_code)

OUT = ED / "dirty_traces.json"
OUT.write_text(json.dumps(dirty, ensure_ascii=False, indent=2),
               encoding="utf-8")
print("\n=== worst examples (first 10) ===")
shown = 0
for d in dirty:
    for b in d["bad_steps"]:
        if b["verdict"] != "WRONG":
            continue
        print("  [%s] %s" % (d["file"], d["kind"]))
        print("     %s   -> TRUE %.6f" % (b["step"], b["true"]))
        shown += 1
        if shown >= 10:
            break
    if shown >= 10:
        break
print("\ndirty list saved: %s (%d traces)" % (OUT, len(dirty)))
print("D33 DONE")
