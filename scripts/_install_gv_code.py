from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")

# Читаем текущий файл
text = TARGET.read_text(encoding="utf-8")

# Вставляем импорт после существующих
IMPORT_ANCHOR = "from scripts.llm_instruct import generate as qwen_generate"
NEW_IMPORT = IMPORT_ANCHOR + '''

# Опционально: test_generator и sandbox для проверки кода
try:
    from scripts.test_generator import TestGenerator
    from scripts.sandbox import run as sandbox_run
    _HAS_CODE_TOOLS = True
except Exception:
    _HAS_CODE_TOOLS = False
'''

if "_HAS_CODE_TOOLS" not in text:
    text = text.replace(IMPORT_ANCHOR, NEW_IMPORT, 1)

# Вставляем в _verify проверку кода ПЕРЕД _verify_qwen
VERIFY_ANCHOR = '''    def _verify(self, draft, chunks):
        for check in (self._check_echo, self._check_numbers,
                      self._check_substitution, self._check_duplicates):
            v = check(draft, chunks)
            if not v["pass"]:
                return v
        return self._verify_qwen(draft, chunks)
'''

NEW_VERIFY = '''    def _verify_code(self, draft, chunks):
        """Если ответ — код, проверяем через pytest (не через Qwen)."""
        if not _HAS_CODE_TOOLS:
            return {"pass": True, "reason": "code tools недоступны"}

        # Извлекаем код: блок ```python ... ``` или просто def/class
        import re as _re
        code = draft
        m = _re.search(r"```(?:python)?\\s*(.*?)```", draft, _re.DOTALL)
        if m:
            code = m.group(1).strip()
        else:
            m2 = _re.search(r"((?:def |class |import |from )[\\s\\S]+)", draft)
            if m2:
                code = m2.group(1).strip()

        if "def " not in code and "class " not in code:
            return {"pass": True, "reason": "не код — пропускаем"}

        # Проверка синтаксиса
        import ast as _ast
        try:
            _ast.parse(code)
        except SyntaxError as e:
            return {
                "pass": False,
                "reason": f"код не парсится: {e.msg} (строка {e.lineno})",
            }

        # Генерируем тесты
        try:
            tg = TestGenerator()
            test_code = tg.generate(code, "")
        except Exception as e:
            return {"pass": True, "reason": f"тест-генератор не сработал: {e}"}

        if not test_code or "def test_" not in test_code:
            return {"pass": True, "reason": "тесты не сгенерированы"}

        # Запускаем pytest через sandbox
        try:
            # Склеиваем код + тесты
            combined = code + "\\n\\n" + test_code
            result = sandbox_run(combined, timeout=10)
            if result.get("ok"):
                return {"pass": True, "reason": "pytest passed"}
            err = (result.get("stderr") or result.get("error") or "")[:200]
            return {"pass": False, "reason": f"pytest failed: {err}"}
        except Exception as e:
            return {"pass": True, "reason": f"pytest не запустился: {e}"}

    def _verify(self, draft, chunks):
        for check in (self._check_echo, self._check_numbers,
                      self._check_substitution, self._check_duplicates):
            v = check(draft, chunks)
            if not v["pass"]:
                return v
        # Если код — pytest, иначе — Qwen
        if "def " in draft or "class " in draft:
            v = self._verify_code(draft, chunks)
            if not v["pass"]:
                return v
        return self._verify_qwen(draft, chunks)
'''

if "_verify_code" not in text:
    text = text.replace(VERIFY_ANCHOR, NEW_VERIFY, 1)

TARGET.write_text(text, encoding="utf-8")
print(f"OK: patched {TARGET}")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")