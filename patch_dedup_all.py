# -*- coding: utf-8 -*-
import json, hashlib, shutil, sys
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict

ROOT = Path(r"G:\Romul")
F = ROOT / "data" / "replay_buffer.jsonl"
BK = ROOT / "_backup_patch" / ("replay_buffer_dedup_all_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".jsonl")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

rows, raw_bad = [], 0
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            raw_bad += 1

before = Counter((r.get("category") or "?").lower() for r in rows)
print("до:", dict(before), "| непарсящихся строк:", raw_bad)

# группируем по хэшу task, выбираем лучший экземпляр
groups = defaultdict(list)
for r in rows:
    h = hashlib.sha256((r.get("task") or "").encode("utf-8")).hexdigest()
    groups[h].append(r)

def score(r):
    return (1 if r.get("verified") else 0,
            float(r.get("fitness") or 0.0),
            len(r.get("answer") or ""),
            1 if (r.get("code") or "").strip() else 0)

kept = []
dropped = 0
for h, cand in groups.items():
    best = max(cand, key=score)
    kept.append(best)
    dropped += len(cand) - 1

# порядок сохраняем по timestamp, чтобы история не перемешалась
kept.sort(key=lambda r: r.get("timestamp") or 0)

with F.open("w", encoding="utf-8") as fh:
    for r in kept:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")

after = Counter((r.get("category") or "?").lower() for r in kept)
print("удалено дублей:", dropped)
print("после:", dict(after))

# ---------- ГЕЙТЫ ----------
h_all = Counter(hashlib.sha256((r.get("task") or "").encode("utf-8")).hexdigest() for r in kept)
gates = {
  "no_duplicates": all(c == 1 for c in h_all.values()),
  "total_matches_unique": len(kept) == len(groups),
  "market_untouched": after.get("market") == before.get("market"),
  "coding_395": after.get("coding") == 395,
  "finance_1157": after.get("finance") == 1157,
  "all_verified": all(r.get("verified") for r in kept),
  "all_have_answer": all((r.get("answer") or "").strip() for r in kept),
  "no_parse_loss": raw_bad == 0,
}
print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BK, F)
    print("\nROLLBACK: буфер восстановлен")
    sys.exit(1)

# итоговая пригодность
withcode = sum(1 for r in kept if (r.get("code") or "").strip())
chars = sum(len(r.get("task","")) + len(r.get("answer","")) for r in kept)
print("\nИТОГО: %d уникальных проверенных примеров" % len(kept))
print("  с кодом: %d | текстовых: %d" % (withcode, len(kept)-withcode))
print("  объём: %.2f МБ (~%.0f тыс. токенов)" % (chars/1e6, chars/3.5/1000))
print("\nALL GATES PASSED")
