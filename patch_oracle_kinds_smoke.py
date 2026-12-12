# -*- coding: utf-8 -*-
import sys, shutil, py_compile, importlib
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\market_oracle.py")
BK = Path(r"G:\Romul\_backup_patch") / ("market_oracle_kinds_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
shutil.copy2(F, BK)
print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")
gates = {}

# ---------- 1. метод kinds() ----------
if "def kinds(self)" in s:
    print("note: kinds() already present")
    gates["kinds_method"] = True
else:
    anchor = "    def generate_task(self, kind, seed=None):"
    if anchor in s:
        s = s.replace(anchor,
            "    def kinds(self):\n"
            "        \"\"\"List of available task kinds.\"\"\"\n"
            "        return list(self.SPECS.keys())\n\n"
            + anchor, 1)
        gates["kinds_method"] = True
    else:
        gates["kinds_method"] = False
        print("FAIL: generate_task anchor not found")

F.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(F), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

sys.path.insert(0, r"G:\Romul")
try:
    import scripts.market_oracle as mom
    importlib.reload(mom)
    mo = mom.MarketOracle()
    gates["kinds_callable"] = callable(getattr(mo, "kinds", None))
    gates["kinds_returns_10"] = len(mo.kinds()) == 10
    print("kinds():", mo.kinds())

    # ---------- 2. песочница доступна ----------
    from scripts.sandbox_docker import run_in_docker
    gates["sandbox_import"] = True

    # проверяем песочницу на заведомо верном коде одного нового kind
    code = ("def bond_net_profit(face, price_pct, nkd, coupons_gross, redemption, tax, fee_pct):\n"
            "    clean = face * price_pct / 100.0\n"
            "    fee = clean * fee_pct / 100.0\n"
            "    dirty = clean + nkd + fee\n"
            "    tax_cp = max(coupons_gross, 0.0) * tax\n"
            "    gain = redemption - clean\n"
            "    tax_gain = max(gain, 0.0) * tax\n"
            "    return (coupons_gross - tax_cp) + redemption - tax_gain - dirty\n")
    t = mo.generate_task("bond_net_profit", seed=777)
    p = mo.parse_task(t["text"])
    test = mo.make_test_code("bond_net_profit", p)
    r = run_in_docker(code, test, timeout=60)
    print("sandbox result:", str(r)[:200])
    ok = (r is True) or (isinstance(r, dict) and (r.get("ok") or r.get("passed") or r.get("success")))
    if isinstance(r, tuple):
        ok = bool(r[0])
    gates["sandbox_runs_new_kind"] = bool(ok)

    # ---------- 3. smoke: 1 генерация, 2 особи ----------
    from scripts.evolution_engine import EvolutionEngine
    eng = EvolutionEngine()
    print("\nsmoke: evolve_branch(market, generations=1, population_size=2)")
    res = eng.evolve_branch(category="market", generations=1, population_size=2, top_n=2)
    print("smoke result:", str(res)[:400])
    gates["smoke_completed"] = res is not None
    if isinstance(res, dict):
        v = res.get("verified", res.get("verified_count", 0))
        f = res.get("failed", res.get("failed_count", 0))
        print("verified=%s failed=%s" % (v, f))
        gates["smoke_has_verified"] = (v or 0) >= 1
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

print("\nALL GATES PASSED - контур обучения готов к ночи")
