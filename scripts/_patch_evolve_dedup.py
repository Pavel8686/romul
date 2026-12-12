# G:\Romul\scripts\_patch_evolve_dedup.py
"""Фикс evolve_branch: дедупликация all_nodes по id + порог verified 0.7 (вместо 0.5)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v420f"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# --- ФИКС 1: select — порог verified 0.7 ---
OLD1 = """        for h in scored[:top_n]:
            h.status = "verified" if h.fitness >= 0.5 else "pending"
"""
NEW1 = """        for h in scored[:top_n]:
            h.status = "verified" if h.fitness >= 0.7 else "pending"
"""
if OLD1 in text:
    text = text.replace(OLD1, NEW1, 1)
    print("  FIX1: select verified threshold 0.5 -> 0.7")
else:
    print("  WARN1: select блок не найден — пропуск")

# --- ФИКС 2: evolve_branch — дедупликация all_nodes по id ---
OLD2 = """        fitness_fn = self.fitness_coding if category == "coding" else self.fitness_finance
        all_nodes: list[Hypothesis] = []
        population = self._seed_population(category, population_size)
        all_nodes.extend(population)
"""
NEW2 = """        fitness_fn = self.fitness_coding if category == "coding" else self.fitness_finance
        all_nodes: dict[str, Hypothesis] = {}
        def _add(hs):
            for h in hs:
                if h.id in all_nodes:
                    all_nodes[h.id].status = h.status
                    all_nodes[h.id].fitness = h.fitness
                    all_nodes[h.id].fossil_reason = h.fossil_reason
                else:
                    all_nodes[h.id] = h
        population = self._seed_population(category, population_size)
        _add(population)
"""
if OLD2 in text:
    text = text.replace(OLD2, NEW2, 1)
    print("  FIX2: all_nodes -> dict (dedup по id)")
else:
    print("  WARN2: evolve_branch начало не найдено — пропуск")

# --- ФИКС 3: внутри evolve_branch — extend -> _add ---
# survivors
text = text.replace(
    "            survivors = self.select(population, fitness_fn, top_n=top_n)\n            all_nodes.extend(survivors)",
    "            survivors = self.select(population, fitness_fn, top_n=top_n)\n            _add(survivors)",
    1,
)
# next_pop
text = text.replace(
    "            population = next_pop[:population_size]\n            all_nodes.extend(population)",
    "            population = next_pop[:population_size]\n            _add(population)",
    1,
)
# final
text = text.replace(
    "        final = self.select(population, fitness_fn, top_n=top_n)\n        all_nodes.extend(final)\n        self._add_to_tree(category, all_nodes)",
    "        final = self.select(population, fitness_fn, top_n=top_n)\n        _add(final)\n        all_nodes_list = list(all_nodes.values())\n        self._add_to_tree(category, all_nodes_list)",
    1,
)
# verified/failed из all_nodes -> all_nodes_list
text = text.replace(
    "        for h in all_nodes:\n            if h.status == \"verified\":\n                self._persist_verified_to_replay(h)\n\n        verified = [h for h in all_nodes if h.status == \"verified\"]\n        failed = [h for h in all_nodes if h.status == \"failed\"]",
    "        for h in all_nodes_list:\n            if h.status == \"verified\":\n                self._persist_verified_to_replay(h)\n\n        verified = [h for h in all_nodes_list if h.status == \"verified\"]\n        failed = [h for h in all_nodes_list if h.status == \"failed\"]",
    1,
)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: эволюция пропатчена")