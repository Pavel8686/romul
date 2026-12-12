from pathlib import Path
import re

TARGET = Path(r"G:\Romul\scripts\active_rag.py")
text = TARGET.read_text(encoding="utf-8")

# 1. Импорт Router
if "from scripts.router import Router" not in text:
    anchor = "from scripts.llm_instruct import generate as qwen_generate"
    if anchor not in text:
        print("[FAIL] не найден импорт llm_instruct")
        raise SystemExit(1)
    text = text.replace(
        anchor,
        anchor + "\nfrom scripts.router import Router",
        1,
    )
    print("OK: Router импортирован")

# 2. self.router в __init__
if "self.router = Router()" not in text:
    anchor = "self.vs = vs or VectorStore()"
    if anchor in text:
        text = text.replace(
            anchor,
            anchor + "\n        self.router = Router()",
            1,
        )
        print("OK: self.router добавлен")

# 3. Заменить _plan по маркерам: от "def _plan" до следующего "def "
pattern = re.compile(
    r"(    def _plan\(self, question[^)]*\)[^:]*:\n)"
    r"(.*?)"
    r"(?=\n    def |\n\nclass |\Z)",
    re.DOTALL,
)

NEW_BODY = '''        # 1. Категорию определяет Router (детерминированно, без Qwen)
        try:
            r = self.router.classify(question)
            category = r.get("category", "general")
            if category not in ("finance", "coding", "general"):
                category = "general"
        except Exception:
            category = "general"

        # 2. Поисковый запрос — Qwen (или fallback на сам вопрос)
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
        return {"category": category, "query": query}
'''

def replace_plan(m):
    header = m.group(1)
    return header + NEW_BODY

new_text, n = pattern.subn(replace_plan, text, count=1)
if n == 0:
    print("[FAIL] _plan не найден по маркерам")
    raise SystemExit(1)

print(f"OK: _plan заменён (совпадений: {n})")
TARGET.write_text(new_text, encoding="utf-8")

import ast
try:
    ast.parse(new_text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")