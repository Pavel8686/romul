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
SFT = ROOT / "data" / "sft"
print("=" * 70)
print("C7a TOKENIZE + LEAK CHECK + MASK UNIT TEST")
print("=" * 70)


def load(p):
    out = []
    for ln in p.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def pct(v, q):
    if not v:
        return 0
    s = sorted(v)
    return s[min(len(s) - 1, int(q * len(s)))]


tr = load(SFT / "train_v5.jsonl")
ev = load(SFT / "eval_v4.jsonl")
print("train=%d eval=%d" % (len(tr), len(ev)))
print("")
print("=== A. coding spec overlap (leak check) ===")
tc = set(str(r.get("spec")) for r in tr if r.get("category") == "coding")
ec = set(str(r.get("spec")) for r in ev if r.get("category") == "coding")
inter = sorted(tc & ec)
print("train coding specs:", len(tc))
print("eval  coding specs:", len(ec), sorted(ec))
print("OVERLAP:", len(inter), inter)
print("verdict:", "LEAK" if inter else "clean held-out")
print("")
print("=== B. bare finance by kind ===")
for name, rows in [("train", tr), ("eval", ev)]:
    bare = [r for r in rows if r.get("category") == "finance"
            and not r.get("cot")
            and not str(r.get("kind", "")).startswith("formula_")]
    print("%s bare=%d  %s" % (name, len(bare),
                              dict(Counter(r.get("kind") for r in bare))))
print("")
print("=== C. tokenizer discovery ===")
cands = []
md = ROOT / "models"
if md.exists():
    for p in md.rglob("tokenizer_config.json"):
        cands.append(str(p.parent))
hf = Path.home() / ".cache" / "huggingface" / "hub"
if hf.exists():
    for p in hf.rglob("tokenizer_config.json"):
        cands.append(str(p.parent))
cands.append("ai-forever/rugpt3small_based_on_gpt2")
seen = set()
uniq = []
for c in cands:
    if c not in seen:
        seen.add(c)
        uniq.append(c)
print("candidates:", len(uniq))
from transformers import AutoTokenizer
toks = []
for c in uniq[:12]:
    try:
        t = AutoTokenizer.from_pretrained(c, local_files_only=True)
        toks.append((c, t))
        print("  OK   %-58s vocab=%d" % (c[-58:], len(t)))
    except Exception as e:
        print("  miss %-58s %s" % (c[-58:], type(e).__name__))
if not toks:
    print("ABORT: no local tokenizer available")
    raise SystemExit(2)
print("")
print("=== D. token lengths per tokenizer ===")
for name, t in toks:
    print("--- %s" % name[-60:])
    for split, rows in [("train", tr), ("eval", ev)]:
        tot = []
        for r in rows:
            a = len(t(str(r.get("prompt", "")),
                      add_special_tokens=False)["input_ids"])
            b = len(t(str(r.get("completion", "")),
                      add_special_tokens=False)["input_ids"])
            tot.append(a + b + 1)
        print("  %-5s p50=%d p90=%d p99=%d max=%d"
              % (split, pct(tot, .5), pct(tot, .9),
                 pct(tot, .99), max(tot)))
        for ml in [384, 512, 768]:
            n = sum(1 for x in tot if x > ml)
            print("      over %d: %d" % (ml, n))
print("")
print("=== E. mask unit test ===")
name, tok = toks[0]
print("using:", name[-60:])
ML = 512


def build(prompt, completion):
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    c = tok(completion, add_special_tokens=False)["input_ids"]
    if tok.eos_token_id is not None:
        c = c + [tok.eos_token_id]
    ids = p + c
    lab = [-100] * len(p) + list(c)
    n_exp = min(len(c), max(0, ML - len(p)))
    ids = ids[:ML]
    lab = lab[:ML]
    att = [1] * len(ids)
    pid = tok.pad_token_id
    if pid is None:
        pid = tok.eos_token_id or 0
    pad = ML - len(ids)
    ids = ids + [pid] * pad
    lab = lab + [-100] * pad
    att = att + [0] * pad
    return ids, lab, att, len(p), n_exp


fails = 0
samples = []
for r in tr:
    if r.get("category") == "finance" and r.get("cot"):
        samples.append(r)
        break
for r in tr:
    if r.get("category") == "coding":
        samples.append(r)
        break
for r in tr:
    ids, lab, att, np, ne = build(str(r.get("prompt", "")),
                                  str(r.get("completion", "")))
    sup = sum(1 for x in lab if x != -100)
    ok1 = sup == ne
    ok2 = all(x == -100 for x in lab[:min(np, ML)])
    ok3 = len(ids) == ML and len(lab) == ML and len(att) == ML
    ok4 = all(lab[i] == -100 for i in range(ML) if att[i] == 0)
    if not (ok1 and ok2 and ok3 and ok4):
        fails += 1
print("checked %d rows, failures=%d (target 0)" % (len(tr), fails))
for r in samples:
    ids, lab, att, np, ne = build(str(r.get("prompt", "")),
                                  str(r.get("completion", "")))
    keep = [lab[i] for i in range(ML) if lab[i] != -100]
    print("")
    print("  category:", r.get("category"))
    print("  prompt tokens:", np, "| supervised:", len(keep))
    print("  supervised text:", repr(tok.decode(keep)[:180]))
print("")
print("MASK TEST:", "PASS" if fails == 0 else "FAIL")
print("")
print("C7a DONE")
