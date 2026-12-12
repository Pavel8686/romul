# -*- coding: utf-8 -*-
import re, sys, json, shutil, py_compile, importlib
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "market_oracle.py"
BK = ROOT / "_backup_patch" / ("market_oracle_full_numeric_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
shutil.copy2(F, BK); print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")

# ---------- 1. 5 числовых видов ----------
NEW_SPECS = '''     "calc_bond_dirty_price": {
      "params": ["face","price_pct","nkd"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,110.0),"nkd":(0.0,50.0)},
      "ref": _bond_dirty_price, "tol": 1e-6, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую полную стоимость покупки "
                   "одной облигации в рублях. Номинал {face} руб., цена {price_pct}% номинала, "
                   "НКД {nkd} руб. Полная стоимость складывается из чистой цены в рублях и НКД. "
                   "Чистая цена в рублях = номинал * цена_в_процентах / 100. Верни одно число."),
     },
     "calc_bond_coupon_tax": {
      "params": ["coupons_gross","tax"],
      "ranges": {"coupons_gross":(0.0,500.0),"tax":(0.13,0.13)},
      "ref": _bond_coupon_tax, "tol": 1e-9, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую НДФЛ с купонного потока "
                   "облигации в рублях. Сумма будущих купонов {coupons_gross} руб., "
                   "ставка налога {tax}. НДФЛ = купоны * ставка. Верни одно число."),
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
                   "Чистая цена = номинал * цена_в_процентах / 100. Полная стоимость = чистая_цена + НКД + комиссия. "
                   "НДФЛ на купоны = купоны * ставка. НДФЛ на финрез = max(погашение - чистая_цена, 0) * ставка. "
                   "Прибыль = купоны - НДФЛ_купоны + погашение - НДФЛ_финрез - полная_стоимость. "
                   "Верни одно число."),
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
                   "Формула: полная_стоимость = (купоны_нетто + погашение*(1-tax) - НКД*tax) / (1 + цель - tax); "
                   "чистая_цена = полная_стоимость - НКД; ответ = чистая_цена/номинал*100. "
                   "Верни одно число."),
     },
     "calc_breakeven_default": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","recovery"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,95.0),"nkd":(0.0,25.0),
                 "coupons_gross":(20.0,200.0),"redemption":(1000.0,1000.0),
                 "tax":(0.13,0.13),"recovery":(0.3,0.8)},
      "ref": _breakeven_default_prob, "tol": 1e-6, "mode": "numeric",
      "template": ("Напиши функцию solve() без аргументов, возвращающую безубыточную вероятность "
                   "дефолта p в диапазоне от 0 до 1, при которой ожидаемый финансовый результат "
                   "равен нулю: p * результат_при_дефолте + (1-p) * результат_при_исполнении = 0. "
                   "Номинал {face}, цена {price_pct}% номинала, НКД {nkd}, сумма "
                   "купонов {coupons_gross}, погашение {redemption}, НДФЛ {tax}, возврат при дефолте "
                   "{recovery} от суммы погашения. При дефолте купоны не выплачиваются. "
                   "результат_исполнения = купоны*(1-tax) + погашение - max(погашение-clean,0)*tax - dirty. "
                   "recovered = recovery * погашение. "
                   "результат_дефолт = recovered - max(recovered-clean,0)*tax - dirty. "
                   "Если результат_исполнения <= 0: return None. Если результат_дефолт >= 0: return 0.0. "
                   "Иначе: return результат_исполнения / (результат_исполнения - результат_дефолт). "
                   "Верни одно число (или None)."),
     },
'''

# ---------- 2. Замена generate_task ----------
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

# ---------- 3. Замена make_test_code ----------
NEW_TEST = '''    def make_test_code(self, kind, payload):
        sp = self.SPECS[kind]
        if sp.get("mode") == "numeric":
            return "\\n".join([
              "import math",
              "TOL=%r" % sp["tol"],
              "EXPECTED=%r" % payload["answer"],
              "def test_%s():" % kind,
              "    got = solve()",
              "    if EXPECTED is None:",
              "        assert got is None, ('expected None, got', got)",
              "        return",
              "    assert isinstance(got,(int,float)), 'must be numeric, got ' + repr(got)",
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

# --- ВСТАВКА ВИДОВ ---
if '"calc_bond_dirty_price"' in s:
    print("note: числовые виды уже есть")
else:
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
    if end<0: print("FAIL: SPECS not found"); sys.exit(1)
    head=s[:end].rstrip()
    if not head.endswith(","): head+=","
    s=head+"\n"+NEW_SPECS+s[end:]
    print("числовые виды вставлены")

# --- ЗАМЕНА generate_task ---
pat_g = re.compile(r"    def generate_task\(self, kind, seed=None\):.*?(?=    def parse_task)", re.DOTALL)
s, n1 = pat_g.subn(lambda m: NEW_GEN, s)
print("generate_task blocks replaced:", n1)

# --- ЗАМЕНА make_test_code ---
pat_t = re.compile(r"    def make_test_code\(self, kind, payload\):.*?(?=if __name__)", re.DOTALL)
s, n2 = pat_t.subn(lambda m: NEW_TEST, s)
print("make_test_code blocks replaced:", n2)

F.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(F), doraise=True); print("compile OK")
except Exception as e:
    print("COMPILE FAIL:", e); shutil.copy2(BK, F); sys.exit(1)

# ---------- ПРОВЕРКА ----------
sys.path.insert(0, str(ROOT))
import scripts.market_oracle as mom
importlib.reload(mom)
mo = mom.MarketOracle()
print("kinds:", len(mo.SPECS))
print("числовые:", [k for k in mo.SPECS if k.startswith("calc_")])

# прямой прогон
for k in ["calc_bond_dirty_price","calc_bond_coupon_tax","calc_bond_net_profit",
          "calc_bond_price_for_yield","calc_breakeven_default"]:
    try:
        t = mo.generate_task(k, seed=42)
        p = mo.parse_task(t["text"])
        ns = {"math": __import__("math")}
        exec(mo.make_test_code(k, p), ns)
        ref = "def solve():\n    return %r\n" % p["answer"]
        exec(ref, ns)
        ns["test_"+k]()
        print("  OK  ", k, "answer=", p["answer"])
    except Exception as e:
        print("  FAIL", k, "->", type(e).__name__, str(e)[:120])

# ---------- SMOKE через evolve_branch ----------
NEW = ["calc_bond_dirty_price","calc_bond_coupon_tax","calc_bond_net_profit",
       "calc_bond_price_for_yield","calc_breakeven_default"]
rot = ROOT / "data" / "market_kind_rotation.json"
all_k = list(mo.SPECS.keys())
rot.write_text(json.dumps({"offset": all_k.index(NEW[0]), "seq": 777000,
                           "last_kinds": []}, ensure_ascii=False), encoding="utf-8")

import scripts.evolution_engine as ee
importlib.reload(ee)
eng = ee.EvolutionEngine()

print("\n=== SMOKE: 5 числовых видов, gen=1 pop=5 ===")
res = eng.evolve_branch(category="market", generations=1, population_size=5, top_n=2)
print("result:", json.dumps(res, ensure_ascii=False))

# читаем свежие узлы
tree = ROOT / "data" / "knowledge_tree" / "market.json"
if tree.exists():
    d = json.loads(tree.read_text(encoding="utf-8"))
    nodes = d.get("nodes", d if isinstance(d, list) else [])
    if isinstance(nodes, dict): nodes = list(nodes.values())
    def ts_of(n): return n.get("ts") or n.get("timestamp") or 0
    recent = sorted(nodes, key=ts_of, reverse=True)[:5]
    print("\n=== СВЕЖИЕ УЗЛЫ ДЕРЕВА (что написала модель) ===")
    for i, n in enumerate(recent, 1):
        print(f"\n--- узел {i} ---")
        print("kind:", n.get("kind"), "| verified:", n.get("verified"), "| fitness:", n.get("fitness"))
        task = str(n.get("task",""))[:180]
        print("task:", task.replace("\n"," "))
        code = str(n.get("code","") or n.get("text",""))
        print("CODE:")
        print(code[:500])
        for k2 in ("reason","error","fossil_reason"):
            if n.get(k2):
                print(k2+":", str(n[k2])[:400])

print("\nБЭКАП НЕ УДАЛЁН:", BK.name)
