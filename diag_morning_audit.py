from pathlib import Path
import json
from collections import Counter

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
print(f"Market трейсов: {len(traces)}")
print("=" * 68)

# Покрытие видов
kinds = Counter()
fitness = []
verified = 0
for t in traces:
    kind = t.get("kind") or "?"
    kinds[kind] += 1
    if t.get("verified"):
        verified += 1
    f = t.get("fitness")
    if f is not None:
        fitness.append(f)

print("\nПокрытие видов (ожидаем все 10):")
for k, cnt in sorted(kinds.items(), key=lambda x: -x[1]):
    mark = "✓" if cnt >= 5 else " "
    print(f"  {mark} {k:<28} {cnt}")

print(f"\nVerified: {verified}/{len(traces)}")
if fitness:
    print(f"Fitness: min={min(fitness):.2f} avg={sum(fitness)/len(fitness):.2f} max={max(fitness):.2f}")

# Новые трейсы за ночь (последние 150)
print("\n" + "=" * 68)
print("Последние 5 трейсов:")
for t in traces[-5:]:
    kind = t.get("kind") or "?"
    ts = t.get("timestamp", 0)
    from datetime import datetime
    dt = datetime.fromtimestamp(ts).strftime("%H:%M:%S") if ts else "?"
    print(f"  {dt} {kind:<28} verified={t.get('verified')} fitness={t.get('fitness')}")

# Проверка на ошибки в логе
logs = sorted(Path(r"G:\Romul\logs").glob("market_night_*.log"))
if logs:
    last_log = logs[-1]
    print(f"\n" + "=" * 68)
    print(f"Последний лог: {last_log.name}")
    txt = last_log.read_text(encoding="utf-8", errors="replace")
    lines = txt.strip().split("\n")
    # Показываем последние 10 строк
    print("Последние 10 строк:")
    for l in lines[-10:]:
        print(f"  {l[:100]}")
    # Ищем ошибки
    errors = [l for l in lines if "ERROR" in l.upper() or "FAIL" in l.upper() or "exception" in l.lower()]
    if errors:
        print(f"\n⚠️ Найдено {len(errors)} строк с ошибками:")
        for e in errors[:5]:
            print(f"  {e[:100]}")
    else:
        print("\n✅ Ошибок не найдено")
