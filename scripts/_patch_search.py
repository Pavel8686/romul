# G:\Romul\scripts\_patch_search.py
"""Фикс _seed_population: search(query, n_results=2, collection=<cat>) + collection по категории."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v420e"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# OLD — текущий блок поиска в _seed_population (простая строка)
OLD = "                hits = self.vs.search(q, k=2)"

# NEW — правильная сигнатура + collection по категории
NEW = """                _coll_map = {"coding": "knowledge_coding",
                             "finance": "knowledge_finance",
                             "general": "knowledge_general",
                             "medicine": "knowledge_medicine"}
                _collection = _coll_map.get(category, "knowledge_general")
                hits = self.vs.search(q, n_results=2, collection=_collection)"""

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ")
    m = re.search(r"for q in queries\[:size\]:.*?return population", text, re.DOTALL)
    if m:
        print("=== ТЕКУЩИЙ БЛОК ===")
        print(m.group(0)[:800])
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: _seed_population исправлен")