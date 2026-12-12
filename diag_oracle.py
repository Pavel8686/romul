from pathlib import Path
import json, re

S = Path(r"G:\Romul\scripts")
ROOT = Path(r"G:\Romul")

def outline(name, limit=60):
    p = S / name
    print("=" * 68)
    print("FILE:", name, "| exists:", p.exists())
    if not p.exists():
        return
    txt = p.read_text(encoding="utf-8-sig", errors="replace")
    lines = txt.split("\n")
    print("lines:", len(lines))
    print("-- defs / classes --")
    for i, l in enumerate(lines, 1):
        if re.match(r"\s*(def |class )", l):
            print("  %4d: %s" % (i, l.strip()[:100]))
    print("-- ключевые слова (ground truth / verify / random / llm) --")
    kw = ("ground_truth", "expected", "correct", "verify", "oracle", "random",
          "randint", "uniform", "generate", "ask_llm", "query_llm", "cloud")
    shown = 0
    for i, l in enumerate(lines, 1):
        low = l.lower()
        if any(k in low for k in kw) and shown < limit:
            print("  %4d: %s" % (i, l.strip()[:110]))
            shown += 1

outline("market_oracle.py")
outline("market_data.py", limit=25)

print("=" * 68)
print("MARKET TRACES: первые 3 целиком (обрезано до 700 симв)")
f = ROOT / "data" / "replay_buffer.jsonl"
n = 0
with f.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        c = str(r.get("category") or r.get("domain") or "")
        if "market" in c.lower():
            n += 1
            print("\n--- trace %d ---" % n)
            print(json.dumps(r, ensure_ascii=False)[:700])
            if n >= 3:
                break

print("\n" + "=" * 68)
print("AUTO_LEARN_LOOP: как вызывается market")
p = S / "auto_learn_loop.py"
if p.exists():
    for i, l in enumerate(p.read_text(encoding="utf-8-sig", errors="replace").split("\n"), 1):
        if "market" in l.lower():
            print("  %4d: %s" % (i, l.strip()[:110]))
