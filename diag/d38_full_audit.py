import argparse
import ast
import json
import re
import shutil
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
TR = ROOT / "data" / "training"
EV = ROOT / "data" / "eval"
PURE = re.compile(r"^[\d.+\-*/() ]+$")
LEAD = re.compile(r"^(-?\d+(?:\.\d+)?)")
HASOP = re.compile(r"\d\s*[+\-*/]")
NUMTAIL = re.compile(r"^-?\d+(?:\.\d+)?\s*[^\d+\-*/]*$")
LISTNUM = re.compile(r"^\s*\d+[.)]\s+")

ap = argparse.ArgumentParser()
ap.add_argument("--apply", action="store_true")
A = ap.parse_args()

def norm(s):
    s = str(s).replace(chr(160), " ").replace(chr(8239), " ")
    s = s.replace(chr(215), "*").replace(chr(247), "/")
    for a in ("\\[", "\\]", "\\(", "\\)", "$"):
        s = s.replace(a, " ")
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", s)
    return s.replace(",", ".")

def safe_eval(e):
    try:
        node = ast.parse(e.strip(), mode="eval").body
    except Exception:
        return None
    def ev(n):
        if isinstance(n, ast.Constant):
            if isinstance(n.value, (int, float)):
                return n.value
        if isinstance(n, ast.UnaryOp):
            if isinstance(n.op, (ast.UAdd, ast.USub)):
                v = ev(n.operand)
                return v if isinstance(n.op, ast.UAdd) else -v
        if isinstance(n, ast.BinOp):
            a = ev(n.left)
            b = ev(n.right)
            if a is None or b is None:
                raise ValueError
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if isinstance(n.op, ast.Div):
                return a / b if b else None
        raise ValueError
    try:
        return ev(node)
    except Exception:
        return None

def is_expr(s):
    return bool(PURE.match(s)) and bool(HASOP.search(s))

def steps(text):
    out = []
    pend = {}
    for raw in norm(text).splitlines():
        line = LISTNUM.sub("", raw.strip())
        if not line or "=" not in line:
            continue
        parts = [p.strip() for p in line.split("=")]
        hit = False
        for i in range(len(parts) - 1):
            if not is_expr(parts[i]):
                continue
            nxt = parts[i + 1]
            if is_expr(nxt) or not NUMTAIL.match(nxt):
                continue
            mr = LEAD.match(nxt)
            t = safe_eval(parts[i])
            if mr and t is not None:
                out.append((parts[i], mr.group(1), t))
                hit = True
        if hit:
            continue
        if len(parts) != 2:
            continue
        lhs, rhs = parts
        if is_expr(rhs):
            pend[lhs] = rhs
            continue
        mn = LEAD.match(rhs)
        if mn and lhs in pend and NUMTAIL.match(rhs):
            e = pend.pop(lhs)
            t = safe_eval(e)
            if t is not None:
                out.append((e, mn.group(1), t))
    return out

def check(expr, stated, true):
    z = float(stated)
    k = len(stated.split(".")[1]) if "." in stated else 0
    d = abs(true - z)
    exact = ("/" not in expr) and ("." not in expr)
    if exact:
        return ("OK" if d <= 1e-9 else "WRONG")
    if d <= 0.5 * (10.0 ** (-k)) + 1e-9:
        return "OK"
    rel = d / max(abs(true), 1e-12)
    if k >= 8 and rel > 1e-6:
        return "FABRICATED"
    if rel < 5e-3:
        return "ROUND"
    return "WRONG"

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
    b = p.with_suffix(p.suffix + ".bak.d38")
    if not b.exists():
        shutil.copy(p, b)
    with p.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

print("=" * 70)
print("D38 FULL AUDIT  apply=%s" % A.apply)
print("=" * 70)
quar = []
names = ["train_final.jsonl", "val_final.jsonl"]
names.append("traces_clean.jsonl")
names.append("train_cot.jsonl")
print("\n=== A. AUDIT (n-operand + LaTeX) ===")
for nm in names:
    rows = load(TR / nm)
    fin = [r for r in rows if str(r.get("category")) == "finance"]
    cnt = Counter()
    nst = 0
    wst = 0
    nostep = []
    keep = []
    for r in rows:
        if str(r.get("category")) != "finance":
            keep.append(r)
            continue
        st = steps(r.get("output", ""))
        if st:
            wst += 1
        else:
            nostep.append(r)
        bad = []
        for e, c, t in st:
            v = check(e, c, t)
            nst += 1
            cnt[v] += 1
            if v in ("WRONG", "FABRICATED"):
                bad.append({"expr": e, "stated": c,
                            "true": t, "verdict": v})
        if bad:
            quar.append({"file": nm, "kind": r.get("kind"),
                         "task": str(r.get("instruction", ""))[:150],
                         "bad": bad})
        else:
            keep.append(r)
    print("  %-22s fin=%d with_steps=%d steps=%d dropped=%d"
          % (nm, len(fin), wst, nst, len(rows) - len(keep)))
    print("      %s" % dict(cnt))
    if nostep:
        print("      no-step: %s"
              % dict(Counter(str(r.get("kind")) for r in nostep)))
    if A.apply and len(keep) < len(rows):
        save(TR / nm, keep)
        print("      WRITTEN")

print("\n=== B. CODING COVERAGE VIA ALIAS ROUTER ===")
import sys
sys.path.insert(0, str(ROOT))
try:
    from scripts.strong_test_generator import SPECS
    def route(d):
        t = str(d).lower()
        for k, sp in SPECS.items():
            if re.search(sp["alias"], t):
                return k
        return None
    trn = load(TR / "train_final.jsonl")
    b2 = load(EV / "frozen_bench_v2.jsonl")
    ct = [x for x in trn if str(x.get("category")) == "coding"]
    cov = Counter()
    for x in ct:
        cov[route(x.get("instruction", ""))] += 1
    print("  train coding rows=%d" % len(ct))
    print("  routed kinds: %s"
          % {k: v for k, v in cov.items() if k})
    print("  UNROUTED: %d" % cov.get(None, 0))
    bk = {str(x.get("kind")) for x in b2 if x.get("kind")}
    tk = {k for k in cov if k}
    print("  bench-only kinds: %s" % sorted(bk - tk))
    for k in ("binary_search", "count_vowels",
              "fizzbuzz", "reverse_string"):
        print("     %-16s in_train=%s" % (k, k in tk))
except Exception as ex:
    print("  ERR %s: %s" % (type(ex).__name__, ex))

print("\n=== C. HARD SET VERBATIM (need generator) ===")
b2 = load(EV / "frozen_bench_v2.jsonl")
hard = [x for x in b2
        if str(x.get("kind", "")).startswith(("chain_", "formula_"))]
print("  hard rows=%d  (target >=60)" % len(hard))
for x in hard:
    print("  --- %s" % x.get("kind"))
    print("      %s" % str(x.get("instruction", ""))[:200])
    print("      expected=%s" % str(x.get("expected", ""))[:60])

print("\n=== D. REPLAY QUARANTINE ===")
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
        print("  BAD kind=%s exp=%.6f got=%.6f"
              % (r.get("kind"), exp, got))
        if A.apply:
            r["verified"] = False
            r["quarantine"] = "final!=expected (old tol)"
print("  flagged=%d" % hit)
if A.apply and hit:
    save(rp, rb)
    print("  WRITTEN")

EV.mkdir(parents=True, exist_ok=True)
qp = EV / "quarantine_d38.json"
qp.write_text(json.dumps(quar, ensure_ascii=False, indent=2),
              encoding="utf-8")
print("\nstep quarantine: %d -> %s" % (len(quar), qp))
print("D38 DONE")
