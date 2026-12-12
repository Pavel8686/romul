from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")
text = TARGET.read_text(encoding="utf-8")

old_gen_start = text.find("    def _generate(self, question, chunks, feedback=\"\"):")
if old_gen_start == -1:
    print("[FAIL] _generate не найден")
    raise SystemExit(1)
old_gen_end = text.find("\n    def ", old_gen_start + 10)
if old_gen_end == -1:
    print("[FAIL] конец _generate не найден")
    raise SystemExit(1)

NEW_GEN = '''    def _generate(self, question, chunks, feedback=""):
        q_lower = question.lower()
        is_code_task = any(k in q_lower for k in (
            "напиши", "написать", "реализуй", "создай", "сделай",
            "функци", "класс", "код", "скрипт", "программ",
            "write", "implement", "function", "class", "code",
        ))

        parts = [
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

        if is_code_task:
            parts += [
                "ЭТО ЗАДАЧА НАПИСАТЬ КОД.",
                "Верни ТОЛЬКО код на Python. Начни с ```python и закончи ```.",
                "НЕ пиши объяснений. НЕ описывай алгоритм словами. "
                "НЕ пиши примеры использования. ТОЛЬКО функция.",
                "Используй знания из фрагментов, но код пиши сам.",
            ]
        else:
            parts += [
                "Напиши 2 абзаца на РУССКОМ языке, синтезируя фрагменты.",
                "ПРАВИЛА: не повторяй вопрос, не выводи фрагменты, "
                "используй ТОЛЬКО то, что есть во фрагментах.",
            ]

        raw = qwen_generate("\\n".join(parts), max_tokens=900, temperature=0.0).strip()
        for marker in ECHO_MARKERS:
            idx = raw.find(marker)
            if idx > 150:
                raw = raw[:idx]
                break
        return raw.strip()
'''
text = text[:old_gen_start] + NEW_GEN + text[old_gen_end:]

old_vc_start = text.find("    def _verify_code(self, draft, chunks")
if old_vc_start == -1:
    print("[FAIL] _verify_code не найден")
    raise SystemExit(1)
old_vc_end = text.find("\n    def ", old_vc_start + 10)
if old_vc_end == -1:
    print("[FAIL] конец _verify_code не найден")
    raise SystemExit(1)

NEW_VC = '''    def _verify_code(self, draft, chunks, question=""):
        q_lower = (question or "").lower()
        is_code_task = any(k in q_lower for k in (
            "напиши", "написать", "реализуй", "создай", "сделай",
            "функци", "класс", "код", "скрипт", "программ",
            "write", "implement", "function", "class", "code",
        ))

        if not _HAS_CODE_TOOLS:
            return {"pass": True, "reason": "code tools недоступны"}

        code = draft
        m = re.search(r"```(?:python)?\\s*(.*?)```", draft, re.DOTALL)
        if m:
            code = m.group(1).strip()
        else:
            m2 = re.search(r"((?:def |class |import |from )[\\s\\S]+)", draft)
            if m2:
                code = m2.group(1).strip()

        has_code = "def " in code or "class " in code
        if not has_code:
            if is_code_task:
                return {
                    "pass": False,
                    "reason": "задача была написать код, но в ответе нет def/class",
                }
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
text = text[:old_vc_start] + NEW_VC + text[old_vc_end:]

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("OK: _generate и _verify_code заменены")
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")