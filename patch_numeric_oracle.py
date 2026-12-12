# -*- coding: utf-8 -*-
import re, sys, json, math, shutil, py_compile, importlib
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "market_oracle.py"
BK = ROOT / "_backup_patch" / ("market_oracle_numeric_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
shutil.copy2(F, BK); print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")
gates = {}

NEW_SPECS = '''     "calc_bond_dirty_price": {
      "params": ["face","price_pct","nkd"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,110.0),"nkd":(0.0,50.0)},
      "ref": _bond_dirty_price, "tol": 1e-6, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую полную стоимость покупки "
                   "одной облигации в рублях. Номинал {face} руб., цена {price_pct}% номинала, "
                   "НКД {nkd} руб. Полная стоимость складывается из чистой цены в рублях и НКД. "
                   "Верни число."),
     },
     "calc_bond_coupon_tax": {
      "params": ["coupons_gross","tax"],
      "ranges": {"coupons_gross":(0.0,500.0),"tax":(0.13,0.13)},
      "ref": _bond_coupon_tax, "tol": 1e-9, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую НДФЛ с купонного потока "
                   "облигации в рублях. Сумма будущих купонов {coupons_gross} руб., "
                   "ставка налога {tax}. Верни число."),
     },
     "calc_bond_net_profit": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","fee_pct"],
      "ranges": {"face":(1000,1000),"price_pct":(60.0,110.0),"nkd":(0.0,40.0),
                 "coupons_gross":(0.0,500.0),"redemption":(1000.0,1000.0),
                 "tax":(0.13,0.13),"fee_pct":(0.0,0.3)},
      "ref": _bond_net_profit, "tol": 1e-6, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую чистую прибыль в рублях "
                   "при удержании облигации до погашения. Номинал {face}, цена покупки {price_pct}% "
                   "номинала, НКД {nkd}, сумма будущих купонов {coupons_gross}, погашение номинала "
                   "{redemption}, ставка НДФЛ {tax}, комиссия брокера {fee_pct}% от чистой цены. "
                   "НДФЛ удерживается отдельно с купонов и с положительной разницы между суммой "
                   "погашения и чистой ценой покупки. Верни число."),
     },
     "calc_bond_price_for_yield": {
      "params": ["face","nkd","coupons_gross","redemption","tax","target_net"],
      "ranges": {"face":(1000,1000),"nkd":(0.0,40.0),"coupons_gross":(0.0,200.0),
                 "redemption":(1000.0,1000.0),"tax":(0.13,0.13),"target_net":(0.20,0.45)},
      "ref": _bond_price_for_yield, "tol": 1e-6, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую максимальную чистую цену "
                   "облигации в процентах номинала, при которой отношение чистой прибыли к полной "
                   "стоимости покупки равно {target_net}. Номинал {face}, НКД {nkd}, сумма купонов "
                   "{coupons_gross}, погашение {redemption}, НДФЛ {tax}, комиссия нулевая. "
                   "Доходность простая, без реинвестирования; погашение не ниже чистой цены. "
                   "Верни число."),
     },
     "calc_breakeven_default": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","recovery"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,95.0),"nkd":(0.0,25.0),
                 "coupons_gross":(20.0,200.0),"redemption":(1000.0,1000.0),
                 "tax":(0.13,0.13),"recovery":(0.3,0.8)},
      "ref": _breakeven_default_prob, "tol": 1e-6, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую безубыточную вероятность "
                   "дефолта p в диапазоне от 0 до 1, при которой ожидаемый финансовый результат "
                   "равен нулю: p умножить на результат при дефолте плюс (1-p) умножить на результат "
                   "при исполнении. Номинал {face}, цена {price_pct}% номинала, НКД {nkd}, сумма "
                   "купонов {coupons_gross}, погашение {redemption}, НДФЛ {tax}, возврат при дефолте "
                   "{recovery} от суммы погашения. При дефолте купоны не выплачиваются. Верни число."),
     },
'''

def dict_end(src, ob):
    depth=0; i=ob; q=None; esc=False
    while i < len(src):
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

if '"calc_bond_net_profit"' in s:
    print("note: numeric specs already present"); gates["specs_added"]=True
else:
    cls=s.find("class MarketOracle:"); sp=s.find("SPECS",cls); ob=s.find("{",sp)
    end=dict_end(s,ob)
    if end<0: print("FAIL: SPECS brace not found"); sys.exit(1)
    head=s[:end].rstrip()
    if not head.endswith(","): head+=","
    s=head+"\n"+NEW_SPECS+s[end:]
    gates["specs_added"]=True
    print("numeric specs inserted at", end)

NEW_GEN = '''    def generate_task(self, kind, seed=None):
        rnd = random.Random(seed)
        sp = self.SPECS[kind]
        vals = []
        for k in sp["params"]:
            lo, hi = sp["ranges"][k]
            vals.append(round(rnd.uniform(lo, hi), 4) if isinstance(lo, float) else rnd.randint(int(lo), int(hi)))
        exp = sp["ref"](*vals)
        payload = {"type":"market","kind":kind,"params":sp["params"],"values":vals,"answer":exp}
        if sp.get("mode") == "numeric":
            q = sp["template"].format(**dict(zip(sp["params"], vals)))
        else:
            q = sp["question"]
        return {"kind":kind,"text":q + MARKER + json.dumps(payload),
                "values":vals,"expected":exp}

'''
pat_g = re.compile(r"    def generate_task\(self, kind, seed=None\):.*?(?=    def parse_task)", re.DOTALL)
s, n1 = pat_g.subn(lambda m: NEW_GEN, s)
gates["generate_replaced"] = (n1 == 1)

NEW_TEST = '''    def make_test_code(self, kind, payload):
        sp = self.SPECS[kind]
        if sp.get("mode") == "numeric":
            return "\\n".join([
              "import math",
              "TOL=%r" % sp["tol"],
              "EXPECTED=%r" % payload["answer"],
              "def test_%s():" % kind,
              "    got = solve()",
              "    assert isinstance(got,(int,float)), 'must be numeric'",
              "    assert math.isfinite(got), 'must be finite'",
              "    assert abs(got-EXPECTED) <= TOL*max(1.0,abs(EXPECTED)), (got,EXPECTED)",
            ])
        return "\\n".join([
          "import math",
          "TOL=%r" % sp["tol"],
          "CASES=%r" % [(payload["values"], payload["answer"])],
          "def test_%s():" % kind,
          "    for args, exp in CASES:",
          "        got = %s(*args)" % kind,
          "        assert isinstance(got,(int,float)), 'must be numeric'",
          "        assert math.isfinite(got), 'must be finite'",
          "        assert abs(got-exp) <= TOL*max(1.0,abs(exp)), (args,got,exp)",
        ])

'''
pat_t = re.compile(r"    def make_test_code\(self, kind, payload\):.*?(?=if __name__)", re.DOTALL)
s, n2 = pat_t.subn(lambda m: NEW_TEST, s)
gates["test_replaced"] = (n2 == 1)

F.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(F), doraise=True); gates["compile"]=True
except Exception as e:
    gates["compile"]=False; print("COMPILE FAIL:", e)

sys.path.insert(0, str(ROOT))
NEW = ("calc_bond_dirty_price","calc_bond_coupon_tax","calc_bond_net_profit",
       "calc_bond_price_for_yield","calc_breakeven_default")
try:
    import scripts.market_oracle as mom
    importlib.reload(mom)
    mo = mom.MarketOracle()
    gates["kinds_15"] = len(mo.SPECS) == 15
    print("kinds:", len(mo.SPECS))

    for k in NEW:
        prompts = set(); ok = True
        for sd in range(20):
            t = mo.generate_task(k, seed=5000+sd)
            p = mo.parse_task(t["text"])
            if t["expected"] is None or not math.isfinite(t["expected"]): ok=False
            prompts.add(t["text"].split("###ORACLE###")[0])
            ref = "def solve():\n    return %r\n" % p["answer"]
            ns = {"math": math}
            exec(mo.make_test_code(k, p), ns)
            exec(ref, ns)
            ns["test_"+k]()
        gates["gen20_"+k] = ok
        gates["unique20_"+k] = len(prompts) == 20
        print("  %-26s unique prompts %d/20" % (k, len(prompts)))

    from scripts.sandbox_docker import run_in_docker
    t = mo.generate_task("calc_bond_net_profit", seed=777)
    p = mo.parse_task(t["text"])
    ref = "def solve():\n    return %r\n" % p["answer"]
    r = run_in_docker(ref, mo.make_test_code("calc_bond_net_profit", p), timeout=60)
    gates["sandbox_numeric"] = bool(r.get("ok"))
    print("sandbox:", str(r)[:150])

    # реальный смоук на 5 новых видах
    ROT = ROOT / "data" / "market_kind_rotation.json"
    all_k = list(mo.SPECS.keys())
    ROT.write_text(json.dumps({"offset": all_k.index(NEW[0]), "seq": 900000,
                               "last_kinds": []}, ensure_ascii=False), encoding="utf-8")
    import scripts.evolution_engine as ee
    importlib.reload(ee)
    eng = ee.EvolutionEngine()
    print("\nsmoke: 5 числовых видов, gen=1 pop=5")
    res = eng.evolve_branch(category="market", generations=1, population_size=5, top_n=2)
    print("result:", json.dumps(res, ensure_ascii=False)[:250])
    gates["smoke_verified_ge1"] = (res or {}).get("verified",0) >= 1
except Exception as e:
    gates["runtime"]=False
    print("RUNTIME FAIL:", type(e).__name__, e)
    import traceback; traceback.print_exc()

print("\n--- GATES ---")
for k,v in gates.items(): print(("  OK   " if v else "  FAIL ")+k)
if not all(gates.values()):
    shutil.copy2(BK, F); print("\nROLLBACK"); sys.exit(1)
print("\nALL GATES PASSED - числовой режим готов")
