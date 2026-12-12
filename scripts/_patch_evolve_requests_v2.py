# G:\Romul\scripts\_patch_evolve_requests_v2.py
"""evolution_engine.evolve_branch: failed > 0 → RequestQueue.add."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215e"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "request_queue" in text:
    print("SKIP: request_queue уже есть")
    sys.exit(0)

# Найти блок episodic (v4.21.3) — вставить RequestQueue ПЕРЕД
OLD = '''        # V4.21.3: episodic — личная история
        try:
            from scripts.episodic_memory import EpisodicMemory'''

NEW = '''        # V4.21.5: если failed > 0 — запрос на данные
        if len(failed) > 0:
            try:
                from scripts.request_queue import RequestQueue
                rq = RequestQueue()
                for h in failed[:3]:  # не более 3 запросов за раз
                    rq.add(
                        f"Почему не работает: {h.text[:100]}? (fossil: {h.fossil_reason[:80]})",
                        category=category, priority=3, source="evolve_failed",
                    )
                print(f"[EvolutionEngine] RequestQueue: {min(len(failed), 3)} запросов добавлено")
            except Exception as _e:
                print(f"[EvolutionEngine] RequestQueue error: {_e}")

        # V4.21.3: episodic — личная история
        try:
            from scripts.episodic_memory import EpisodicMemory'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — episodic блок не найден")
    import re
    m = re.search(r"# V4\.21\.3.*?episodic", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:500]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: evolve_branch → RequestQueue (failed)")