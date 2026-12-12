# -*- coding: utf-8 -*-
import re, sys, json, shutil, py_compile, importlib
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "market_oracle.py"
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = ROOT / "_backup_patch" / ("market_oracle_readd_" + TS + ".py")
shutil.copy2(F, BK); print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")

NEW_SPECS = '''     "calc_bond_dirty_price": {
      "params": ["face","price_pct","nkd"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,110.0),"nkd":(0.0,50.0)},
      "ref": _bond_dirty_price, "tol": 1e-6, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую полную стоимость покупки "
                   "одной облигации в рублях. Номинал {face} руб., цена {price_pct}% номинала, "
                   "НКД {nkd} руб. Полная стоимость складывается из чистой цены в рублях и НКД. "
                   "Чистая цена в рублях = номинал * цена_в_процентах / 100. Верни одно число."),
     },
'''

if '"calc_bond_dirty_price"' not in s:
    def dict_end(src, ob):
        depth=0;i=ob;q=None;esc=False
        while i<len(src):
            ch=src[i]
            if q:
                if esc: esc=False
                elif ch=="\\": esc=True
                elif src.startswith(q,i): i+=len(q)-1; q=None
            else:
                if src.startswith('"""',i) or src.startswith("'''",i): q=src[i:i+3]; i+=2
                elif ch in "\"'": q=ch
                elif ch=="{": depth+=1
                elif ch=="}":
                    depth-=1
                    if depth==0: return i
            i+=1
        return -1
    cls=s.find("class MarketOracle:"); sp=s.find("SPECS",cls); ob=s.find("{",sp)
    end=dict_end(s,ob)
    head=s[:end].rstrip()
    if not head.endswith(","): head+=","
    s=head+"\n"+NEW_SPECS+s[end:]
    F.write_text(s, encoding="utf-8")
    print("calc_bond_dirty_price добавлен")
else:
    print("уже присутствует")

py_compile.compile(str(F), doraise=True)
print("compile OK")

sys.path.insert(0, str(ROOT))
import scripts.market_oracle as mom
importlib.reload(mom)
mo = mom.MarketOracle()
kinds = list(mo.SPECS.keys())
idx = kinds.index("calc_bond_dirty_price")
print("kinds:", len(kinds), "| index calc_bond_dirty_price:", idx)

# показать промпт
t = mo.generate_task("calc_bond_dirty_price", seed=42)
print("\n--- ПРОМПТ ---")
print(t["text"].split("###ORACLE###")[0])
print("expected:", t["expected"])

# тест-код, который будет проверять
p = mo.parse_task(t["text"])
print("\n--- TEST CODE ---")
print(mo.make_test_code("calc_bond_dirty_price", p))

# смещение ровно на числовой вид, ОДИН экземпляр
rot = ROOT / "data" / "market_kind_rotation.json"
rot.write_text(json.dumps({"offset": idx, "seq": 5000000, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")

import scripts.evolution_engine as ee
importlib.reload(ee)
eng = ee.EvolutionEngine()
print("\n--- evolve_branch(market, gen=1, pop=1) ---")
res = eng.evolve_branch(category="market", generations=1, population_size=1, top_n=1)
print("result:", json.dumps(res, ensure_ascii=False))

# читаем самый свежий узел дерева
tree = ROOT / "data" / "knowledge_tree" / "market.json"
if tree.exists():
    d = json.loads(tree.read_text(encoding="utf-8"))
    nodes = d.get("nodes", d if isinstance(d, list) else [])
    if isinstance(nodes, dict): nodes = list(nodes.values())
    def ts_of(n):
        return n.get("ts") or n.get("timestamp") or 0
    nodes_sorted = sorted(nodes, key=ts_of, reverse=True)
    print("\n--- СВЕЖИЙ УЗЕЛ ДЕРЕВА (что написала модель) ---")
    for n in nodes_sorted[:2]:
        print("kind:", n.get("kind"), "| verified:", n.get("verified"), "| fitness:", n.get("fitness"))
        print("task[:150]:", str(n.get("task",""))[:150].replace("\n"," "))
        print("CODE:")
        print(str(n.get("code","") or n.get("text",""))[:600])
        for k in ("reason","error","fossil_reason"):
            if n.get(k):
                print(k+":", str(n[k])[:400])
        print("-"*60)
