from pathlib import Path
import re

TARGET = Path(r"G:\Romul\scripts\active_rag.py")
text = TARGET.read_text(encoding="utf-8")

# 1. Добавить CODE_SYNONYMS после импортов
if "CODE_SYNONYMS" not in text:
    anchor = "class ActiveRAG:"
    syn = '''CODE_SYNONYMS = {
    "сложение": "add addition",
    "сложить": "add",
    "сложени": "add",
    "чётность": "even odd parity",
    "четность": "even odd",
    "чётн": "even",
    "четн": "even",
    "палиндром": "palindrome",
    "факториал": "factorial",
    "стек": "stack",
    "очередь": "queue",
    "сортировка": "sort",
    "пузырьком": "bubble sort",
    "слиянием": "merge sort",
    "максимум": "max maximum",
    "минимум": "min minimum",
    "бинарный": "binary search",
    "поиск": "search",
}


class ActiveRAG:'''
    text = text.replace(anchor, syn, 1)

# 2. Заменить _assess: для code task — всегда enough=True
pat = re.compile(
    r"(    def _assess\(self[^)]*\)[^:]*:\n)"
    r"(.*?)"
    r"(?=\n    def |\n\nclass |\Z)",
    re.DOTALL,
)
NEW_ASSESS = '''        q_lower = question.lower()
        is_code_task = any(k in q_lower for k in (
            "напиши", "написать", "реализуй", "создай", "сделай",
            "функци", "класс", "код", "скрипт", "программ",
            "write", "implement", "function", "class", "code",
        ))
        if is_code_task:
            return {"enough": True, "missing": ""}

        formatted = "\\n\\n".join(
            f"[{i+1}] {self._text(c)[:500]}"
            for i, c in enumerate(chunks[:8])
            if self._text(c)
        )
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
text, n = pat.subn(lambda m: m.group(1) + NEW_ASSESS, text, count=1)
if n == 0:
    print("[FAIL] _assess не найден")
    raise SystemExit(1)
print("OK: _assess заменён")

# 3. В _plan — добавить английские синонимы для code task
pat_plan = re.compile(
    r"(    def _plan\(self[^)]*\)[^:]*:\n)"
    r"(.*?)"
    r"(?=\n    def |\n\nclass |\Z)",
    re.DOTALL,
)
NEW_PLAN = '''        try:
            r = self.router.classify(question)
            category = r.get("category", "general")
            if category not in ("finance", "coding", "general"):
                category = "general"
        except Exception:
            category = "general"

        prompt = (
            f"Вопрос: {question}\\n\\n"
            "Сформулируй один поисковый запрос из 2-4 ключевых слов "
            "для поиска в учебниках.\\n"
            'Верни ТОЛЬКО JSON: {"query": "..."}'
        )
        raw = qwen_generate(prompt, max_tokens=120, temperature=0.0)
        query = question[:80]
        try:
            s = raw.find("{"); e = raw.rfind("}") + 1
            data = json.loads(raw[s:e])
            if data.get("query"):
                query = data["query"]
        except Exception:
            pass

        # Для code task — добавить английские синонимы (embedding лучше ищет)
        if category == "coding":
            q_low = question.lower()
            extras = []
            for ru, en in CODE_SYNONYMS.items():
                if ru in q_low:
                    extras.append(en)
            if extras:
                query = query + " " + " ".join(extras[:2])

        return {"category": category, "query": query}
'''
text, n = pat_plan.subn(lambda m: m.group(1) + NEW_PLAN, text, count=1)
if n == 0:
    print("[FAIL] _plan не найден")
    raise SystemExit(1)
print("OK: _plan расширен синонимами")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")