"""Fix macro_oracle: TR в тождествах, разделители тысяч, реализм."""
from pathlib import Path
import re

src = Path(r"G:\Romul\scripts\macro_oracle.py")
txt = src.read_text(encoding="utf-8")
n = 0

# FIX 1: sectoral_balances с трансфертами
o1 = '''    if has("S", "I", "T", "G", "NX"):
        e = (d["S"] - d["I"]) + (d["T"] - d["G"])'''
n1 = '''    if has("S", "I", "T", "G", "NX"):
        tr = d.get("TR") or 0.0
        e = (d["S"] - d["I"]) + (d["T"] - tr - d["G"])'''
if o1 in txt:
    txt = txt.replace(o1, n1, 1); n += 1; print("FIX 1: sectoral_balances + TR")
else:
    print("FIX 1 SKIP")

# FIX 2: budget_deficit с трансфертами
o2 = '''    if has("deficit", "G", "T"):
        e = d["G"] - d["T"]'''
n2 = '''    if has("deficit", "G", "T"):
        tr = d.get("TR") or 0.0
        e = d["G"] + tr - d["T"]'''
if o2 in txt:
    txt = txt.replace(o2, n2, 1); n += 1; print("FIX 2: budget_deficit + TR")
else:
    print("FIX 2 SKIP")

# FIX 3: инфляция — реалистичный диапазон
o3 = '''    "gen": lambda r: {"p0": r.randint(100, 200),
                      "p1": r.randint(201, 240)},'''
n3 = '''    "gen": lambda r: {"p0": r.randint(100, 200),
                      "d": r.randint(1, 15)},
    "post": lambda p: dict(p, p1=p["p0"] + p["d"]),'''
if o3 in txt:
    txt = txt.replace(o3, n3, 1); n += 1; print("FIX 3: inflation 0.5-15%")
else:
    print("FIX 3 SKIP")

# FIX 4: скорость денег — P как индекс (база 100)
o4 = '''    "q": ("M={M}, уровень цен P={P}, реальный выпуск Y={Y}. "
          "Из M*V = P*Y найди скорость V = P*Y/M. Ответ - одно число."),
    "ans": lambda p: p["P"] * p["Y"] / p["M"],'''
n4 = '''    "q": ("M={M}, индекс цен P={P} (база=100), реальный выпуск Y={Y}. "
          "Из M*V = (P/100)*Y найди V = P*Y/(100*M). Ответ - одно число."),
    "ans": lambda p: p["P"] * p["Y"] / (100.0 * p["M"]),'''
if o4 in txt:
    txt = txt.replace(o4, n4, 1); n += 1; print("FIX 4: velocity P/100")
else:
    print("FIX 4 SKIP")

# FIX 5: уточнение, что T — чистые налоги
o5 = '''          "найди NX = (S - I) + (T - G). Ответ - одно число."'''
n5 = '''          "найди NX = (S - I) + (T - G), где T - чистые налоги "
          "(уже за вычетом трансфертов). Ответ - одно число."'''
if o5 in txt:
    txt = txt.replace(o5, n5, 1); n += 1; print("FIX 5: sectoral_nx T net")
else:
    print("FIX 5 SKIP")

src.write_text(txt, encoding="utf-8")

# FIX 6: extract_number — перезапись метода по строкам
lines = src.read_text(encoding="utf-8").splitlines()
start = None
for i, ln in enumerate(lines):
    if "def extract_number" in ln:
        start = i - 1 if lines[i - 1].strip() == "@staticmethod" else i
        break
if start is None:
    print("FIX 6 SKIP: extract_number not found")
    raise SystemExit(2)
end = None
for j in range(start + 1, len(lines)):
    if lines[j].startswith("    def "):
        end = j
        break
if end is None:
    end = len(lines)

block = [
    "    @staticmethod",
    "    def extract_number(response):",
    "        if response is None:",
    "            return None",
    '        s = str(response).replace(chr(160), " ").replace(chr(8239), " ")',
    '        s = s.replace(",", ".")',
    r'        m = re.search(r"ОТВЕТ\s*:\s*(-?\d[\d ]*(?:\.\d+)?)", s, re.I)',
    "        if m:",
    '            return float(m.group(1).replace(" ", ""))',
    "        def _norm(mm):",
    '            return mm.group(0).replace(" ", "")',
    r'        s = re.sub(r"(?<!\d)\d{1,3}(?: \d{3})+(?!\d)", _norm, s)',
    r'        nums = re.findall(r"-?\d+(?:\.\d+)?", s)',
    "        if not nums:",
    "            return None",
    "        return float(nums[-1])",
    "",
]
lines[start:end] = block
src.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("FIX 6: extract_number (thousands + OTVET)")
print("total fixes: %d/6" % (n + 1))
print("written:", src, src.stat().st_size, "bytes")
