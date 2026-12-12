from pathlib import Path
import json, re
from collections import Counter
from datetime import datetime, timezone

F = Path(r"G:\Romul\data\replay_buffer.jsonl")
traces = []
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        if (r.get("category") or "").lower() != "market":
            continue
        # извлекаем kind из ###ORACLE### внутри task
        kind = r.get("kind") or "?"
        if kind == "?" or kind is None:
            m = re.search(r"###ORACLE###(.*)", r.get("task", ""))
            if m:
                try:
                    kind = json.loads(m.group(1)).get("kind", "?")
                except Exception:
                    kind = "?"
        traces.append({"kind": kind,
                       "verified": bool(r.get("verified")),
                       "fitness": r.get("fitness"),
                       "ts": r.get("timestamp", 0)})

print("=" * 70)
print(f"Всего market трейсов: {len(traces)}")

kinds = Counter(t["kind"] for t in traces)
verified = sum(1 for t in traces if t["verified"])
fitness = [t["fitness"] for t in traces if isinstance(t["fitness"], (int, float))]

print(f"Verified: {verified}/{len(traces)} ({100*verified/len(traces):.1f}%)")
if fitness:
    print(f"Fitness: min={min(fitness):.2f} avg={sum(fitness)/len(fitness):.2f} max={max(fitness):.2f}")

print("\nПокрытие видов (цель - все 10, каждый >= 10 трейсов):")
expected = {"total_return_net","dividend_yield","cagr","bond_price",
            "bond_dirty_price","bond_coupon_tax","bond_net_profit",
            "bond_price_for_yield","breakeven_default_prob","bond_xirr_simple"}
for k in sorted(expected):
    cnt = kinds.get(k, 0)
    mark = "✓" if cnt >= 10 else " " if cnt > 0 else "✗"
    print(f"  {mark} {k:<28} {cnt}")

missing = expected - set(kinds.keys())
if missing:
    print(f"\n⚠️ Отсутствуют виды: {missing}")
else:
    print("\n✅ Все 10 видов покрыты")

# свежие трейсы (последние 24ч)
now = datetime.now().timestamp()
fresh = [t for t in traces if t["ts"] and (now - t["ts"]) < 86400]
print(f"\nТрейсов за последние 24ч: {len(fresh)}")
print(f"Из них новых (после вчерашних 66): {len(fresh) - 30 if len(fresh) > 30 else 0}")

# последний лог
logs = sorted(Path(r"G:\Romul\logs").glob("market_night_v2_*.log"))
if logs:
    last = logs[-1]
    txt = last.read_text(encoding="utf-8", errors="replace")
    errs = [l for l in txt.split("\n") if "ERROR" in l.upper() and "error: 0" not in l.lower()]
    print(f"\nЛог: {last.name}, размер {len(txt)//1024} КБ")
    print(f"Строк с ERROR: {len(errs)}")
    for e in errs[:3]:
        print(f"  {e.strip()[:120]}")
