from pathlib import Path
import json
from collections import Counter
from datetime import datetime

F = Path(r"G:\Romul\data\replay_buffer.jsonl")
if not F.exists():
    print("replay_buffer not found")
    exit(1)

traces = []
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        if (r.get("category") or "").lower() == "market":
            traces.append(r)

print("=" * 68)
print(f"Market трейсов всего: {len(traces)}")
print("=" * 68)

# Покрытие видов
kinds = Counter()
fitness = []
verified = 0
failed = 0
for t in traces:
    kind = t.get("kind") or "?"
    kinds[kind] += 1
    if t.get("verified"):
        verified += 1
    else:
        failed += 1
    f = t.get("fitness")
    if f is not None:
        fitness.append(f)

print("\nПокрытие видов (ожидаем все 10):")
for k, cnt in sorted(kinds.items(), key=lambda x: -x[1]):
    mark = "✓" if cnt >= 3 else " "
    print(f"  {mark} {k:<28} {cnt}")

print(f"\nVerified: {verified}/{len(traces)} ({100*verified/len(traces):.1f}%)")
print(f"Failed: {failed}/{len(traces)}")
if fitness:
    print(f"Fitness: min={min(fitness):.2f} avg={sum(fitness)/len(fitness):.2f} max={max(fitness):.2f}")

# Новые трейсы за ночь (последние 10)
print("\n" + "=" * 68)
print("Последние 10 трейсов (должны быть свежими):")
for t in traces[-10:]:
    kind = t.get("kind") or "?"
    ts = t.get("timestamp", 0)
    dt = datetime.fromtimestamp(ts).strftime("%m-%d %H:%M") if ts else "?"
    v = "✓" if t.get("verified") else "✗"
    f = t.get("fitness", "?")
    print(f"  {dt} {v} {kind:<24} fitness={f}")

# Проверка на ошибки в логе
logs = sorted(Path(r"G:\Romul\logs").glob("market_night_*.log"))
if logs:
    last_log = logs[-1]
    print(f"\n" + "=" * 68)
    print(f"Последний лог: {last_log.name}")
    txt = last_log.read_text(encoding="utf-8", errors="replace")
    lines = [l for l in txt.strip().split("\n") if l.strip()]
    
    # Считаем verified/failed из лога
    v_count = sum(1 for l in lines if "verified=" in l)
    f_count = sum(1 for l in lines if "failed=" in l and "failed=0" not in l)
    print(f"Строк с verified=: {v_count}")
    print(f"Строк с failed>0: {f_count}")
    
    # Последние 5 строк
    print("\nПоследние 5 строк лога:")
    for l in lines[-5:]:
        print(f"  {l[:100]}")
    
    # Ищем ошибки
    errors = [l for l in lines if "ERROR" in l.upper() or "FAIL" in l.upper() or "exception" in l.lower()]
    if errors:
        print(f"\n⚠️ Найдено {len(errors)} строк с ошибками (первые 3):")
        for e in errors[:3]:
            print(f"  {e[:100]}")
    else:
        print("\n✅ Ошибок не найдено")
else:
    print("\nЛоги не найдены")
