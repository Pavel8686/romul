import json, re
from pathlib import Path
from collections import defaultdict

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
print("1. ДЛИНА task ПО ВИДАМ + ПРИЗНАК ОБРЕЗКИ")
print("=" * 70)
by = defaultdict(list)
for r in rows:
    t = r.get("task", "")
    m = re.search(r"def (\w+)\(", t)
    name = m.group(1) if m else "?"
    by[name].append(t)

for name, ts in sorted(by.items()):
    t = ts[0]
    has = "###ORACLE###" in t
    print("  %-24s n=%3d len=%4d marker=%s" % (name, len(ts), len(t), has))
    print("      хвост: ...%s" % t[-70:].replace("\n", " "))

print("\n" + "=" * 70)
print("2. ПОИСК ОБРЕЗКИ В КОДЕ")
print("=" * 70)
pats = ("[:500]", "[:400]", "[:300]", "[:200]", "[:600]", "[:800]", "[:1000]",
        "truncate", "max_len", "MAX_LEN", "task[:", "text[:")
for p in sorted((ROOT / "scripts").glob("*.py")):
    if p.name.startswith("_") or p.name.startswith("patch"):
        continue
    try:
        lines = p.read_text(encoding="utf-8-sig", errors="replace").split("\n")
    except Exception:
        continue
    for i, l in enumerate(lines, 1):
        if any(k in l for k in pats):
            low = l.lower()
            if any(w in low for w in ("task", "text", "prompt", "question", "hypo")):
                print("  %s:%d  %s" % (p.name, i, l.strip()[:100]))

print("\n" + "=" * 70)
print("3. УНИКАЛЬНЫЕ ЗАДАЧИ (что реально выучено)")
print("=" * 70)
seen = {}
for r in rows:
    t = r.get("task", "")
    if t not in seen:
        seen[t] = r
print("уникальных:", len(seen))
for t in seen:
    m = re.search(r"def (\w+)\(", t)
    print("  %-24s len=%4d marker=%s" % (m.group(1) if m else "?", len(t), "###ORACLE###" in t))
