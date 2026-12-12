import argparse
import json
import random
import sys
import time
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model

ap = argparse.ArgumentParser()
ap.add_argument("--root", default="G:/Romul")
ap.add_argument("--model", default=None)
ap.add_argument("--data", default=None)
ap.add_argument("--eval_data", default=None)
ap.add_argument("--out", default=None)
ap.add_argument("--epochs", type=int, default=3)
ap.add_argument("--batch_size", type=int, default=1)
ap.add_argument("--grad_accum", type=int, default=4)
ap.add_argument("--eval_batch_size", type=int, default=0)
ap.add_argument("--lr", type=float, default=1e-4)
ap.add_argument("--max_len", type=int, default=384)
ap.add_argument("--rank", type=int, default=2)
ap.add_argument("--alpha", type=int, default=0)
ap.add_argument("--dropout", type=float, default=0.05)
ap.add_argument("--lora_all", action="store_true")
ap.add_argument("--qlora", action="store_true")
ap.add_argument("--patience", type=int, default=2)
ap.add_argument("--warmup", type=int, default=20)
ap.add_argument("--max_grad_norm", type=float, default=1.0)
ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--keep_bare", action="store_true")
ap.add_argument("--limit_train", type=int, default=0)
ap.add_argument("--limit_eval", type=int, default=0)
ap.add_argument("--selftest", action="store_true")
ap.add_argument("--unit_test", action="store_true")
ap.add_argument("--dry_run", action="store_true")
A = ap.parse_args()

ROOT = Path(A.root)
DRY = A.dry_run
MODEL = A.model or ("ai-forever/rugpt3small_based_on_gpt2" if DRY
                    else str(ROOT / "models" / "Qwen2.5-Coder-32B-Instruct"))
DATA = Path(A.data) if A.data else ROOT / "data" / "sft" / "train_v6.jsonl"
EVAL = Path(A.eval_data) if A.eval_data else ROOT / "data" / "sft" / "eval_v6.jsonl"
OUT = Path(A.out) if A.out else ROOT / "adapters" / ("sft_dryrun_v3" if DRY
                                                     else "qwen32_student_v1")
EPOCHS = 2 if DRY else A.epochs
BS = 4 if DRY else A.batch_size
GA = 1 if DRY else A.grad_accum
LT = 24 if DRY else A.limit_train
LE = 12 if DRY else A.limit_eval
EBS = A.eval_batch_size if A.eval_batch_size > 0 else BS
USE_QLORA = A.qlora and not DRY

print("=" * 70)
print("SFT TRAIN v3 (micro-batch + grad accum + ckpt)")
print("=" * 70)
print("model:", MODEL)
print("data:", DATA.name, "| eval:", EVAL.name)
print("out:", OUT)
print("epochs=%d micro_bs=%d grad_accum=%d eff_bs=%d lr=%g max_len=%d rank=%d qlora=%s"
      % (EPOCHS, BS, GA, BS * GA, A.lr, A.max_len, A.rank, USE_QLORA))


def decide(hist, patience):
    best = float("inf")
    bi = -1
    bad = 0
    stop = False
    for i, h in enumerate(hist):
        e = h["eval_loss"]
        if e < best - 1e-6:
            best = e
            bi = i
            bad = 0
        else:
            bad += 1
            if bad >= patience:
                stop = True
                break
    return bi, best, stop


if A.unit_test:
    print("")
    print("=== UNIT TEST: decide() ===")
    cases = []
    cases.append(("monotone down", [3.0, 2.5, 2.0], 2, 2, False))
    cases.append(("rise after min", [3.0, 2.0, 2.2, 2.4], 2, 1, True))
    cases.append(("plateau", [2.0, 2.0, 2.0], 2, 0, True))
    cases.append(("single epoch", [2.0], 2, 0, False))
    cases.append(("recover within patience", [3.0, 2.0, 2.1, 1.9], 2, 3, False))
    cases.append(("patience 1", [3.0, 2.0, 2.1], 1, 1, True))
    cases.append(("noisy but improving", [3.0, 2.9, 2.95, 2.8], 3, 3, False))
    bad = 0
    for name, seq, pat, want_i, want_stop in cases:
        h = [{"eval_loss": v} for v in seq]
        bi, bv, st = decide(h, pat)
        ok = (bi == want_i) and (st == want_stop)
        if not ok:
            bad += 1
        print("  %-24s best_i=%d stop=%-5s want_i=%d want_stop=%-5s %s"
              % (name, bi, st, want_i, want_stop, "OK" if ok else "FAIL"))
    print("")
    print("UNIT TEST:", "PASS" if bad == 0 else "FAIL %d" % bad)
    raise SystemExit(0 if bad == 0 else 3)


def resolve_tok(model_path):
    if DRY:
        return model_path, False
    if Path(model_path).exists():
        return model_path, False
    alt = ROOT / "models" / "Qwen2.5-Coder-7B-Instruct"
    if alt.exists():
        return str(alt), True
    return model_path, False



def load(p):
    out = []
    for ln in p.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def filter_rows(rows):
    if A.keep_bare:
        return rows, 0
    keep = []
    drop = 0
    for r in rows:
        bare = (r.get("category") == "finance"
                and not r.get("cot")
                and not str(r.get("kind", "")).startswith("formula_"))
        if bare:
            drop += 1
        else:
            keep.append(r)
    return keep, drop


tr_raw = load(DATA)
ev_raw = load(EVAL)
tr, dropped = filter_rows(tr_raw)
if LT:
    tr = tr[:LT]
if LE:
    ev_raw = ev_raw[:LE]
print("train rows: %d (bare dropped %d) | eval rows: %d"
      % (len(tr), dropped, len(ev_raw)))

TOK_SRC, tok_fb = resolve_tok(MODEL)
if tok_fb:
    print("NOTE: target absent locally; tokenizer from:", TOK_SRC)
tok = AutoTokenizer.from_pretrained(TOK_SRC, local_files_only=True,
                                    clean_up_tokenization_spaces=False)
if tok.pad_token_id is None:
    tok.pad_token = tok.eos_token
PAD = tok.pad_token_id


def encode(r):
    p = tok(str(r.get("prompt", "")), add_special_tokens=False)["input_ids"]
    c = tok(str(r.get("completion", "")), add_special_tokens=False)["input_ids"]
    if tok.eos_token_id is not None:
        c = c + [tok.eos_token_id]
    ids = (p + c)[:A.max_len]
    lab = ([-100] * len(p) + c)[:A.max_len]
    return ids, lab, len(p)


def build(rows):
    enc = []
    zero = 0
    for r in rows:
        ids, lab, np = encode(r)
        if sum(1 for x in lab if x != -100) == 0:
            zero += 1
            continue
        enc.append((ids, lab, np))
    return enc, zero


tr_enc, z1 = build(tr)
ev_enc, z2 = build(ev_raw)
print("encoded train=%d eval=%d | zero-supervised dropped: %d/%d"
      % (len(tr_enc), len(ev_enc), z1, z2))
N = len(tr_enc)
if N == 0 or len(ev_enc) == 0:
    print("ABORT: empty train or eval")
    raise SystemExit(2)
SUP = sum(sum(1 for x in l if x != -100) for _, l, _ in tr_enc)
print("supervised tokens per epoch:", SUP)


def collate(items):
    L = max(len(i[0]) for i in items)
    ii, ll, aa = [], [], []
    for ids, lab, _ in items:
        pad = L - len(ids)
        ii.append(ids + [PAD] * pad)
        ll.append(lab + [-100] * pad)
        aa.append([1] * len(ids) + [0] * pad)
    return torch.tensor(ii), torch.tensor(ll), torch.tensor(aa)


def epoch_order(seed, ep):
    rng = random.Random(seed * 1000 + ep)
    o = list(range(N))
    rng.shuffle(o)
    return o




if A.selftest:
    print("")
    print("=== SELFTEST (no model loaded) ===")
    fails = []
    micro_steps = (N + BS - 1) // BS
    opt_steps = (micro_steps + GA - 1) // GA
    seen_all = []
    orders = []
    for ep in range(1, EPOCHS + 1):
        o = epoch_order(A.seed, ep)
        orders.append(o)
        seen = []
        nb = 0
        for i in range(0, N, BS):
            chunk = o[i:i + BS]
            seen.extend(chunk)
            nb += 1
        seen_all.append(sorted(seen))
        if nb != micro_steps:
            fails.append("ep%d micro steps %d != %d" % (ep, nb, micro_steps))
        if sorted(seen) != list(range(N)):
            fails.append("ep%d coverage broken" % ep)
    print("  micro steps/epoch:", micro_steps, "| opt steps/epoch:", opt_steps)
    print("  coverage each epoch exact once:",
          all(s == list(range(N)) for s in seen_all))
    uniq_orders = len(set(tuple(o) for o in orders))
    print("  distinct shuffles:", uniq_orders, "/", EPOCHS)
    if EPOCHS > 1 and uniq_orders < 2:
        fails.append("shuffle not changing order")
    mask_bad = 0
    for ids, lab, np in tr_enc:
        if any(x != -100 for x in lab[:min(np, A.max_len)]):
            mask_bad += 1
    print("  prompt-mask violations:", mask_bad)
    if mask_bad:
        fails.append("prompt not masked")
    b = collate(tr_enc[:BS])
    shp_ok = b[0].shape == b[1].shape == b[2].shape
    print("  batch shapes equal:", shp_ok, tuple(b[0].shape))
    if not shp_ok:
        fails.append("shape mismatch")
    pad_bad = 0
    for bi in range(b[0].shape[0]):
        for j in range(b[0].shape[1]):
            if b[2][bi][j].item() == 0 and b[1][bi][j].item() != -100:
                pad_bad += 1
    print("  pad-mask violations:", pad_bad)
    if pad_bad:
        fails.append("pad not masked")
    print("")
    print("SELFTEST:", "PASS" if not fails else "FAIL " + str(fails))
    raise SystemExit(0 if not fails else 3)


if not DRY and not Path(MODEL).exists():
    print("ABORT: model path not found:", MODEL)
    print("Download weights first or pass --model.")
    raise SystemExit(2)

t0 = time.time()
if USE_QLORA:
    from transformers import BitsAndBytesConfig
    from peft import prepare_model_for_kbit_training
    bnb = BitsAndBytesConfig(load_in_4bit=True,
                             bnb_4bit_quant_type="nf4",
                             bnb_4bit_compute_dtype=torch.bfloat16,
                             bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, quantization_config=bnb, device_map="auto",
        local_files_only=True, torch_dtype=torch.bfloat16)
    model = prepare_model_for_kbit_training(model)
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False})
    model.config.use_cache = False
    DEV = next(model.parameters()).device
else:
    _dt = torch.bfloat16 if torch.cuda.is_available() else torch.float32
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, torch_dtype=_dt, device_map="auto")
    if torch.cuda.is_available():
        model.config.use_cache = False
    DEV = next(model.parameters()).device
print("model loaded %.1fs on %s" % (time.time() - t0, DEV))

ref = None
for k, v in model.state_dict().items():
    if "wte.weight" in k or "embed_tokens.weight" in k:
        ref = (k, v.detach().clone())
        break

mt = getattr(model.config, "model_type", "")
if mt == "gpt2":
    targets = ["c_attn"]
else:
    targets = ["q_proj", "k_proj", "v_proj", "o_proj"]
    if A.lora_all:
        targets += ["gate_proj", "up_proj", "down_proj"]
print("model_type:", mt, "| targets:", targets)
alpha = A.alpha if A.alpha > 0 else 2 * A.rank
cfg = LoraConfig(r=A.rank, lora_alpha=alpha, lora_dropout=A.dropout,
                 target_modules=targets, task_type="CAUSAL_LM")
model = get_peft_model(model, cfg)
n_tr = sum(p.numel() for p in model.parameters() if p.requires_grad)
print("trainable params: %d (%.2fM)" % (n_tr, n_tr / 1e6))
ratio = n_tr / max(SUP, 1)
print("params per supervised token: %.1f" % ratio)
if ratio > 200:
    print("  WARNING: capacity too high for data. Lower --rank or grow data.")

opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
                        lr=A.lr)
micro_steps = (N + BS - 1) // BS
opt_per_epoch = (micro_steps + GA - 1) // GA
total_opt = opt_per_epoch * EPOCHS
warm = min(A.warmup, max(1, total_opt // 10))
print("micro_steps/epoch=%d opt_steps/epoch=%d total_opt=%d warmup=%d"
      % (micro_steps, opt_per_epoch, total_opt, warm))


def evaluate():
    model.eval()
    tl = 0.0
    ts = 0
    with torch.no_grad():
        for i in range(0, len(ev_enc), EBS):
            ids, lab, att = collate(ev_enc[i:i + EBS])
            ids, lab, att = ids.to(DEV), lab.to(DEV), att.to(DEV)
            ns = int((lab != -100).sum().item())
            out = model(input_ids=ids, attention_mask=att, labels=lab)
            tl += float(out.loss.item()) * ns
            ts += ns
    model.train()
    return tl / max(ts, 1)


OUT.mkdir(parents=True, exist_ok=True)
hist = []
best = float("inf")
best_ep = -1
bad = 0
opt_step = 0
train_sec = 0.0
completed_epochs = 0
model.train()
for ep in range(1, EPOCHS + 1):
    order = epoch_order(A.seed, ep)
    tl = 0.0
    ts = 0
    te = time.time()
    opt.zero_grad(set_to_none=True)
    accum = 0
    for i in range(0, N, BS):
        idx = order[i:i + BS]
        ids, lab, att = collate([tr_enc[j] for j in idx])
        ids, lab, att = ids.to(DEV), lab.to(DEV), att.to(DEV)
        lr_now = A.lr * min(1.0, (opt_step + 1) / warm)
        for g in opt.param_groups:
            g["lr"] = lr_now
        out = model(input_ids=ids, attention_mask=att, labels=lab)
        loss = out.loss
        ns = int((lab != -100).sum().item())
        (loss / GA).backward()
        tl += float(loss.item()) * ns
        ts += ns
        accum += 1
        last = (i + BS >= N)
        if accum == GA or last:
            if accum != GA and accum > 0:
                scale = GA / accum
                for p in model.parameters():
                    if p.requires_grad and p.grad is not None:
                        p.grad.mul_(scale)
            torch.nn.utils.clip_grad_norm_(
                [p for p in model.parameters() if p.requires_grad],
                A.max_grad_norm)
            opt.step()
            opt.zero_grad(set_to_none=True)
            opt_step += 1
            accum = 0
    tr_loss = tl / max(ts, 1)
    ev_loss = evaluate()
    sec = time.time() - te
    train_sec += sec
    completed_epochs = ep
    ep_dir = OUT / ("ep%d" % ep)
    model.save_pretrained(str(ep_dir))
    hist.append({"epoch": ep, "train_loss": round(tr_loss, 5),
                 "eval_loss": round(ev_loss, 5),
                 "micro_steps": micro_steps, "opt_steps": opt_per_epoch,
                 "sec": round(sec, 1)})
    bi, bv, stop = decide(hist, A.patience)
    improved = (bi == len(hist) - 1)
    hist[-1]["best"] = improved
    if improved:
        best = bv
        best_ep = ep
        model.save_pretrained(str(OUT / "best"))
    print("ep %d/%d train=%.4f eval=%.4f%s (%.1fs)"
          % (ep, EPOCHS, tr_loss, ev_loss, " *" if improved else "", sec))
    if stop:
        print("early stop at epoch", ep)
        break

same = True
if ref is not None:
    for k, v in model.state_dict().items():
        if k == ref[0]:
            same = bool(torch.equal(v.detach(), ref[1]))
            break
files = sorted(p.name for p in (OUT / "best").iterdir()) if (OUT / "best").exists() else []
tps = (SUP * completed_epochs) / max(train_sec, 1e-9)
report = {"model": MODEL, "data": str(DATA), "eval": str(EVAL),
          "rows_train": N, "rows_eval": len(ev_enc),
          "sup_tokens_per_epoch": SUP, "trainable_params": n_tr,
          "params_per_token": round(ratio, 1),
          "rank": A.rank, "alpha": alpha, "targets": targets, "lr": A.lr,
          "micro_batch": BS, "grad_accum": GA, "effective_batch": BS * GA,
          "max_len": A.max_len, "qlora": USE_QLORA,
          "opt_steps": opt_step, "train_sec": round(train_sec, 1),
          "sup_tokens_per_sec": round(tps, 1),
          "best_epoch": best_ep, "best_eval_loss": round(best, 5),
          "base_untouched": same, "history": hist}
(OUT / "train_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print("")
print("=== GATES ===")
print("best epoch:", best_ep, "| best eval_loss: %.4f" % best)
print("base untouched:", same)
print("sup tokens/sec:", round(tps, 1))
print("best adapter files:", files)
print("report:", OUT / "train_report.json")
ok = best_ep > 0 and same and any(f.startswith("adapter_model.") for f in files)
print("TRAIN:", "PASS" if ok else "FAIL")
