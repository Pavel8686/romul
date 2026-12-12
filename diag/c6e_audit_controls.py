try:
    import _tee
except Exception:
    pass
import sys
import json
import re
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle, SPECS
mo = MacroOracle()
SFT = ROOT / "data" / "sft"
print("=" * 70)
print("C6e AUDIT WITH SELF-CONTROLS (cyrillic class fixed)")
print("=" * 70)
CYR = "".join(chr(c) for c in range(0x410, 0x450))
CYR = CYR + chr(0x401) + chr(0x451)
FIRST = "A-Za-z_" + CYR
CONT = FIRST + "0-9"
PARAM = re.compile("([" + FIRST + "][" + CONT + "]*)"
                   + r"\s*=\s*(-?\d+(?:\.\d+)?)")
ALIAS = {}
ALIAS["ВВП"] = "nom"
ALIAS["дефлятор"] = "df"
ALIAS["реальный"] = "real"
ALIAS["прошлый"] = "p0"
ALIAS["текущий"] = "p1"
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
    spec = SPECS.get(kind)
    if spec is None or "ans" not in spec:
        return None, "no_numeric_spec"
    p = parse_params(prompt)
    try:
        return float(spec["ans"](p)), None
    except Exception as e:
        return None, "param_fail:%s" % type(e).__name__


def bad_mult(s):
    for a, b, c in MULT.findall(s or ""):
        fa, fb, fc = float(a), float(b), float(c)
        e = fa * fb
        if abs(e - fc) > max(1e-4, 1e-4 * abs(fc)):
            return "%s*%s=%s (верно %g)" % (a, b, c, e)
    return None


def close(a, b):
    return abs(a - b) <= max(1e-4, 1e-4 * abs(b))


def is_bare(s):
    return bool(re.fullmatch(r"\s*ОТВЕТ\s*:\s*-?[\d.]+\s*", s or "", re.I))


print("")
print("=== CONTROL 0: parsed keys for previously failing kinds ===")
for k in ["real_gdp", "gdp_deflator", "inflation"]:
    t = mo.generate_task(kind=k, seed=31000)
    keys = list(parse_params(t["question"]).keys())
    print("  %-14s keys=%s" % (k, keys))
print("=== CONTROL 1: all numeric kinds reconstruct ===")
kinds = [k for k in SPECS if "ans" in SPECS[k]]
bad = 0
for i, k in enumerate(kinds):
    t = mo.generate_task(kind=k, seed=31000 + i)
    exp, err = reconstruct(k, t["question"])
    ok = err is None and close(exp, t["answer"])
    if not ok:
        bad += 1
        print("  FAIL %-20s err=%s exp=%s true=%.6f"
              % (k, err, exp, t["answer"]))
print("kinds=%d  failures=%d  (target 0)" % (len(kinds), bad))
print("")
print("=== CONTROL 2: decimal CoT must NOT be flagged ===")
dec = ("LF / WAP = 41 / 74 = 0.5540540540540541\n"
       "0.5540540540540541 * 100 = 55.40540540540541\n"
       "ОТВЕТ: 55.4054")
d2 = bad_mult(dec)
print("  decimal flagged:", d2, "(target None)")
print("=== CONTROL 3: real poison MUST be flagged ===")
poi = "P * Y = 119 * 293 = 34847\nОТВЕТ: 2.6593"
d3 = bad_mult(poi)
print("  poison flagged:", d3)
c1 = bad == 0
c2 = d2 is None
c3 = d3 is not None
print("")
print("SELF-CONTROLS:", "PASS" if (c1 and c2 and c3) else "FAIL")
if not (c1 and c2 and c3):
    print("ABORT: auditor is not trustworthy, no files written")
    raise SystemExit(2)


def audit(r):
    kind = r.get("kind") or r.get("spec")
    compl = str(r.get("completion", ""))
    if kind and str(kind).startswith("formula_"):
        return None, "formula_code", False
    exp, err = reconstruct(kind, r.get("prompt", ""))
    if err:
        return exp, err, False
    got = mo.extract_number(compl)
    if got is None:
        return exp, "no_number", False
    if not close(got, float(exp)):
        return exp, "FINAL exp=%.6f got=%.6f" % (exp, got), False
    bm = bad_mult(compl)
    if bm:
        return exp, "STEP " + bm, False
    return exp, "ok", not is_bare(compl)


for split in ["train", "eval"]:
    src = SFT / (split + ".jsonl")
    if not src.exists():
        print(split, "MISSING")
        continue
    rows = []
    for ln in src.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            rows.append(json.loads(ln))
    fin = [r for r in rows if r.get("category") == "finance"]
    cod = [r for r in rows if r.get("category") == "coding"]
    print("")
    print("=== %s: fin=%d cod=%d ===" % (split, len(fin), len(cod)))
    keep = []
    reasons = Counter()
    drops = []
    cot = 0
    bare = 0
    for r in fin:
        exp, why, has_cot = audit(r)
        reasons[why.split(" ")[0]] += 1
        if why.startswith("ok") or why == "formula_code":
            r2 = dict(r)
            r2["expected"] = exp
            r2["cot"] = has_cot
            keep.append(r2)
            if has_cot:
                cot += 1
            else:
                bare += 1
        else:
            drops.append((r, exp, why))
    print("reasons:", dict(reasons))
    print("kept=%d  CoT=%d  bare=%d" % (len(keep), cot, bare))
    print("kept by kind:", dict(Counter(r.get("kind") for r in keep)))
    for r, e, w in drops[:10]:
        print("  DROP %-18s %s" % (str(r.get("kind"))[:18], w[:95]))
    rate = len(keep) / max(len(fin), 1)
    print("keep-rate: %.1f%%" % (100 * rate))
    if rate < 0.6:
        print("ABORT %s: keep-rate < 60%%, no file written" % split)
        continue
    out = keep + [dict(r, verified_code=True) for r in cod]
    dst = SFT / (split + "_v4.jsonl")
    with dst.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("WROTE %s rows=%d (fin=%d cod=%d)"
          % (dst.name, len(out), len(keep), len(cod)))
print("")
print("C6e DONE")
