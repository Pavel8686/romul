from pathlib import Path
import re
p = Path(r"G:\Romul\diag\d40_baseline_hardbench.py")
t = p.read_bytes().decode("utf-8-sig")
lines = t.splitlines()
pat = re.compile(r"^(\s*)(elif|if)\s+abs\(got - expected\) <= .+:\s*$")
hit = False
for i, ln in enumerate(lines):
    m = pat.match(ln)
    if m:
        indent, kw = m.group(1), m.group(2)
        lines[i] = indent + kw + " abs(got - expected) <= max(1e-6, 0.01 * abs(expected)):"
        hit = True
        print("patched line", i + 1)
        break
if not hit:
    print("NOT FOUND"); raise SystemExit(2)
text = "\n".join(lines) + "\n"
compile(text, str(p), "exec")
p.write_text(text, encoding="utf-8")
print("OK, size:", p.stat().st_size)
