import argparse
import ast
import json
import random
import re
import shutil
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
TR = ROOT / "data" / "training"
EV = ROOT / "data" / "eval"
EV.mkdir(parents=True, exist_ok=True)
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

def sev(e):
    try:
        n = ast.parse(e.strip(), mode="eval").body
    except Exception:
        return None
    def ev(x):
        if isinstance(x, ast.Constant):
            if isinstance(x.value, (int, float)):
                return x.value
        if isinstance(x, ast.UnaryOp):
            if isinstance(x.op, (ast.UAdd, ast.USub)):
                v = ev(x.operand)
                return v if isinstance(x.op, ast.UAdd) else -v
        if isinstance(x, ast.BinOp):
            a = ev(x.left)
            b = ev(x.right)
            if a is None or b is None:
                raise ValueError
            if isinstance(x.op, ast.Add):
                return a + b
            if isinstance(x.op, ast.Sub):
                return a - b
            if isinstance(x.op, ast.Mult):
                return a * b
            if isinstance(x.op, ast.Div):
                return a / b if b else None
        raise ValueError
    try:
        return ev(n)
    except Exception:
        return None

def isx(s):
    return bool(PURE.match(s)) and bool(HASOP.search(s))

def steps(text):
    out = []
    pend = {}
    for raw in norm(text).splitlines():
        line = LISTNUM.sub("", raw.strip())
        if not line or "=" not in line:
            continue
        pp = [p.strip() for p in line.split("=")]
        hit = False
        for i in range(len(pp) - 1):
            if not isx(pp[i]):
                continue
            nx = pp[i + 1]
            if isx(nx) or not NUMTAIL.match(nx):
                continue
            mr = LEAD.match(nx)
            t = sev(pp[i])
            if mr and t is not None:
                out.append((pp[i], mr.group(1), t))
                hit = True
        if hit:
            continue
        if len(pp) != 2:
            continue
        lhs, rhs = pp
        if isx(rhs):
            pend[lhs] = rhs
            continue
        mn = LEAD.match(rhs)
        if mn and lhs in pend and NUMTAIL.match(rhs):
            e = pend.pop(lhs)
            t = sev(e)
            if t is not None:
                out.append((e, mn.group(1), t))
    return out

def bad_row(text):
    for e, c, t in steps(text):
        z = float(c)
        k = len(c.split(".")[1]) if "." in c else 0
        d = abs(t - z)
        exact = ("/" not in e) and ("." not in e)
        if exact:
            if d > 1e-9:
                return True
            continue
        if d <= 0.5 * (10.0 ** (-k)) + 1e-9:
            continue
        rel = d / max(abs(t), 1e-12)
        if k >= 8 and rel > 1e-6:
            return True
        if rel >= 5e-3:
            return True
    return False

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
    b = p.with_suffix(p.suffix + ".bak.d39")
    if not b.exists():
        shutil.copy(p, b)
    with p.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

print("=" * 70)
print("D39 QUARANTINE + HARD BENCH  apply=%s" % A.apply)
print("=" * 70)

print("\n=== A. QUARANTINE (3 fabricated per file) ===")
for nm in ["train_final.jsonl", "val_final.jsonl",
           "traces_clean.jsonl", "train_cot.jsonl"]:
    p = TR / nm
    rows = load(p)
    keep = []
    drop = []
    for r in rows:
        if str(r.get("category")) != "finance":
            keep.append(r)
            continue
        if bad_row(r.get("output", "")):
            drop.append(r)
        else:
            keep.append(r)
    print("  %-22s %d -> %d  (drop %d)"
          % (nm, len(rows), len(keep), len(drop)))
    for r in drop:
        print("      kind=%s task=%s"
              % (r.get("kind"), str(r.get("instruction", ""))[:60]))
    if A.apply and drop:
        save(p, keep)
        print("      WRITTEN")

print("\n=== B. REPLAY FINAL QUARANTINE ===")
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
        nn = re.findall(r"-?\d+(?:\.\d+)?", ans)
        got = float(nn[-1]) if nn else None
    if got is None:
        continue
    exp = float(e)
    if abs(got - exp) > max(1e-4, 1e-4 * max(abs(exp), abs(got))):
        hit += 1
        print("  BAD kind=%s exp=%.6f got=%.6f"
              % (r.get("kind"), exp, got))
        if A.apply:
            r["verified"] = False
            r["quarantine"] = "final!=expected"
print("  flagged=%d" % hit)
if A.apply and hit:
    save(rp, rb)
    print("  WRITTEN")

print("\n=== C. HARD CHAIN BENCH GENERATOR ===")
CH = {}
CH["chain_gdp_saving"] = {
 "g": lambda r: {"C": r.randint(300, 600), "I": r.randint(120, 300),
                 "G": r.randint(100, 260), "X": r.randint(60, 180),
                 "M": r.randint(60, 200), "T": r.randint(80, 200),
                 "TR": r.randint(30, 110)},
 "q": ("C={C}, I={I}, G={G}, X={X}, M={M}, T={T}, TR={TR}. "
       "Найди по шагам Y = C+I+G+(X-M), затем Yd = Y-T+TR, "
       "затем S = Yd-C. В ответе дай S."),
 "a": lambda p: (p["C"] + p["I"] + p["G"] + p["X"] - p["M"])
                - p["T"] + p["TR"] - p["C"],
 "ok": lambda p: True,
}
CH["chain_real_gdp"] = {
 "g": lambda r: {"C": r.randint(350, 700), "I": r.randint(150, 350),
                 "G": r.randint(120, 300), "X": r.randint(80, 220),
                 "M": r.randint(80, 260), "df": r.randint(95, 135)},
 "q": ("C={C}, I={I}, G={G}, X={X}, M={M}, дефлятор={df}. "
       "Найди номинальный Y = C+I+G+(X-M), затем реальный ВВП "
       "= Y/дефлятор*100. В ответе дай реальный."),
 "a": lambda p: (p["C"] + p["I"] + p["G"] + p["X"] - p["M"])
                / p["df"] * 100.0,
 "ok": lambda p: True,
}
CH["chain_lfpr"] = {
 "g": lambda r: {"E": r.randint(400, 900), "U": r.randint(40, 200),
                 "WAP": r.randint(700, 1200)},
 "q": ("Занятые E={E}, безработные U={U}, население труд. "
       "возраста WAP={WAP}. Найди LF = E+U, затем уровень "
       "участия = LF/WAP*100. В ответе дай уровень участия."),
 "a": lambda p: (p["E"] + p["U"]) / p["WAP"] * 100.0,
 "ok": lambda p: 55.0 <= (p["E"] + p["U"]) / p["WAP"] * 100.0 <= 90.0,
}
CH["chain_exports"] = {
 "g": lambda r: {"S": r.randint(200, 420), "I": r.randint(180, 400),
                 "T": r.randint(120, 300), "G": r.randint(150, 340),
                 "M": r.randint(90, 260)},
 "q": ("S={S}, I={I}, T={T}, G={G}, импорт M={M}. "
       "Найди NX = (S-I)+(T-G), затем экспорт X = NX+M. "
       "В ответе дай X."),
 "a": lambda p: (p["S"] - p["I"]) + (p["T"] - p["G"]) + p["M"],
 "ok": lambda p: (p["S"] - p["I"]) + (p["T"] - p["G"]) + p["M"] >= 20,
}
CH["chain_money"] = {
 "g": lambda r: {"M2": r.randint(1200, 2600), "MB": r.randint(200, 450),
                 "MB2": r.randint(250, 600)},
 "q": ("M2={M2}, MB={MB}. Найди мультипликатор m = M2/MB. "
       "Затем при новой базе MB2={MB2} найди M2_нов = m*MB2. "
       "В ответе дай M2_нов."),
 "a": lambda p: p["M2"] / p["MB"] * p["MB2"],
 "ok": lambda p: 2.5 <= p["M2"] / p["MB"] <= 7.0,
}
CH["chain_cpi"] = {
 "g": lambda r: {"p0": r.randint(110, 180), "p1": r.randint(120, 210)},
 "q": ("ИПЦ был {p0}, стал {p1}. Найди инфляцию "
       "pi = (p1-p0)/p0*100. Затем при том же темпе найди "
       "следующий ИПЦ = p1*(1+pi/100). В ответе дай следующий ИПЦ."),
 "a": lambda p: p["p1"] * (1 + (p["p1"] - p["p0"]) / p["p0"]),
 "ok": lambda p: 1.0 <= (p["p1"] - p["p0"]) / p["p0"] * 100.0 <= 15.0,
}

out = []
seen = set()
rej = 0
for i, k in enumerate(sorted(CH)):
    sp = CH[k]
    n = 0
    s = 50000 + i * 1000
    lim = s + 5000
    while n < 15 and s < lim:
        r = random.Random(s)
        s += 1
        p = sp["g"](r)
        if not sp["ok"](p):
            rej += 1
            continue
        ins = sp["q"].format(**p)
        if ins in seen:
            rej += 1
            continue
        seen.add(ins)
        out.append({"instruction": ins,
                    "expected": round(float(sp["a"](p)), 6),
                    "kind": k, "params": p, "seed": s - 1,
                    "source": "chain_foundry_v1"})
        n += 1
print("  generated=%d rejected=%d" % (len(out), rej))
print("  by kind: %s" % dict(Counter(x["kind"] for x in out)))
viol = sum(1 for t in out if not CH[t["kind"]]["ok"](t["params"]))
print("  constraint violations: %d (target 0)" % viol)
for k in sorted(CH):
    v = [x["expected"] for x in out if x["kind"] == k]
    if v:
        print("    %-20s n=%2d  %.2f .. %.2f"
              % (k, len(v), min(v), max(v)))
hp = EV / "hard_chains_v1.jsonl"
with hp.open("w", encoding="utf-8") as f:
    for t in out:
        f.write(json.dumps(t, ensure_ascii=False) + "\n")
print("  written: %s" % hp)

print("\n=== D. REAL HELD-OUT INVENTORY ===")
b2 = load(EV / "frozen_bench_v2.jsonl")
trn = load(TR / "train_final.jsonl")
tk = {str(x.get("kind")) for x in trn if x.get("kind")}
bk = {str(x.get("kind")) for x in b2 if x.get("kind")}
held = sorted(bk - tk)
print("  train kinds (all categories)=%d" % len(tk))
print("  bench kinds=%d" % len(bk))
print("  genuinely held-out: %s" % held)
print("  hard_chains_v1 rows=%d  -> A/B power OK" % len(out))
print("\nD39 DONE")
