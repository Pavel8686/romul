import sys
import json
import ast
import re
import random
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
TD = ROOT / "data" / "training"
recs = []
with (TD / "traces_clean.jsonl").open(encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            recs.append(json.loads(line))

print("=" * 70)
print("D27 TRAINING DATA AUDIT")
print("=" * 70)
print("records:", len(recs))
print("by category:", dict(Counter(r.get("category") for r in recs)))

ALLOWED = (ast.Add, ast.Sub, ast.Mult, ast.Div)

def safe_calc(expr):
    if len(expr) > 80:
        return None
    try:
        tree = ast.parse(expr, mode="eval")
    except Exception:
        return None
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            if isinstance(n.value, (int, float)):
                return float(n.value)
            raise ValueError("const")
        if isinstance(n, ast.UnaryOp):
            if isinstance(n.op, ast.UAdd):
                return ev(n.operand)
            if isinstance(n.op, ast.USub):
                return -ev(n.operand)
            raise ValueError("unary")
        if isinstance(n, ast.BinOp):
            if not isinstance(n.op, ALLOWED):
                raise ValueError("op")
            a = ev(n.left)
            b = ev(n.right)
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if abs(b) < 1e-12:
                raise ValueError("div0")
            return a / b
        raise ValueError("node")
    try:
        return ev(tree)
    except Exception:
        return None

def norm(s):
    s = s.replace(chr(160), " ").replace(chr(8722), "-")
    s = s.replace(chr(215), "*").replace(chr(247), "/")
    s = s.replace(",", ".")
    s = re.sub(r"(?<!\d)\d{1,3}(?: \d{3})+(?!\d)",
               lambda m: m.group(0).replace(" ", ""), s)
    return s

NUM = r"-?\d+(?:\.\d+)?"

def audit_steps(text):
    total = 0
    bad = []
    for raw in str(text).splitlines():
        line = norm(raw).strip()
        if not line or "ОТВЕТ" in line.upper():
            continue
        parts = [p.strip() for p in line.split("=")]
        if len(parts) < 2:
            continue
        for i in range(len(parts) - 1):
            lhs = parts[i]
            rhs = parts[i + 1]
            if not re.fullmatch(NUM, rhs):
                continue
            if not re.fullmatch(r"[0-9+\-*/(). ]+", lhs):
                continue
            if not re.search(r"[+\-*/]", lhs[1:]):
                continue
            got = safe_calc(lhs)
            if got is None:
                continue
            total += 1
            want = float(rhs)
            tol = max(1e-4, 1e-4 * abs(got))
            if abs(got - want) > tol:
                bad.append((lhs, want, round(got, 6)))
    return total, bad

print()
print("=== FINANCE: audit of every written arithmetic step ===")
fin = [r for r in recs if r.get("category") == "finance"]
fin_clean = []
fin_bad = []
no_steps = 0
step_total = 0
for r in fin:
    n, bad = audit_steps(r.get("output", ""))
    step_total += n
    if n == 0:
        no_steps += 1
    if bad:
        r["_bad_steps"] = bad
        fin_bad.append(r)
    else:
        fin_clean.append(r)
print("finance records:", len(fin))
print("verifiable steps checked:", step_total)
print("records with NO verifiable steps:", no_steps)
print("records with WRONG steps:", len(fin_bad))
print("clean finance:", len(fin_clean))
for r in fin_bad[:6]:
    print("  kind=%s" % r.get("kind"))
    for lhs, want, got in r["_bad_steps"][:2]:
        print("     %s = %s  (верно %s)" % (lhs, want, got))

print()
print("=== CODING: sanity ===")
cod = [r for r in recs if r.get("category") == "coding"]
md = sum(1 for r in cod if "```" in r.get("output", ""))
nod = sum(1 for r in cod
          if "def " not in r.get("output", "")
          and "class " not in r.get("output", ""))
print("coding records:", len(cod))
print("with markdown fences:", md, "(target 0)")
print("without def/class:", nod, "(target 0)")
cod_clean = [r for r in cod
             if "```" not in r.get("output", "")
             and ("def " in r.get("output", "")
                  or "class " in r.get("output", ""))]

print()
print("=== LEAKAGE CHECK (old split) ===")
old_tr = set()
old_va = set()
for name, bucket in [("train.jsonl", old_tr), ("val.jsonl", old_va)]:
    p = TD / name
    if p.exists():
        with p.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    bucket.add(json.loads(line).get("instruction", ""))
overlap = old_tr & old_va
print("instructions present in BOTH train and val:", len(overlap))
for s in list(overlap)[:5]:
    print("   ", s[:70])

print()
print("=== REBUILD SPLIT (hold out whole coding tasks) ===")
clean = fin_clean + cod_clean
rng = random.Random(42)
cod_tasks = sorted({r["instruction"] for r in cod_clean})
rng.shuffle(cod_tasks)
n_vt = max(1, int(len(cod_tasks) * 0.15))
val_tasks = set(cod_tasks[:n_vt])
print("coding tasks total:", len(cod_tasks))
print("coding tasks held out:", n_vt)

train = []
val = []
for r in cod_clean:
    if r["instruction"] in val_tasks:
        val.append(r)
    else:
        train.append(r)

groups = {}
for r in fin_clean:
    groups.setdefault(str(r.get("kind")), []).append(r)
for k, g in groups.items():
    rng.shuffle(g)
    n = max(1, int(len(g) * 0.15)) if len(g) >= 4 else 0
    val.extend(g[:n])
    train.extend(g[n:])

tr_ins = {r["instruction"] for r in train}
va_ins = {r["instruction"] for r in val}
print("new overlap:", len(tr_ins & va_ins), "(target 0)")

def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

write_jsonl(TD / "train.jsonl", train)
write_jsonl(TD / "val.jsonl", val)
write_jsonl(TD / "rejected_steps.jsonl", fin_bad)

report = {
    "input_records": len(recs),
    "finance_total": len(fin),
    "finance_steps_checked": step_total,
    "finance_wrong_steps": len(fin_bad),
    "finance_no_steps": no_steps,
    "finance_clean": len(fin_clean),
    "coding_total": len(cod),
    "coding_markdown": md,
    "coding_no_def": nod,
    "coding_clean": len(cod_clean),
    "old_split_leakage": len(overlap),
    "coding_tasks_held_out": n_vt,
    "new_split_leakage": len(tr_ins & va_ins),
    "train": len(train),
    "val": len(val),
}
(TD / "audit_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

print()
print("train:", len(train), "| val:", len(val))
print("rejected_steps.jsonl:", len(fin_bad), "(для DPO позже)")

print()
print("=== SAMPLE: finance ===")
if fin_clean:
    s = fin_clean[0]
    print("INSTRUCTION:", s["instruction"][:120])
    print("OUTPUT:")
    print(s["output"][:500])
print()
print("=== SAMPLE: coding ===")
if cod_clean:
    s = cod_clean[0]
    print("INSTRUCTION:", s["instruction"][:120])
    print("OUTPUT:")
    print(s["output"][:300])
print()
print("D27 DONE")
