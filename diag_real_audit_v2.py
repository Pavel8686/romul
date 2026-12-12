import re, json, hashlib
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")

def read_log(p):
    raw = p.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace"), "utf-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return raw.decode("utf-8-sig", errors="replace"), "utf-8-sig"
    if b"\x00" in raw[:400]:
        return raw.decode("utf-16-le", errors="replace"), "utf-16-le"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1251", errors="replace"), "cp1251"

logs = sorted(Path(r"G:\Romul\logs").glob("market_real_*.log"))
p = logs[-1]
txt, enc = read_log(p)
print("лог: %s | кодировка: %s | байт: %d" % (p.name, enc, p.stat().st_size))

cyc = re.findall(r"market: verified=(\d+) failed=(\d+) \((\d+)s\)", txt)
print("найдено циклов: %d" % len(cyc))
tot_v = tot_f = 0
for i, (v, f, s) in enumerate(cyc, 1):
    print("  цикл %2d: verified=%s failed=%s time=%ss" % (i, v, f, s))
    tot_v += int(v); tot_f += int(f)
zero = sum(1 for _, _, s in cyc if int(s) == 0)
real = sum(1 for _, _, s in cyc if int(s) > 0)
print("итого: verified=%d failed=%d | реальных циклов=%d нулевых=%d" % (tot_v, tot_f, real, zero))

seqs = re.findall(r"\(seq=(\d+)\)", txt)
print("seq в засеве:", seqs)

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

h = Counter(hashlib.sha256(r.get("task","").encode("utf-8")).hexdigest() for r in rows)
kinds = Counter(); bad = 0
for r in rows:
    k = kind_of(r.get("task",""))
    if k: kinds[k] += 1
    else: bad += 1

expected = {"total_return_net","dividend_yield","cagr","bond_price",
            "bond_dirty_price","bond_coupon_tax","bond_net_profit",
            "bond_price_for_yield","breakeven_default_prob","bond_xirr_simple"}

gates = {
  "no_duplicates": len(rows) == len(h),
  "no_broken_payload": bad == 0,
  "all_10_kinds": set(kinds.keys()) == expected,
  "each_ge_10": all(kinds.get(k,0) >= 10 for k in expected),
  "cycles_parsed": len(cyc) == 10,
  "no_zero_cycles": zero == 0 and real == 10,
  "seq_monotonic": len(seqs) == 10 and all(int(seqs[i]) < int(seqs[i+1]) for i in range(len(seqs)-1)),
  "all_verified": tot_v == 100 and tot_f == 0,
}
print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)
print("\nИТОГ:", "контур обучения закрыт" if all(gates.values()) else "осталась проблема")
