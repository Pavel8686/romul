try:
    import _tee
except Exception:
    pass
import sys
import json
from collections import Counter
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.replay_buffer import ReplayBuffer
from scripts.strong_test_generator import TASKS
OUT = ROOT / "data" / "sft"
OUT.mkdir(parents=True, exist_ok=True)
print("=" * 70)
print("C3b SFT DATASET BUILD")
print("=" * 70)
HOLD_C = []
HOLD_C.append("binary_search")
HOLD_C.append("quicksort")
HOLD_C.append("merge_sort")
HOLD_C.append("sieve_of_eratosthenes")
HOLD_C.append("second_largest")
HOLD_C.append("chunk_list")
HOLD_C.append("longest_common_prefix")
HOLD_C.append("is_balanced")
HOLD_F = ["quantity_velocity", "gdp_deflator", "lfpr"]
rev = {}
for k, v in TASKS.items():
    rev[v.strip()] = k
hold_texts = set()
for k in HOLD_C:
    if k in TASKS:
        hold_texts.add(TASKS[k].strip())
print("held-out coding specs:", len(hold_texts))
print("held-out macro kinds:", HOLD_F)
rb = ReplayBuffer()
seen = set()
rows = []
skip_legacy = 0
skip_dup = 0
for x in rb.items:
    if x.get("verified") is not True:
        skip_legacy += 1
        continue
    task = str(x.get("task", "")).strip()
    ans = str(x.get("answer", "")).strip()
    if not task or not ans:
        continue
    key = (task, ans)
    if key in seen:
        skip_dup += 1
        continue
    seen.add(key)
    cat = x.get("category", "")
    kind = x.get("kind")
    spec = rev.get(task, kind or "freeform")
    ev = (task in hold_texts) or (kind in HOLD_F)
    rows.append({"prompt": task, "completion": ans,
                 "category": cat, "kind": kind,
                 "spec": spec, "split": "eval" if ev else "train"})
print("skipped legacy:", skip_legacy, "| duplicates:", skip_dup)
print("total clean pairs:", len(rows))
print("by split:", dict(Counter(r["split"] for r in rows)))
print("train by cat:", dict(Counter(r["category"] for r in rows if r["split"] == "train")))
print("eval by spec:", dict(Counter(r["spec"] for r in rows if r["split"] == "eval")))
for sp in ["train", "eval"]:
    p = OUT / (sp + ".jsonl")
    sub = [r for r in rows if r["split"] == sp]
    with p.open("w", encoding="utf-8") as f:
        for r in sub:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote %-16s %d rows" % (p.name, len(sub)))
print("")
print("=== token lengths (prompt+completion, no pad) ===")
try:
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(
        "ai-forever/rugpt3small_based_on_gpt2",
        local_files_only=True,
        clean_up_tokenization_spaces=False)
    for cat in ["coding", "finance"]:
        sub = [r for r in rows if r["category"] == cat]
        if not sub:
            continue
        pl = []
        cl = []
        for r in sub:
            pl.append(len(tok(r["prompt"])["input_ids"]))
            cl.append(len(tok(r["completion"])["input_ids"]))
        tot = [a + b + 1 for a, b in zip(pl, cl)]
        tot.sort()
        n = len(tot)
        over = sum(1 for t in tot if t > 512)
        print("%s n=%d prompt_med=%d compl_med=%d total med=%d p90=%d max=%d"
              % (cat, n, sorted(pl)[n // 2], sorted(cl)[n // 2],
                 tot[n // 2], tot[int(n * 0.9)], tot[-1]))
        print("   over 512: %d (target 0)" % over)
except Exception as e:
    print("tokenizer unavailable:", type(e).__name__, e)
print("")
print("C3b DONE")
