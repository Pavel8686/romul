import json, re, hashlib
from pathlib import Path
from collections import Counter

F = Path(r"G:\Romul\data\replay_buffer.jsonl")
rows = []
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            rows.append(json.loads(line))
        except Exception:
            pass

print("=" * 72)
print("АУДИТ ДАТАСЕТА ПЕРЕД ЭКСПОРТОМ")
print("=" * 72)

by_cat = {}
for r in rows:
    by_cat.setdefault((r.get("category") or "?").lower(), []).append(r)

ISIN = re.compile(r"\bRU[A-Z0-9]{10}\b")
VOLATILE = re.compile(r"(последняя цена|текущая цена|LAST|котировк|на \d{2}\.\d{2}\.\d{4})", re.I)

total_uniq = 0
for cat, rs in sorted(by_cat.items()):
    h = Counter(hashlib.sha256(r.get("task","").encode("utf-8")).hexdigest() for r in rs)
    uniq = len(h)
    total_uniq += uniq
    nocode = sum(1 for r in rs if not (r.get("code") or "").strip())
    noans = sum(1 for r in rs if not (r.get("answer") or "").strip())
    unver = sum(1 for r in rs if not r.get("verified"))
    isin = sum(1 for r in rs if ISIN.search(r.get("task","") + r.get("answer","")))
    vol = sum(1 for r in rs if VOLATILE.search(r.get("task","")))
    print("\n%s: записей %d | уникальных %d | дублей %d" % (cat, len(rs), uniq, len(rs)-uniq))
    print("   без кода: %d | без ответа: %d | не verified: %d" % (nocode, noans, unver))
    print("   с ISIN: %d | с волатильными формулировками: %d" % (isin, vol))
    if len(rs) - uniq > 0:
        print("   топ повторов:", [c for _, c in h.most_common(3)])

print("\n" + "=" * 72)
print("ВСЕГО записей: %d | уникальных: %d | дублей: %d"
      % (len(rows), total_uniq, len(rows)-total_uniq))

# пригодные для LoRA: verified + есть код + без волатильных фактов
good = []
for r in rows:
    if not r.get("verified"):
        continue
    if not (r.get("code") or "").strip():
        continue
    if ISIN.search(r.get("task","") + r.get("answer","")):
        continue
    good.append(r)
gh = {}
for r in good:
    k = hashlib.sha256(r.get("task","").encode("utf-8")).hexdigest()
    if k not in gh:
        gh[k] = r
print("\nПРИГОДНЫХ для LoRA (verified + код + без ISIN, дедуп): %d" % len(gh))
cc = Counter((r.get("category") or "?").lower() for r in gh.values())
for c, n in cc.most_common():
    print("   %-12s %d" % (c, n))

chars = sum(len(r.get("task","")) + len(r.get("code","")) for r in gh.values())
print("\nобъём текста: %.1f МБ (~%.0f тыс. токенов)" % (chars/1e6, chars/3.5/1000))
