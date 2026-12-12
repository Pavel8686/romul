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
print("REPLAY CAP AUDIT")
print("=" * 70)
rbp = ROOT / "scripts" / "replay_buffer.py"
lines = rbp.read_text(encoding="utf-8-sig").splitlines()
print("--- lines with cap / trim logic ---")
KEY = ["max_size", "maxlen", "max_items", "cap", "1000",
       "pop(0)", "del self.items", "self.items[", "trim", "evict"]
for i, ln in enumerate(lines):
    low = ln.lower()
    if any(k.lower() in low for k in KEY):
        print("%4d: %s" % (i + 1, ln.rstrip()))
print("")
print("--- current buffer composition ---")
from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
items = rb.items
print("total:", len(items))
ver = [x for x in items if x.get("verified") is True]
leg = [x for x in items if x.get("verified") is not True]
print("verified:", len(ver), "| legacy(no flag):", len(leg))
print("by category (all):", dict(Counter(x.get("category") for x in items)))
print("by category (verified):",
      dict(Counter(x.get("category") for x in ver)))
seen = set()
uniq = []
for x in ver:
    k = (str(x.get("task", "")).strip(), str(x.get("answer", "")).strip())
    if k in seen:
        continue
    seen.add(k)
    uniq.append(x)
print("unique verified pairs:", len(uniq))
print("unique by category:", dict(Counter(x.get("category") for x in uniq)))
print("")
print("--- spec coverage vs train_v5 ---")
old = set()
p = ROOT / "data" / "sft" / "train_v5.jsonl"
if p.exists():
    for ln in p.read_text(encoding="utf-8-sig").splitlines():
        if ln.strip():
            r = json.loads(ln)
            if r.get("category") == "coding":
                old.add(str(r.get("spec")))
now = set()
for x in uniq:
    if x.get("category") == "coding":
        now.add(str(x.get("kind") or x.get("spec")))
print("coding specs in train_v5:", len(old))
print("coding kinds in buffer now:", len(now))
lost = sorted(old - now)
print("LOST specs:", len(lost), lost)
print("")
print("--- finance kinds now ---")
fk = Counter(str(x.get("kind")) for x in uniq
             if x.get("category") == "finance")
for k, v in fk.most_common():
    print("   %-30s %d" % (k, v))
print("")
n = len(uniq)
tok = int(n * 77.3)
print("--- capacity projection ---")
print("unique rows: %d | est supervised tokens: %d" % (n, tok))
for name, pcount in [("r2 attn", 1261568), ("r4 attn", 2523136),
                     ("r8 attn", 5046272), ("r8 all7", 20185088)]:
    print("   %-9s %.1f params/token" % (name, pcount / max(tok, 1)))
print("")
print("AUDIT DONE")
