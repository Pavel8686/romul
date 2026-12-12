from pathlib import Path
import json

ROOT = Path(r"G:\Romul")

print("=" * 72)
print("1. auto_learn_loop.py: определение have_docker и вызовы веток")
print("=" * 72)
S = ROOT / "scripts" / "auto_learn_loop.py"
txt = S.read_text(encoding="utf-8-sig", errors="replace").split("\n")
for i, l in enumerate(txt, 1):
    low = l.lower()
    if any(k in low for k in ("docker", "no_market", "have_", "def log", "no-finance", "no-coding")):
        print(f"{i:4d}: {l.rstrip()[:110]}")

print("\n" + "=" * 72)
print("2. auto_learn_loop.py: строки 95-175 (блок веток целиком)")
print("=" * 72)
for i in range(94, min(175, len(txt))):
    print(f"{i+1:4d}: {txt[i].rstrip()[:110]}")

print("\n" + "=" * 72)
print("3. Извлечение kind из трейсов (парсинг ###ORACLE###)")
print("=" * 72)
F = ROOT / "data" / "replay_buffer.jsonl"
import re
from collections import Counter
kinds_top = Counter()
kinds_inner = Counter()
fresh = 0
import time
now = time.time()
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        if (r.get("category") or "").lower() != "market":
            continue
        kinds_top[r.get("kind") or "NULL"] += 1
        m = re.search(r"###ORACLE###(.*)", r.get("task", ""))
        if m:
            try:
                p = json.loads(m.group(1))
                kinds_inner[p.get("kind", "?")] += 1
            except Exception:
                kinds_inner["PARSE_ERR"] += 1
        ts = r.get("timestamp", 0)
        if ts and (now - ts) < 86400:
            fresh += 1

print("kind верхнего уровня:", dict(kinds_top))
print("kind внутри ORACLE:", dict(kinds_inner))
print(f"трейсов за последние 24ч: {fresh}")
