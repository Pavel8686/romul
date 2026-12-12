"""Ремонт macro_oracle.py: убрать дубликат extract_number, вернуть @staticmethod."""
from pathlib import Path
import re
import sys
import inspect

src = Path(r"G:\Romul\scripts\macro_oracle.py")
text = src.read_text(encoding="utf-8")
lines = text.splitlines()

pat = re.compile(r"^\s*def extract_number\s*\(")
idxs = [i for i, ln in enumerate(lines) if pat.match(ln)]
print("extract_number defs at lines:", [i + 1 for i in idxs])

if not idxs:
    print("ERROR: extract_number not found")
    raise SystemExit(2)

removed = 0
for i in reversed(idxs[1:]):
    start = i
    if start > 0 and lines[start - 1].strip().startswith("@"):
        start -= 1
    indent = len(lines[i]) - len(lines[i].lstrip())
    end = len(lines)
    for j in range(i + 1, len(lines)):
        ln = lines[j]
        if not ln.strip():
            continue
        cur = len(ln) - len(ln.lstrip())
        if cur <= indent and ln.lstrip().startswith(("def ", "class ", "@")):
            end = j
            break
        if cur < indent:
            end = j
            break
    del lines[start:end]
    removed += 1
    print("removed duplicate block: lines %d..%d" % (start + 1, end))

idxs2 = [i for i, ln in enumerate(lines) if pat.match(ln)]
i = idxs2[0]
if i == 0 or lines[i - 1].strip() != "@staticmethod":
    lines.insert(i, "    @staticmethod")
    print("restored @staticmethod")
else:
    print("@staticmethod already present")

text = "\n".join(lines) + "\n"

# --- идемпотентная проверка FIX 1..5 ---
fixes = 0

o1 = '''    if has("S", "I", "T", "G", "NX"):
        e = (d["S"] - d["I"]) + (d["T"] - d["G"])'''
n1 = '''    if has("S", "I", "T", "G", "NX"):
        tr = d.get("TR") or 0.0
        e = (d["S"] - d["I"]) + (d["T"] - tr - d["G"])'''
if o1 in text:
    text = text.replace(o1, n1, 1); fixes += 1; print("re-applied FIX 1 (sectoral + TR)")

o2 = '''    if has("deficit", "G", "T"):
        e = d["G"] - d["T"]'''
n2 = '''    if has("deficit", "G", "T"):
        tr = d.get("TR") or 0.0
        e = d["G"] + tr - d["T"]'''
if o2 in text:
    text = text.replace(o2, n2, 1); fixes += 1; print("re-applied FIX 2 (deficit + TR)")

o3 = '''    "gen": lambda r: {"p0": r.randint(100, 200),
                      "p1": r.randint(201, 240)},'''
n3 = '''    "gen": lambda r: {"p0": r.randint(100, 200),
                      "d": r.randint(1, 15)},
    "post": lambda p: dict(p, p1=p["p0"] + p["d"]),'''
if o3 in text:
    text = text.replace(o3, n3, 1); fixes += 1; print("re-applied FIX 3 (inflation range)")

o4 = '''    "q": ("M={M}, уровень цен P={P}, реальный выпуск Y={Y}. "
          "Из M*V = P*Y найди скорость V = P*Y/M. Ответ - одно число."),
    "ans": lambda p: p["P"] * p["Y"] / p["M"],'''
n4 = '''    "q": ("M={M}, индекс цен P={P} (база=100), реальный выпуск Y={Y}. "
          "Из M*V = (P/100)*Y найди V = P*Y/(100*M). Ответ - одно число."),
    "ans": lambda p: p["P"] * p["Y"] / (100.0 * p["M"]),'''
if o4 in text:
    text = text.replace(o4, n4, 1); fixes += 1; print("re-applied FIX 4 (velocity P/100)")

o5 = '''          "найди NX = (S - I) + (T - G). Ответ - одно число."'''
n5 = '''          "найди NX = (S - I) + (T - G), где T - чистые налоги "
          "(уже за вычетом трансфертов). Ответ - одно число."'''
if o5 in text:
    text = text.replace(o5, n5, 1); fixes += 1; print("re-applied FIX 5 (T net)")

print("extra fixes applied now: %d (0 = уже были применены)" % fixes)

# --- синтаксис ДО записи ---
try:
    compile(text, str(src), "exec")
except SyntaxError as e:
    print("SYNTAX ERROR line %s: %s" % (e.lineno, e.msg))
    raise SystemExit(2)

src.write_text(text, encoding="utf-8")
print("written: %s (%d bytes)" % (src, src.stat().st_size))

# --- проверка РЕЗУЛЬТАТА, а не только синтаксиса ---
sys.path.insert(0, r"G:\Romul")
from scripts.macro_oracle import MacroOracle

is_static = isinstance(
    inspect.getattr_static(MacroOracle, "extract_number"), staticmethod
)
print("\nextract_number is staticmethod:", is_static)
print("--- source ---")
print(inspect.getsource(MacroOracle.extract_number))
print("smoke 'ОТВЕТ: 1 234,5' ->", MacroOracle.extract_number("ОТВЕТ: 1 234,5"))
print("smoke 'примерно 1 234,5' ->", MacroOracle.extract_number("примерно 1 234,5"))
print("\nREPAIR DONE")
