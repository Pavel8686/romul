# -*- coding: utf-8 -*-
import re, sys, json, shutil, py_compile, importlib
from pathlib import Path
from datetime import datetime
from collections import Counter

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "evolution_engine.py"
BK = ROOT / "_backup_patch" / ("evolution_engine_rot_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")
gates = {}

NEW_BLOCK = '''        if category == "market":
            try:
                from scripts.market_oracle import MarketOracle
                mo = MarketOracle()
                kinds = list(mo.SPECS.keys())
                # ROTATION: смещение сохраняется между циклами -> покрытие всех kinds
                import json as _json
                from pathlib import Path as _Path
                _rot = _Path(__file__).resolve().parent.parent / "data" / "market_kind_rotation.json"
                _off = 0
                try:
                    if _rot.exists():
                        _off = int(_json.loads(_rot.read_text(encoding="utf-8")).get("offset", 0))
                except Exception:
                    _off = 0
                _n = len(kinds)
                out = []
                _used = []
                for i in range(size):
                    kind = kinds[(_off + i) % _n]
                    task = mo.generate_task(kind, seed=10000 + _off + i)
                    h = Hypothesis("market_%d" % i, "market", task["text"])
                    h.kind = kind
                    out.append(h)
                    _used.append(kind)
                try:
                    _rot.parent.mkdir(parents=True, exist_ok=True)
                    _rot.write_text(_json.dumps(
                        {"offset": (_off + size) % _n, "last_kinds": _used},
                        ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass
                print("[EvolutionEngine] market seed kinds: %s" % ", ".join(_used))
                return out
            except Exception as e:
                print(f"[EvolutionEngine] market seed error: {e}")
                return []
'''

pat = re.compile(r'        if category == "market":\n.*?(?=        elif category == "finance":)', re.DOTALL)
s, n = pat.subn(lambda m: NEW_BLOCK, s)
gates["block_replaced"] = (n == 1)
print("market seed blocks replaced:", n)

F.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(F), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

# стартовое смещение = 4, чтобы следующий цикл сразу взял НОВЫЕ виды
ROT = ROOT / "data" / "market_kind_rotation.json"
ROT.parent.mkdir(parents=True, exist_ok=True)
ROT.write_text(json.dumps({"offset": 4, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")
print("rotation initialized: offset=4 (первые 4 старых вида уже покрыты)")

sys.path.insert(0, str(ROOT))
try:
    import scripts.evolution_engine as ee
    importlib.reload(ee)
    import scripts.market_oracle as mom
    all_kinds = set(mom.MarketOracle().SPECS.keys())
    gates["ten_kinds"] = len(all_kinds) == 10

    eng = ee.EvolutionEngine()
    seen = Counter()
    print("\n--- ротация: 3 последовательных засева по 4 ---")
    for call in range(3):
        pop = eng._seed_population("market", 4)
        ks = [getattr(h, "kind", "?") for h in pop]
        seen.update(ks)
        print("  засев %d: %s" % (call + 1, ks))
        gates["seed_nonempty_%d" % call] = len(pop) == 4

    gates["full_coverage_3_calls"] = set(seen.keys()) == all_kinds
    gates["new_kinds_reached"] = all(k in seen for k in
        ("bond_dirty_price","bond_coupon_tax","bond_net_profit",
         "bond_price_for_yield","breakeven_default_prob","bond_xirr_simple"))
    print("\nпокрытие за 3 засева:", dict(seen))

    # smoke на НОВЫХ видах: 1 поколение, 4 особи (offset теперь указывает дальше)
    ROT.write_text(json.dumps({"offset": 4, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")
    print("\n--- smoke: evolve_branch(market, gen=1, pop=4) на новых видах ---")
    res = eng.evolve_branch(category="market", generations=1, population_size=4, top_n=2)
    print("result:", json.dumps(res, ensure_ascii=False)[:300])
    gates["smoke_ran"] = res is not None
    gates["smoke_verified_ge1"] = (res or {}).get("verified", 0) >= 1

except Exception as e:
    gates["runtime"] = False
    print("RUNTIME FAIL:", type(e).__name__, e)
    import traceback; traceback.print_exc()

# диагностика причин отказа (из дерева знаний)
print("\n" + "=" * 68)
print("ПРИЧИНЫ ОТКАЗА в knowledge_tree/market.json")
tree = ROOT / "data" / "knowledge_tree" / "market.json"
if tree.exists():
    try:
        d = json.loads(tree.read_text(encoding="utf-8"))
        nodes = d.get("nodes", d if isinstance(d, list) else [])
        if isinstance(nodes, dict):
            nodes = list(nodes.values())
        print("узлов:", len(nodes))
        reasons = Counter()
        shown = 0
        for nd in nodes:
            if not isinstance(nd, dict):
                continue
            ok = nd.get("verified")
            if ok is False or (nd.get("fitness") or 0) < 1.0:
                r = str(nd.get("reason") or nd.get("error") or "?")[:90]
                reasons[r] += 1
                if shown < 5:
                    print("  FAIL:", r)
                    shown += 1
        print("\nтоп причин:")
        for r, c in reasons.most_common(6):
            print("  %3d x %s" % (c, r))
    except Exception as e:
        print("tree parse error:", type(e).__name__, str(e)[:100])
else:
    print("дерево не найдено")

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BK, F)
    print("\nROLLBACK: восстановлен бэкап")
    sys.exit(1)

print("\nALL GATES PASSED - ротация видов работает")
