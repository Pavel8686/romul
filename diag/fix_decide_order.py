from pathlib import Path
p = Path(r"G:\Romul\scripts\sft_train_v2.py")
lines = p.read_text(encoding="utf-8-sig").splitlines()
d = None
u = None
for i, ln in enumerate(lines):
    if ln == "def decide(hist, patience):":
        d = i
    if ln == "if A.unit_test:":
        u = i
if d is None or u is None:
    print("ABORT: markers not found", d, u)
    raise SystemExit(2)
if d < u:
    print("already ordered correctly")
    raise SystemExit(0)
end = None
for j in range(d, min(len(lines), d + 30)):
    if lines[j] == "    return bi, best, stop":
        end = j
        break
if end is None:
    print("ABORT: end of decide not found")
    raise SystemExit(2)
tail = end + 1
while tail < len(lines) and lines[tail].strip() == "":
    tail += 1
block = lines[d:tail]
del lines[d:tail]
u2 = None
for i, ln in enumerate(lines):
    if ln == "if A.unit_test:":
        u2 = i
        break
lines[u2:u2] = block
txt = "\n".join(lines) + "\n"
compile(txt, str(p), "exec")
p.write_text(txt, encoding="utf-8")
nd = nu = None
for i, ln in enumerate(txt.splitlines()):
    if ln == "def decide(hist, patience):":
        nd = i
    if ln == "if A.unit_test:":
        nu = i
print("decide at line", nd + 1, "| unit_test at line", nu + 1)
print("order ok:", nd < nu)
print("compile OK, size:", p.stat().st_size)
