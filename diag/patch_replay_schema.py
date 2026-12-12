"""Единая схема replay-трейса + сохранение ответа модели на гипотезе."""
from pathlib import Path
import re
import sys
import inspect

src = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = src.read_bytes().decode("utf-8-sig").splitlines()

# 1. fitness_finance: сохранить ответ модели
hit = False
for i, ln in enumerate(lines):
    if "raw = self._llm(prompt, temperature=0.0)" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines.insert(i + 1, ind + "h.answer = raw")
        hit = True
        print("fitness_finance: h.answer saved (line %d)" % (i + 2))
        break
if not hit:
    print("WARN: raw=self._llm(...) not found in fitness_finance")

# 2. fitness_coding: сохранить код
hit2 = False
for i, ln in enumerate(lines):
    if "code = self._extract_code(h)" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines.insert(i + 1, ind + "h.code = code")
        hit2 = True
        print("fitness_coding: h.code saved (line %d)" % (i + 2))
        break
if not hit2:
    print("WARN: code=self._extract_code(h) not found")

# 3. заменить _persist_verified_to_replay целиком
NEW = '''    def _persist_verified_to_replay(self, h: Hypothesis):
        """V5: единая схема трейса task/answer/code/verified/fitness."""
        if not self.replay:
            return
        import time as _t
        mo = None
        try:
            from scripts.macro_oracle import MacroOracle
            mo = MacroOracle()
        except Exception:
            mo = None
        task_text = h.text
        kind = None
        expected = None
        if mo is not None:
            payload = mo.parse_task(h.text)
            if payload:
                task_text = h.text.split(mo.MARKER)[0].strip()
                kind = payload.get("kind")
                expected = payload.get("answer")
        item = {
            "task": task_text[:500],
            "answer": str(getattr(h, "answer", "") or "")[:2000],
            "code": str(getattr(h, "code", "") or "")[:4000],
            "category": h.category,
            "verified": True,
            "fitness": h.fitness,
            "kind": kind,
            "expected": expected,
            "lineage": list(h.lineage),
            "generation": h.generation,
            "source": "evolution",
            "timestamp": _t.time(),
        }
        try:
            self.replay.add(item)
        except Exception as e:
            print(f"[EvolutionEngine] replay.add error: {e}")
'''

pat = re.compile(r"^(\s*)def _persist_verified_to_replay\s*\(")
start = None
indent = ""
for i, ln in enumerate(lines):
    m = pat.match(ln)
    if m:
        start = i
        indent = m.group(1)
        break
if start is None:
    print("ERROR: _persist_verified_to_replay not found")
    raise SystemExit(2)
end = len(lines)
base = len(indent)
for j in range(start + 1, len(lines)):
    ln = lines[j]
    if not ln.strip():
        continue
    cur = len(ln) - len(ln.lstrip())
    if cur <= base and ln.lstrip().startswith(("def ", "class ", "@")):
        end = j
        break
    if cur < base:
        end = j
        break
out = []
for ln in NEW.split("\n"):
    if not ln.strip():
        out.append("")
    else:
        body = ln[4:] if ln.startswith("    ") else ln.lstrip()
        out.append(indent + body)
lines[start:end] = out
print("_persist_verified_to_replay replaced (lines %d..%d)" % (start + 1, end))

text = "\n".join(lines) + "\n"
compile(text, str(src), "exec")
src.write_text(text, encoding="utf-8")
print("compile OK, written:", src.stat().st_size, "bytes")

sys.path.insert(0, r"G:\Romul")
from scripts.evolution_engine import EvolutionEngine as E
s = inspect.getsource(E._persist_verified_to_replay)
print("has 'verified':", '"verified": True' in s)
print("has answer attr:", 'getattr(h, "answer"' in s)
print("has code attr:", 'getattr(h, "code"' in s)
print("PATCH REPLAY DONE")
