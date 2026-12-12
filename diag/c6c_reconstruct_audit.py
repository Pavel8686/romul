try:
    import _tee
except Exception:
    pass
import json
import re
import sys
from collections import Counter
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle, SPECS
from scripts.strong_test_generator import StrongTestGenerator
from scripts.sandbox_docker import run_in_docker
mo = MacroOracle()
stg = StrongTestGenerator()
SFT = ROOT / "data" / "sft"
VERIFY_CODING = True
NUM = r"(-?\d+(?:\.\d+)?)"
print("=" * 70)
print("C6c RECONSTRUCT EXPECTED + AUDIT + COT SPLIT")
print("=" * 70)


def parse_params(text):
    out = {}
    pat = r"([A-Za-z\u0400-\u04FF_][A-Za-z0-9_]*)\s*=\s*" + NUM
    for m in re.finditer(pat, text or ""):
        k = m.group(1)
        if k not in out:
            out[k] = float(m.group(2))
    return out


def close(a, b):
    return abs(a - b) <= max(1e-4, 1e-4 * abs(b))


def is_bare(s):
    return bool(re.fullmatch(r"\s*\u041e\u0422\u0412\u0415\u0422\s*:\s*-?[\d.]+\s*",
                             s or "", re.I))


def bad_mult(s):
    for a, b, c in re.findall(r"(\d+)\s*\*\s*(\d+)\s*=\s*(\d+)", s or ""):
        if int(a) * int(b) != int(c):
            return "%s*%s=%s" % (a, b, c)
    return None


def audit_fin(r):
    kind = r.get("kind") or r.get("spec")
    spec = SPECS.get(kind)
    if spec is None or "ans" not in spec:
        return None, "no_spec:%s" % kind
    p = parse_params(r.get("prompt", ""))
    try:
        exp = float(spec["ans"](p))
    except Exception as e:
        return None, "param_fail:%s" % type(e).__name__
    got = mo.extract_number(r.get("completion", ""))
    if got is None:
        return exp, "no_number"
    if not close(got, exp):
        return exp, "final_mismatch exp=%.6f got=%.6f" % (exp, got)
    bm = bad_mult(r.get("completion", ""))
    if bm:
        return exp, "wrong_step " + bm
    return exp, "ok"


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
    print("=== %s: total=%d finance=%d coding=%d ===" %
          (split, len(rows), len(fin), len(cod)))
    keep = []
    reasons = Counter()
    cot_n = 0
    bare_n = 0
    drops = []
    for r in fin:
        exp, why = audit_fin(r)
        if why != "ok":
            reasons[why.split(" ")[0]] += 1
            drops.append((r, exp, why))
            continue
        bare = is_bare(r.get("completion", ""))
        if bare:
            bare_n += 1
        else:
            cot_n += 1
        r2 = dict(r)
        r2["expected"] = exp
        r2["cot"] = not bare
        keep.append(r2)
        reasons["ok"] += 1
    print("finance reasons:", dict(reasons))
    print("finance kept=%d  CoT=%d  bare=%d" % (len(keep), cot_n, bare_n))
    print("finance by kind (kept):",
          dict(Counter(r.get("kind") for r in keep)))
    for r, e, w in drops[:6]:
        print("  DROP %-20s %s" % (str(r.get("kind"))[:20], w[:90]))
        print("       compl: %s" % str(r.get("completion", ""))[-110:])
    ck = []
    cr = Counter()
    for r in cod:
        tests = stg.generate(r.get("completion", ""), r.get("prompt", ""))
        if not tests:
            cr["no_spec"] += 1
            r2 = dict(r)
            r2["verified_code"] = None
            ck.append(r2)
            continue
        if not VERIFY_CODING:
            cr["skip"] += 1
            ck.append(dict(r))
            continue
        d = run_in_docker(r.get("completion", ""), tests, timeout=90)
        if d.get("ok"):
            cr["pass"] += 1
            r2 = dict(r)
            r2["verified_code"] = True
            ck.append(r2)
        else:
            cr["fail"] += 1
            print("  CODE FAIL spec=%s" % str(r.get("spec"))[:24])
            print("       %s" % (d.get("stdout") or "")[-160:])
    print("coding:", dict(cr))
    rate = len(keep) / max(len(fin), 1)
    print("finance keep-rate: %.1f%%" % (100 * rate))
    if rate < 0.5:
        print("ABORT %s: keep-rate < 50%%, no file written" % split)
        continue
    out = keep + ck
    dst = SFT / (split + "_v3.jsonl")
    with dst.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("WROTE %s  rows=%d (fin=%d cod=%d)" %
          (dst.name, len(out), len(keep), len(ck)))
print("")
print("C6c DONE")
