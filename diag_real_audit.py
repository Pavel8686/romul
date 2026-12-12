import json, re, hashlib
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
F = ROOT / "data" / "replay_buffer.jsonl"

rows = []
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        if (r.get("category") or "").lower() == "market":
            rows.append(r)

def kind_of(t):
    m = re.search(r"###ORACLE###\s*(\{.*)", t, re.DOTALL)
    if not m: return None
    try: return json.loads(m.group(1).splitlines()[0]).get("kind")
    except Exception: return None

hashes = Counter(hashlib.sha256(r.get("task","").encode("utf-8")).hexdigest() for r in rows)
kinds = Counter()
bad = 0
for r in rows:
    k = kind_of(r.get("task",""))
    if k: kinds[k] += 1
    else: bad += 1

expected = {"total_return_net","dividend_yield","cagr","bond_price",
            "bond_dirty_price","bond_coupon_tax","bond_net_profit",
            "bond_price_for_yield","breakeven_default_prob","bond_xirr_simple"}

print("=" * 70)
print("market записей: %d | уникальных задач: %d | дублей: %d"
      % (len(rows), len(hashes), len(rows)-len(hashes)))
print("битых payload: %d" % bad)
print("\nпокрытие (цель: каждый >= 10):")
for k in sorted(expected):
    c = kinds.get(k, 0)
    print("  %s %-26s %d" % ("OK " if c >= 10 else ("-- " if c else "NO "), k, c))

# тайминги из лога
logs = sorted(Path(r"G:\Romul\logs").glob("market_real_*.log"))
zero = 0; nonzero = 0
if logs:
    txt = logs[-1].read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r"market: verified=(\d+) failed=(\d+) \((\d+)s\)", txt):
        if int(m.group(3)) == 0: zero += 1
        else: nonzero += 1
    print("\nлог: %s" % logs[-1].name)
    print("циклов с реальным временем: %d | с 0s: %d" % (nonzero, zero))

gates = {
  "no_duplicates": len(rows) == len(hashes),
  "no_broken_payload": bad == 0,
  "all_10_kinds": set(kinds.keys()) == expected,
  "each_ge_10": all(kinds.get(k,0) >= 10 for k in expected),
  "no_zero_cycles": zero == 0 and nonzero > 0,
}
print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)
print("\nитог:", "обучение реально" if all(gates.values()) else "есть проблема, разбираем")
