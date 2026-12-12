import sys, shutil, py_compile, importlib
from pathlib import Path

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "market_oracle.py"
BKDIR = ROOT / "_backup_patch"

print("=" * 68)
print("1. ТЕКУЩЕЕ СОСТОЯНИЕ")
try:
    compile(F.read_text(encoding="utf-8-sig"), "cur", "exec")
    print("   текущий файл: КОМПИЛИРУЕТСЯ")
    broken = False
except SyntaxError as e:
    print("   текущий файл: СЛОМАН ->", str(e).splitlines()[0][:70])
    broken = True

print("\n" + "=" * 68)
print("2. ПОИСК СТАБИЛЬНОГО БЭКАПА (без calc_, компилируется)")
best = None
for c in sorted(BKDIR.glob("market_oracle_*.py"), key=lambda p: p.stat().st_mtime, reverse=True):
    try:
        txt = c.read_text(encoding="utf-8-sig")
        compile(txt, str(c), "exec")
        nref = txt.count('"ref":')
        ncalc = txt.count('"calc_')
        tag = "СТабильный" if ncalc == 0 and nref >= 10 else ("числовой" if ncalc else "?")
        print("   OK   %-42s видов=%2d calc=%d [%s]" % (c.name, nref, ncalc, tag))
        if best is None and ncalc == 0 and nref >= 10:
            best = c
    except SyntaxError as e:
        print("   FAIL %-42s %s" % (c.name, str(e).splitlines()[0][:45]))

if best is None:
    print("\n   стабильный бэкап не найден, беру последний компилируемый")
    for c in sorted(BKDIR.glob("market_oracle_*.py"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            compile(c.read_text(encoding="utf-8-sig"), str(c), "exec"); best = c; break
        except SyntaxError:
            pass
if best is None:
    print("НЕТ целого бэкапа"); sys.exit(1)

print("\n   выбран:", best.name)
shutil.copy2(best, F)

print("\n" + "=" * 68)
print("3. ПРОВЕРКА ПОСЛЕ ВОССТАНОВЛЕНИЯ")
py_compile.compile(str(F), doraise=True)
sys.path.insert(0, str(ROOT))
import scripts.market_oracle as mom
importlib.reload(mom)
mo = mom.MarketOracle()
print("   компиляция: ОК | видов:", len(mo.SPECS))

ok = 0
for k in mo.SPECS:
    try:
        t = mo.generate_task(k, seed=7)
        p = mo.parse_task(t["text"])
        assert p and p.get("answer") is not None
        mo.make_test_code(k, p)
        ok += 1
    except Exception as e:
        print("   FAIL %s -> %s" % (k, str(e)[:60]))
print("   генерация+тест: %d/%d видов" % (ok, len(mo.SPECS)))
print("\nВОССТАНОВЛЕНО" if ok == len(mo.SPECS) else "\nЕСТЬ ПРОБЛЕМЫ")
