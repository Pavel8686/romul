try:
    import _tee
except Exception:
    pass
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
SFT = ROOT / "data" / "sft"
print("=" * 70)
print("EXAM LEAK CHECK: eval_v6 vs eval_set_v1")
print("=" * 70)


def load(p):
    return [json.loads(l) for l in
            p.read_text(encoding="utf-8-sig").splitlines() if l.strip()]


exam = json.loads((ROOT / "data" / "eval" / "eval_set_v1.json").read_text(
    encoding="utf-8-sig"))
erows = exam["rows"]
ep = set(str(r["prompt"]).strip() for r in erows)
tr = load(SFT / "train_v6.jsonl")
ev = load(SFT / "eval_v6.jsonl")
tr_ov = [r for r in tr if str(r["prompt"]).strip() in ep]
ev_ov = [r for r in ev if str(r["prompt"]).strip() in ep]
print("exam rows:", len(erows))
print("train rows:", len(tr), "| exact exam prompt overlap:", len(tr_ov))
print("eval rows:", len(ev), "| exact exam prompt overlap:", len(ev_ov))
if tr_ov:
    print("ABORT: train contains exam prompts")
    raise SystemExit(3)
clean = [r for r in ev if str(r["prompt"]).strip() not in ep]
out = SFT / "eval_v6_clean.jsonl"
with out.open("w", encoding="utf-8") as f:
    for r in clean:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("wrote:", out.name, "rows:", len(clean))
print("EXAM LEAK CHECK:", "PASS" if not tr_ov else "FAIL")
