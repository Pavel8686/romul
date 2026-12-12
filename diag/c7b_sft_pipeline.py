try:
    import _tee
except Exception:
    pass
import argparse
import json
import sys
import time
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model
ap = argparse.ArgumentParser()
ap.add_argument("--base", default="ai-forever/rugpt3small_based_on_gpt2")
ap.add_argument("--rows", type=int, default=20)
ap.add_argument("--steps", type=int, default=30)
ap.add_argument("--bs", type=int, default=4)
ap.add_argument("--lr", type=float, default=1e-4)
ap.add_argument("--ml", type=int, default=384)
ap.add_argument("--keep-bare", action="store_true")
ap.add_argument("--out", default=str(ROOT / "adapters" / "sft_pilot"))
A = ap.parse_args()
torch.manual_seed(42)
SFT = ROOT / "data" / "sft"
print("=" * 70)
print("C7b SFT PIPELINE VALIDATION (CPU)")
print("=" * 70)


def load(p):
    out = []
    for ln in p.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


tr = load(SFT / "train_v5.jsonl")
ev = load(SFT / "eval_v4.jsonl")
if not A.keep_bare:
    before = len(tr)
    tr = [r for r in tr
          if not (r.get("category") == "finance"
                  and not r.get("cot")
                  and not str(r.get("kind", "")).startswith("formula_"))]
    print("dropped bare finance: %d -> %d rows" % (before, len(tr)))
rows = tr[:A.rows]
print("pilot rows:", len(rows))
tok = AutoTokenizer.from_pretrained(A.base, local_files_only=True)
if tok.pad_token_id is None:
    tok.pad_token = tok.eos_token
print("tokenizer vocab=%d eos=%r pad=%r"
      % (len(tok), tok.eos_token, tok.pad_token))


def encode(prompt, completion):
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    c = tok(completion, add_special_tokens=False)["input_ids"]
    if tok.eos_token_id is not None:
        c = c + [tok.eos_token_id]
    ids = (p + c)[:A.ml]
    lab = ([-100] * len(p) + c)[:A.ml]
    return ids, lab


enc = [encode(str(r.get("prompt", "")),
              str(r.get("completion", ""))) for r in rows]
sup = [sum(1 for x in l if x != -100) for _, l in enc]
print("supervised tokens per row: min=%d max=%d" % (min(sup), max(sup)))
if min(sup) == 0:
    print("ABORT: some row has zero supervised tokens")
    raise SystemExit(2)
batches = []
for i in range(0, len(enc), A.bs):
    chunk = enc[i:i + A.bs]
    L = max(len(x) for x, _ in chunk)
    ii, ll, aa = [], [], []
    for ids, lab in chunk:
        pad = L - len(ids)
        ii.append(ids + [tok.pad_token_id] * pad)
        ll.append(lab + [-100] * pad)
        aa.append([1] * len(ids) + [0] * pad)
    batches.append((torch.tensor(ii), torch.tensor(ll), torch.tensor(aa)))
print("batches=%d  max_len_in_batch=%d"
      % (len(batches), max(b.shape[1] for b, _, _ in batches)))
t0 = time.time()
model = AutoModelForCausalLM.from_pretrained(A.base, local_files_only=True)
SUF = "transformer.h.0.mlp.c_fc.weight"
ref = None
for k, v in model.state_dict().items():
    if k.endswith(SUF):
        ref = (k, v.detach().clone())
        break
print("base loaded in %.1fs, ref param: %s"
      % (time.time() - t0, ref[0] if ref else None))
cfg = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05,
                 target_modules=["c_attn"], task_type="CAUSAL_LM")
model = get_peft_model(model, cfg)
n_tr = sum(p.numel() for p in model.parameters() if p.requires_grad)
n_all = sum(p.numel() for p in model.parameters())
print("trainable=%d / total=%d (%.3f%%)"
      % (n_tr, n_all, 100.0 * n_tr / max(n_all, 1)))
opt = torch.optim.AdamW([p for p in model.parameters()
                         if p.requires_grad], lr=A.lr)
model.train()
losses = []
t1 = time.time()
for step in range(A.steps):
    ids, lab, att = batches[step % len(batches)]
    out = model(input_ids=ids, attention_mask=att, labels=lab)
    loss = out.loss
    opt.zero_grad()
    loss.backward()
    opt.step()
    losses.append(float(loss.item()))
    if step % 5 == 0 or step == A.steps - 1:
        print("  step %2d  loss=%.4f" % (step, losses[-1]))
print("train time %.1fs" % (time.time() - t1))
same = True
if ref is not None:
    for k, v in model.state_dict().items():
        if k.endswith(SUF):
            same = bool(torch.equal(v.detach(), ref[1]))
            break
print("base param unchanged:", same)
outp = Path(A.out)
outp.mkdir(parents=True, exist_ok=True)
model.save_pretrained(str(outp))
files = sorted(p.name for p in outp.iterdir())
print("adapter dir:", files)
has_cfg = "adapter_config.json" in files
has_w = any(f.startswith("adapter_model.") for f in files)
model.eval()
pr = str(ev[0].get("prompt", ""))
ids = tok(pr, return_tensors="pt")["input_ids"]
gen = dict(max_new_tokens=50, do_sample=False,
           pad_token_id=tok.pad_token_id)
with torch.no_grad():
    with model.disable_adapter():
        gb = model.generate(ids, **gen)[0][ids.shape[1]:]
    ga = model.generate(ids, **gen)[0][ids.shape[1]:]
print("")
print("eval prompt:", pr[:90])
print("BASE   :", repr(tok.decode(gb)[:160]))
print("ADAPTED:", repr(tok.decode(ga)[:160]))
ok_loss = losses[-1] < losses[0]
print("")
print("=== GATES ===")
print("loss decreasing:", ok_loss, "(%.4f -> %.4f)" % (losses[0], losses[-1]))
print("trainable > 0 and < total:", 0 < n_tr < n_all)
print("base untouched:", same)
print("adapter saved separately:", has_cfg and has_w)
allok = ok_loss and 0 < n_tr < n_all and same and has_cfg and has_w
print("PIPELINE:", "PASS" if allok else "FAIL")
print("")
print("C7b DONE")
