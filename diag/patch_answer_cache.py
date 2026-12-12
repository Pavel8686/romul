"""answer<-code fallback + кэш фитнеса в select()."""
from pathlib import Path
import sys
import inspect

src = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = src.read_bytes().decode("utf-8-sig").splitlines()

# 1. answer <- code
hit = False
for i, ln in enumerate(lines):
    if "self.replay.add(item)" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i:i] = [
            ind + 'if not item["answer"] and item["code"]:',
            ind + '    item["answer"] = item["code"]',
        ]
        hit = True
        print("answer<-code fallback inserted at line %d" % (i + 1))
        break
if not hit:
    print("WARN: self.replay.add(item) not found")

# 2. кэш фитнеса внутри select()
start = None
base = 0
for i, ln in enumerate(lines):
    if ln.lstrip().startswith("def select("):
        start = i
        base = len(ln) - len(ln.lstrip())
        break
if start is None:
    print("ERROR: select() not found")
    raise SystemExit(2)
end = len(lines)
for j in range(start + 1, len(lines)):
    ln = lines[j]
    if not ln.strip():
        continue
    cur = len(ln) - len(ln.lstrip())
    if cur <= base and ln.lstrip().startswith(("def ", "class ", "@")):
        end = j
        break
hit2 = False
for i in range(start, end):
    if lines[i].strip() == "f, fb = fitness_fn(h)":
        ind = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
        lines[i:i + 1] = [
            ind + "ck = (h.id, h.text)",
            ind + '_c = getattr(self, "_fit_cache", None)',
            ind + "if _c is None:",
            ind + "    _c = {}",
            ind + "    self._fit_cache = _c",
            ind + "if ck in _c:",
            ind + "    f, fb = _c[ck]",
            ind + "else:",
            ind + "    f, fb = fitness_fn(h)",
            ind + "    _c[ck] = (f, fb)",
        ]
        hit2 = True
        print("fitness cache inserted at line %d" % (i + 1))
        break
if not hit2:
    print("WARN: fitness_fn line not found in select")

text = "\n".join(lines) + "\n"
compile(text, str(src), "exec")
src.write_text(text, encoding="utf-8")
print("compile OK, written:", src.stat().st_size, "bytes")

sys.path.insert(0, r"G:\Romul")
from scripts.evolution_engine import EvolutionEngine as E
s = inspect.getsource(E._persist_verified_to_replay)
print("fallback present:", 'item["answer"] = item["code"]' in s)
s2 = inspect.getsource(E.select)
print("cache present:", "_fit_cache" in s2)
print("PATCH DONE")
