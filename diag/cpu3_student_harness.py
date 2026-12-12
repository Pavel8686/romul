try:
    import _tee
except Exception:
    pass
import sys
import re
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("CPU-3 STUDENT INFERENCE HARNESS (plumbing test on 125M pilot)")
print("=" * 70)
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
BASE = "ai-forever/rugpt3small_based_on_gpt2"
ADAPTER = str(ROOT / "adapters" / "sft_pilot")


def load_student(base, adapter=None):
    tok = AutoTokenizer.from_pretrained(base, local_files_only=True)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(base, local_files_only=True)
    if adapter:
        model = PeftModel.from_pretrained(model, adapter)
    model.eval()
    return tok, model


def gen(model, tok, prompt, max_new=96):
    ids = tok(prompt, return_tensors="pt")["input_ids"]
    with torch.no_grad():
        out = model.generate(ids, max_new_tokens=max_new,
                             do_sample=False, pad_token_id=tok.pad_token_id)
    return tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)


print("=== A. load base + adapter ===")
adapter_cfg = Path(ADAPTER) / "adapter_config.json"
use_adapter = adapter_cfg.exists()
print("  adapter present:", use_adapter)
try:
    tok, model = load_student(BASE, ADAPTER if use_adapter else None)
    n_all = sum(p.numel() for p in model.parameters())
    print("  loaded OK, params=%d" % n_all)
except Exception as e:
    print("  LOAD FAIL:", type(e).__name__, e)
    raise SystemExit(2)
print("")
print("=== B. generation smoke (plumbing, not capability) ===")
prompts = [
    ("coding", "Напиши функцию is_anagram_palindrome(s)."),
    ("finance", "Расходы бюджета G=27, доходы T=29. Найди дефицит = G - T. Ответ - одно число."),
]
gen_ok = 0
for cat, p in prompts:
    try:
        out = gen(model, tok, p)
        gen_ok += 1
        print("  [%s] GEN len=%d: %s" % (cat, len(out), repr(out[:80])))
    except Exception as e:
        print("  [%s] GEN FAIL: %s %s" % (cat, type(e).__name__, e))
print("")
print("=== C. oracle routing + extraction (capability-independent) ===")
from scripts.strong_test_generator import StrongTestGenerator
stg = StrongTestGenerator()
REF = ("def is_anagram_palindrome(s):\n"
       "    s = ''.join(ch.lower() for ch in s if ch.isalnum())\n"
       "    freq = {}\n"
       "    for ch in s:\n"
       "        freq[ch] = freq.get(ch, 0) + 1\n"
       "    odd = sum(1 for v in freq.values() if v % 2 == 1)\n"
       "    return odd <= 1\n")
tests = stg.generate(REF, "is_anagram_palindrome")
print("  coding route produced tests:", bool(tests))
m = re.search(r"ОТВЕТ:\s*(-?\d+(?:\.\d+)?)", "ОТВЕТ: -2")
print("  finance extract 'ОТВЕТ: -2' ->", m.group(1) if m else None)
print("")
print("=== D. summary ===")
plumb = use_adapter and gen_ok == 2 and bool(tests) and m is not None
print("  adapter loaded:", use_adapter)
print("  generations ok:", gen_ok, "/ 2")
print("  routing+extract ok:", bool(tests) and m is not None)
print("HARNESS PLUMBING:", "PASS" if plumb else "CHECK OUTPUT")
print("CPU-3 DONE")
