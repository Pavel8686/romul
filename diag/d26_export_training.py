import sys
import json
import time
import random
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.replay_buffer import ReplayBuffer
from scripts.macro_oracle import MacroOracle, SPECS
from scripts.strong_test_generator import StrongTestGenerator
from scripts.sandbox_docker import run_in_docker

mo = MacroOracle()
stg = StrongTestGenerator()
items = ReplayBuffer().items

print("=" * 70)
print("D26 EXPORT TRAINING TRACES (strict re-verification)")
print("=" * 70)
print("total traces:", len(items))
print("by category:", dict(Counter(x.get("category") for x in items)))

probe = run_in_docker(
    "def _p():\n    return 1\n",
    "def test_p():\n    assert _p() == 1\n",
    timeout=60,
)
if not probe["ok"]:
    print("ERROR: Docker sandbox not working. Start Docker Desktop.")
    print(probe.get("error") or probe.get("stdout"))
    raise SystemExit(2)
print("Docker sandbox: OK")

drop = Counter()
fin_ok = []
code_bucket = []

for x in items:
    if x.get("verified") is not True:
        drop["not_verified"] += 1
        continue
    cat = x.get("category")
    kind = str(x.get("kind") or "")
    ans = str(x.get("answer") or "").strip()
    code = str(x.get("code") or "").strip()
    if cat == "finance" and not kind.startswith("formula_"):
        if mo.MARKER in ans:
            drop["fin_legacy_payload"] += 1
            continue
        exp = x.get("expected")
        if exp is None:
            drop["fin_no_expected"] += 1
            continue
        if not ans:
            drop["fin_empty"] += 1
            continue
        v = mo.verify({"answer": float(exp)}, ans)
        if not v["pass"]:
            drop["fin_arithmetic_fail"] += 1
            continue
        fin_ok.append(x)
    else:
        src = code or ans
        src = src.replace("```python", "").replace("```", "").strip()
        if "def " not in src and "class " not in src:
            drop["code_no_def"] += 1
            continue
        task = str(x.get("task") or "").strip()
        if cat == "finance" and kind.startswith("formula_"):
            tests = SPECS.get(kind, {}).get("test_code", "")
        else:
            tests = stg.generate(src, task)
        if not tests:
            drop["code_no_oracle"] += 1
            continue
        code_bucket.append((x, src, tests))

print()
print("finance passed strict arithmetic:", len(fin_ok))
print("code traces to re-verify:", len(code_bucket))
print("dropped so far:", dict(drop))

print()
print("=== Docker re-verification ===")
t0 = time.time()
code_ok = []
for i, (x, src, tests) in enumerate(code_bucket, 1):
    r = run_in_docker(src, tests, timeout=60)
    if r["ok"]:
        code_ok.append((x, src))
    else:
        drop["code_pytest_fail"] += 1
    if i % 25 == 0:
        print("  %d/%d (%.0fs)" % (i, len(code_bucket), time.time() - t0))
print("code passed Docker:", len(code_ok), "of", len(code_bucket))

fin_list = []
fin_by_kind = {}
seen_tasks = set()
for x in fin_ok:
    key = str(x.get("task") or "").strip()
    if key in seen_tasks:
        continue
    k = str(x.get("kind") or "?")
    if fin_by_kind.get(k, 0) >= 20:
        continue
    seen_tasks.add(key)
    fin_by_kind[k] = fin_by_kind.get(k, 0) + 1
    fin_list.append(x)

code_list = []
code_seen = set()
per_task = Counter()
for x, src in code_ok:
    key = str(x.get("task") or "").strip()
    sig = (key, " ".join(src.split()))
    if sig in code_seen or per_task[key] >= 3:
        continue
    code_seen.add(sig)
    per_task[key] += 1
    code_list.append((x, src))

print()
print("unique finance examples:", len(fin_list))
print("unique coding examples:", len(code_list))

records = []
for x in fin_list:
    records.append({
        "instruction": str(x.get("task") or "").strip(),
        "input": "",
        "output": str(x.get("answer") or "").strip(),
        "category": "finance",
        "kind": x.get("kind"),
    })
for x, src in code_list:
    records.append({
        "instruction": str(x.get("task") or "").strip(),
        "input": "",
        "output": src,
        "category": "coding",
        "kind": x.get("kind"),
    })

rng = random.Random(42)
groups = {}
for rec in records:
    gk = (rec["category"], str(rec.get("kind") or rec["instruction"][:40]))
    groups.setdefault(gk, []).append(rec)
train = []
val = []
for gk, recs in groups.items():
    rng.shuffle(recs)
    n_val = max(1, int(len(recs) * 0.15)) if len(recs) >= 3 else 0
    val.extend(recs[:n_val])
    train.extend(recs[n_val:])

out_dir = ROOT / "data" / "training"
out_dir.mkdir(parents=True, exist_ok=True)

def write_jsonl(path, recs):
    with path.open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

write_jsonl(out_dir / "traces_clean.jsonl", records)
write_jsonl(out_dir / "train.jsonl", train)
write_jsonl(out_dir / "val.jsonl", val)

report = {
    "total_raw": len(items),
    "dropped": dict(drop),
    "finance_unique": len(fin_list),
    "finance_by_kind": fin_by_kind,
    "coding_unique": len(code_list),
    "train": len(train),
    "val": len(val),
    "elapsed_seconds": round(time.time() - t0, 1),
}
(out_dir / "export_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

print()
print("=== EXPORT DONE ===")
print("train:", len(train), "| val:", len(val))
print("files:", out_dir)
print("report:", json.dumps(report, ensure_ascii=False))
