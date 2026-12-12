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

print("=" * 70)
print("1. ДУБЛИКАТЫ")
print("=" * 70)
h = Counter(hashlib.sha256(r.get("task","").encode("utf-8")).hexdigest() for r in rows)
uniq = len(h)
print("всего market трейсов:", len(rows))
print("уникальных task:", uniq)
print("дублей:", len(rows) - uniq)
print("топ повторов:", [c for _, c in h.most_common(5)])

print("\n" + "=" * 70)
print("2. ВСЕ kind, включая неопознанные")
print("=" * 70)
kinds = Counter()
unknown_samples = []
for r in rows:
    task = r.get("task","")
    m = re.search(r"###ORACLE###\s*(\{.*)", task, re.DOTALL)
    k = None
    if m:
        try:
            k = json.loads(m.group(1).splitlines()[0]).get("kind")
        except Exception:
            k = "PARSE_ERR"
    if not k:
        k = "NO_MARKER"
        if len(unknown_samples) < 3:
            unknown_samples.append(task[:220])
    kinds[k] += 1
for k, c in kinds.most_common():
    print("  %-26s %d" % (k, c))
for s in unknown_samples:
    print("\n  NO_MARKER sample:", s.replace("\n"," ")[:200])

print("\n" + "=" * 70)
print("3. ПОИСК ТРЁХ ПРОПАВШИХ ВИДОВ ПО СЫРОМУ ТЕКСТУ")
print("=" * 70)
for name in ("bond_net_profit", "bond_price_for_yield", "breakeven_default_prob"):
    hits = [r for r in rows if name in r.get("task","")]
    print("  %-24s найдено в task: %d" % (name, len(hits)))
    if hits:
        t = hits[0]
        print("     verified=%s fitness=%s" % (t.get("verified"), t.get("fitness")))
        print("     task[:200]:", t.get("task","")[:200].replace("\n"," "))
        print("     code[:160]:", (t.get("code") or "")[:160].replace("\n"," "))

print("\n" + "=" * 70)
print("4. МЕХАНИЗМ ДЕДУПА В evolution_engine")
print("=" * 70)
pe = ROOT / "scripts" / "evolution_engine.py"
lines = pe.read_text(encoding="utf-8-sig", errors="replace").split("\n")
for i, l in enumerate(lines, 1):
    low = l.lower()
    if any(k in low for k in ("dedup", "duplicate", "seen", "cache", "_hash", "already")):
        print("%4d: %s" % (i, l.strip()[:110]))
