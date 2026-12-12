# -*- coding: utf-8 -*-
import sys, shutil, py_compile, math, importlib
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\market_oracle.py")
BK = Path(r"G:\Romul\_backup_patch") / ("market_oracle_ext2_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")
gates = {}

NEW_HELPERS = '''

def _bond_dirty_price(face, price_pct, nkd):
    """Total purchase price per bond in rubles."""
    return face * price_pct / 100.0 + nkd


def _bond_coupon_tax(coupons_gross, tax):
    """Personal income tax on total coupon flow."""
    return max(coupons_gross, 0.0) * tax


def _bond_net_profit(face, price_pct, nkd, coupons_gross, redemption, tax, fee_pct):
    """Net profit to maturity. Tax applied separately to coupons and to capital gain."""
    clean = face * price_pct / 100.0
    fee = clean * fee_pct / 100.0
    dirty = clean + nkd + fee
    tax_cp = max(coupons_gross, 0.0) * tax
    gain = redemption - clean
    tax_gain = max(gain, 0.0) * tax
    return (coupons_gross - tax_cp) + redemption - tax_gain - dirty


def _bond_price_for_yield(face, nkd, coupons_gross, redemption, tax, target_net):
    """Max clean price in % of face so that net_profit / dirty_price == target_net.
    Simple yield, no reinvestment, no fee. Assumes redemption >= clean.
    """
    if target_net <= 0:
        return None
    net_coupons = coupons_gross - max(coupons_gross, 0.0) * tax
    denom = 1.0 + target_net - tax
    if denom <= 0:
        return None
    dirty = (net_coupons + redemption * (1.0 - tax) - nkd * tax) / denom
    clean = dirty - nkd
    if clean <= 0 or clean > redemption:
        return None
    return clean / face * 100.0


def _breakeven_default_prob(face, price_pct, nkd, coupons_gross, redemption, tax, recovery):
    """Probability p such that p*profit_default + (1-p)*profit_ok == 0."""
    clean = face * price_pct / 100.0
    dirty = clean + nkd
    tax_cp = max(coupons_gross, 0.0) * tax
    tax_gain_ok = max(redemption - clean, 0.0) * tax
    profit_ok = (coupons_gross - tax_cp) + redemption - tax_gain_ok - dirty
    recovered = recovery * redemption
    tax_gain_def = max(recovered - clean, 0.0) * tax
    profit_def = recovered - tax_gain_def - dirty
    if profit_ok <= 0:
        return None
    if profit_def >= 0:
        return 0.0
    return profit_ok / (profit_ok - profit_def)


def _bond_xirr_simple(d0, a0, d1, a1, d2, a2):
    """IRR r solving a0 + a1/(1+r)**d1 + a2/(1+r)**d2 == 0 by bisection."""
    def npv(r):
        return a0 + a1 / ((1.0 + r) ** d1) + a2 / ((1.0 + r) ** d2)
    lo, hi = -0.9999, 10.0
    flo, fhi = npv(lo), npv(hi)
    tries = 0
    while flo * fhi > 0 and tries < 10:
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

if "_bond_price_for_yield" in s:
    print("note: helpers already present, skipping insert")
else:
    cls = s.find("class MarketOracle:")
    if cls < 0:
        print("FAIL: class MarketOracle not found"); sys.exit(1)
    s = s[:cls] + NEW_HELPERS.strip() + "\n\n\n" + s[cls:]
gates["helpers_present"] = all(("_" + k) in s for k in
    ("bond_dirty_price","bond_coupon_tax","bond_net_profit",
     "bond_price_for_yield","breakeven_default_prob","bond_xirr_simple"))

NEW_SPECS = '''     "bond_dirty_price": {
      "params": ["face","price_pct","nkd"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,110.0),"nkd":(0.0,50.0)},
      "ref": _bond_dirty_price, "tol": 1e-6,
      "question": ("Write a Python function bond_dirty_price(face, price_pct, nkd) returning "
                   "face * price_pct / 100 + nkd. This is the total purchase price per bond in rubles."),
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
                 "coupons_gross":(0.0,500.0),"redemption":(1000.0,1000.0),
                 "tax":(0.13,0.13),"fee_pct":(0.0,0.3)},
      "ref": _bond_net_profit, "tol": 1e-6,
      "question": ("Write a Python function bond_net_profit(face, price_pct, nkd, coupons_gross, "
                   "redemption, tax, fee_pct). clean = face*price_pct/100; fee = clean*fee_pct/100; "
                   "dirty = clean+nkd+fee; tax_cp = max(coupons_gross,0)*tax; gain = redemption-clean; "
                   "tax_gain = max(gain,0)*tax; "
                   "return (coupons_gross - tax_cp) + redemption - tax_gain - dirty."),
     },
     "bond_price_for_yield": {
      "params": ["face","nkd","coupons_gross","redemption","tax","target_net"],
      "ranges": {"face":(1000,1000),"nkd":(0.0,40.0),"coupons_gross":(0.0,200.0),
                 "redemption":(1000.0,1000.0),"tax":(0.13,0.13),"target_net":(0.20,0.45)},
      "ref": _bond_price_for_yield, "tol": 1e-6,
      "question": ("Write a Python function bond_price_for_yield(face, nkd, coupons_gross, redemption, "
                   "tax, target_net) returning the MAXIMUM clean price in percent of face such that "
                   "net_profit / dirty_price == target_net. Simple yield, no reinvestment, no fee, "
                   "assume redemption >= clean. net_coupons = coupons_gross*(1-tax); "
                   "dirty = (net_coupons + redemption*(1-tax) - nkd*tax) / (1 + target_net - tax); "
                   "clean = dirty - nkd; return clean/face*100."),
     },
     "breakeven_default_prob": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","recovery"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,95.0),"nkd":(0.0,25.0),
                 "coupons_gross":(20.0,200.0),"redemption":(1000.0,1000.0),
                 "tax":(0.13,0.13),"recovery":(0.3,0.8)},
      "ref": _breakeven_default_prob, "tol": 1e-6,
      "question": ("Write a Python function breakeven_default_prob(face, price_pct, nkd, coupons_gross, "
                   "redemption, tax, recovery) returning p in [0,1] with "
                   "p*profit_default + (1-p)*profit_ok == 0. clean = face*price_pct/100; dirty = clean+nkd; "
                   "profit_ok = coupons_gross*(1-tax) + redemption - max(redemption-clean,0)*tax - dirty; "
                   "recovered = recovery*redemption; "
                   "profit_default = recovered - max(recovered-clean,0)*tax - dirty; "
                   "if profit_ok <= 0 return None; if profit_default >= 0 return 0.0; "
                   "else return profit_ok/(profit_ok-profit_default)."),
     },
     "bond_xirr_simple": {
      "params": ["d0","a0","d1","a1","d2","a2"],
      "ranges": {"d0":(0.0,0.0),"a0":(-1000.0,-100.0),"d1":(0.2,0.9),"a1":(50.0,400.0),
                 "d2":(1.0,3.0),"a2":(900.0,1100.0)},
      "ref": _bond_xirr_simple, "tol": 1e-4,
      "question": ("Write a Python function bond_xirr_simple(d0, a0, d1, a1, d2, a2) returning the IRR r "
                   "that solves a0 + a1/(1+r)**d1 + a2/(1+r)**d2 == 0, where d are years from t0. "
                   "Use bisection starting from [-0.9999, 10] and expand the upper bound if needed."),
     },
'''

def find_dict_end(src, open_idx):
    depth = 0; i = open_idx; in_str = None; esc = False
    while i < len(src):
        ch = src[i]
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif src.startswith(in_str, i):
                i += len(in_str) - 1; in_str = None
        else:
            if src.startswith('"""', i) or src.startswith("'''", i):
                in_str = src[i:i+3]
                i += 2
            elif ch in "\"'":
                in_str = ch
            elif ch == "{": depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0: return i
        i += 1
    return -1

if '"bond_price_for_yield"' in s:
    print("note: SPECS already extended")
    gates["specs_inserted"] = True
else:
    cls = s.find("class MarketOracle:")
    sp = s.find("SPECS", cls)
    ob = s.find("{", sp)
    end = find_dict_end(s, ob)
    if end < 0:
        print("FAIL: cannot locate SPECS closing brace"); sys.exit(1)
    head = s[:end].rstrip()
    if not head.endswith(","):
        head += ","
    s = head + "\n" + NEW_SPECS + s[end:]
    gates["specs_inserted"] = True
    print("SPECS extended via brace matching at offset", end)

F.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(F), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

sys.path.insert(0, r"G:\Romul")
NEW_KINDS = ("bond_dirty_price","bond_coupon_tax","bond_net_profit",
             "bond_price_for_yield","breakeven_default_prob","bond_xirr_simple")
try:
    import scripts.market_oracle as mom
    importlib.reload(mom)
    mo = mom.MarketOracle()
    gates["all_specs_present"] = all(k in mo.SPECS for k in NEW_KINDS)
    gates["spec_count_10"] = len(mo.SPECS) == 10
    print("kinds:", list(mo.SPECS.keys()))

    for k in NEW_KINDS:
        try:
            t = mo.generate_task(k, seed=12345)
            p = mo.parse_task(t["text"])
            ns = {"math": math, k: getattr(mom, "_" + k)}
            exec(mo.make_test_code(k, p), ns)
            ns["test_" + k]()
            gates["runs_" + k] = True
        except Exception as e:
            gates["runs_" + k] = False
            print("  FAIL", k, type(e).__name__, str(e)[:110])

    # robustness: 20 seeds, no None answers
    for k in NEW_KINDS:
        ok = True
        for sd in range(20):
            t = mo.generate_task(k, seed=1000 + sd)
            if t["expected"] is None or not isinstance(t["expected"], (int, float)):
                ok = False; break
            if not math.isfinite(t["expected"]):
                ok = False; break
        gates["no_none_" + k] = ok

    # ROUND-TRIP: цена под цель -> подставляем обратно -> получаем ту же доходность
    rt_ok = True
    for tgt in (0.20, 0.25, 0.30, 0.35, 0.45):
        for nkd in (0.0, 10.0, 40.0):
            for cpn in (0.0, 100.0, 200.0):
                pct = mom._bond_price_for_yield(1000.0, nkd, cpn, 1000.0, 0.13, tgt)
                if pct is None:
                    rt_ok = False; continue
                profit = mom._bond_net_profit(1000.0, pct, nkd, cpn, 1000.0, 0.13, 0.0)
                dirty = mom._bond_dirty_price(1000.0, pct, nkd)
                got = profit / dirty
                if abs(got - tgt) > 1e-6:
                    rt_ok = False
                    print("  roundtrip mismatch tgt=%.2f got=%.6f" % (tgt, got))
    gates["roundtrip_price_for_yield"] = rt_ok

    prices = [mom._bond_price_for_yield(1000.0, 10.0, 200.0, 1000.0, 0.13, t)
              for t in (0.20, 0.25, 0.30, 0.35, 0.45)]
    gates["price_monotonic"] = all(prices[i] > prices[i+1] for i in range(len(prices)-1))
    print("price_for_yield 20/25/30/35/45%%:", [round(p, 2) for p in prices])

    p = mom._breakeven_default_prob(1000.0, 62.0, 8.63, 34.52, 1000.0, 0.13, 0.5)
    gates["breakeven_samolet"] = p is not None and 0.72 <= p <= 0.75
    print("breakeven Samolet recovery=50%%: %.4f" % p)

    r = mom._bond_xirr_simple(0.0, -1000.0, 1.0, 0.0, 1.0, 1100.0)
    gates["xirr_sanity"] = r is not None and abs(r - 0.10) < 1e-4
    print("xirr -1000 -> +1100 @1y: %.6f" % r)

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

print("\nALL GATES PASSED - MarketOracle: 10 kinds")
