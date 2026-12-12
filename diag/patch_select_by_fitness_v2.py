"""Fix select(): status by fitness for all; top_n only for survivors."""
from pathlib import Path
src = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = src.read_text(encoding="utf-8").splitlines()

start = None
indent = ""
for i, ln in enumerate(lines):
    if "scored.sort(key=lambda x: x.fitness, reverse=True)" in ln:
        start = i + 1
        indent = ln[:len(ln) - len(ln.lstrip())]
        break

if start is None:
    print("ERROR: sort line not found")
    raise SystemExit(2)

end = None
for j in range(start, len(lines)):
    if "return scored[:top_n]" in lines[j]:
        end = j
        break

if end is None:
    print("ERROR: return line not found")
    raise SystemExit(2)

new_block = [
    indent + "for h in scored:",
    indent + "    _thr = 0.7 if h.category == \"coding\" else 0.5",
    indent + "    h.status = \"verified\" if h.fitness >= _thr else \"failed\"",
    indent + "# FIX: top_n affects only selection for mutation, not status",
]

lines[start:end] = new_block
src.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("FIX applied: replaced lines %d..%d" % (start + 1, end + 1))
print("written:", src, src.stat().st_size, "bytes")
