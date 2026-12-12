import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
report = json.loads((ROOT / "data" / "auto_learn_report.json").read_text(encoding="utf-8"))
cycles = report.get("cycles", [])
print("=" * 70)
print("ИТОГ ДЛИТЕЛЬНОГО ЦИКЛА")
print("=" * 70)
print(f"Всего циклов: {len(cycles)}")
print(f"Время: {report.get('total_elapsed_seconds', 0) / 60:.1f} мин")
if cycles:
    last = cycles[-1]
    print(f"\nПоследний цикл:")
    print(f"  Replay: {last.get('replay')}")
    print(f"  Tree coding: {last.get('tree_coding')}")
    print(f"  Tree finance: {last.get('tree_finance')}")
    print(f"  Request queue: {last.get('request_queue')}")
    print(f"\nДинамика verified по циклам:")
    for i, c in enumerate(cycles, 1):
        tc = c.get('tree_coding', {})
        tf = c.get('tree_finance', {})
        print(f"  Цикл {i}: coding verified={tc.get('verified', 0)}, finance verified={tf.get('verified', 0)}")
else:
    print("Циклов нет в отчёте")
