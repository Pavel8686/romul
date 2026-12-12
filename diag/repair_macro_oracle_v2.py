"""Ремонт macro_oracle v2: снять BOM + убрать дубликат extract_number."""
from pathlib import Path
import re
import sys
import inspect

src = Path(r"G:\Romul\scripts\macro_oracle.py")
raw = src.read_bytes()
had_bom = raw.startswith(b"\xef\xbb\xbf")
print("BOM present:", had_bom)
text = raw.decode("utf-8-sig")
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
print("duplicates removed:", removed)

idxs2 = [i for i, ln in enumerate(lines) if pat.match(ln)]
i = idxs2[0]
if i == 0 or lines[i - 1].strip() != "@staticmethod":
    lines.insert(i, "    @staticmethod")
    print("restored @staticmethod")
else:
    print("@staticmethod already present")

text = "\n".join(lines) + "\n"
text = text.lstrip("\ufeff")

try:
    compile(text, str(src), "exec")
    print("compile: OK")
except SyntaxError as e:
    print("SYNTAX ERROR line %s: %s" % (e.lineno, e.msg))
    raise SystemExit(2)

src.write_text(text, encoding="utf-8")
print("written: %s (%d bytes)" % (src, src.stat().st_size))
print("BOM now:", src.read_bytes().startswith(b"\xef\xbb\xbf"))

sys.path.insert(0, r"G:\Romul")
from scripts.macro_oracle import MacroOracle

is_static = isinstance(
    inspect.getattr_static(MacroOracle, "extract_number"), staticmethod
)
print("\nextract_number is staticmethod:", is_static)
print("--- source ---")
print(inspect.getsource(MacroOracle.extract_number))
print("smoke 'ОТВЕТ: 1 234,5'    ->", MacroOracle.extract_number("ОТВЕТ: 1 234,5"))
print("smoke 'примерно 1 234,5'  ->", MacroOracle.extract_number("примерно 1 234,5"))
print("\nREPAIR DONE")
