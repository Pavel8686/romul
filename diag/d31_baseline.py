import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import requests

from scripts.macro_oracle import MacroOracle, SPECS as MS
from scripts.strong_test_generator import StrongTestGenerator
from scripts.sandbox_docker import run_in_docker

ED = ROOT / "data" / "eval"
URL = "http://localhost:11434/api/generate"

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="")
ap.add_argument("--tiers", default="A,B,C,F,K")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--tokens", type=int, default=700)
ap.add_argument("--resume", action="store_true")
ap.add_argument("--tag", default="")
A = ap.parse_args()

bench = []
p = ED / "frozen_bench_v2.jsonl"
with p.open(encoding="utf-8-sig") as f:
    for line in f:
        line = line.strip()
        if line:
            bench.append(json.loads(line))

tiers = set(x.strip() for x in A.tiers.split(",") if x.strip())
bench = [b for b in bench if b.get("tier") in tiers]
if A.limit:
    bench = bench[:A.limit]

model = A.model
if not model:
    tags = requests.get("http://localhost:11434/api/tags",
                        timeout=20).json()
    names = [m["name"] for m in tags.get("models", [])]
    print("available models:", names)
    pick = [n for n in names if "32b" in n]
    model = pick[0] if pick else names[0]
print("MODEL:", model)
print("tasks:", len(bench), "| tiers:", sorted(tiers))

tag = A.tag or re.sub(r"[^A-Za-z0-9_.-]", "_", model)
OUT = ED / ("baseline_" + tag + ".json")

done = {}
if A.resume and OUT.exists():
    old = json.loads(OUT.read_text(encoding="utf-8-sig"))
    for r in old.get("items", []):
        done[r["instruction"]] = r
    print("resume: already done", len(done))

COT = ("Ты — макроэкономист. Реши задачу аккуратно, по шагам. ")
COT2 = ("Сначала выпиши промежуточные вычисления: каждую сумму, "
        "разность и деление считай отдельной строкой, не в уме. "
        "Перепроверь каждое сложение, вычитание и умножение: "
        "пересчитай действие ещё раз, прежде чем записать результат. "
        "Затем на ПОСЛЕДНЕЙ строке напиши строго: ОТВЕТ: <число>. "
        "Число без единиц измерения и без пробелов внутри. "
        "Если нужно округление - до 4 знаков после запятой.")
CODE = (" Ответ — только код Python, без markdown, "
        "без пояснений, без примеров использования.")

def ask(prompt):
    for k in range(3):
        try:
            r = requests.post(URL, timeout=900, json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.0,
                            "num_predict": A.tokens},
            })
            if r.status_code >= 500:
                time.sleep(5 * (k + 1))
                continue
            r.raise_for_status()
            return r.json().get("response", "").strip()
        except Exception:
            time.sleep(5 * (k + 1))
    return ""

def clean_code(s):
    s = str(s).strip()
    if "```" in s:
        for part in s.split("```"):
            q = part.strip()
            if q.startswith("python"):
                q = q[6:].strip()
            if "def " in q or "class " in q:
                return q
    return s

mo = MacroOracle()
stg = StrongTestGenerator()
items = list(done.values())
t_start = time.time()

for i, b in enumerate(bench, 1):
    ins = b["instruction"]
    if ins in done:
        continue
    tier = b.get("tier")
    kind = b.get("kind")
    t0 = time.time()
    rec = {"tier": tier, "kind": kind, "instruction": ins,
           "category": b.get("category"), "pass": False,
           "expected": b.get("expected"), "got": None,
           "note": "", "raw": ""}
    try:
        if b.get("type") == "numeric":
            raw = ask(COT + ins + " " + COT2)
            v = mo.verify({"answer": b["expected"]}, raw)
            rec["pass"] = bool(v.get("pass"))
            rec["got"] = v.get("got")
            rec["note"] = str(v.get("reason", ""))[:120]
            rec["raw"] = raw[-400:]
        elif b.get("type") == "formula":
            q = MS.get(kind, {}).get("question", ins)
            tc = MS.get(kind, {}).get("test_code", "")
            raw = clean_code(ask("Ты — экономист-программист. "
                                 + q + CODE))
            rec["raw"] = raw[:400]
            if "def " not in raw:
                rec["note"] = "no code"
            elif not tc:
                rec["note"] = "no oracle tests"
            else:
                r = run_in_docker(raw, tc, timeout=90)
                rec["pass"] = bool(r.get("ok"))
                rec["note"] = "" if r.get("ok") else \
                    str(r.get("stdout", ""))[-160:]
        else:
            raw = clean_code(ask(ins + CODE))
            rec["raw"] = raw[:400]
            tests = stg.generate(raw, ins)
            if "def " not in raw and "class " not in raw:
                rec["note"] = "no code"
            elif not tests:
                rec["note"] = "NO SPEC (fail-closed)"
            else:
                r = run_in_docker(raw, tests, timeout=90)
                rec["pass"] = bool(r.get("ok"))
                rec["note"] = "" if r.get("ok") else \
                    str(r.get("stdout", ""))[-160:]
    except Exception as e:
        rec["note"] = "ERR %s: %s" % (type(e).__name__, str(e)[:80])
    rec["elapsed"] = round(time.time() - t0, 1)
    items.append(rec)
    done[ins] = rec
    mark = "PASS" if rec["pass"] else "FAIL"
    print("[%d/%d] %s %-22s %s (%.0fs)"
          % (i, len(bench), tier, str(kind)[:22], mark,
             rec["elapsed"]), flush=True)
    OUT.write_text(json.dumps(
        {"model": model, "items": items},
        ensure_ascii=False, indent=2), encoding="utf-8")

print()
print("=== SUMMARY by tier ===")
tiers_all = sorted({r["tier"] for r in items})
tot_ok = 0
for t in tiers_all:
    g = [r for r in items if r["tier"] == t]
    ok = sum(1 for r in g if r["pass"])
    tot_ok += ok
    print("  %s: %d/%d" % (t, ok, len(g)))
print("  TOTAL: %d/%d" % (tot_ok, len(items)))
print("elapsed: %.1f min" % ((time.time() - t_start) / 60.0))
print("saved:", OUT)
print()
print("=== failures (first 8) ===")
bad = [r for r in items if not r["pass"]]
for r in bad[:8]:
    print("  %s %-20s %s" % (r["tier"], str(r["kind"])[:20],
                             r["note"][:90]))
print()
print("D31 DONE")
