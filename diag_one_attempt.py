import sys, json
from pathlib import Path
sys.path.insert(0, r"G:\Romul")

import scripts.evolution_engine as ee
import scripts.market_oracle as mom

eng = ee.EvolutionEngine()
mo = mom.MarketOracle()

print("=" * 72)
print("ПРОМПТ первой новой задачи (calc_bond_dirty_price)")
print("=" * 72)
t = mo.generate_task("calc_bond_dirty_price", seed=42)
prompt = t["text"].split("###ORACLE###")[0]
print(prompt)
print("\nexpected:", t["expected"])

print("\n" + "=" * 72)
print("ЗАПУСК evolve_branch: gen=1 pop=1, один человек пишет решение")
print("=" * 72)

# смещение указываем на первый новый вид
ROT = Path(r"G:\Romul\data\market_kind_rotation.json")
ROT.write_text(json.dumps({"offset": 4, "seq": 2000000, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")

res = eng.evolve_branch(category="market", generations=1, population_size=1, top_n=1)
print("result:", json.dumps(res, ensure_ascii=False))

print("\n" + "=" * 72)
print("КОД, который написала модель (из дерева)")
print("=" * 72)
tree = Path(r"G:\Romul\data\knowledge_tree\market.json")
try:
    d = json.loads(tree.read_text(encoding="utf-8"))
    nodes = d.get("nodes", d if isinstance(d, list) else [])
    if isinstance(nodes, dict): nodes = list(nodes.values())
    newest = max(nodes, key=lambda n: n.get("generation", 0) if isinstance(n, dict) else 0)
    print("generation:", newest.get("generation"))
    print("verified:", newest.get("verified"))
    print("fitness:", newest.get("fitness"))
    print("reason/error:", newest.get("reason") or newest.get("error") or "?")
    code = newest.get("code", "")
    print("\n--- code ---")
    print(code[:1200] if code else "(пусто)")
    print("\n--- answer ---")
    print(str(newest.get("answer",""))[:400])
except Exception as e:
    print("ERR:", type(e).__name__, str(e)[:120])

print("\n" + "=" * 72)
print("СРАВНЕНИЕ со старым промптом (dividend_yield)")
print("=" * 72)
t_old = mo.generate_task("dividend_yield", seed=42)
print(t_old["text"].split("###ORACLE###")[0])
