# -*- coding: utf-8 -*-
import re, sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\bond_analytics.py")
BK = Path(r"G:\Romul\_backup_patch") / ("bond_analytics_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

src = F.read_text(encoding="utf-8-sig")

# ---------- 1. адаптивная граница в xirr ----------
NEW_XIRR = '''def xirr(cfs, lo=-0.9999, hi=1000.0, iters=400):
    """IRR по фактическим датам, ACT/365. Граница расширяется自适应 при экстремальной доходности."""
    if not cfs or len(cfs) < 2:
        return None
    t0 = cfs[0][0]

    def npv(r):
        total = 0.0
        for d, a in cfs:
            yrs = (d - t0).days / 365.0
            total += a / ((1.0 + r) ** yrs)
        return total

    flo = npv(lo)
    fhi = npv(hi)
    tries = 0
    while flo * fhi > 0 and tries < 12:
        hi *= 10.0
        fhi = npv(hi)
        tries += 1
    if flo * fhi > 0:
        return None
    for _ in range(iters):
        mid = (lo + hi) / 2.0
        fm = npv(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo = mid
            flo = fm
    return (lo + hi) / 2.0
'''
NEW_XIRR = NEW_XIRR.replace("自适应", "автоматически")

hdr = re.search(r"^def xirr\s*\(", src, re.M)
if not hdr:
    print("FAIL: def xirr not found"); sys.exit(1)
start = hdr.start()
nl = src.find("\n", start)
if nl == -1:
    nl = len(src)
nxt = re.search(r"^(?:def |class |if __name__)", src[nl + 1:], re.M)
end = nl + 1 + nxt.start() if nxt else len(src)
src = src[:start] + NEW_XIRR.rstrip() + "\n\n\n" + src[end:]
print("xirr replaced (adaptive bracket)")

# ---------- 2. алгебраическая точка входа вместо бисекции ----------
NEW_ENTRY = '''    # --- точка входа: честная цена под целевую net-доходность (алгебра, без перебора) ---
    inflows = []
    for r in cp:
        inflows.append((_date(r["coupondate"]), _val(r) * (1.0 - tax)))
    for r in am:
        inflows.append((_date(r["amortdate"]), _val(r)))
    y_last = (last_date - today).days / 365.0
    f_fee = fee_pct / 100.0

    def fair_price(t):
        """Максимальная цена покупки, при которой net-XIRR >= t. Решается аналитически."""
        if t is None or t <= -0.9999:
            return None
        base = 1.0 + t
        pv = 0.0
        for d, a in inflows:
            pv += a / (base ** ((d - today).days / 365.0))
        k = tax / (base ** y_last)
        denom = 1.0 - k / (1.0 + f_fee)
        if denom <= 0:
            return None
        dy = (pv - k * red_gross - k * nkd / (1.0 + f_fee)) / denom
        cl = (dy - nkd) / (1.0 + f_fee)
        if cl >= red_gross:
            dy = pv
            cl = (dy - nkd) / (1.0 + f_fee)
        if cl <= 0 or dy <= 0:
            return None
        return round(cl / face * 100.0, 2), round(dy, 2)

    entry = []
    for t in targets:
        fp = fair_price(t)
        entry.append({"target_net_pct": round(t * 100, 2),
                      "max_price_pct": (fp[0] if fp else None),
                      "max_dirty": (fp[1] if fp else None)})

'''

pat = re.compile(r"    entry = \[\].*?(?=    warn = \[\])", re.DOTALL)
src, n = pat.subn(NEW_ENTRY, src)
print("entry blocks replaced:", n)
if n != 1:
    print("FAIL: expected exactly 1 entry block"); sys.exit(1)

F.write_text(src, encoding="utf-8")

# ---------- ГЕЙТЫ ----------
gates = {}
try:
    py_compile.compile(str(F), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

body = F.read_text(encoding="utf-8")
gates["cyrillic_intact"] = ("АНАЛИТИКА ОБЛИГАЦИИ" in body and "???" not in body)
gates["single_xirr"] = body.count("def xirr(") == 1
gates["single_entry"] = body.count("    entry = []") == 1

sys.path.insert(0, r"G:\Romul")
try:
    import importlib
    import scripts.bond_analytics as ba
    importlib.reload(ba)
    from datetime import date

    EXPECT = {"RU000A10B9Q9": ("TQCB", 25.5, "2028-03-24"),
              "RU000A107RZ0": ("TQCB", 21.0, "2027-01-24"),
              "RU000A107G22": ("TQCB", 15.0, "2026-12-18")}
    res = {}
    for isin, (board, cpn, mat) in EXPECT.items():
        a = ba.analyze(isin)
        res[isin] = a
        gates["ok_" + isin] = a.get("ok") is True
        if not a.get("ok"):
            print("FAIL", isin, a.get("reason")); continue
        s = a["snap"]
        gates["board_" + isin] = s["board"] == board
        gates["coupon_" + isin] = abs((s["coupon_pct"] or 0) - cpn) < 0.01
        gates["mat_" + isin] = str(a["amortizations"][-1]["amortdate"]) == mat
        gates["math_" + isin] = a["profit"] is not None and a["xirr_net"] is not None
        prices = [e["max_price_pct"] for e in a["entry"] if e["max_price_pct"] is not None]
        gates["entry_found_" + isin] = len(prices) == len(a["entry"])
        gates["entry_monotonic_" + isin] = all(prices[i] > prices[i + 1] for i in range(len(prices) - 1))
        gates["entry_positive_" + isin] = all(p > 0 for p in prices)

    r = ba.xirr([(date(2026, 1, 1), -1000.0), (date(2027, 1, 1), 1100.0)])
    gates["xirr_sanity"] = r is not None and abs(r - 0.10) < 0.005
    r2 = ba.xirr([(date(2026, 1, 1), -10.0), (date(2026, 1, 22), 20.0)])
    gates["xirr_extreme"] = r2 is not None and r2 > 1.0
    gates["distress_samolet"] = res["RU000A107RZ0"].get("distress") is True
    gates["no_distress_glorax"] = res["RU000A10B9Q9"].get("distress") is False
    gates["bad_isin"] = ba.analyze("RU0000000000").get("ok") is False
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

print("\nALL GATES PASSED\n")
for isin, a in res.items():
    s = a["snap"]
    print(str(s["shortname"]) + " | текущая цена " + str(s["price_pct"]) + "% | net XIRR " + str(a["xirr_net"]) + "%")
    for e in a["entry"]:
        print("   цель " + str(e["target_net_pct"]) + "% net -> не дороже "
              + str(e["max_price_pct"]) + "% = " + str(e["max_dirty"]) + " руб. с НКД")
    print("")
