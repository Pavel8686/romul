import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "auto_learn_loop.py"

BK = ROOT / "_backup_patch" / ("loop2_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)

src = F.read_text(encoding="utf-8-sig")
patched = False

OLD_ARGS = '    ap.add_argument("--no-finance", action="store_true")'
NEW_ARGS = '''    ap.add_argument("--no-finance", action="store_true")
    ap.add_argument("--market-gen", type=int, default=2)
    ap.add_argument("--market-pop", type=int, default=3)
    ap.add_argument("--no-market", action="store_true")'''
if OLD_ARGS in src:
    src = src.replace(OLD_ARGS, NEW_ARGS)
    patched = True
    print("ADDED market args")
else:
    print("WARN: args anchor not found")

OLD_RETRY = "        if a.retry:"
NEW_BLOCK = '''        if not a.no_market and have_docker:
            t0 = time.time()
            try:
                r = e.evolve_branch(category="market",
                                    generations=a.market_gen,
                                    population_size=a.market_pop, top_n=2)
                rec["market"] = r
                log("market: verified=%s failed=%s (%.0fs)"
                    % (r.get("verified"), r.get("failed"), time.time() - t0))
            except Exception as ex:
                rec["market_error"] = "%s: %s" % (type(ex).__name__, ex)
                log("market ERROR: %s" % ex)

        if a.retry:'''
if OLD_RETRY in src and "a.no_market" not in src:
    src = src.replace(OLD_RETRY, NEW_BLOCK)
    patched = True
    print("ADDED market branch")
else:
    print("WARN: retry anchor not found or market already added")

OLD_CATS = '["coding", "finance"]'
NEW_CATS = '["coding", "finance", "market"]'
if OLD_CATS in src:
    src = src.replace(OLD_CATS, NEW_CATS)
    patched = True
    print("ADDED market to retry list")
else:
    print("WARN: retry categories anchor not found")

if patched:
    F.write_text(src, encoding="utf-8")
    py_compile.compile(str(F), doraise=True)
    print("PATCHED auto_learn_loop.py")
else:
    print("NOTHING PATCHED - file left unchanged")
