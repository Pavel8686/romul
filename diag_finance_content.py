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

fin = [r for r in rows if (r.get("category") or "").lower() == "finance"]
nocode = [r for r in fin if not (r.get("code") or "").strip()]

print("=" * 72)
print("FINANCE БЕЗ КОДА: %d записей" % len(nocode))
print("=" * 72)

print("\nраспределение по source:")
for s, c in Counter(r.get("source","?") for r in nocode).most_common():
    print("   %-20s %d" % (s, c))

print("\nраспределение по kind:")
for s, c in Counter(str(r.get("kind")) for r in nocode).most_common(8):
    print("   %-20s %d" % (s, c))

print("\nдлина answer:")
lens = sorted(len(r.get("answer","")) for r in nocode)
if lens:
    print("   min=%d  median=%d  max=%d" % (lens[0], lens[len(lens)//2], lens[-1]))
    print("   короче 50 симв: %d" % sum(1 for l in lens if l < 50))
    print("   длиннее 200 симв: %d" % sum(1 for l in lens if l > 200))

print("\n" + "=" * 72)
print("ПРИМЕРЫ (3 уникальных, task + answer)")
print("=" * 72)
seen = set(); shown = 0
for r in nocode:
    t = r.get("task","")
    h = hashlib.sha256(t.encode()).hexdigest()
    if h in seen: continue
    seen.add(h); shown += 1
    print("\n--- пример %d (source=%s) ---" % (shown, r.get("source")))
    print("TASK  :", t[:260].replace("\n"," "))
    print("ANSWER:", (r.get("answer") or "")[:400].replace("\n"," "))
    print("verified=%s fitness=%s" % (r.get("verified"), r.get("fitness")))
    if shown >= 3: break

print("\n" + "=" * 72)
print("ПЕРЕСЧЁТ ПРИГОДНЫХ (verified + непустой answer, дедуп, без ISIN)")
print("=" * 72)
ISIN = re.compile(r"\bRU[A-Z0-9]{10}\b")
good = {}
for r in rows:
    if not r.get("verified"): continue
    ans = (r.get("answer") or "").strip()
    if len(ans) < 20: continue
    blob = r.get("task","") + ans
    if ISIN.search(blob): continue
    h = hashlib.sha256(r.get("task","").encode()).hexdigest()
    if h not in good: good[h] = r

cc = Counter((r.get("category") or "?").lower() for r in good.values())
print("всего пригодных: %d" % len(good))
for c, n in cc.most_common():
    print("   %-12s %d" % (c, n))
chars = sum(len(r.get("task","")) + len(r.get("answer","")) for r in good.values())
print("\nобъём: %.2f МБ (~%.0f тыс. токенов)" % (chars/1e6, chars/3.5/1000))

withcode = sum(1 for r in good.values() if (r.get("code") or "").strip())
print("из них с кодом: %d | текстовых: %d" % (withcode, len(good)-withcode))
