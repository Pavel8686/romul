try:
    import _tee
except Exception:
    pass
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
torch.manual_seed(0)
base = "ai-forever/rugpt3small_based_on_gpt2"
print("loading", base)
tok = AutoTokenizer.from_pretrained(base, local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(base, local_files_only=True)
model.eval()
prompts = [
    "Столица Франции - это",
    "Валовой внутренний продукт - это",
    "1 + 1 =",
    "Рабочая сила равна 59, население 61. Уровень участия равен",
]
for p in prompts:
    ids = tok(p, return_tensors="pt")["input_ids"]
    with torch.no_grad():
        out = model.generate(
            ids,
            max_new_tokens=40,
            do_sample=False,
            pad_token_id=tok.eos_token_id,
            repetition_penalty=1.2,
        )
    gen = out[0][ids.shape[1]:]
    text = tok.decode(gen, skip_special_tokens=True)
    visible = len(text.strip())
    print("Q: %-55s" % p)
    print("   A: %s" % repr(text[:120]))
    print("   non-whitespace chars: %d" % visible)
    print("")
