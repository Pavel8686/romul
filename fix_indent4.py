import sys
from pathlib import Path

F = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = F.read_text(encoding="utf-8-sig").split("\n")

# ??????? task = mo.parse_task(h.text)
task_line = None
for i, line in enumerate(lines):
    if "task = mo.parse_task(h.text)" in line:
        task_line = i
        break
if task_line is None:
    print("FAIL: task line not found"); sys.exit(1)

base = len(lines[task_line]) - len(lines[task_line].lstrip(" "))
print(f"Base indent for task = {base} (line {task_line+1})")

# ?????????? ????? ?????
end = len(lines) - 1
for i in range(task_line + 1, len(lines)):
    s = lines[i]
    if s.strip() == "":
        continue
    indent = len(s) - len(s.lstrip(" "))
    if indent <= base and (s.lstrip().startswith("def ") or s.lstrip().startswith("class ")):
        end = i - 1; break
    if indent <= base and not s.lstrip().startswith(("#", ")", "]", "}")):
        end = i - 1; break

print(f"Block ends at line {end+1}")

# ??????? ?????? ???????? ?????? ????? task_line ? ?? ?????? ? ??? ?????? ???? base
first_indent = None
for i in range(task_line + 1, end + 1):
    s = lines[i]
    if s.strip() == "":
        continue
    first_indent = len(s) - len(s.lstrip(" "))
    break

if first_indent is None:
    print("FAIL: empty block"); sys.exit(1)

shift = first_indent - base
print(f"first_indent in block = {first_indent}, shift = -{shift}")

if shift <= 0:
    print("Nothing to shift"); sys.exit(0)

for i in range(task_line + 1, end + 1):
    s = lines[i]
    if s.strip() == "":
        continue
    indent = len(s) - len(s.lstrip(" "))
    new_indent = max(base, indent - shift)
    lines[i] = " " * new_indent + s.lstrip(" ")

F.write_text("\n".join(lines), encoding="utf-8")
print("PATCHED: aligned block to task indent")
