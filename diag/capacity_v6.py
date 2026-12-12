import json
from pathlib import Path
from transformers import AutoTokenizer
ROOT = Path(r"G:\Romul")
tok = AutoTokenizer.from_pretrained(
    str(ROOT / "models" / "Qwen2.5-Coder-7B-Instruct"),
    local_files_only=True, clean_up_tokenization_spaces=False)
rows = [json.loads(l) for l in
        (ROOT / "data" / "sft" / "train_v6.jsonl").read_text(
            encoding="utf-8-sig").splitlines() if l.strip()]
sup = 0
tot = []
for r in rows:
    c = len(tok(r["completion"], add_special_tokens=False)["input_ids"]) + 1
    p = len(tok(r["prompt"], add_special_tokens=False)["input_ids"])
    sup += c
    tot.append(p + c)
tot.sort()
print("rows:", len(rows), "| supervised tokens:", sup)
print("total len p50=%d p90=%d max=%d" %
      (tot[len(tot)//2], tot[int(len(tot)*.9)], tot[-1]))
print("")
print("%-10s %12s %10s" % ("config", "params", "p/token"))
for name, pc in [("7B r2", 1261568), ("7B r4", 2523136), ("7B r8", 5046272),
                 ("32B r2", 4194304), ("32B r4", 8388608),
                 ("32B r8", 16777216)]:
    print("%-10s %12d %10.1f" % (name, pc, pc / sup))
