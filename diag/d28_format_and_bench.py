import sys
import json
import re
import random
from pathlib import Path
from collections import defaultdict

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.strong_test_generator import SPECS, StrongTestGenerator
from scripts.macro_oracle import MacroOracle

TD = ROOT / "data" / "training"
ED = ROOT / "data" / "eval"
ED.mkdir(parents=True, exist_ok=True)

recs = []
with (TD / "traces_clean.jsonl").open(encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            recs.append(json.loads(line))

CALC = re.compile(r"\d\s*[+\-*/]\s*\d")

def has_cot(out):
    return bool(CALC.search(str(out)))

fin = [r for r in recs if r.get("category") == "finance"]
cod = [r for r in recs if r.get("category") == "coding"]

print("=" * 70)
print("D28 FORMAT COMPOSITION + FROZEN BENCHMARK")
print("=" * 70)
print("finance:", len(fin), "| coding:", len(cod))

print()
print("=== FINANCE: step-by-step vs bare answer, by kind ===")
bk = defaultdict(lambda: {"cot": 0, "bare": 0})
for r in fin:
    k = str(r.get("kind"))
    key = "cot" if has_cot(r.get("output", "")) else "bare"
    bk[k][key] += 1
print("  %-22s %5s %5s" % ("kind", "CoT", "bare"))
for k in sorted(bk):
    print("  %-22s %5d %5d" % (k, bk[k]["cot"], bk[k]["bare"]))

fin_cot = [r for r in fin if has_cot(r.get("output", ""))]
fin_bare = [r for r in fin if not has_cot(r.get("output", ""))]
print("  TOTAL CoT:", len(fin_cot), "| bare:", len(fin_bare))

print()
print("=== REBUILD: CoT-only finance + all coding ===")
rng = random.Random(42)
stg = StrongTestGenerator()

def route(desc):
    t = str(desc).lower()
    for k, spec in SPECS.items():
        if re.search(spec["alias"], t):
            return k
    return None

cod_tasks = sorted({r["instruction"] for r in cod})
rng.shuffle(cod_tasks)
n_vt = max(1, int(len(cod_tasks) * 0.15))
val_tasks = set(cod_tasks[:n_vt])

train = []
val = []
for r in cod:
    if r["instruction"] in val_tasks:
        val.append(r)
    else:
        train.append(r)

groups = {}
for r in fin_cot:
    groups.setdefault(str(r.get("kind")), []).append(r)
for k, g in groups.items():
    rng.shuffle(g)
    n = max(1, int(len(g) * 0.15)) if len(g) >= 4 else 0
    val.extend(g[:n])
    train.extend(g[n:])

tr_ins = {r["instruction"] for r in train}
va_ins = {r["instruction"] for r in val}
print("coding tasks held out:", n_vt)
print("overlap:", len(tr_ins & va_ins), "(target 0)")
print("train:", len(train), "| val:", len(val))

def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

write_jsonl(TD / "train_cot.jsonl", train)
write_jsonl(TD / "val_cot.jsonl", val)
write_jsonl(TD / "finance_bare_backup.jsonl", fin_bare)

print()
print("=== FROZEN BENCHMARK (fresh seeds, never in train) ===")
mo = MacroOracle()
bench = []
all_ins = tr_ins | va_ins
seeds = [70001, 70002]
numeric = [k for k in mo.kinds() if not k.startswith("formula_")]
formulas = [k for k in mo.kinds() if k.startswith("formula_")]

dup = 0
for k in numeric:
    for s in seeds:
        t = mo.generate_task(kind=k, seed=s)
        q = t["question"]
        if q in all_ins:
            dup += 1
            continue
        bench.append({
            "category": "finance",
            "type": "numeric",
            "kind": k,
            "instruction": q,
            "expected": t["answer"],
            "seed": s,
        })
for k in formulas:
    t = mo.generate_task(kind=k, seed=70003)
    bench.append({
        "category": "finance",
        "type": "formula",
        "kind": k,
        "instruction": t["question"],
        "expected": None,
        "seed": 70003,
    })
for ins in sorted(val_tasks):
    bench.append({
        "category": "coding",
        "type": "code",
        "kind": route(ins),
        "instruction": ins,
        "expected": None,
        "seed": None,
    })

write_jsonl(ED / "frozen_bench_v1.jsonl", bench)
print("finance numeric:", sum(1 for b in bench if b["type"] == "numeric"))
print("finance formula:", sum(1 for b in bench if b["type"] == "formula"))
print("coding held-out:", sum(1 for b in bench if b["type"] == "code"))
print("collisions with train/val:", dup, "(target 0)")
print("total benchmark:", len(bench))
print("file:", ED / "frozen_bench_v1.jsonl")

report = {
    "finance_cot": len(fin_cot),
    "finance_bare": len(fin_bare),
    "by_kind": dict(bk),
    "coding_tasks": len(cod_tasks),
    "coding_held_out": n_vt,
    "train_cot": len(train),
    "val_cot": len(val),
    "benchmark_size": len(bench),
    "benchmark_collisions": dup,
}
(TD / "format_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print()
print("D28 DONE")
