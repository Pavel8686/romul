try:
    import _tee
except Exception:
    pass
import sys
import re
import json
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.replay_buffer import ReplayBuffer
from scripts.macro_oracle import MacroOracle, SPECS as MSPECS
from scripts.strong_test_generator import SPECS, TASKS, StrongTestGenerator
from scripts.sandbox_docker import run_in_docker
from transformers import AutoTokenizer
mo = MacroOracle()
stg = StrongTestGenerator()
SFT = ROOT / "data" / "sft"
SFT.mkdir(parents=True, exist_ok=True)
QWEN = str(ROOT / "models" / "Qwen2.5-Coder-7B-Instruct")
print("=" * 70)
print("REBUILD DATASET v6 (with self-controls)")
print("=" * 70)
CYR = "".join(chr(c) for c in range(0x410, 0x450))
CYR = CYR + chr(0x401) + chr(0x451)
FIRST = "A-Za-z_" + CYR
CONT = FIRST + "0-9"
PARAM = re.compile("([" + FIRST + "][" + CONT + "]*)"
                   + r"\s*=\s*(-?\d+(?:\.\d+)?)")
ALIAS = {"ВВП": "nom", "дефлятор": "df", "реальный": "real",
         "прошлый": "p0", "текущий": "p1"}
NUM = r"\d+(?:\.\d+)?"
MULT = re.compile(r"(?<![\d.])(" + NUM + r")\s*\*\s*("
                  + NUM + r")\s*=\s*(" + NUM + r")(?![\d.])")


def parse_params(text):
    out = {}
    for m in PARAM.finditer(text or ""):
        k = m.group(1)
        if k not in out:
            out[k] = float(m.group(2))
    for k in list(out.keys()):
        if k in ALIAS:
            out.setdefault(ALIAS[k], out[k])
    return out


def reconstruct(kind, prompt):
    sp = MSPECS.get(kind)
    if sp is None or "ans" not in sp:
        return None, "no_numeric_spec"
    try:
        return float(sp["ans"](parse_params(prompt))), None
    except Exception as e:
        return None, "param_fail:" + type(e).__name__


def bad_mult(s):
    for a, b, c in MULT.findall(s or ""):
        fa, fb, fc = float(a), float(b), float(c)
        e = fa * fb
        if abs(e - fc) > max(1e-4, 1e-4 * abs(fc)):
            return "%s*%s=%s (true %g)" % (a, b, c, e)
    return None


def close(a, b):
    return abs(a - b) <= max(1e-4, 1e-4 * abs(b))


def is_bare(s):
    return bool(re.fullmatch(r"\s*ОТВЕТ\s*:\s*-?[\d.]+\s*", s or "", re.I))


print("")
print("=== SELF-CONTROLS ===")
kinds = [k for k in MSPECS if "ans" in MSPECS[k]]
bad = 0
for i, k in enumerate(kinds):
    t = mo.generate_task(kind=k, seed=41000 + i)
    e, err = reconstruct(k, t["question"])
    if err or not close(e, t["answer"]):
        bad += 1
        print("  FAIL", k, err)
print("  kinds=%d failures=%d (target 0)" % (len(kinds), bad))
dec = "0.5540540540540541 * 100 = 55.40540540540541"
poi = "P * Y = 119 * 293 = 34847"
c2 = bad_mult(dec) is None
c3 = bad_mult(poi) is not None
print("  decimal not flagged:", c2)
print("  poison flagged:", c3)
if bad or not c2 or not c3:
    print("ABORT: auditor untrustworthy")
    raise SystemExit(2)
print("  SELF-CONTROLS: PASS")

rb = ReplayBuffer()
seen = set()
uniq = []
for x in rb.items:
    if x.get("verified") is not True:
        continue
    t = str(x.get("task", "")).strip()
    a = str(x.get("answer", "")).strip()
    if not t or not a or (t, a) in seen:
        continue
    seen.add((t, a))
    uniq.append(x)
print("")
print("unique verified:", len(uniq))
rev = {}
for k, v in TASKS.items():
    rev[v.strip()] = k


def spec_of(task):
    t = str(task).strip()
    if t in rev:
        return rev[t]
    low = t.lower()
    for k, sp in SPECS.items():
        try:
            if re.search(sp["alias"], low):
                return k
        except Exception:
            pass
    return "freeform"


HOLD_C = ["binary_search", "chunk_list", "is_balanced",
          "longest_common_prefix", "merge_sort", "quicksort",
          "second_largest", "sieve_of_eratosthenes"]
HOLD_F = ["quantity_velocity", "gdp_deflator", "lfpr"]
OVER = ["formula_gdp_deflator", "formula_quantity_velocity"]
rows = []
stats = Counter()
for x in uniq:
    cat = x.get("category")
    task = str(x.get("task", "")).strip()
    comp = str(x.get("answer", "")).strip()
    kind = x.get("kind")
    spec = spec_of(task) if cat == "coding" else str(kind)
    if cat == "coding":
        tests = stg.generate(comp, task)
        if not tests:
            stats["code_no_spec"] += 1
            continue
        d = run_in_docker(comp, tests, timeout=90)
        if not d.get("ok"):
            stats["code_fail"] += 1
            continue
        stats["code_pass"] += 1
        exp = None
        cot = False
    elif str(kind).startswith("formula_"):
        tc = MSPECS.get(kind, {}).get("test_code", "")
        if not tc:
            stats["formula_no_tests"] += 1
            continue
        d = run_in_docker(comp, tc, timeout=60)
        if not d.get("ok"):
            stats["formula_fail"] += 1
            continue
        stats["formula_pass"] += 1
        exp = None
        cot = False
    else:
        exp, err = reconstruct(kind, task)
        if err:
            stats[err.split(":")[0]] += 1
            continue
        got = mo.extract_number(comp)
        if got is None:
            stats["no_number"] += 1
            continue
        if not close(got, float(exp)):
            stats["final_mismatch"] += 1
            continue
        if bad_mult(comp):
            stats["wrong_step"] += 1
            continue
        stats["fin_pass"] += 1
        cot = not is_bare(comp)
    split = "eval" if (spec in HOLD_C or str(kind) in HOLD_F) else "train"
    rows.append({"prompt": task, "completion": comp, "category": cat,
                 "kind": kind, "spec": spec, "split": split,
                 "expected": exp, "cot": cot})
print("verification:", dict(stats))
bare_tr = sum(1 for r in rows if r["split"] == "train"
              and r["category"] == "finance" and not r["cot"]
              and not str(r["kind"]).startswith("formula_"))
bare_ev = sum(1 for r in rows if r["split"] == "eval"
              and r["category"] == "finance" and not r["cot"]
              and not str(r["kind"]).startswith("formula_"))
rows = [r for r in rows if not (r["category"] == "finance"
        and not r["cot"] and not str(r["kind"]).startswith("formula_"))]
print("bare dropped: train=%d eval=%d" % (bare_tr, bare_ev))
ov = [r for r in rows if r["split"] == "train" and str(r["kind"]) in OVER]
rows = [r for r in rows if not (r["split"] == "train"
        and str(r["kind"]) in OVER)]
print("concept overlap dropped:", len(ov))
tr = [r for r in rows if r["split"] == "train"]
ev = [r for r in rows if r["split"] == "eval"]
tc = set(r["spec"] for r in tr if r["category"] == "coding")
ec = set(r["spec"] for r in ev if r["category"] == "coding")
tf = set(str(r["kind"]) for r in tr if r["category"] == "finance")
ef = set(str(r["kind"]) for r in ev if r["category"] == "finance")
print("")
print("TRAIN=%d EVAL=%d" % (len(tr), len(ev)))
print("coding spec overlap:", sorted(tc & ec), "(must be empty)")
print("finance kind overlap:", sorted(tf & ef), "(must be empty)")
if (tc & ec) or (tf & ef):
    print("ABORT: leakage")
    raise SystemExit(3)
for name, sub in [("train_v6", tr), ("eval_v6", ev)]:
    p = SFT / (name + ".jsonl")
    with p.open("w", encoding="utf-8") as f:
        for r in sub:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote %s rows=%d %s" % (p.name, len(sub),
                                  dict(Counter(r["category"] for r in sub))))
print("")
print("=== QWEN TOKEN MEASUREMENT ===")
tok = AutoTokenizer.from_pretrained(QWEN, local_files_only=True,
                                    clean_up_tokenization_spaces=False)
sup = 0
tot = []
for r in tr:
    c = tok(r["completion"], add_special_tokens=False)["input_ids"]
    p = tok(r["prompt"], add_special_tokens=False)["input_ids"]
    sup += len(c) + 1
    tot.append(len(p) + len(c) + 1)
tot.sort()
print("train supervised tokens (actual):", sup)
print("total len p50=%d p90=%d max=%d" %
      (tot[len(tot) // 2], tot[int(len(tot) * .9)], tot[-1]))
for name, pc in [("r2 attn", 1261568), ("r4 attn", 2523136),
                 ("r8 attn", 5046272)]:
    print("   %-9s %.1f params/token" % (name, pc / max(sup, 1)))
print("")
print("REBUILD v6 DONE")
