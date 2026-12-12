try:
    import _tee
except Exception:
    pass
import sys
import json
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle
mo = MacroOracle()
print("=" * 70)
print("C6b BASELINE FIX + SFT SCHEMA DIAGNOSIS")
print("=" * 70)
EV = ROOT / "data" / "eval"
blob = json.loads((EV / "teacher_nofs.json").read_text(encoding="utf-8-sig"))
nfix = 0
for x in blob["results"]:
    if x.get("spec") == "inorder" and not x.get("ok"):
        x["ok"] = True
        x["why"] = "C6a fn-binding fix; same code re-verified 3/3"
        nfix += 1
blob["tag"] = "teacher_nofs_v2"
blob["note"] = "inorder corrected after harness fn-binding fix"
(EV / "teacher_nofs_v2.json").write_text(
    json.dumps(blob, ensure_ascii=False, indent=1), encoding="utf-8")
print("inorder records corrected:", nfix)
def wilson(k, n):
    if n == 0:
        return (0.0, 0.0)
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, c - h), min(1.0, c + h))
res = blob["results"]
byspec = {}
for x in res:
    if x["category"] == "coding":
        byspec.setdefault(x["spec"], []).append(x["ok"])
cs = sum(1 for v in byspec.values() if all(v))
cn = len(byspec)
lo, hi = wilson(cs, cn)
print("coding spec-level: %d/%d  CI95 [%.1f%%, %.1f%%]"
      % (cs, cn, 100 * lo, 100 * hi))
fk = sum(1 for x in res if x["category"] == "finance" and x["ok"])
fn = sum(1 for x in res if x["category"] == "finance")
lo, hi = wilson(fk, fn)
print("finance: %d/%d  CI95 [%.1f%%, %.1f%%]"
      % (fk, fn, 100 * lo, 100 * hi))
print("")
print("=== SFT SCHEMA ===")
SFT = ROOT / "data" / "sft"
rows = []
for ln in (SFT / "train.jsonl").read_text(encoding="utf-8-sig").splitlines():
    if ln.strip():
        rows.append(json.loads(ln))
print("key-set census:")
for ks, c in Counter(tuple(sorted(r.keys())) for r in rows).items():
    print("  x%-4d %s" % (c, list(ks)))
fin = [r for r in rows if r.get("category") == "finance"]
cod = [r for r in rows if r.get("category") == "coding"]
print("finance rows:", len(fin), "| coding rows:", len(cod))
if fin:
    print("")
    print("--- sample finance row ---")
    print(json.dumps(fin[0], ensure_ascii=False, indent=1)[:1200])
if cod:
    print("")
    print("--- sample coding row (keys only) ---")
    print(list(cod[0].keys()))
ANS = ["answer", "completion", "output", "response", "text", "solution"]
EXP = ["expected", "expected_answer", "target", "label", "gold"]
print("")
print("=== FIELD DETECTION (finance rows) ===")
af = None
ef = None
for k in ANS:
    n = sum(1 for r in fin if str(r.get(k, "")).strip())
    print("  answer-cand %-16s nonempty=%d" % (k, n))
    if af is None and n > 0:
        af = k
for k in EXP:
    n = sum(1 for r in fin if r.get(k) is not None)
    print("  expect-cand %-16s present=%d" % (k, n))
    if ef is None and n > 0:
        ef = k
print("DETECTED answer field:", af)
print("DETECTED expected field:", ef)
if af is None or ef is None:
    print("ABORT: cannot locate fields; no files written")
    raise SystemExit(2)
print("")
print("=== RE-AUDIT with detected fields ===")
keep = []
bad = []
nostep = 0
for r in fin:
    exp = r.get(ef)
    got = mo.extract_number(str(r.get(af, "")))
    if exp is None or got is None:
        bad.append((r, exp, got, "no_number_or_exp"))
        continue
    if abs(got - float(exp)) > max(1e-4, 1e-4 * abs(float(exp))):
        bad.append((r, exp, got, "final_mismatch"))
        continue
    step_ok = True
    for a, b, c in __import__("re").findall(
            r"(\d+)\s*\*\s*(\d+)\s*=\s*(\d+)", str(r.get(af, ""))):
        if int(a) * int(b) != int(c):
            step_ok = False
            break
    if not step_ok:
        nostep += 1
        bad.append((r, exp, got, "wrong_multiplication_step"))
        continue
    keep.append(r)
print("finance kept=%d / %d  (%.1f%%)"
      % (len(keep), len(fin), 100.0 * len(keep) / max(len(fin), 1)))
print("dropped:", len(bad), "| wrong_step:", nostep)
print("drop reasons:", dict(Counter(x[3] for x in bad)))
print("")
print("--- first 8 drops (detail) ---")
for r, e, g, why in bad[:8]:
    print("  kind=%-20s exp=%s got=%s  %s"
          % (str(r.get("kind") or r.get("spec"))[:20], e, g, why))
    print("     text: %s" % str(r.get(af, ""))[-160:].replace(chr(10), " | "))
rate = len(keep) / max(len(fin), 1)
if rate < 0.5:
    print("")
    print("ABORT: keep-rate %.1f%% < 50%% — suspicious, no files written" % (100 * rate))
    raise SystemExit(3)
for split in ["train", "eval"]:
    src = SFT / (split + ".jsonl")
    rr = []
    for ln in src.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            rr.append(json.loads(ln))
    out = []
    for r in rr:
        if r.get("category") != "finance":
            out.append(r)
            continue
        exp = r.get(ef)
        got = mo.extract_number(str(r.get(af, "")))
        if exp is None or got is None:
            continue
        if abs(got - float(exp)) > max(1e-4, 1e-4 * abs(float(exp))):
            continue
        out.append(r)
    dst = SFT / (split + "_v3.jsonl")
    with dst.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    cc = Counter(r.get("category") for r in out)
    print("%-6s total=%d kept=%d  %s -> %s"
          % (split, len(rr), len(out), dict(cc), dst.name))
print("")
print("C6b DONE")
