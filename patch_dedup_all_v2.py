# -*- coding: utf-8 -*-
import json, hashlib, shutil, sys
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict

ROOT = Path(r"G:\Romul")
F = ROOT / "data" / "replay_buffer.jsonl"
BK = ROOT / "_backup_patch" / ("replay_buffer_dedup_v2_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".jsonl")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

rows, bad_lines = [], 0
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            bad_lines += 1

before = Counter((r.get("category") or "?").lower() for r in rows)
print("до:", dict(before), "| непарсящихся строк:", bad_lines)

# ---------- ШАГ 1: отбрасываем непроверенные ----------
unverified = [r for r in rows if not r.get("verified")]
print("\nотброшено непроверенных: %d" % len(unverified))
for r in unverified[:5]:
    print("   [%s] %s" % (r.get("category"), (r.get("task") or "")[:90].replace("\n", " ")))
rows = [r for r in rows if r.get("verified")]

# ---------- ШАГ 2: отбрасываем пустые ответы ----------
noans = [r for r in rows if not (r.get("answer") or "").strip()]
print("отброшено без ответа: %d" % len(noans))
rows = [r for r in rows if (r.get("answer") or "").strip()]

# ---------- ШАГ 3: дедуп, лучший экземпляр в группе ----------
groups = defaultdict(list)
for r in rows:
    h = hashlib.sha256((r.get("task") or "").encode("utf-8")).hexdigest()
    groups[h].append(r)

def score(r):
    return (float(r.get("fitness") or 0.0),
            len(r.get("answer") or ""),
            1 if (r.get("code") or "").strip() else 0)

kept, dropped = [], 0
for h, cand in groups.items():
    kept.append(max(cand, key=score))
    dropped += len(cand) - 1

kept.sort(key=lambda r: r.get("timestamp") or 0)

with F.open("w", encoding="utf-8") as fh:
    for r in kept:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")

after = Counter((r.get("category") or "?").lower() for r in kept)
print("\nудалено дублей: %d" % dropped)
print("после:", dict(after))

# ---------- ГЕЙТЫ (ожидания вычисляются из данных, не хардкодятся) ----------
exp_fin = len({hashlib.sha256((r.get("task") or "").encode()).hexdigest()
               for r in rows if (r.get("category") or "").lower() == "finance"})
exp_cod = len({hashlib.sha256((r.get("task") or "").encode()).hexdigest()
               for r in rows if (r.get("category") or "").lower() == "coding"})
exp_mkt = len({hashlib.sha256((r.get("task") or "").encode()).hexdigest()
               for r in rows if (r.get("category") or "").lower() == "market"})

h_all = Counter(hashlib.sha256((r.get("task") or "").encode("utf-8")).hexdigest() for r in kept)
gates = {
  "no_duplicates": all(c == 1 for c in h_all.values()),
  "all_verified": all(r.get("verified") for r in kept),
  "all_have_answer": all((r.get("answer") or "").strip() for r in kept),
  "total_matches_groups": len(kept) == len(groups),
  "finance_expected": after.get("finance") == exp_fin,
  "coding_expected": after.get("coding") == exp_cod,
  "market_expected": after.get("market") == exp_mkt,
  "market_107": after.get("market") == 107,
  "no_parse_loss": bad_lines == 0,
}
print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BK, F)
    print("\nROLLBACK: буфер восстановлен")
    sys.exit(1)

withcode = sum(1 for r in kept if (r.get("code") or "").strip())
chars = sum(len(r.get("task","")) + len(r.get("answer","")) for r in kept)
print("\nИТОГО: %d уникальных проверенных примеров" % len(kept))
print("  с кодом: %d | текстовых: %d" % (withcode, len(kept) - withcode))
print("  объём: %.2f МБ (~%.0f тыс. токенов)" % (chars / 1e6, chars / 3.5 / 1000))
fit = [float(r.get("fitness") or 0) for r in kept]
print("  fitness: min=%.2f avg=%.3f" % (min(fit), sum(fit) / len(fit)))
print("\nALL GATES PASSED")
