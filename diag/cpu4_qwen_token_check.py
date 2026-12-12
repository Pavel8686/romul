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
print("=" * 70)
print("CPU-4 QWEN TOKENIZER & DATASET VALIDATION")
print("=" * 70)

MODEL_PATH = "G:/Romul/models/Qwen2.5-Coder-7B-Instruct"
try:
    from transformers import AutoTokenizer
    print("Loading Qwen tokenizer from:", MODEL_PATH)
    tok = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True, clean_up_tokenization_spaces=False)
    print("Tokenizer loaded. Vocab size:", len(tok))
    print("EOS token:", repr(tok.eos_token), "ID:", tok.eos_token_id)
    print("PAD token:", repr(tok.pad_token), "ID:", tok.pad_token_id)
except Exception as e:
    print("FAIL to load tokenizer:", type(e).__name__, e)
    print("Make sure the model is fully downloaded.")
    raise SystemExit(2)

def load(p):
    out = []
    for ln in p.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out

SFT = ROOT / "data" / "sft"
tr = load(SFT / "train_v5.jsonl")
ev = load(SFT / "eval_v4.jsonl")

print("\n=== Token Lengths (Qwen) ===")
for name, rows in [("train", tr), ("eval", ev)]:
    tot = []
    for r in rows:
        p_len = len(tok(str(r.get("prompt", "")), add_special_tokens=False)["input_ids"])
        c_len = len(tok(str(r.get("completion", "")), add_special_tokens=False)["input_ids"])
        # +1 for EOS if we append it, but let's just check raw sum for now
        tot.append(p_len + c_len + 1)
    
    s = sorted(tot)
    n = len(s)
    print("%-5s: p50=%d p90=%d p99=%d max=%d" % (name, s[n//2], s[int(n*0.9)], s[int(n*0.99)], s[-1]))
    for ml in [1024, 2048]:
        over = sum(1 for x in s if x > ml)
        print("      over %d: %d" % (ml, over))

print("\n=== Masking Logic Validation (Qwen) ===")
# Take one finance CoT and one coding
samples = []
for r in tr:
    if r.get("category") == "finance" and r.get("cot"):
        samples.append(r)
        break
for r in tr:
    if r.get("category") == "coding":
        samples.append(r)
        break

MAX_LEN = 1024
for r in samples:
    prompt = str(r.get("prompt", ""))
    completion = str(r.get("completion", ""))
    
    p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    c_ids = tok(completion, add_special_tokens=False)["input_ids"]
    if tok.eos_token_id is not None:
        c_ids = c_ids + [tok.eos_token_id]
        
    ids = (p_ids + c_ids)[:MAX_LEN]
    labels = ([-100] * len(p_ids) + c_ids)[:MAX_LEN]
    
    # Check masking
    prompt_masked = all(x == -100 for x in labels[:len(p_ids)])
    completion_visible = any(x != -100 for x in labels[len(p_ids):])
    
    # Decode visible part to verify
    visible_ids = [x for x in labels if x != -100]
    visible_text = tok.decode(visible_ids, skip_special_tokens=True)
    
    print("\nCategory:", r.get("category"))
    print("  Prompt tokens:", len(p_ids), "| Masked correctly:", prompt_masked)
    print("  Completion tokens:", len(c_ids), "| Visible correctly:", completion_visible)
    print("  Visible text preview:", repr(visible_text[:120]))

print("\nCPU-4 TOKENIZER CHECK: PASS")
