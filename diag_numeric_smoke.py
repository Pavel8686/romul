import sys, json
from pathlib import Path
sys.path.insert(0, r"G:\Romul")

import importlib
import scripts.evolution_engine as ee
importlib.reload(ee)

import scripts.market_oracle as mom
importlib.reload(mom)

# ставим смещение на первый calc-вид
rot = Path(r"G:\Romul\data\market_kind_rotation.json")
rot.write_text(json.dumps({"offset": 4, "seq": 0, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")

eng = ee.EvolutionEngine()

print("=" * 72)
print("1. Промпт, который уйдёт в модель")
print("=" * 72)
pop = eng._seed_population("market", 5)
for h in pop[:2]:
    print("\n---", getattr(h, "kind", "?"))
    print(h.text[:800])

print("\n" + "=" * 72)
print("2. Запуск evolve_branch на 5 числовых видов")
print("=" * 72)
res = eng.evolve_branch(category="market", generations=1, population_size=5, top_n=2)
print("result:", json.dumps(res, ensure_ascii=False))

print("\n" + "=" * 72)
print("3. Последние 3 узла дерева знаний (что написала модель)")
print("=" * 72)
tree = Path(r"G:\Romul\data\knowledge_tree\market.json")
if tree.exists():
    d = json.loads(tree.read_text(encoding="utf-8"))
    nodes = d.get("nodes", d if isinstance(d, list) else [])
    if isinstance(nodes, dict):
        nodes = list(nodes.values())
    recent = sorted(nodes, key=lambda n: n.get("ts", 0), reverse=True)[:3]
    for i, n in enumerate(recent, 1):
        print("\n--- узел %d ---" % i)
        print("kind:", n.get("kind"))
        print("verified:", n.get("verified"), "| fitness:", n.get("fitness"))
        print("task:", str(n.get("task", ""))[:200])
        code = n.get("code") or n.get("text", "")
        print("code/model_output:", str(code)[:400])
        if n.get("reason"):
            print("reason:", str(n.get("reason"))[:300])
        if n.get("error"):
            print("error:", str(n.get("error"))[:300])
