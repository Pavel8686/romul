"""D28: fix sectoral_nx + apply blacklist + control all formula specs."""
from pathlib import Path
import sys
import json
from collections import Counter
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
nl = chr(10)
print("=" * 70)
print("D28 FIX + FORMULA CONTROL")
print("=" * 70)
mo_p = ROOT / "scripts" / "macro_oracle.py"
lines = mo_p.read_bytes().decode("utf-8-sig").splitlines()
hit = False
for i, ln in enumerate(lines):
    if "sectoral_nx(100" in ln and "== 20" in ln:
        lines[i] = ln.replace("== 20", "== 30")
        hit = True
        print("FIX 1 line %d: %s" % (i + 1, lines[i].strip()))
        break
if not hit:
    print("FIX 1: pattern absent (already fixed?)")
if hit:
    t = nl.join(lines) + nl
    compile(t, str(mo_p), "exec")
    mo_p.write_text(t, encoding="utf-8")
    print("macro_oracle saved: %d bytes" % mo_p.stat().st_size)
ee_p = ROOT / "scripts" / "evolution_engine.py"
lines = ee_p.read_bytes().decode("utf-8-sig").splitlines()
hit2 = False
for i, ln in enumerate(lines):
    if ln.strip() == "kinds = mo.kinds()":
        ind = ln[:len(ln) - len(ln.lstrip())]
        blk = []
        blk.append(ind + "_all = mo.kinds()")
        blk.append(ind + "_bad = ('quantity_velocity', 'gdp_deflator',")
        blk.append(ind + "        'gdp_expenditure', 'sectoral_nx')")
        blk.append(ind + "kinds = [k for k in _all")
        blk.append(ind + "         if k.startswith('formula_') or k not in _bad]")
        lines[i:i + 1] = blk
        hit2 = True
        print("FIX 2 applied at line %d" % (i + 1))
        break
if not hit2:
    print("FIX 2: 'kinds = mo.kinds()' not found")
if hit2:
    t = nl.join(lines) + nl
    compile(t, str(ee_p), "exec")
    ee_p.write_text(t, encoding="utf-8")
    print("evolution_engine saved: %d bytes" % ee_p.stat().st_size)
d21 = ROOT / "diag" / "d21_full_evolution.py"
if d21.exists():
    ls = d21.read_bytes().decode("utf-8-sig").splitlines()
    for i, ln in enumerate(ls):
        if "formula_traces = " in ln and "reason" in ln:
            ind = ln[:len(ln) - len(ln.lstrip())]
            ls[i] = ind + "formula_traces = [t for t in finance_traces"
            ls.insert(i + 1, ind + '    if str(t.get("kind","")).startswith("formula_")]')
            t = nl.join(ls) + nl
            compile(t, str(d21), "exec")
            d21.write_text(t, encoding="utf-8")
            print("FIX 3: d21 formula counter repaired")
            break
from scripts.macro_oracle import MacroOracle, SPECS
from scripts.sandbox_docker import run_in_docker
mo = MacroOracle()
fk = [k for k in mo.kinds() if k.startswith("formula_")]
bad = ("quantity_velocity", "gdp_deflator", "gdp_expenditure", "sectoral_nx")
pool = [k for k in mo.kinds() if k.startswith("formula_") or k not in bad]
print("")
print("all kinds: %d | formula kinds: %d" % (len(mo.kinds()), len(fk)))
print("pool after blacklist: %d (formulas %d)" % (len(pool), len(fk)))
import inspect
from scripts.evolution_engine import EvolutionEngine as E
src = inspect.getsource(E._seed_population)
print("blacklist in _seed_population:", "_bad" in src)
REF = {}
c1 = "def gdp_expenditure(C, I, G, X, M):"
c1 += nl + "    return C + I + G + (X - M)"
REF["formula_gdp_expenditure"] = c1
c2 = "def quantity_velocity(M, P, Y):"
c2 += nl + "    return (P / 100) * Y / M"
REF["formula_quantity_velocity"] = c2
c3 = "def gdp_deflator(nom, real):"
c3 += nl + "    return (nom / real) * 100"
REF["formula_gdp_deflator"] = c3
c4 = "def sectoral_nx(S, I, T, G):"
c4 += nl + "    return (S - I) + (T - G)"
REF["formula_sectoral_nx"] = c4
print("")
print("=== CONTROL: reference code must pass every formula spec ===")
ok_all = 0
for k in fk:
    code = REF.get(k)
    tests = SPECS[k].get("test_code", "")
    if not code:
        print("  %-28s NO REFERENCE" % k)
        continue
    r = run_in_docker(code, tests, timeout=90)
    good = bool(r.get("ok"))
    ok_all += int(good)
    print("  %-28s ok=%s (%.1fs)" % (k, good, r.get("elapsed", 0)))
    if not good:
        print((r.get("stdout") or "")[-400:])
print("CONTROL: %d/%d formula specs accept correct code" % (ok_all, len(fk)))
from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
fin = [x for x in rb.items if x.get("category") == "finance"]
ftr = [x for x in fin if str(x.get("kind", "")).startswith("formula_")]
print("")
print("=== REPLAY (correct counting by kind) ===")
print("finance traces: %d | formula traces: %d" % (len(fin), len(ftr)))
cnt = Counter(str(x.get("kind")) for x in fin)
for k, v in cnt.most_common():
    print("   %-28s %d" % (k, v))
if ftr:
    last = ftr[-1]
    print("")
    print("last formula trace kind:", last.get("kind"))
    print("code:", str(last.get("code", ""))[:200].replace(nl, " | "))
print("")
print("D28 DONE")
