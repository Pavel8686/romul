"""Полная интеграция формул в эволюцию."""
from pathlib import Path
import sys
import inspect

ROOT = Path(r"G:\Romul")

# === A. MacroOracle: generate_task для формул ===
mo = ROOT / "scripts" / "macro_oracle.py"
lines = mo.read_bytes().decode("utf-8-sig").splitlines()

# Обновить формулы с явным именем функции
for i, ln in enumerate(lines):
    if '"alias": r"formula.*gdp|формула.*ввп.*расходам",' in ln:
        lines[i] = '    "alias": r"formula_gdp|formula.*gdp|формула.*ввп.*расходам",'
    if '"alias": r"formula.*velocity|формула.*скорость.*денег",' in ln:
        lines[i] = '    "alias": r"formula_velocity|formula.*velocity|формула.*скорость.*денег",'

# Найти generate_task и вставить обработку формул
hit = False
for i, ln in enumerate(lines):
    if "def generate_task(self, kind=None, seed=None):" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        # Найти строку "kind = kind or r.choice(self.kinds())"
        for j in range(i, min(len(lines), i + 15)):
            if "kind = kind or r.choice(self.kinds())" in lines[j]:
                # Вставить ПЕРЕД этой строкой проверку на формулы
                lines[j:j] = [
                    ind + "    if kind and kind.startswith('formula_'):",
                    ind + "        spec = SPECS[kind]",
                    ind + "        question = spec.get('question', '')",
                    ind + "        payload = {'kind': kind, 'type': 'formula'}",
                    ind + "        text = question + '\\n' + self.MARKER + json.dumps(payload, ensure_ascii=False)",
                    ind + "        return {'kind': kind, 'question': question, 'answer': 'formula',",
                    ind + "                'params': {}, 'text': text}",
                    ind,
                ]
                hit = True
                print("generate_task: формулы обработаны")
                break
        break
if not hit:
    print("WARN: generate_task не обновлён")

text_mo = "\n".join(lines) + "\n"
compile(text_mo, str(mo), "exec")
mo.write_text(text_mo, encoding="utf-8")
print("MacroOracle compile OK")

# === B. evolution_engine: fitness_finance ===
ee = ROOT / "scripts" / "evolution_engine.py"
lines = ee.read_bytes().decode("utf-8-sig").splitlines()

# Вставить обработку формул ПЕРЕД "task = mo.parse_task(h.text)"
hit2 = False
for i, ln in enumerate(lines):
    if "task = mo.parse_task(h.text)" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i:i] = [
            ind + "# Обработка задач-формул",
            ind + "if mo.MARKER in h.text:",
            ind + "    try:",
            ind + "        _payload_str = h.text.split(mo.MARKER)[1].strip()",
            ind + "        import json as _j",
            ind + "        _payload = _j.loads(_payload_str.splitlines()[0])",
            ind + "        if _payload.get('type') == 'formula':",
            ind + "            from scripts.macro_oracle import SPECS",
            ind + "            _kind = _payload.get('kind')",
            ind + "            _spec = SPECS.get(_kind, {})",
            ind + "            _question = _spec.get('question', '')",
            ind + "            _prompt = (",
            ind + '                "Ты — экономист-программист. " + _question + " "',
            ind + '                + "Ответ — ТОЛЬКО код функции на Python, без markdown."',
            ind + "            )",
            ind + "            _code = self._llm(_prompt, temperature=0.3)",
            ind + "            if not _code or 'def ' not in _code:",
            ind + "                return 0.0, 'FORMULA: нет валидного кода'",
            ind + "            from scripts.sandbox_docker import run_in_docker",
            ind + "            _test_code = _spec.get('test_code', '')",
            ind + "            _r = run_in_docker(_code, _test_code, timeout=60)",
            ind + "            if _r['ok']:",
            ind + "                h.code = _code",
            ind + "                h.answer = _code",
            ind + "                return 1.0, f'FORMULA: код прошёл тесты'",
            ind + "            else:",
            ind + "                _err = (_r.get('stderr') or _r.get('stdout') or '')[:200]",
            ind + "                return 0.0, f'FORMULA: тесты упали: {_err}'",
            ind + "    except Exception as e:",
            ind + "        return 0.0, f'FORMULA parse error: {e}'",
            ind,
        ]
        hit2 = True
        print("fitness_finance: обработка формул добавлена")
        break
if not hit2:
    print("WARN: fitness_finance не найден")

text_ee = "\n".join(lines) + "\n"
compile(text_ee, str(ee), "exec")
ee.write_text(text_ee, encoding="utf-8")
print("EvolutionEngine compile OK")

# === Проверка ===
sys.path.insert(0, str(ROOT))
from scripts.macro_oracle import MacroOracle
from scripts.evolution_engine import EvolutionEngine, Hypothesis

mo_inst = MacroOracle()
task = mo_inst.generate_task(kind="formula_gdp_expenditure", seed=123)
print("\n=== Тест генерации формулы ===")
print("kind:", task['kind'])
print("text preview:", task['text'][:120])
print("has FORMULA marker:", mo_inst.MARKER in task['text'])

e = EvolutionEngine()
h = Hypothesis("test_formula", "finance", task['text'])
print("\n=== Тест fitness_finance на формуле ===")
f, r = e.fitness_finance(h)
print(f"fitness={f:.3f} reason={r[:100]}")

print("\nPATCH FORMULA FULL DONE")
