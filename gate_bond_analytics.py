# -*- coding: utf-8 -*-
import sys, py_compile
from pathlib import Path

F = Path(r"G:\Romul\scripts\bond_analytics.py")
sys.path.insert(0, r"G:\Romul")
gates = {}

try:
    py_compile.compile(str(F), doraise=True)
    gates["compile"] = True
except Exception as e:
    gates["compile"] = False
    print("COMPILE FAIL:", e)

body = F.read_text(encoding="utf-8")
gates["cyrillic_intact"] = ("АНАЛИТИКА ОБЛИГАЦИИ" in body and "ДОПУЩЕНИЯ" in body and "???" not in body)

try:
    from scripts.bond_analytics import analyze, format_report, snapshot, xirr
    from datetime import date

    # известные значения, проверенные ранее на живом MOEX
    EXPECT = {
        "RU000A10B9Q9": ("ГЛОРАКС", "TQCB", 25.5, "2028-03-24"),
        "RU000A107RZ0": ("амолет", "TQCB", 21.0, "2027-01-24"),
        "RU000A107G22": ("КОРПСАН", "TQCB", 15.0, "2026-12-18"),
    }
    res = {}
    for isin, (nm, board, cpn, mat) in EXPECT.items():
        a = analyze(isin)
        res[isin] = a
        ok = a.get("ok") is True
        gates["ok_" + isin] = ok
        if not ok:
            print("FAIL", isin, a.get("reason"))
            continue
        s = a["snap"]
        gates["board_" + isin] = (s["board"] == board)
        gates["coupon_" + isin] = (abs((s["coupon_pct"] or 0) - cpn) < 0.01)
        gates["mat_" + isin] = (str(a["amortizations"][-1]["amortdate"]) == mat)
        gates["name_" + isin] = (nm in str(s["shortname"]) or nm in str(s["fullname"]))
        gates["flows_" + isin] = (a["coupons_n"] >= 1 and a["cp_gross"] > 0 and a["red_gross"] > 0)
        gates["math_" + isin] = (a["profit"] is not None and a["xirr_net"] is not None)
        gates["future_only_" + isin] = all(
            date.fromisoformat(r["coupondate"]) > date.today() for r in a["coupons"])
        gates["entry_" + isin] = any(e["max_price_pct"] is not None for e in a["entry"])

    gates["distress_samolet"] = res["RU000A107RZ0"].get("distress") is True
    gates["distress_corpsan"] = res["RU000A107G22"].get("distress") is True
    gates["no_distress_glorax"] = res["RU000A10B9Q9"].get("distress") is False
    gates["recovery_present"] = len(res["RU000A107RZ0"].get("recovery", [])) > 0

    # XIRR sanity: -1000 сегодня, +1100 через год -> ~10%
    r = xirr([(date(2026, 1, 1), -1000.0), (date(2027, 1, 1), 1100.0)])
    gates["xirr_sanity"] = (r is not None and abs(r - 0.10) < 0.005)

    # негативные тесты
    gates["bad_isin"] = (analyze("RU0000000000").get("ok") is False)
    gates["report_no_llm"] = ("АНАЛИТИКА ОБЛИГАЦИИ" in format_report(res["RU000A10B9Q9"]))

except Exception as e:
    gates["runtime"] = False
    print("RUNTIME FAIL:", type(e).__name__, e)
    import traceback; traceback.print_exc()

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    print("\nGATES FAILED - модуль НЕ удаляю, но интеграцию не делать. Пришлите вывод.")
    sys.exit(1)

print("\nALL GATES PASSED\n")
print(format_report(res["RU000A107RZ0"]))
