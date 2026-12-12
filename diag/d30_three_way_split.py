import sys
import json
import re
import random
from pathlib import Path

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.strong_test_generator import SPECS as CS
from scripts.macro_oracle import MacroOracle, SPECS as MS

TD = ROOT / "data" / "training"
ED = ROOT / "data" / "eval"

def load(p):
    out = []
    if p.exists():
        with p.open(encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out

recs = load(TD / "traces_clean.jsonl")
bench = load(ED / "frozen_bench_v2.jsonl")
print("=" * 70)
print("D30 THREE-WAY SPLIT: TRAIN / VAL / BENCH")
print("=" * 70)
print("records:", len(recs), "| bench v2:", len(bench))

def route(desc):
    t = str(desc).lower()
    for k, sp in CS.items():
        if re.search(sp["alias"], t):
            return k
    return None

fq = {}
for k, sp in MS.items():
    if k.startswith("formula_"):
        fq[str(sp.get("question", "")).strip()] = k
fixed = 0
for r in recs:
    ins = str(r.get("instruction", "")).strip()
    if ins in fq:
        r["category"] = "finance_formula"
        r["kind"] = fq[ins]
        fixed += 1
print("formula traces relabeled:", fixed)

CALC = re.compile(r"\d\s*[+\-*/]\s*\d")
cod = [r for r in recs if r.get("category") == "coding"]
fin = [r for r in recs if r.get("category") == "finance"
       and CALC.search(str(r.get("output", "")))]
frm = [r for r in recs if r.get("category") == "finance_formula"]
print("coding:", len(cod), "| finance CoT:", len(fin), "| formula:", len(frm))

by_spec = {}
noroute = 0
for r in cod:
    k = route(r.get("instruction", ""))
    if k is None:
        noroute += 1
        continue
    by_spec.setdefault(k, []).append(r)
print("coding specs:", len(by_spec), "| still unrouted:", noroute)

bench_specs = set()
bench_f_kinds = set()
for b in bench:
    if b.get("tier") == "K":
        k = route(b.get("instruction", ""))
        if k:
            bench_specs.add(k)
    if b.get("tier") == "F":
        bench_f_kinds.add(b.get("kind"))
print("bench coding specs:", sorted(bench_specs))
print("bench formula kinds:", sorted(bench_f_kinds))

rng = random.Random(42)
rest = sorted(set(by_spec) - bench_specs)
rng.shuffle(rest)
val_specs = set(rest[:2])
print("val-only coding specs:", sorted(val_specs))

train = []
val = []
for k, g in by_spec.items():
    if k in bench_specs:
        continue
    if k in val_specs:
        val.extend(g)
    else:
        train.extend(g)

fg = {}
for r in fin:
    fg.setdefault(str(r.get("kind")), []).append(r)
for k, g in fg.items():
    rng.shuffle(g)
    n = max(1, int(len(g) * 0.15)) if len(g) >= 4 else 0
    val.extend(g[:n])
    train.extend(g[n:])

frm_keep = [r for r in frm if r.get("kind") not in bench_f_kinds]
print("formula traces kept in train:", len(frm_keep),
      "| excluded (in bench F):", len(frm) - len(frm_keep))
train.extend(frm_keep)

all_ins = {r["instruction"] for r in train + val}
mo = MacroOracle()
bumped = 0
unfixable = []
for b in bench:
    if b.get("category") != "finance":
        continue
    if b["instruction"] not in all_ins:
        continue
    k = str(b.get("kind") or "")
    if b.get("type") != "numeric" or k.startswith("chain"):
        unfixable.append(k)
        continue
    s = int(b.get("seed") or 70001)
    done = False
    for bump in (1000, 2000, 3000, 4000, 5000):
        t = mo.generate_task(kind=k, seed=s + bump)
        if t["question"] not in all_ins:
            b["instruction"] = t["question"]
            b["expected"] = round(float(t["answer"]), 6)
            b["seed"] = s + bump
            bumped += 1
            done = True
            break
    if not done:
        unfixable.append(k)
print("finance bench seeds bumped:", bumped)
print("unfixable collisions:", unfixable)

bench = [b for b in bench if b.get("tier") != "K"]
seen = set()
for k in sorted(bench_specs):
    for r in by_spec.get(k, []):
        ins = r["instruction"]
        if ins in seen:
            continue
        seen.add(ins)
        bench.append({"category": "coding", "type": "code", "tier": "K",
                      "kind": k, "instruction": ins, "expected": None})

ti = {r["instruction"] for r in train}
vi = {r["instruction"] for r in val}
bi = {b["instruction"] for b in bench}
print()
print("=== DISJOINTNESS (all targets 0) ===")
print("instruction train&val:  ", len(ti & vi))
print("instruction train&bench:", len(ti & bi))
print("instruction val&bench:  ", len(vi & bi))
ts = {route(r["instruction"]) for r in train if r["category"] == "coding"}
vs = {route(r["instruction"]) for r in val if r["category"] == "coding"}
bs = {route(b["instruction"]) for b in bench if b["category"] == "coding"}
print("spec train&val:         ", len(ts & vs))
print("spec train&bench:       ", len(ts & bs))
print("spec val&bench:         ", len(vs & bs))

def write(p, rows):
    with p.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

write(TD / "train_final.jsonl", train)
write(TD / "val_final.jsonl", val)
write(ED / "frozen_bench_v2.jsonl", bench)

tiers = {}
for b in bench:
    t = b.get("tier")
    tiers[t] = tiers.get(t, 0) + 1
print()
print("train:", len(train), "| val:", len(val), "| bench:", len(bench))
print("bench tiers:", tiers)
print("train by category:",
      dict(__import__("collections").Counter(r["category"] for r in train)))

rep = {"train": len(train), "val": len(val), "bench": len(bench),
       "bench_specs": sorted(bench_specs), "val_specs": sorted(val_specs),
       "formula_relabeled": fixed, "seeds_bumped": bumped,
       "unfixable": unfixable, "tiers": tiers,
       "leak_train_val": len(ti & vi),
       "leak_train_bench": len(ti & bi),
       "leak_val_bench": len(vi & bi)}
(TD / "split_final_report.json").write_text(
    json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
print()
print("D30 DONE")
