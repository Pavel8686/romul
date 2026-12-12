import _tee
import sys
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.replay_buffer import ReplayBuffer
from scripts.macro_oracle import MacroOracle
print("=" * 70)
print("D23 REPLAY FORMULA AUDIT")
print("=" * 70)
rb = ReplayBuffer()
fin = [x for x in rb.items if x.get("category") == "finance"]
print(f"finance трейсов всего: {len(fin)}")
formula_traces = []
numeric_traces = []
legacy_traces = []
for t in fin:
    task_text = t.get("task", "")
    answer = t.get("answer", "")
    code = t.get("code", "")
    if "[MACRO_TASK]" in task_text and '"type": "formula"' in task_text:
        formula_traces.append(t)
    elif "[MACRO_TASK]" in task_text:
        numeric_traces.append(t)
    else:
        legacy_traces.append(t)
print(f"  формульных: {len(formula_traces)}")
print(f"  числовых:   {len(numeric_traces)}")
print(f"  legacy:     {len(legacy_traces)}")
print()
if formula_traces:
    print("--- последний формульный трейс ---")
    last = formula_traces[-1]
    print(json.dumps(last, ensure_ascii=False, indent=2)[:800])
else:
    print("Формульных трейсов НЕТ в replay")
    print("Причина: формулы прошли как verified, но _persist_verified")
    print("мог не сохранить код/ответ")
print()
print("--- примеры числовых (последние 3) ---")
for t in numeric_traces[-3:]:
    kind = t.get("kind", "?")
    fit = t.get("fitness", 0)
    ans = str(t.get("answer", ""))[:80]
    print(f"  {kind:24s} fit={fit:.3f} ans={ans}")
print()
print("--- legacy (первые 3) ---")
for t in legacy_traces[:3]:
    keys = list(t.keys())[:6]
    print(f"  keys={keys}")
print()
print("D23 DONE")
