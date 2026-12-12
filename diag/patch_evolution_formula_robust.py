"""Робастный патч evolution_engine.py для поддержки формул."""
from pathlib import Path
import re

ee = Path(r"G:\Romul\scripts\evolution_engine.py")
text = ee.read_bytes().decode("utf-8-sig")

# Ищем точку вставки
target = "task = mo.parse_task(h.text)"
if target in text:
    if "if _payload.get('type') == 'formula':" in text:
        print("Обработка формул в fitness_finance уже присутствует.")
    else:
        indent = "        "
        new_code = f"""{indent}# Обработка задач-формул
{indent}if mo.MARKER in h.text:
{indent}    try:
{indent}        import json as _j
{indent}        _payload_str = h.text.split(mo.MARKER)[1].strip()
{indent}        _payload = _j.loads(_payload_str.splitlines()[0])
{indent}        if _payload.get('type') == 'formula':
{indent}            from scripts.macro_oracle import SPECS
{indent}            _kind = _payload.get('kind')
{indent}            _spec = SPECS.get(_kind, {{}})
{indent}            _question = _spec.get('question', '')
{indent}            _prompt = (
{indent}                "Ты — экономист-программист. " + _question + " "
{indent}                + "Ответ — ТОЛЬКО код функции на Python, без markdown."
{indent}            )
{indent}            _code = self._llm(_prompt, temperature=0.3)
{indent}            if not _code or 'def ' not in _code:
{indent}                return 0.0, 'FORMULA: нет валидного кода'
{indent}            from scripts.sandbox_docker import run_in_docker
{indent}            _test_code = _spec.get('test_code', '')
{indent}            _r = run_in_docker(_code, _test_code, timeout=60)
{indent}            if _r['ok']:
{indent}                h.code = _code
{indent}                h.answer = _code
{indent}                return 1.0, 'FORMULA: код прошёл тесты'
{indent}            else:
{indent}                _err = (_r.get('stderr') or _r.get('stdout') or '')[:200]
{indent}                return 0.0, f'FORMULA: тесты упали: {{_err}}'
{indent}    except Exception as e:
{indent}        return 0.0, f'FORMULA parse error: {{e}}'
"""
        text = text.replace(target, new_code + target)
        print("Добавлена обработка формул в fitness_finance.")
else:
    print("ERROR: не найден 'task = mo.parse_task(h.text)'")

# Нормализуем переносы строк и сохраняем
text = text.replace("\r\n", "\n").replace("\r", "\n")
ee.write_text(text, encoding="utf-8")

# Проверка компиляции
import py_compile
try:
    py_compile.compile(str(ee), doraise=True)
    print("compile OK")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR:", e)

print("PATCH DONE")
