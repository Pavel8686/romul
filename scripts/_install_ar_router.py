from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\active_rag.py")
text = TARGET.read_text(encoding="utf-8")

# 1. Импорт Router
if "from scripts.router import Router" not in text:
    anchor = "from scripts.llm_instruct import generate as qwen_generate"
    text = text.replace(
        anchor,
        anchor + "\nfrom scripts.router import Router",
        1,
    )

# 2. В __init__ создаём router
if "self.router = Router()" not in text:
    anchor = "self.vs = vs or VectorStore()"
    text = text.replace(
        anchor,
        anchor + "\n        self.router = Router()",
        1,
    )

# 3. _plan: сначала Router, Qwen — только для query
OLD_PLAN = '''    def _plan(self, question):
        prompt = (
            f"Вопрос: {question}\\n\\n"
            "Определи категорию (finance / coding / general) и сформулируй "
            "один поисковый запрос из 2-4 ключевых слов.\\n"
            'Верни ТОЛЬКО JSON: {"category": "...", "query": "..."}'
        )
        raw = qwen_generate(prompt, max_tokens=120, temperature=0.0)
        try:
            s = raw.find("{"); e = raw.rfind("}") + 1
            data = json.loads(raw[s:e])
            if data.get("category") not in ("finance", "coding", "general"):
                data["category"] = "general"
            if not data.get("query"):
                data["query"] = question[:80]
            return data
        except Exception:
            return {"category": "general", "query": question[:80]}
'''

NEW_PLAN = '''    def _plan(self, question):
        # 1. Категорию определяет Router (детерминированно, без Qwen)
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

if OLD_PLAN in text:
    text = text.replace(OLD_PLAN, NEW_PLAN, 1)
    print("OK: _plan patched")
else:
    print("[FAIL] _plan not found — файл уже пропатчен или изменён")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")