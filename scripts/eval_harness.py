"""Eval harness: frozen held-out set. Reusable for teacher and student."""
import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.evolution_engine import EvolutionEngine, Hypothesis
from scripts.strong_test_generator import StrongTestGenerator
from scripts.sandbox_docker import run_in_docker
EVAL = ROOT / "data" / "eval" / "eval_set_v1.json"
OUT = ROOT / "data" / "eval"


def wilson(k, n):
    if n == 0:
        return (0.0, 0.0)
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, c - h), min(1.0, c + h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="teacher_nofs")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--fewshot", action="store_true")
    ap.add_argument("--limit-coding", type=int, default=0)
    ap.add_argument("--limit-finance", type=int, default=0)
    a = ap.parse_args()
    rows = json.loads(EVAL.read_text(encoding="utf-8-sig"))["rows"]
    cod = [r for r in rows if r["category"] == "coding"]
    fin = [r for r in rows if r["category"] == "finance"]
    if a.limit_coding:
        cod = cod[:a.limit_coding]
    if a.limit_finance:
        fin = fin[:a.limit_finance]
    print("tag=%s samples=%d fewshot=%s" % (a.tag, a.samples, a.fewshot))
    print("coding=%d finance=%d" % (len(cod), len(fin)))
    e = EvolutionEngine()
    e._use_fewshot = bool(a.fewshot)
    stg = StrongTestGenerator()
    res = []
    t0 = time.time()
    dest = OUT / (a.tag + ".json")

    def save():
        blob = {"tag": a.tag, "fewshot": a.fewshot,
                "samples": a.samples, "elapsed": round(time.time() - t0, 1),
                "results": res}
        dest.write_text(json.dumps(blob, ensure_ascii=False, indent=1),
                        encoding="utf-8")

    print("")
    print("=== CODING ===")
    for r in cod:
        spec = r["spec"]
        task = r["prompt"]
        oks = []
        for s in range(a.samples):
            h = Hypothesis("ev_%s_%d" % (spec, s), "coding", task)
            h.fossil_reason = ""
            code = e._extract_code(h)
            tests = stg.generate(code, task)
            if not tests:
                ok = False
                why = "NO_SPEC"
            else:
                d = run_in_docker(code, tests, timeout=90)
                ok = bool(d.get("ok"))
                why = "" if ok else (d.get("stdout") or "")[-200:]
            oks.append(ok)
            res.append({"category": "coding", "spec": spec,
                        "sample": s, "ok": ok, "why": why,
                        "code": code[:1200]})
        print("  %-24s %s  pass@1=%.2f pass@k=%s"
              % (spec, "".join("+" if x else "-" for x in oks),
                 sum(oks) / len(oks), any(oks)))
        save()

    print("")
    print("=== FINANCE ===")
    for i, r in enumerate(fin):
        h = Hypothesis("ev_%s_%d" % (r["spec"], i), "finance", r["text"])
        f, why = e.fitness_finance(h)
        ok = f >= 0.5
        res.append({"category": "finance", "spec": r["spec"],
                    "ok": ok, "why": why[:200],
                    "expected": r.get("expected"),
                    "answer": str(getattr(h, "answer", ""))[-400:]})
        if (i + 1) % 10 == 0:
            print("  %d/%d done" % (i + 1, len(fin)))
            save()
    save()

    print("")
    print("=== SUMMARY ===")
    for cat in ["coding", "finance"]:
        sub = [x for x in res if x["category"] == cat]
        k = sum(1 for x in sub if x["ok"])
        n = len(sub)
        lo, hi = wilson(k, n)
        print("%s: %d/%d = %.1f%%  CI95 [%.1f%%, %.1f%%]"
              % (cat, k, n, 100 * k / max(n, 1), 100 * lo, 100 * hi))
    print("")
    print("--- per spec ---")
    agg = defaultdict(list)
    for x in res:
        agg[(x["category"], x["spec"])].append(x["ok"])
    for key in sorted(agg):
        v = agg[key]
        print("  %-8s %-24s %d/%d" % (key[0], key[1], sum(v), len(v)))
    ck = [x for x in res if x["category"] == "coding"]
    byspec = defaultdict(list)
    for x in ck:
        byspec[x["spec"]].append(x["ok"])
    any_ok = sum(1 for v in byspec.values() if any(v))
    print("")
    print("coding pass@%d (any): %d/%d" % (a.samples, any_ok, len(byspec)))
    print("elapsed %.1f min" % ((time.time() - t0) / 60))
    print("saved:", dest)


if __name__ == "__main__":
    main()
