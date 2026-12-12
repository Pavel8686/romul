"""Диагностика и исправление сохранения h.answer для числовых и формульных задач."""
import sys
from pathlib import Path
import inspect

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

ee_path = ROOT / "scripts" / "evolution_engine.py"
lines = ee_path.read_bytes().decode("utf-8-sig").splitlines()

print("=" * 70)
print("1. ПРОВЕРКА И ИСПРАВЛЕНИЕ СОХРАНЕНИЯ h.answer")
print("=" * 70)

# Исправляем числовые задачи (raw = self._llm(...))
hit_raw = False
for i, ln in enumerate(lines):
    if "raw = self._llm(prompt, temperature=_temp)" in ln:
        # Проверяем, есть ли уже h.answer = raw в следующих 3 строках
        if not any("h.answer = raw" in lines[i+j] for j in range(1, 4)):
            ind = ln[:len(ln) - len(ln.lstrip())]
            lines.insert(i + 1, ind + "h.answer = raw")
            hit_raw = True
            print(f"  [+] Добавлено h.answer = raw после строки {i+1}")

# Исправляем формулы (_code = self._llm(...))
hit_formula = False
for i, ln in enumerate(lines):
    if "_code = self._llm(_prompt, temperature=0.3)" in ln:
        # Ищем место перед запуском в Docker и вставляем сохранение
        for j in range(i+1, min(len(lines), i+10)):
            if "from scripts.sandbox_docker import run_in_docker" in lines[j]:
                # Проверяем, не добавлено ли уже
                if not any("h.answer = _code" in lines[j+k] for k in range(-3, 3)):
                    ind = lines[j][:len(lines[j]) - len(lines[j].lstrip())]
                    lines.insert(j, ind + "h.code = _code")
                    lines.insert(j + 1, ind + "h.answer = _code")
                    hit_formula = True
                    print(f"  [+] Добавлено h.code/h.answer = _code перед строкой {j+1}")
                break

if hit_raw or hit_formula:
    text = "\n".join(lines) + "\n"
    compile(text, str(ee_path), "exec")
    ee_path.write_text(text, encoding="utf-8")
    print("  [OK] Файл обновлен и скомпилирован.")
else:
    print("  [OK] Все сохранения ответов уже на месте.")

print("\n" + "=" * 70)
print("2. ПРОВЕРКА REPLAY BUFFER (последние 10 finance трейсов)")
print("=" * 70)

from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
finance_traces = [t for t in rb.items if t.get("category") == "finance"]

print(f"Всего finance трейсов: {len(finance_traces)}")
for t in finance_traces[-10:]:
    kind = t.get("kind", "NONE")
    verified = t.get("verified")
    fitness = t.get("fitness")
    task = str(t.get("task", ""))[:60]
    answer = str(t.get("answer", ""))[:60]
    code = str(t.get("code", ""))[:60]
    
    print(f"\n  kind: {kind}")
    print(f"  verified: {verified} | fitness: {fitness}")
    print(f"  task:   {task}...")
    print(f"  answer: {answer}...")
    print(f"  code:   {code}...")

print("\n" + "=" * 70)
print("3. ПРОВЕРКА ПАРСИНГА ФОРМУЛ В MacroOracle")
print("=" * 70)

from scripts.macro_oracle import MacroOracle
mo = MacroOracle()
test_text = "Напиши функцию...\n[MACRO_TASK]{\"kind\": \"formula_gdp_expenditure\", \"type\": \"formula\"}"
payload = mo.parse_task(test_text)
print(f"  parse_task результат: {payload}")
if payload:
    print(f"  kind из payload: {payload.get('kind')}")
    print(f"  type из payload: {payload.get('type')}")

print("\nДИАГНОСТИКА ЗАВЕРШЕНА")
