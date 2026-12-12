"""Диагностика формул: показать код модели, тест и полную ошибку."""
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle, SPECS
from scripts.evolution_engine import EvolutionEngine, Hypothesis
from scripts.sandbox_docker import run_in_docker

print("=" * 70)
print("D19 FORMULA DEBUG")
print("=" * 70)

mo = MacroOracle()
e = EvolutionEngine()

# Генерируем задачу
task = mo.generate_task(kind="formula_gdp_expenditure", seed=123)
print("\n=== Задача ===")
print("kind:", task['kind'])
print("question:", task['question'])

# Генерируем код
h = Hypothesis("debug", "finance", task['text'])
import json
payload = json.loads(task['text'].split(mo.MARKER)[1].splitlines()[0])
kind = payload.get('kind')
spec = SPECS.get(kind, {})
question = spec.get('question', '')
prompt = "Ты — экономист-программист. " + question + " Ответ — ТОЛЬКО код функции на Python, без markdown."

print("\n=== Prompt ===")
print(prompt[:200])

code = e._llm(prompt, temperature=0.3)
print("\n=== Сгенерированный код ===")
print(code)

# Тест
test_code = spec.get('test_code', '')
print("\n=== Тест ===")
print(test_code)

# Запуск в Docker
print("\n=== Docker run ===")
r = run_in_docker(code, test_code, timeout=60)
print("ok:", r['ok'])
print("elapsed:", r['elapsed'])
print("\n=== STDOUT ===")
print(r.get('stdout', ''))
print("\n=== STDERR ===")
print(r.get('stderr', ''))

print("\nD19 DONE")
