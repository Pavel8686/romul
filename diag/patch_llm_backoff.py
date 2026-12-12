"""_llm: backoff на 5xx + флаг INFRA; нормализация EOL; диагностика retry."""
from pathlib import Path
import re
import sys
import inspect

ROOT = Path(r"G:\Romul")
ee = ROOT / "scripts" / "evolution_engine.py"
raw = ee.read_bytes()
print("EOL before: CRLF=%d  CRCRLF=%d  size=%d"
      % (raw.count(b"\r\n"), raw.count(b"\r\r\n"), len(raw)))
t = raw.decode("utf-8-sig")
t = t.replace("\r\r\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
lines = t.splitlines()
print("lines after normalize:", len(lines))


def replace_method(lines, name, new_src):
    pat = re.compile(r"^(\s*)def " + re.escape(name) + r"\s*\(")
    start = None
    indent = ""
    for i, ln in enumerate(lines):
        m = pat.match(ln)
        if m:
            start = i
            indent = m.group(1)
            break
    if start is None:
        return False, "not found"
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
    for ln in new_src.split("\n"):
        if not ln.strip():
            out.append("")
        else:
            body = ln[4:] if ln.startswith("    ") else ln.lstrip()
            out.append(indent + body)
    lines[start:end] = out
    return True, "lines %d..%d" % (start + 1, end)


NEW_LLM = '''    def _llm(self, prompt: str, temperature: float = 0.7) -> str:
        """Ollama с backoff на 5xx/сбой. "" только после всех попыток."""
        import time as _t
        import requests
        self._llm_failed = False
        last = None
        for attempt in range(4):
            try:
                r = requests.post(
                    self.ollama_url,
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {"temperature": temperature,
                                    "num_predict": self.max_tokens},
                    },
                    timeout=300,
                )
                if r.status_code >= 500:
                    last = "HTTP %d" % r.status_code
                    _t.sleep(5 * (attempt + 1))
                    continue
                r.raise_for_status()
                return r.json().get("response", "").strip()
            except Exception as e:
                last = "%s: %s" % (type(e).__name__, e)
                _t.sleep(5 * (attempt + 1))
        self._llm_failed = True
        print(f"[EvolutionEngine] LLM failed after retries: {last}")
        return ""
'''

ok, info = replace_method(lines, "_llm", NEW_LLM)
print("_llm replaced:", ok, info)
if not ok:
    raise SystemExit(2)

# INFRA-метка в fitness_finance
hit = False
for i, ln in enumerate(lines):
    if "raw = self._llm(prompt, temperature=_temp)" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i + 1:i + 1] = [
            ind + 'if not raw and getattr(self, "_llm_failed", False):',
            ind + '    return 0.0, "INFRA: LLM недоступна (не ошибка модели)"',
        ]
        hit = True
        print("INFRA marker inserted in fitness_finance")
        break
if not hit:
    print("WARN: finance _llm call not found")

text = "\n".join(lines) + "\n"
compile(text, str(ee), "exec")
ee.write_text(text, encoding="utf-8")
print("compile OK, size:", ee.stat().st_size)

sys.path.insert(0, str(ROOT))
from scripts.evolution_engine import EvolutionEngine as E, Hypothesis

print("\n--- retry_failed source ---")
print(inspect.getsource(E.retry_failed))
print("\n--- Hypothesis.from_dict source ---")
print(inspect.getsource(Hypothesis.from_dict))
print("\n--- Hypothesis fields ---")
import dataclasses
print([f.name for f in dataclasses.fields(Hypothesis)])
print("\nbackoff present:", "for attempt in range(4)" in inspect.getsource(E._llm))
print("PATCH LLM DONE")
