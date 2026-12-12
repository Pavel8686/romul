import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
finance_traces = [t for t in rb.items if t.get("category") == "finance"]
print(f"Всего трейсов finance: {len(finance_traces)}")

# Правильная проверка: смотрим на поле kind
formula_traces = [t for t in finance_traces if str(t.get("kind", "")).startswith("formula_")]
print(f"Из них формул (по полю kind): {len(formula_traces)}")

if formula_traces:
    print("\nПоследние формулы в replay buffer:")
    for t in formula_traces[-3:]:
        print(f"  kind: {t.get('kind')}")
        print(f"  fitness: {t.get('fitness')}")
        print(f"  task: {t.get('task', '')[:80]}...")
else:
    print("\nФормул в replay buffer действительно нет.")
    # Проверим, есть ли вообще задачи с маркером
    macro_traces = [t for t in finance_traces if "[MACRO_TASK]" in str(t.get("task", ""))]
    print(f"Трейсов с маркером [MACRO_TASK]: {len(macro_traces)}")

print("\nD23 DONE")
