import sys
import json
import re
import random
from pathlib import Path

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.strong_test_generator import SPECS as CS
from scripts.macro_oracle import SPECS as MS, MacroOracle

TD = ROOT / "data" / "training"
ED = ROOT / "data" / "eval"
ED.mkdir(parents=True, exist_ok=True)

def load(p):
    out = []
    if p.exists():
        with p.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out

recs = load(TD / "traces_clean.jsonl")
CALC = re.compile(r"\d\s*[+\-*/]\s*\d")

def route(desc):
    t = str(desc).lower()
    for k, sp in CS.items():
        if re.search(sp["alias"], t):
            return k
    return None

fin = [r for r in recs if r.get("category") == "finance"]
cod = [r for r in recs if r.get("category") == "coding"]
fin_cot = [r for r in fin if CALC.search(str(r.get("output", "")))]

print("=" * 70)
print("D29 SPEC-LEVEL SPLIT + HARD BENCHMARK")
print("=" * 70)
print("finance CoT:", len(fin_cot), "| coding:", len(cod))

by_spec = {}
noroute = 0
for r in cod:
    k = route(r.get("instruction", ""))
    if k is None:
        noroute += 1
        k = "_unknown"
    by_spec.setdefault(k, []).append(r)
print("coding specs:", len(by_spec), "| unrouted:", noroute)

print()
print("=== v1 SEMANTIC LEAKAGE CHECK ===")
old = load(ED / "frozen_bench_v1.jsonl")
old_specs = set()
for b in old:
    if b.get("category") == "coding":
        old_specs.add(route(b.get("instruction", "")))
tr_specs = set()
for r in load(TD / "train.jsonl"):
    k = route(r.get("instruction", ""))
    if k:
        tr_specs.add(k)
leak = {x for x in (old_specs & tr_specs) if x}
print("v1 coding bench specs:", len(old_specs))
print("LEAKED specs (in bench AND train):", len(leak))
for k in sorted(leak):
    print("   ", k)

print()
print("=== REBUILD: hold out whole specs ===")
rng = random.Random(42)
specs = sorted(by_spec.keys())
rng.shuffle(specs)
n_hold = max(1, int(len(specs) * 0.15))
hold = set(specs[:n_hold])
print("held out specs:", n_hold, "of", len(specs))
print("held out:", sorted(hold))

train = []
val = []
for k, g in by_spec.items():
    if k in hold:
        val.extend(g)
    else:
        train.extend(g)

fg = {}
for r in fin_cot:
    fg.setdefault(str(r.get("kind")), []).append(r)
for k, g in fg.items():
    rng.shuffle(g)
    n = max(1, int(len(g) * 0.15)) if len(g) >= 4 else 0
    val.extend(g[:n])
    train.extend(g[n:])

a = {route(r["instruction"]) for r in train if r["category"] == "coding"}
b = {route(r["instruction"]) for r in val if r["category"] == "coding"}
print("spec overlap train/val:", len(a & b), "(target 0)")
print("train:", len(train), "| val:", len(val))

def write(p, rows):
    with p.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

write(TD / "train_spec.jsonl", train)
write(TD / "val_spec.jsonl", val)

print()
print("=== BUILD TIRED BENCHMARK ===")
mo = MacroOracle()
bench = []
all_ins = {r["instruction"] for r in train + val}

def mk(kind, params, tier):
    sp = MS[kind]
    p = dict(params)
    if "post" in sp:
        p = sp["post"](p)
    return {
        "category": "finance", "type": "numeric", "tier": tier,
        "kind": kind, "instruction": sp["q"].format(**p),
        "expected": round(float(sp["ans"](p)), 6),
    }

numeric = [k for k in MS if not k.startswith("formula_")]
for k in numeric:
    for s in (70001, 70002):
        t = mo.generate_task(kind=k, seed=s)
        bench.append({"category": "finance", "type": "numeric",
                      "tier": "A", "kind": k,
                      "instruction": t["question"],
                      "expected": round(float(t["answer"]), 6)})

def hp(kind, r):
    if kind == "quantity_velocity":
        return {"M": r.randint(100, 999), "P": r.randint(100, 999),
                "Y": r.randint(100, 999)}
    if kind == "gdp_deflator":
        return {"real": r.randint(100, 999), "nom": r.randint(100, 999)}
    if kind == "real_gdp":
        return {"nom": r.randint(1000, 9999), "df": r.randint(90, 130)}
    if kind == "unemployment_rate":
        return {"E": r.randint(500, 999), "U": r.randint(100, 499)}
    if kind == "lfpr":
        return {"WAP": r.randint(500, 999), "LF": r.randint(300, 499)}
    if kind == "inflation":
        return {"p0": r.randint(100, 999), "d": r.randint(1, 99)}
    if kind == "money_multiplier":
        return {"MB": r.randint(100, 999),
                "m": round(r.uniform(2.0, 6.0), 2)}
    return None

hk = ["quantity_velocity", "gdp_deflator", "real_gdp",
      "unemployment_rate", "lfpr", "inflation", "money_multiplier"]
for i, k in enumerate(hk):
    for j in range(3):
        r = random.Random(80000 + i * 10 + j)
        bench.append(mk(k, hp(k, r), "B"))
bench.append(mk("quantity_velocity",
                {"M": 131, "P": 119, "Y": 293}, "B"))

def ch(q, ans, kind):
    return {"category": "finance", "type": "numeric", "tier": "C",
            "kind": kind, "instruction": q,
            "expected": round(float(ans), 6)}

C, I, G, X, M, T, TR = 417, 203, 155, 97, 143, 121, 64
Y = C + I + G + (X - M)
Yd = Y - T + TR
S = Yd - C
bench.append(ch("C=%d, I=%d, G=%d, X=%d, M=%d, T=%d, TR=%d. "
                "Найди по шагам Y = C+I+G+(X-M), затем Yd = Y-T+TR, "
                "затем S = Yd-C. В ответе дай S."
                % (C, I, G, X, M, T, TR), S, "chain_gdp_saving"))

C, I, G, X, M, df = 512, 247, 183, 131, 199, 117
Y = C + I + G + (X - M)
bench.append(ch("C=%d, I=%d, G=%d, X=%d, M=%d, дефлятор=%d. "
                "Найди номинальный Y = C+I+G+(X-M), затем "
                "реальный ВВП = Y/дефлятор*100. В ответе дай реальный."
                % (C, I, G, X, M, df), Y / df * 100.0, "chain_real_gdp"))

E, U, WAP = 683, 127, 941
LF = E + U
bench.append(ch("Занятые E=%d, безработные U=%d, население труд. "
                "возраста WAP=%d. Найди LF = E+U, затем уровень "
                "участия = LF/WAP*100. В ответе дай уровень участия."
                % (E, U, WAP), LF / WAP * 100.0, "chain_lfpr"))

S, I, T, G, M = 317, 284, 196, 253, 147
NX = (S - I) + (T - G)
bench.append(ch("S=%d, I=%d, T=%d, G=%d, импорт M=%d. Найди "
                "NX = (S-I)+(T-G), затем экспорт X = NX+M. "
                "В ответе дай X." % (S, I, T, G, M), NX + M, "chain_exports"))

M2, MB, MB2 = 1873, 311, 427
m = M2 / MB
bench.append(ch("M2=%d, MB=%d. Найди мультипликатор m = M2/MB. "
                "Затем при новой базе MB2=%d найди M2_нов = m*MB2. "
                "В ответе дай M2_нов." % (M2, MB, MB2), m * MB2, "chain_money"))

p0, p1 = 137, 151
pi = (p1 - p0) / p0 * 100.0
bench.append(ch("ИПЦ был %d, стал %d. Найди инфляцию pi = (p1-p0)/p0*100. "
                "Затем при том же темпе найди следующий ИПЦ = p1*(1+pi/100). "
                "В ответе дай следующий ИПЦ." % (p0, p1),
                p1 * (1 + pi / 100.0), "chain_cpi"))

for k in MS:
    if k.startswith("formula_"):
        t = mo.generate_task(kind=k, seed=70003)
        bench.append({"category": "finance", "type": "formula",
                      "tier": "F", "kind": k,
                      "instruction": t["question"], "expected": None})

seen = set()
for ins in sorted({r["instruction"] for r in by_spec.get("_unknown", [])}):
    pass
for k in sorted(hold):
    for ins in sorted({r["instruction"] for r in by_spec[k]}):
        if ins in seen:
            continue
        seen.add(ins)
        bench.append({"category": "coding", "type": "code",
                      "tier": "K", "kind": k,
                      "instruction": ins, "expected": None})

dup = sum(1 for x in bench if x["instruction"] in all_ins)
write(ED / "frozen_bench_v2.jsonl", bench)

tiers = {}
for x in bench:
    tiers[x["tier"]] = tiers.get(x["tier"], 0) + 1
print("tiers:", tiers)
print("total:", len(bench))
print("collisions with train/val:", dup, "(target 0)")

rep = {"train": len(train), "val": len(val),
       "coding_specs_held_out": sorted(hold),
       "v1_leaked_specs": sorted(leak),
       "tiers": tiers, "bench_total": len(bench),
       "collisions": dup}
(TD / "split_report.json").write_text(
    json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
print()
print("D29 DONE")
