try:
    import _tee
except Exception:
    pass
import sys
import json
import inspect
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("C2 TRAINING DATA READINESS")
print("=" * 70)
from scripts.replay_buffer import ReplayBuffer
print("--- ReplayBuffer.sample source ---")
print(inspect.getsource(ReplayBuffer.sample))
rb = ReplayBuffer()
items = rb.items
for cat in ["coding", "finance"]:
    sub = [x for x in items if x.get("category") == cat]
    ver = [x for x in sub if x.get("verified") is True]
    print("%-8s all=%d verified=%d legacy=%d"
          % (cat, len(sub), len(ver), len(sub) - len(ver)))
print("")
print("--- tokenizer: pad / truncation at max_length=128 ---")
tok = None
try:
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(
        "ai-forever/rugpt3small_based_on_gpt2",
        local_files_only=True)
    print("tokenizer from cache, vocab=%d" % len(tok))
except Exception as e:
    print("tokenizer unavailable: %s: %s" % (type(e).__name__, e))
MAXLEN = 128
if tok is not None:
    for cat in ["coding", "finance"]:
        ver = []
        for x in items:
            if x.get("category") != cat:
                continue
            if x.get("verified") is not True:
                continue
            ver.append(x)
        if not ver:
            print("%s: no verified traces" % cat)
            continue
        ans = [str(x.get("answer", "")) for x in ver]
        lens = [len(tok(a)["input_ids"]) for a in ans]
        n = len(lens)
        pads = sum(max(0, MAXLEN - L) for L in lens)
        trunc = sum(1 for L in lens if L > MAXLEN)
        srt = sorted(lens)
        print("")
        print("%s: n=%d tokens min=%d med=%d avg=%d max=%d"
              % (cat, n, srt[0], srt[n // 2], sum(lens) // n, srt[-1]))
        print("  PAD share of labels: %.1f%%"
              % (100.0 * pads / (n * MAXLEN)))
        print("  truncated: %d/%d (%.1f%%)"
              % (trunc, n, 100.0 * trunc / n))
        if cat == "finance":
            lost = 0
            for a in ans:
                ids = tok(a)["input_ids"]
                if len(ids) > MAXLEN:
                    head = tok.decode(ids[:MAXLEN])
                    if "ОТВЕТ" not in head:
                        lost += 1
            print("  truncated AND lost OTVET: %d" % lost)
        both = []
        for x in ver[:200]:
            s = str(x.get("task", "")) + "\n" + str(x.get("answer", ""))
            both.append(len(tok(s)["input_ids"]))
        both.sort()
        m = len(both)
        print("  task+answer tokens: med=%d p90=%d max=%d"
              % (both[m // 2], both[int(m * 0.9)], both[-1]))
print("")
print("--- adapters contents ---")
ad = ROOT / "adapters"
for d in sorted(ad.iterdir()):
    if not d.is_dir():
        continue
    print("  %s:" % d.name)
    for f in sorted(d.iterdir()):
        print("     %-26s %d B" % (f.name, f.stat().st_size))
    cfg = d / "adapter_config.json"
    if cfg.exists():
        c = json.loads(cfg.read_text(encoding="utf-8-sig"))
        print("     r=%s alpha=%s targets=%s"
              % (c.get("r"), c.get("lora_alpha"),
                 c.get("target_modules")))
        print("     base=%s" % c.get("base_model_name_or_path"))
print("")
print("--- finance routing in core_v2 ---")
cv = (ROOT / "scripts" / "core_v2.py").read_bytes().decode("utf-8-sig")
for i, ln in enumerate(cv.splitlines()):
    if "romul-finance" in ln or "core_coding" in ln:
        print("  %d: %s" % (i + 1, ln.strip()[:110]))
print("")
print("C2 DONE")
