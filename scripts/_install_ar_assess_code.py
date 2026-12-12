from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\active_rag.py")
text = TARGET.read_text(encoding="utf-8")

# Найти _assess и заменить
OLD_MARKER = "    def _assess(self, question, chunks):"
start = text.find(OLD_MARKER)
if start == -1:
    print("[FAIL] _assess не найден")
    raise SystemExit(1)

# Найти конец метода — следующий "    def " или "\nclass "
next_def = text.find("\n    def ", start + len(OLD_MARKER))
if next_def == -1:
    next_def = text.find("\nclass ", start + len(OLD_MARKER))
if next_def == -1:
    print("[FAIL] конец _assess не найден")
    raise SystemExit(1)

NEW_ASSESS = '''    def _assess(self, question, chunks):
        q_lower = question.lower()
        is_code_task = any(k in q_lower for k in (
            "напиши", "написать", "реализуй", "создай", "сделай",
            "функци", "класс", "код", "скрипт", "программ",
            "write", "implement", "function", "class", "code",
        ))

        formatted = "\\n\\n".join(
            f"[{i+1}] {self._text(c)[:500]}"
            for i, c in enumerate(chunks[:8])
            if self._text(c)
        )

        if is_code_task:
            # Для задач на код: достаточно ОПИСАНИЯ алгоритма/темы
            prompt = (
                f"Вопрос: {question}\\n\\n"
                f"Фрагменты:\\n{formatted}\\n\\n"
                "Это задача НАПИСАТЬ КОД. Достаточно ли во фрагментах "
                "ОПИСАНИЯ алгоритма/темы/примера, чтобы написать функцию? "
                "Готовый код во фрагментах НЕ обязателен — достаточно описания.\\n"
                'Верни ТОЛЬКО JSON: {"enough": true/false, "missing": "..."}'
            )
        else:
            prompt = (
                f"Вопрос: {question}\\n\\n"
                f"Фрагменты:\\n{formatted}\\n\\n"
                "Содержат ли фрагменты информацию про КАЖДОЕ понятие из вопроса?\\n"
                'Верни ТОЛЬКО JSON: {"enough": true/false, "missing": "..."}'
            )

        raw = qwen_generate(prompt, max_tokens=150, temperature=0.0)
        try:
            s = raw.find("{"); e = raw.rfind("}") + 1
            return json.loads(raw[s:e])
        except Exception:
            return {"enough": True, "missing": ""}

'''

text = text[:start] + NEW_ASSESS + text[next_def+1:]
TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("OK: _assess заменён")
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")