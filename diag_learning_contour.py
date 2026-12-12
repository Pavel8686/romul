from pathlib import Path
import json, re

ROOT = Path(r"G:\Romul")
S = ROOT / "scripts"

print("=== генераторы и верификаторы market ===")
for p in sorted(S.glob("*.py")):
    n = p.name.lower()
    if any(k in n for k in ("market", "learn", "verif", "gate", "evolve", "evolution")):
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        uses_live = ("external_sources" in txt) or ("bond_analytics" in txt) or ("iss.moex.com" in txt)
        print("  %-34s live_data=%s" % (p.name, uses_live))

print("\n=== replay_buffer ===")
for cand in ("data/replay_buffer.jsonl", "replay_buffer.jsonl", "data/replay/replay_buffer.jsonl"):
    f = ROOT / cand
    if f.exists():
        cnt = {}
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                c = r.get("category") or r.get("domain") or "?"
                cnt[c] = cnt.get(c, 0) + 1
        print("  ", cand, "total=", sum(cnt.values()))
        for k, v in sorted(cnt.items(), key=lambda x: -x[1]):
            print("     %-16s %d" % (k, v))
        break
else:
    print("   replay_buffer не найден по стандартным путям")

print("\n=== market-задачи: есть ли реальные ISIN в трейсах ===")
f = None
for cand in ("data/replay_buffer.jsonl", "replay_buffer.jsonl"):
    if (ROOT / cand).exists():
        f = ROOT / cand; break
if f:
    hits = 0; total = 0; sample = None
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except Exception:
                continue
            c = str(r.get("category") or r.get("domain") or "")
            if "market" in c.lower():
                total += 1
                blob = json.dumps(r, ensure_ascii=False)
                if re.search(r"RU[A-Z0-9]{10}", blob):
                    hits += 1
                    if sample is None:
                        sample = blob[:300]
    print("   market трейсов:", total, "| с ISIN:", hits)
    if sample:
        print("   пример:", sample)
