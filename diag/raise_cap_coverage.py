try:
    import _tee
except Exception:
    pass
import sys
import re
import json
from pathlib import Path
from collections import Counter
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("RAISE REPLAY CAP + PROPER SPEC COVERAGE")
print("=" * 70)
p = ROOT / "scripts" / "replay_buffer.py"
src = p.read_text(encoding="utf-8-sig")
if "max_size=50000" in src:
    print("cap already raised")
else:
    old = "def __init__(self, path=None, max_size=1000):"
    new = "def __init__(self, path=None, max_size=50000):"
    if old not in src:
        print("ABORT: signature not found")
        raise SystemExit(2)
    src = src.replace(old, new)
    compile(src, str(p), "exec")
    bak = p.with_suffix(".py.bak.cap")
    if not bak.exists():
        bak.write_bytes(p.read_bytes())
    p.write_text(src, encoding="utf-8")
    print("cap 1000 -> 50000, backup:", bak.name)
from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
print("max_size now:", rb.max_size, "| items:", len(rb.items))
from scripts.strong_test_generator import SPECS, TASKS
rev = {}
for k, v in TASKS.items():
    rev[v.strip()] = k


def spec_of(task):
    t = str(task).strip()
    if t in rev:
        return rev[t]
    low = t.lower()
    for k, sp in SPECS.items():
        try:
            if re.search(sp["alias"], low):
                return k
        except Exception:
            pass
    return "freeform"


seen = set()
uniq = []
for x in rb.items:
    if x.get("verified") is not True:
        continue
    k = (str(x.get("task", "")).strip(), str(x.get("answer", "")).strip())
    if k in seen or not k[0] or not k[1]:
        continue
    seen.add(k)
    uniq.append(x)
cod = [x for x in uniq if x.get("category") == "coding"]
fin = [x for x in uniq if x.get("category") == "finance"]
cs = Counter(spec_of(x.get("task", "")) for x in cod)
print("")
print("--- coding coverage (routed) ---")
print("unique coding:", len(cod), "| distinct specs:", len(cs))
for k, v in cs.most_common():
    print("   %-28s %d" % (k, v))
HOLD_C = ["binary_search", "chunk_list", "is_balanced",
          "longest_common_prefix", "merge_sort", "quicksort",
          "second_largest", "sieve_of_eratosthenes"]
HOLD_F = ["quantity_velocity", "gdp_deflator", "lfpr"]
print("")
print("--- split projection ---")
tr_c = [x for x in cod if spec_of(x.get("task", "")) not in HOLD_C]
ev_c = [x for x in cod if spec_of(x.get("task", "")) in HOLD_C]
tr_f = [x for x in fin if str(x.get("kind")) not in HOLD_F]
ev_f = [x for x in fin if str(x.get("kind")) in HOLD_F]
print("train coding:", len(tr_c), "| eval coding:", len(ev_c))
print("train finance:", len(tr_f), "| eval finance:", len(ev_f))
print("TRAIN total:", len(tr_c) + len(tr_f))
print("EVAL total:", len(ev_c) + len(ev_f))
n = len(tr_c) + len(tr_f)
tok = int(n * 77.3)
print("")
print("--- capacity on projected train ---")
print("rows %d | est tokens %d" % (n, tok))
for name, pc in [("r2 attn", 1261568), ("r4 attn", 2523136),
                 ("r8 attn", 5046272)]:
    print("   %-9s %.1f params/token" % (name, pc / max(tok, 1)))
print("")
print("DONE")
