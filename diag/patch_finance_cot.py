"""fitness_finance: разрешить пошаговые вычисления вместо 'только число'."""
from pathlib import Path
import sys
import inspect

ee = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = ee.read_bytes().decode("utf-8-sig").splitlines()

key = None
for i, ln in enumerate(lines):
    if "Ты — макроэкономист" in ln:
        key = i
        break
if key is None:
    print("ERROR: finance prompt not found")
    raise SystemExit(2)

start = None
for i in range(key, max(-1, key - 6), -1):
    if lines[i].strip().startswith("prompt = ("):
        start = i
        break
if start is None:
    print("ERROR: prompt = ( not found")
    raise SystemExit(2)

end = None
for j in range(key, min(len(lines), key + 12)):
    if lines[j].strip() == ")":
        end = j
        break
if end is None:
    print("ERROR: closing paren not found")
    raise SystemExit(2)

ind = lines[start][:len(lines[start]) - len(lines[start].lstrip())]
new = [
    ind + "prompt = (",
    ind + '    "Ты — макроэкономист. Реши задачу аккуратно, по шагам. "',
    ind + "    + question + \" \"",
    ind + '    + "Сначала выпиши промежуточные вычисления: каждую сумму, "',
    ind + '    + "разность и деление считай отдельной строкой, не в уме. "',
    ind + '    + "Затем на ПОСЛЕДНЕЙ строке напиши строго: ОТВЕТ: <число>. "',
    ind + '    + "Число без единиц измерения и без пробелов внутри. "',
    ind + '    + "Если нужно округление - до 4 знаков после запятой."',
    ind + ")",
]
lines[start:end + 1] = new
print("prompt replaced (lines %d..%d)" % (start + 1, end + 1))

text = "\n".join(lines) + "\n"
compile(text, str(ee), "exec")
ee.write_text(text, encoding="utf-8")
print("compile OK, size:", ee.stat().st_size)

sys.path.insert(0, r"G:\Romul")
from scripts.evolution_engine import EvolutionEngine as E
s = inspect.getsource(E.fitness_finance)
print("step-by-step present:", "по шагам" in s)
print("old ban removed:", "ТОЛЬКО число" not in s)
print("feedback kept:", "_prev" in s)
print("INFRA kept:", "INFRA" in s)
print("PATCH COT DONE")
