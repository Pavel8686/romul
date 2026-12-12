from pathlib import Path
import re

TARGET = Path(r"G:\Romul\scripts\active_rag.py")
text = TARGET.read_text(encoding="utf-8")

# Найти _assess по маркерам: def _assess(...): ... до следующего def (на том же уровне)
pattern = re.compile(
    r"(    def _assess\(self[^)]*\)[^:]*:\n)"
    r"(.*?)"
    r"(?=\n    def |\n\nclass |\Z)",
    re.DOTALL,
)

NEW_BODY = '''        q_lower = question.lower()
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

new_text, n = pattern.subn(lambda m: m.group(1) + NEW_BODY, text, count=1)
if n == 0:
    print("[FAIL] _assess не найден по маркерам")
    raise SystemExit(1)

print(f"OK: _assess заменён (совпадений: {n})")
TARGET.write_text(new_text, encoding="utf-8")

import ast
try:
    ast.parse(new_text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")