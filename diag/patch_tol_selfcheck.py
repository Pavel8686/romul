"""TOL_ABS 0.01 -> 1e-4 (не маскировать ошибки) + самопроверка в промпте."""
from pathlib import Path
import sys
import inspect

ROOT = Path(r"G:\Romul")

# --- 1. допуск ---
mo = ROOT / "scripts" / "macro_oracle.py"
t = mo.read_bytes().decode("utf-8-sig")
if "TOL_ABS = 0.01" in t:
    t = t.replace("TOL_ABS = 0.01", "TOL_ABS = 1e-4", 1)
    compile(t, str(mo), "exec")
    mo.write_text(t, encoding="utf-8")
    print("TOL_ABS -> 1e-4")
else:
    print("TOL_ABS: already narrowed or pattern absent")

# --- 2. самопроверка в промпте ---
ee = ROOT / "scripts" / "evolution_engine.py"
lines = ee.read_bytes().decode("utf-8-sig").splitlines()
hit = False
for i, ln in enumerate(lines):
    if "Если нужно округление" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i:i] = [
            ind + '+ "Перепроверь каждое сложение, вычитание и умножение: "',
            ind + '+ "пересчитай действие ещё раз, прежде чем записать результат. "',
        ]
        hit = True
        print("self-check inserted at line %d" % (i + 1))
        break
if not hit:
    print("WARN: rounding line not found")

text = "\n".join(lines) + "\n"
compile(text, str(ee), "exec")
ee.write_text(text, encoding="utf-8")
print("compile OK, size:", ee.stat().st_size)

sys.path.insert(0, str(ROOT))
from scripts.macro_oracle import MacroOracle, TOL_ABS
from scripts.evolution_engine import EvolutionEngine as E
print("TOL_ABS now:", TOL_ABS)
m = MacroOracle()
print("velocity 2.6599 vs 2.661603 ->",
      m.verify({"answer": 2.661603}, "ОТВЕТ: 2.6599")["pass"], "(expected False)")
print("rounding 17.1717 vs 17.171717 ->",
      m.verify({"answer": 17.171717}, "ОТВЕТ: 17.1717")["pass"], "(expected True)")
print("self-check in prompt:", "Перепроверь" in inspect.getsource(E.fitness_finance))
print("PATCH TOL DONE")
