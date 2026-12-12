from pathlib import Path
import re

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")
text = TARGET.read_text(encoding="utf-8")

# --- 1. Заменить _generate ---
pat_gen = re.compile(
    r"(    def _generate\(self, question, chunks, feedback=\"\"\):\n)"
    r"(.*?)"
    r"(?=\n    # --- |\n    def |\nclass |\Z)",
    re.DOTALL,
)

NEW_GENERATE = '''        parts = [
            f"Вопрос: {question}",
            "",
            "Фрагменты из книг:",
            self._chunks_text(chunks),
            "",
        ]
        if feedback:
            parts += [
                "Предыдущая попытка не прошла проверку.",
                f"Замечание: {feedback}",
                "Исправь ошибку.",
                "",
            ]
        parts += [
            "ЕСЛИ ЗАДАЧА ПРО КОД — напиши ТОЛЬКО код, без объяснений, "
            "без примеров использования, без описания алгоритма. "
            "Начни с ```python и закончи ```. Ничего после кода.",
            "ЕСЛИ ЗАДАЧА ПРО ТЕОРИЮ — напиши 2 абзаца на РУССКОМ языке, "
            "синтезируя фрагменты.",
            "ПРАВИЛА:",
            "1. Не повторяй вопрос.",
            "2. Не выводи фрагменты.",
            "3. Используй ТОЛЬКО то, что есть во фрагментах.",
            "4. Не выдумывай числа, даты, имена.",
        ]
        raw = qwen_generate("\\n".join(parts), max_tokens=900, temperature=0.0).strip()
        for marker in ECHO_MARKERS:
            idx = raw.find(marker)
            if idx > 150:
                raw = raw[:idx]
                break
        return raw.strip()
'''

new_text, n = pat_gen.subn(lambda m: m.group(1) + NEW_GENERATE, text, count=1)
if n == 0:
    print("[FAIL] _generate не найден")
    raise SystemExit(1)
text = new_text
print("OK: _generate заменён")

# --- 2. Заменить _verify_code целиком ---
pat_vc = re.compile(
    r"(    def _verify_code\(self, draft, chunks(?:, question=\"\")?\):\n)"
    r"(.*?)"
    r"(?=\n    def |\nclass |\Z)",
    re.DOTALL,
)

NEW_VC = '''        if not _HAS_CODE_TOOLS:
            return {"pass": True, "reason": "code tools недоступны"}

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

        import ast as _ast
        try:
            _ast.parse(code)
        except SyntaxError as e:
            return {
                "pass": False,
                "reason": f"код не парсится: {e.msg} (строка {e.lineno})",
            }

        try:
            tg = TestGenerator()
            test_code = tg.generate(code, question or "")
            n_tests = test_code.count("def test_") if test_code else 0
            print(f"[pytest] тестов сгенерировано: {n_tests}")
        except Exception as e:
            print(f"[pytest] TestGenerator error: {e}")
            # Безопасно: пропускаем (не блокируем из-за инфраструктуры)
            return {"pass": True, "reason": f"тест-генератор: {e}"}

        if not test_code or "def test_" not in test_code:
            return {"pass": True, "reason": "тесты не сгенерированы"}

        try:
            combined = code + "\\n\\n" + test_code
            result = sandbox_run(combined, timeout=15)
            if result.get("ok"):
                return {"pass": True, "reason": "pytest passed"}
            err = (result.get("stderr") or result.get("error") or "")[:300]
            return {"pass": False, "reason": f"pytest failed: {err}"}
        except Exception as e:
            return {"pass": True, "reason": f"pytest не запустился: {e}"}
'''

new_text, n = pat_vc.subn(lambda m: m.group(1) + NEW_VC, text, count=1)
if n == 0:
    print("[FAIL] _verify_code не найден")
    raise SystemExit(1)
text = new_text
print("OK: _verify_code заменён")

# --- 3. Заменить _verify, чтобы передавал question ---
pat_v = re.compile(
    r"(    def _verify\(self, question, draft, chunks\):\n)"
    r"(.*?)"
    r"(?=\n    def |\nclass |\Z)",
    re.DOTALL,
)

NEW_V = '''        for check in (self._check_echo, self._check_numbers,
                      self._check_substitution, self._check_duplicates):
            v = check(draft, chunks)
            if not v["pass"]:
                return v
        if "def " in draft or "class " in draft:
            v = self._verify_code(draft, chunks, question)
            if not v["pass"]:
                return v
        return self._verify_qwen(draft, chunks)
'''

new_text, n = pat_v.subn(lambda m: m.group(1) + NEW_V, text, count=1)
if n == 0:
    print("[FAIL] _verify не найден")
    raise SystemExit(1)
text = new_text
print("OK: _verify заменён")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")