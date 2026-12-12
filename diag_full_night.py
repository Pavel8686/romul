from pathlib import Path
import json

ROOT = Path(r"G:\Romul")
LOGS = ROOT / "logs"

print("=" * 72)
print("ПОЛНЫЙ ЛОГ ПОСЛЕДНЕЙ НОЧИ")
print("=" * 72)

logs = sorted(LOGS.glob("market_night_*.log"))
if not logs:
    print("Логи не найдены")
    exit(1)

last_log = logs[-1]
print(f"Файл: {last_log.name}")
print(f"Размер: {last_log.stat().st_size} байт")

txt = last_log.read_text(encoding="utf-8", errors="replace")
lines = [l for l in txt.split("\n") if l.strip()]

print(f"\nВсего строк: {len(lines)}")
print(f"\nПервые 10 строк:")
for l in lines[:10]:
    print(f"  {l[:120]}")

print(f"\nСтроки с 'market':")
market_lines = [l for l in lines if "market" in l.lower()]
for l in market_lines[:10]:
    print(f"  {l[:120]}")
print(f"  ... всего {len(market_lines)} строк")

print(f"\nСтроки с 'ERROR' или 'FAIL':")
err_lines = [l for l in lines if "error" in l.lower() or "fail" in l.lower()]
for l in err_lines[:5]:
    print(f"  {l[:120]}")
print(f"  ... всего {len(err_lines)} строк")

print("\n" + "=" * 72)
print("СТРУКТУРА ТРЕЙСОВ (первые 3 market)")
print("=" * 72)

F = ROOT / "data" / "replay_buffer.jsonl"
if not F.exists():
    print("replay_buffer не найден")
    exit(1)

n = 0
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        if (r.get("category") or "").lower() == "market":
            n += 1
            print(f"\n--- трейс {n} ---")
            print(json.dumps(r, ensure_ascii=False, indent=2)[:600])
            if n >= 3:
                break

print("\n" + "=" * 72)
print("КАК auto_learn_loop вызывает evolve_branch")
print("=" * 72)

S = ROOT / "scripts" / "auto_learn_loop.py"
if S.exists():
    txt = S.read_text(encoding="utf-8", errors="replace").split("\n")
    for i, l in enumerate(txt, 1):
        low = l.lower()
        if any(k in low for k in ("evolve_branch", "market", "no_market", "category")):
            print(f"{i:4d}: {l.strip()[:110]}")
else:
    print("auto_learn_loop.py не найден")
