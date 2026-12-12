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
print("D25 FORMULA AUDIT")
print("=" * 70)
from scripts.replay_buffer import ReplayBuffer
from scripts.macro_oracle import MacroOracle, SPECS
mo = MacroOracle()
all_kinds = mo.kinds()
formula_kinds = [k for k in all_kinds if k.startswith("formula_")]
print("kinds total: %d | formula kinds: %d" % (len(all_kinds), len(formula_kinds)))
for k in formula_kinds:
    print("   -", k)
rb = ReplayBuffer()
fin = [t for t in rb.items if t.get("category") == "finance"]
print("\n=== 1. REPLAY: finance трейсы по kind ===")
print("всего finance:", len(fin))
cnt = Counter(str(t.get("kind")) for t in fin)
for k, v in cnt.most_common():
    print("   %-30s %d" % (k, v))
ftr = [t for t in fin if str(t.get("kind", "")).startswith("formula_")]
print("\nформульных трейсов: %d" % len(ftr))
for t in ftr[-3:]:
    print("\n   kind:", t.get("kind"))
    print("   verified:", t.get("verified"), "fitness:", t.get("fitness"))
    print("   task:", str(t.get("task", ""))[:120])
    print("   code:", str(t.get("code", ""))[:200].replace("\n", " | "))
    print("   answer:", str(t.get("answer", ""))[:200].replace("\n", " | "))
print("\n=== 2. ДЕРЕВО finance: узлы по kind и статусу ===")
tp = ROOT / "data" / "knowledge_tree" / "finance.json"
if tp.exists():
    tree = json.loads(tp.read_text(encoding="utf-8-sig"))
    nodes = tree.get("nodes", {})
    stat = Counter()
    fnode = []
    for k, v in nodes.items():
        p = mo.parse_task(str(v.get("text", ""))) or {}
        kd = str(p.get("kind"))
        st = str(v.get("status"))
        stat[(kd, st)] += 1
        if kd.startswith("formula_"):
            fnode.append((k, kd, st, float(v.get("fitness", 0))))
    print("всего узлов:", len(nodes))
    for (kd, st), v in sorted(stat.items()):
        print("   %-30s %-10s %d" % (kd, st, v))
    print("\nформульных узлов: %d" % len(fnode))
    for k, kd, st, f in fnode[:10]:
        print("   %-28s %-30s %-10s fit=%.3f" % (k[:28], kd, st, f))
else:
    print("finance.json не найден")
print("\n=== 3. fitness_finance: нет ли дублей h.code/h.answer ===")
ee = ROOT / "scripts" / "evolution_engine.py"
lines = ee.read_bytes().decode("utf-8-sig").splitlines()
for i, ln in enumerate(lines):
    s = ln.strip()
    if s.startswith("h.code") or s.startswith("h.answer"):
        print("   line %d: %s" % (i + 1, s))
print("\n=== 4. _persist_verified_to_replay: как берётся kind ===")
start = None
for i, ln in enumerate(lines):
    if "def _persist_verified_to_replay" in ln:
        start = i
        break
if start is not None:
    for j in range(start, min(len(lines), start + 45)):
        print("   %d: %s" % (j + 1, lines[j]))
print("\nD25 DONE")
