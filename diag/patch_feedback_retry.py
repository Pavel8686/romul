"""Retry с обратной связью: finance temp 0->0.5 + свой неверный ответ; coding 0.3->0.7."""
from pathlib import Path
import sys
import inspect
import json
import re

ROOT = Path(r"G:\Romul")
ee = ROOT / "scripts" / "evolution_engine.py"
lines = ee.read_bytes().decode("utf-8-sig").splitlines()

# ---- A. finance: feedback + температура ----
idx = None
for i, ln in enumerate(lines):
    if "raw = self._llm(prompt, temperature=0.0)" in ln:
        idx = i
        break
if idx is None:
    print("ERROR: finance _llm call not found")
    raise SystemExit(2)
ind = lines[idx][:len(lines[idx]) - len(lines[idx].lstrip())]
block = [
    ind + "import re as _re",
    ind + '_fr = getattr(h, "fossil_reason", "") or ""',
    ind + '_m = _re.search(r"got=(-?[\\d.]+)", _fr)',
    ind + "_prev = _m.group(1) if _m else None",
    ind + "_temp = 0.0",
    ind + "if _prev is not None:",
    ind + "    _temp = 0.5",
    ind + '    prompt = prompt + (" Твой предыдущий ответ " + _prev',
    ind + '                       + " был НЕВЕРНЫМ. Перепроверь формулу, знаки"',
    ind + '                       + " и порядок действий, затем вычисли заново.")',
    ind + 'elif "got=None" in _fr:',
    ind + "    _temp = 0.5",
]
lines[idx:idx + 1] = block + [ind + "raw = self._llm(prompt, temperature=_temp)"]
print("finance feedback retry inserted at line %d" % (idx + 1))

# ---- B. coding: температура при повторе ----
start = None
for i, ln in enumerate(lines):
    if ln.lstrip().startswith("def _extract_code("):
        start = i
        break
if start is not None:
    end = len(lines)
    base = len(lines[start]) - len(lines[start].lstrip())
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if not ln.strip():
            continue
        cur = len(ln) - len(ln.lstrip())
        if cur <= base and ln.lstrip().startswith(("def ", "class ", "@")):
            end = j
            break
    done = False
    for i in range(start, end):
        if "code = self._llm(" in lines[i]:
            ind2 = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
            lines[i:i] = [
                ind2 + '_fr2 = getattr(h, "fossil_reason", "") or ""',
                ind2 + "_t = 0.7 if _fr2 else 0.3",
            ]
            done = True
            break
    if done:
        for i in range(start, min(end + 2, len(lines))):
            if "temperature=0.3," in lines[i]:
                lines[i] = lines[i].replace("temperature=0.3,", "temperature=_t,")
                print("coding retry temperature wired")
                break
else:
    print("WARN: _extract_code not found")

text = "\n".join(lines) + "\n"
compile(text, str(ee), "exec")
ee.write_text(text, encoding="utf-8")
print("compile OK, written:", ee.stat().st_size, "bytes")

# ---- C. архивировать coding-узлы вне покрытия оракула (fitness 0.5) ----
cp = ROOT / "data" / "knowledge_tree" / "coding.json"
if cp.exists():
    tr = json.loads(cp.read_text(encoding="utf-8-sig"))
    nodes = tr.get("nodes", {})
    drop = {k: v for k, v in nodes.items()
            if abs(float(v.get("fitness", 0)) - 0.5) < 1e-9}
    if drop:
        ap = ROOT / "data" / "knowledge_tree" / "coding_uncovered.json"
        old = {}
        if ap.exists():
            old = json.loads(ap.read_text(encoding="utf-8-sig"))
        old.update(drop)
        ap.write_text(json.dumps(old, ensure_ascii=False, indent=2),
                      encoding="utf-8")
        for k in drop:
            nodes.pop(k, None)
        tr["nodes"] = nodes
        tr["verified"] = [i for i in nodes if nodes[i].get("status") == "verified"]
        tr["failed"] = [i for i in nodes if nodes[i].get("status") != "verified"]
        cp.write_text(json.dumps(tr, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print("coding uncovered archived:", len(drop))

# ---- D. показать _llm для следующего патча (backoff на 500) ----
sys.path.insert(0, str(ROOT))
from scripts.evolution_engine import EvolutionEngine as E
print("\n--- _llm source (для backoff-патча) ---")
print(inspect.getsource(E._llm))
s = inspect.getsource(E.fitness_finance)
print("finance feedback present:", "_prev" in s)
print("expected NOT leaked:", "expected" not in s.split("prompt = prompt +")[1][:400]
      if "prompt = prompt +" in s else "n/a")
print("\nPATCH FEEDBACK DONE")
