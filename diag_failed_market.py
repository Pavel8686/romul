from pathlib import Path
import json

ROOT = Path(r"G:\Romul")

# 1. Смотрим авто-отчёт
print("=" * 72)
print("1. auto_learn_report.json - структура")
print("=" * 72)
rp = ROOT / "data" / "auto_learn_report.json"
if rp.exists():
    data = json.loads(rp.read_text(encoding="utf-8"))
    print("ключи:", list(data.keys()))
    cycles = data.get("cycles", [])
    print("циклов в отчёте:", len(cycles))
    if cycles:
        last = cycles[-1]
        print("\nПоследний цикл:")
        print("  market:", json.dumps(last.get("market", {}), ensure_ascii=False)[:200])
        print("  market_error:", last.get("market_error", "нет"))
        print("  retry_market:", json.dumps(last.get("retry_market", {}), ensure_ascii=False)[:200])

# 2. Смотрим очередь запросов (там могут быть причины отказа)
print("\n" + "=" * 72)
print("2. RequestQueue - последние 5 записей")
print("=" * 72)
try:
    import sys
    sys.path.insert(0, str(ROOT))
    from scripts.evolution_engine import RequestQueue
    rq = RequestQueue()
    items = rq.items if hasattr(rq, "items") else []
    print("всего в очереди:", len(items))
    for it in items[-5:]:
        print("  -", json.dumps(it, ensure_ascii=False)[:150])
except Exception as e:
    print("ошибка:", type(e).__name__, str(e)[:120])

# 3. Смотрим трейсы с fitness < 1 или без verified
print("\n" + "=" * 72)
print("3. Тревожные трейсы (failed или fitness<1)")
print("=" * 72)
F = ROOT / "data" / "replay_buffer.jsonl"
bad = []
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        if (r.get("category") or "").lower() != "market":
            continue
        if not r.get("verified") or (r.get("fitness") or 1.0) < 1.0:
            bad.append(r)

print(f"тревожных трейсов: {len(bad)}")
for b in bad[:3]:
    print("  -", json.dumps(b, ensure_ascii=False)[:200])
