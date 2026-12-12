import sys
from pathlib import Path

F = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = F.read_text(encoding="utf-8-sig").split("\n")

task_line = None
for i, line in enumerate(lines):
    if "task = mo.parse_task(h.text)" in line:
        task_line = i; break
if task_line is None:
    print("FAIL: task not found"); sys.exit(1)

except_line = None
for i in range(task_line, len(lines)):
    if lines[i].lstrip().startswith("except Exception as e:"):
        except_line = i; break
if except_line is None:
    print("FAIL: except not found"); sys.exit(1)

print(f"task at {task_line+1}, except at {except_line+1}")

# ???????? ???? ????? ?? +12 (4 -> 16)
for i in range(task_line, except_line):
    if lines[i].strip() == "":
        continue
    lines[i] = "            " + lines[i]

# ????????? if + try ????? task
insert = [
    '        if h.category == "finance":',
    '            try:',
]
lines = lines[:task_line] + insert + lines[task_line:]

# ???????? except ?? +8 (4 -> 12)
except_idx = except_line + 2
lines[except_idx] = "        " + lines[except_idx]

F.write_text("\n".join(lines), encoding="utf-8")
print("PATCHED v2: finance branch restored, body at 16, except at 12")
