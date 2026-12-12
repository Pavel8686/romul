import sys
from pathlib import Path

F = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = F.read_text(encoding="utf-8-sig").split("\n")

# ??????? "if h.category == finance:" (??????)
if_line = None
for i, line in enumerate(lines):
    if line.strip() == 'if h.category == "finance":':
        if_line = i; break
if if_line is None:
    print("FAIL: finance if not found"); sys.exit(1)

# ????????? ?????? ?????? ???? try:
try_line = if_line + 1
if lines[try_line].strip() != "try:":
    print(f"FAIL: expected try: at line {try_line+1}, got: {lines[try_line]!r}")
    sys.exit(1)
print(f"if at {if_line+1}, try at {try_line+1}")

# ??????? ?????? except (?? ??????? 12, ????? try_line)
except_line = None
for i in range(try_line + 1, len(lines)):
    s = lines[i]
    if s.strip() == "":
        continue
    ind = len(s) - len(s.lstrip(" "))
    if ind == 12 and s.lstrip().startswith("except"):
        except_line = i; break
if except_line is None:
    print("FAIL: matching except at indent 12 not found"); sys.exit(1)
print(f"except at {except_line+1}")

# ???????? ???? try [try_line+1, except_line) ?????? ?? +4
# (12 -> 16, 24 -> 28, ? ?.?.)
for i in range(try_line + 1, except_line):
    s = lines[i]
    if s.strip() == "":
        continue
    lines[i] = "    " + s

# ???? except: ?????? ????? ????? except_line ? ???????? ?? +4, ???? ??? ?? 12
body = except_line + 1
while body < len(lines) and lines[body].strip() == "":
    body += 1
if body < len(lines):
    ind = len(lines[body]) - len(lines[body].lstrip(" "))
    if ind == 12:
        lines[body] = "    " + lines[body]
        print(f"Shifted except body at line {body+1} (12 -> 16)")
    else:
        print(f"WARNING: except body indent={ind}, expected 12 (line {body+1})")

F.write_text("\n".join(lines), encoding="utf-8")
print("PATCHED: try body shifted 12 -> 16")
