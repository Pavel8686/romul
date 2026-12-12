import sys
from pathlib import Path

F = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = F.read_text(encoding="utf-8-sig").split("\n")

# ??????? ?????? ???? "if h.category == finance:" + "try:"
if_line = None
for i, line in enumerate(lines):
    if line.strip() == 'if h.category == "finance":':
        if_line = i; break
if if_line is None:
    print("FAIL: finance if not found"); sys.exit(1)
if try_line_check := (if_line + 1 < len(lines) and lines[if_line+1].strip() == "try:"):
    pass
else:
    print("FAIL: try after finance if not found"); sys.exit(1)
try_line = if_line + 1
print(f"First pair at lines {if_line+1}..{try_line+1}")

# ?????????, ???? ?? ?????? ???? (?????) ????? ?????
dup_if = None
if try_line + 1 < len(lines) and lines[try_line+1].strip() == 'if h.category == "finance":':
    dup_if = try_line + 1
    if dup_if + 1 < len(lines) and lines[dup_if+1].strip() == "try:":
        dup_try = dup_if + 1
        print(f"Duplicate pair at lines {dup_if+1}..{dup_try+1} ? removing")
        # ??????? ?????
        del lines[dup_if:dup_try+1]
    else:
        print("WARNING: second if without try, leaving as is")

# ?????? ???? try ?????????? ????? ????? try_line (?????? try_line+1)
# ?????????? ??? ??????? ??????
body_start = try_line + 1
first_body = None
for i in range(body_start, len(lines)):
    if lines[i].strip() == "":
        continue
    first_body = i; break
if first_body is None:
    print("FAIL: empty try body"); sys.exit(1)
cur_indent = len(lines[first_body]) - len(lines[first_body].lstrip(" "))
want_indent = 12   # try ?? 8 -> ???? ?? 12
shift = cur_indent - want_indent
print(f"First body line {first_body+1} indent={cur_indent}, want={want_indent}, shift=-{shift}")

if shift <= 0:
    print("Nothing to shift"); sys.exit(0)

# ??????? ????? ????? try (?????? except ?? ??????? 8, ?????? ? try)
except_idx = None
for i in range(first_body, len(lines)):
    s = lines[i]
    if s.strip() == "":
        continue
    ind = len(s) - len(s.lstrip(" "))
    if ind == 8 and s.lstrip().startswith("except"):
        except_idx = i; break
if except_idx is None:
    print("FAIL: matching except at indent 8 not found"); sys.exit(1)
print(f"except at line {except_idx+1}")

# ???????? ???? [first_body, except_idx) ????? ?? shift
for i in range(first_body, except_idx):
    s = lines[i]
    if s.strip() == "":
        continue
    ind = len(s) - len(s.lstrip(" "))
    new_ind = max(want_indent, ind - shift)
    lines[i] = " " * new_ind + s.lstrip(" ")

F.write_text("\n".join(lines), encoding="utf-8")
print("PATCHED: removed duplicate pair, aligned try body to 12")
