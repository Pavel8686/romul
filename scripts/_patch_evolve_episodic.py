# G:\Romul\scripts\_patch_evolve_episodic.py
"""evolution_engine.evolve_branch: episodic.add('evolve_completed', ...)"""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4213ev"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "episodic_memory" in text:
    print("SKIP: episodic_memory уже есть")
    sys.exit(0)

# Найти конец evolve_branch (return {...}) и вставить episodic.add ПЕРЕД return
# Найти паттерн: "        verified = [h for h in all_nodes_list if h.status == \"verified\"]"
OLD = '''        verified = [h for h in all_nodes_list if h.status == "verified"]
        failed = [h for h in all_nodes_list if h.status == "failed"]
        return {'''

NEW = '''        verified = [h for h in all_nodes_list if h.status == "verified"]
        failed = [h for h in all_nodes_list if h.status == "failed"]
        # V4.21.3: episodic — личная история
        try:
            from scripts.episodic_memory import EpisodicMemory
            EpisodicMemory().add(
                "evolve_completed", category=category,
                context={
                    "generations": generations,
                    "population_size": population_size,
                    "verified": len(verified),
                    "failed": len(failed),
                    "top_fitness": [h.fitness for h in verified[:top_n]],
                },
                outcome=f"verified={len(verified)}, failed={len(failed)}",
            )
        except Exception as _e:
            print(f"[EvolutionEngine] episodic.add error: {_e}")
        return {'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать конец evolve_branch:")
    m = re.search(r"verified = \[h for h in all_nodes_list.*?return \{", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:500]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: evolution_engine → episodic.add('evolve_completed')")