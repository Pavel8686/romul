"""few-shot из verified-трейсов того же kind в fitness_finance + переключатель."""
from pathlib import Path
import sys
import inspect

ee = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = ee.read_bytes().decode("utf-8-sig").splitlines()

qidx = None
for i, ln in enumerate(lines):
    if "question = h.text.split(mo.MARKER)[0].strip()" in ln:
        qidx = i
        break
if qidx is None:
    print("ERROR: question line not found")
    raise SystemExit(2)
ind = lines[qidx][:len(lines[qidx]) - len(lines[qidx].lstrip())]

shots = [
    ind + 'shots = ""',
    ind + 'if getattr(self, "_use_fewshot", True):',
    ind + "    try:",
    ind + "        from scripts.replay_buffer import ReplayBuffer",
    ind + "        _rb = ReplayBuffer()",
    ind + "        _same = [x for x in _rb.items",
    ind + '                 if x.get("category") == "finance"',
    ind + '                 and x.get("verified") is True',
    ind + '                 and x.get("kind") == task.get("kind")',
    ind + '                 and x.get("answer")]',
    ind + "        for _x in _same[-2:]:",
    ind + '            shots += ("Пример решения похожей задачи:" + chr(10)',
    ind + '                      + str(_x.get("task", ""))[:300] + chr(10)',
    ind + '                      + str(_x.get("answer", ""))[:600]',
    ind + "                      + chr(10) + chr(10))",
    ind + "    except Exception:",
    ind + '        shots = ""',
]
lines[qidx + 1:qidx + 1] = shots
print("few-shot block inserted after line %d" % (qidx + 1))

fidx = None
for i in range(qidx, min(len(lines), qidx + 60)):
    if lines[i].strip() == "import re as _re":
        fidx = i
        break
if fidx is None:
    print("ERROR: feedback block not found")
    raise SystemExit(2)
lines[fidx:fidx] = [ind + "prompt = shots + prompt"]
print("shots prepended to prompt at line %d" % (fidx + 1))

text = "\n".join(lines) + "\n"
compile(text, str(ee), "exec")
ee.write_text(text, encoding="utf-8")
print("compile OK, size:", ee.stat().st_size)

sys.path.insert(0, r"G:\Romul")
from scripts.evolution_engine import EvolutionEngine as E
s = inspect.getsource(E.fitness_finance)
print("fewshot present:", "_use_fewshot" in s)
print("shots prepended:", "prompt = shots + prompt" in s)
print("PATCH FEWSHOT DONE")
