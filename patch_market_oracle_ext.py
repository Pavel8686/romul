# -*- coding: utf-8 -*-
import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\market_oracle.py")
BK = Path(r"G:\Romul\_backup_patch") / ("market_oracle_ext_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")
gates = {}

# ---------- 1. добавляем 6 новых формул после существующих ----------
NEW_HELPERS = '''

def _bond_dirty_price(face, price_pct, nkd):
    """Полная стоимость покупки 1 облигации в рублях."""
    return face * price_pct / 100.0 + nkd


def _bond_coupon_tax(coupons_gross, tax):
    """НДФЛ на суммарный купонный поток."""
    return max(coupons_gross, 0.0) * tax


def _bond_net_profit(face, price_pct, nkd, coupons_gross, redemption, tax, fee_pct):
    """Чистая прибыль до погашения: купоны + погашение - налоги - издержки.
    НДФЛ раздельно на купоны и на финрезультат (redemption - clean_price).
    """
    clean = face * price_pct / 100.0
    fee = clean * fee_pct / 100.0
    dirty = clean + nkd + fee
    tax_cp = max(coupons_gross, 0.0) * tax
    gain = redemption - clean
    tax_gain = max(gain, 0.0) * tax
    return (coupons_gross - tax_cp) + redemption - tax_gain - dirty


def _bond_price_for_yield(face, nkd, coupons_gross, redemption, tax, fee_pct, target_net):
    """Максимальная чистая цена (в % номинала) под целевую net-доходность.
    Упрощённая: без реинвеста купонов, простая годовая = target_net.
    """
    if target_net <= 0:
        return None
    tax_cp = max(coupons_gross, 0.0) * tax
    net_coupons = coupons_gross - tax_cp
    # Чистая прибыль (без издержек) = net_coupons + redemption - tax_gain - dirty
    # dirty = clean + nkd,  tax_gain = max(redemption - clean, 0) * tax
    # Решаем: (net_coupons + redemption - dirty) / dirty = target_net
    # при redemption >= clean (типичный случай) tax_gain учитываем явно
    denom = 1.0 + target_net - tax
    if denom <= 0:
        return None
    dirty = (net_coupons + redemption * (1.0 - tax) - nkd * (1.0 + target_net)) / denom
    clean = dirty - nkd
    if clean <= 0:
        return None
    return clean / face * 100.0


def _breakeven_default_prob(face, price_pct, nkd, coupons_gross, redemption, tax, recovery):
    """Безубыточная вероятность дефолта при возврате recovery*redemption.
    Полная формула: p*profit_if_default + (1-p)*profit_if_ok = 0.
    """
    clean = face * price_pct / 100.0
    dirty = clean + nkd
    tax_cp = max(coupons_gross, 0.0) * tax
    gain_ok = redemption - clean
    tax_gain_ok = max(gain_ok, 0.0) * tax
    profit_ok = (coupons_gross - tax_cp) + redemption - tax_gain_ok - dirty
    recovered = recovery * redemption
    gain_def = recovered - clean
    tax_gain_def = max(gain_def, 0.0) * tax
    profit_def = recovered - tax_gain_def - dirty
    if profit_ok <= 0:
        return None
    if profit_def >= 0:
        return 0.0
    return profit_ok / (profit_ok - profit_def)


def _bond_xirr_simple(d0, a0, d1, a1, d2, a2):
    """XIRR по трём точкам (d=годы от t0, a=сумма). Бисекция."""
    def npv(r):
        return a0 + a1 / ((1 + r) ** d1) + a2 / ((1 + r) ** d2)
    lo, hi = -0.9999, 10.0
    flo = npv(lo)
    fhi = npv(hi)
    tries = 0
    while flo * fhi > 0 and tries < 8:
        hi *= 5.0
        fhi = npv(hi)
        tries += 1
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2.0
        fm = npv(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo = mid
            flo = fm
    return (lo + hi) / 2.0
'''

if "_bond_dirty_price" in s:
    gates["helpers_present"] = True
    print("note: helpers already present")
else:
    # ищем точку вставки - перед классом MarketOracle
    cls_pos = s.find("class MarketOracle:")
    if cls_pos < 0:
        gates["helpers_present"] = False
        print("FAIL: class MarketOracle not found")
    else:
        s = s[:cls_pos] + NEW_HELPERS + "\n\n" + s[cls_pos:]
        gates["helpers_present"] = "_bond_dirty_price" in s

# ---------- 2. добавляем 6 новых SPECS внутрь класса ----------
NEW_SPECS = '''     "bond_dirty_price": {
      "params": ["face","price_pct","nkd"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,110.0),"nkd":(0.0,50.0)},
      "ref": _bond_dirty_price, "tol": 1e-6,
      "question": ("Write a Python function bond_dirty_price(face, price_pct, nkd) returning "
                   "face * price_pct / 100 + nkd (total purchase price per bond in rubles)."),
     },
     "bond_coupon_tax": {
      "params": ["coupons_gross","tax"],
      "ranges": {"coupons_gross":(0.0,500.0),"tax":(0.13,0.13)},
      "ref": _bond_coupon_tax, "tol": 1e-9,
      "question": ("Write a Python function bond_coupon_tax(coupons_gross, tax) returning "
                   "max(coupons_gross, 0) * tax."),
     },
     "bond_net_profit": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","fee_pct"],
      "ranges": {"face":(1000,1000),"price_pct":(60.0,110.0),"nkd":(0.0,40.0),
                 "coupons_gross":(0.0,500.0),"redemption":(1000.0,1000.0),"tax":(0.13,0.13),"fee_pct":(0.0,0.3)},
      "ref": _bond_net_profit, "tol": 1e-4,
      "question": ("Write a Python function bond_net_profit(face, price_pct, nkd, coupons_gross, redemption, tax, fee_pct). "
                   "clean = face*price_pct/100; fee = clean*fee_pct/100; dirty = clean+nkd+fee; "
                   "tax_cp = max(coupons_gross,0)*tax; gain = redemption - clean; "
                   "tax_gain = max(gain,0)*tax; return (coupons_gross - tax_cp) + redemption - tax_gain - dirty."),
     },
     "bond_price_for_yield": {
      "params": ["face","nkd","coupons_gross","redemption","tax","fee_pct","target_net"],
      "ranges": {"face":(1000,1000),"nkd":(0.0,40.0),"coupons_gross":(0.0,400.0),
                 "redemption":(1000.0,1000.0),"tax":(0.13,0.13),"fee_pct":(0.0,0.0),"target_net":(0.10,0.40)},
      "ref": _bond_price_for_yield, "tol": 1e-3,
      "question": ("Write a Python function bond_price_for_yield(face, nkd, coupons_gross, redemption, tax, fee_pct, target_net) "
                   "returning the MAXIMUM clean price in % of face such that net profit / dirty_price = target_net. "
                   "Assume simple yield (no reinvestment), tax 13% on coupons and positive gain separately."),
     },
     "breakeven_default_prob": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","recovery"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,100.0),"nkd":(0.0,40.0),
                 "coupons_gross":(0.0,200.0),"redemption":(1000.0,1000.0),"tax":(0.13,0.13),"recovery":(0.3,0.8)},
      "ref": _breakeven_default_prob, "tol": 1e-4,
      "question": ("Write a Python function breakeven_default_prob(face, price_pct, nkd, coupons_gross, redemption, tax, recovery) "
                   "returning probability p in [0,1] such that p*profit_if_default + (1-p)*profit_if_ok = 0. "
                   "In default: recovered = recovery*redemption, profit_def = recovered - max(recovered-clean,0)*tax - dirty. "
                   "In ok: profit_ok = (coupons - tax_coupons) + redemption - tax_gain_ok - dirty."),
     },
     "bond_xirr_simple": {
      "params": ["d0","a0","d1","a1","d2","a2"],
      "ranges": {"d0":(0.0,0.0),"a0":(-1000.0,-100.0),"d1":(0.2,1.5),"a1":(50.0,400.0),
                 "d2":(1.0,3.0),"a2":(900.0,1100.0)},
      "ref": _bond_xirr_simple, "tol": 1e-3,
      "question": ("Write a Python function bond_xirr_simple(d0,a0,d1,a1,d2,a2) returning IRR r such that "
                   "a0 + a1/(1+r)**d1 + a2/(1+r)**d2 = 0. Use bisection on [-0.9999, 10]."),
     },
'''

if '"bond_dirty_price"' in s and '"breakeven_default_prob"' in s:
    gates["specs_present"] = True
    print("note: SPECS already extended")
else:
    # находим конец существующего SPECS dict (строка с bond_price и закрывающей скобкой)
    anchor = '''      "bond_price": {
       "params": ["face","coupon_rate","ytm","years","freq"],
       "ranges": {"face":(1000,1000),"coupon_rate":(0.05,0.16),"ytm":(0.06,0.20),"years":(1,10),"freq":(2,2)},
       "ref": _bond_price, "tol": 1e-6,
       "question": ("Write a Python function bond_price(face, coupon_rate, ytm, years, freq). "
                    "coupon = face * coupon_rate / freq; y = ytm / freq; n = round(years * freq); "
                    "return sum(coupon / (1 + y) ** t for t in 1..n) + face / (1 + y) ** n."),
      },
     }'''
    if anchor in s:
        s = s.replace(anchor, anchor[:-2] + NEW_SPECS + "     }", 1)
        gates["specs_present"] = True
    else:
        gates["specs_present"] = False
        print("FAIL: bond_price anchor not found (возможно структура уже менялась)")

F.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(F), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

# ---------- 3. живые гейты на всех новых kinds ----------
sys.path.insert(0, r"G:\Romul")
try:
    import importlib
    import scripts.market_oracle as mo_mod
    importlib.reload(mo_mod)
    mo = mo_mod.MarketOracle()

    for k in ("bond_dirty_price", "bond_coupon_tax", "bond_net_profit",
              "bond_price_for_yield", "breakeven_default_prob", "bond_xirr_simple"):
        try:
            t = mo.generate_task(k, seed=10000 + k.__len__())
            p = mo.parse_task(t["text"])
            test_code = mo.make_test_code(k, p)
            # прогоняем сгенерированный test_code
            ns = {"math": __import__("math")}
            # подставляем тестируемую функцию из helpers
            exec(s, {"__builtins__": __builtins__}, ns)
            ns[k] = ns["_" + k]
            exec(test_code, ns)
            ns["test_" + k]()
            gates["runs_" + k] = True
            print("  %-24s expected=%s" % (k, p["answer"]))
        except Exception as e:
            gates["runs_" + k] = False
            print("  FAIL %s: %s" % (k, str(e)[:120]))

    # Монотонность price_for_yield: выше цель -> ниже допустимая цена
    prices = []
    for tgt in (0.10, 0.20, 0.30, 0.40):
        v = mo.SPECS["bond_price_for_yield"]["ref"](
            1000.0, 10.0, 200.0, 1000.0, 0.13, 0.0, tgt)
        prices.append(v)
    gates["price_monotonic"] = all(prices[i] > prices[i+1] for i in range(len(prices)-1))
    print("  price_for_yield targets:", prices)

    # Безубыточная P(дефолт) в [0, 1]
    p = mo.SPECS["breakeven_default_prob"]["ref"](
        1000.0, 62.0, 8.63, 34.52, 1000.0, 0.13, 0.5)
    gates["breakeven_range"] = p is not None and 0.0 <= p <= 1.0
    print("  breakeven_default_prob(recovery=0.5):", p)

    # XIRR sanity
    r = mo.SPECS["bond_xirr_simple"]["ref"](0.0, -1000.0, 1.0, 0.0, 1.0, 1100.0)
    gates["xirr_sanity"] = r is not None and abs(r - 0.10) < 0.005
    print("  xirr -1000/0/+1100@1y:", r)

except Exception as e:
    gates["runtime"] = False
    print("RUNTIME FAIL:", type(e).__name__, e)
    import traceback; traceback.print_exc()

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BK, F)
    print("\nROLLBACK: восстановлен бэкап")
    sys.exit(1)

print("\nALL GATES PASSED - MarketOracle расширен 6 новыми kinds")
print("kinds:", list(mo_mod.MarketOracle().SPECS.keys()))
