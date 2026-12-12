import json
from pathlib import Path

LEVEL1 = Path("containers/memory/unknown/level_1")

# Оставить resolved только реальные
KEEP_RESOLVED = {"mem_2007"}  # Что такое RSI? — реальный ответ
# mem_2023-2025 — возможно, реальные (RAG нашёл шаблоны в knowledge_coding)
# mem_2009 (квантовая физика) — возможно, реальный (RAG нашёл в knowledge_science?)
MAYBE_KEEP = {"mem_2009", "mem_2023", "mem_2024", "mem_2025"}

reset = 0
for f in LEVEL1.glob("mem_*.json"):
    rec = json.loads(f.read_text(encoding="utf-8"))
    if rec.get("status") != "resolved":
        continue
    if rec["id"] in KEEP_RESOLVED:
        continue
    if rec["id"] in MAYBE_KEEP:
        print(f"KEEP: {rec['id']}: {rec['content'][:60]}")
        continue
    rec["status"] = "pending"
    rec["retries"] = 0
    f.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    reset += 1
print(f"reset: {reset}")
