"""ActiveRAG — RAG, который решает, достаточно ли найдено, и ищет ещё.

Формат чанка: {'id': str, 'document': str, 'metadata': dict, 'distance': float}
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
from scripts.vector_store import VectorStore
from scripts.llm_instruct import generate as qwen_generate
from scripts.router import Router


CODE_SYNONYMS = {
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


class ActiveRAG:
    def __init__(self, vs=None):
        self.vs = vs or VectorStore()
        self.router = Router()

    @staticmethod
    def _text(c) -> str:
        if not isinstance(c, dict):
            return str(c) if c else ""
        return c.get("document") or c.get("text") or ""

    @staticmethod
    def _source(c) -> str:
        if not isinstance(c, dict):
            return "?"
        meta = c.get("metadata") or {}
        if isinstance(meta, dict):
            return meta.get("source") or meta.get("book") or "?"
        return "?"

    def _search(self, query, collection, limit, prefer_textbooks=True):
        try:
            results = self.vs.search(
                query,
                n_results=limit * 2 if prefer_textbooks else limit,
                collection=collection,
            ) or []
        except Exception as e:
            print(f"[WARN] search({query!r}) failed: {e}")
            return []
        if not prefer_textbooks:
            return results[:limit]
        base_bad = ("exercise", "manual", "supplement", "solutions",
                    "workbook", "практикум", "задачник")
        bad = base_bad + (("introduction_to", "краткий курс", "advances in")
                          if "finance" in collection else ())
        textbook, other = [], []
        for r in results:
            src = self._source(r).lower()
            (other if any(k in src for k in bad) else textbook).append(r)
        if len(textbook) >= limit:
            return textbook[:limit]
        return textbook + other[:limit - len(textbook)]

    def _split_query(self, question: str) -> list:
        """Разделяет составной вопрос на отдельные понятия."""
        markers = [" и ", " связан", " сравн", " отлич", " vs ", " versus "]
        if not any(m in question.lower() for m in markers):
            return []
        prompt = (
            f"Вопрос: {question}\n\n"
            "Этот вопрос содержит два или более отдельных понятия.\n"
            "Выдели каждое понятие отдельно — как 1-3 поисковых запроса из 1-3 слов.\n"
            'Верни ТОЛЬКО JSON: {"queries": ["...", "..."]}'
        )
        raw = qwen_generate(prompt, max_tokens=120, temperature=0.0)
        try:
            s = raw.find("{"); e = raw.rfind("}") + 1
            data = json.loads(raw[s:e])
            qs = data.get("queries", [])
            return [q for q in qs if isinstance(q, str) and q][:3]
        except Exception:
            return []

    def _plan(self, question: str) -> dict:
        try:
            r = self.router.classify(question)
            category = r.get("category", "general")
            if category not in ("finance", "coding", "general"):
                category = "general"
        except Exception:
            category = "general"

        prompt = (
            f"Вопрос: {question}\n\n"
            "Сформулируй один поисковый запрос из 2-4 ключевых слов "
            "для поиска в учебниках.\n"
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

    def _assess(self, question: str, chunks: list) -> dict:
        q_lower = question.lower()
        is_code_task = any(k in q_lower for k in (
            "напиши", "написать", "реализуй", "создай", "сделай",
            "функци", "класс", "код", "скрипт", "программ",
            "write", "implement", "function", "class", "code",
        ))
        if is_code_task:
            return {"enough": True, "missing": ""}

        formatted = "\n\n".join(
            f"[{i+1}] {self._text(c)[:500]}"
            for i, c in enumerate(chunks[:8])
            if self._text(c)
        )
        prompt = (
            f"Вопрос: {question}\n\n"
            f"Фрагменты:\n{formatted}\n\n"
            "Содержат ли фрагменты информацию про КАЖДОЕ понятие из вопроса?\n"
            'Верни ТОЛЬКО JSON: {"enough": true/false, "missing": "..."}'
        )
        raw = qwen_generate(prompt, max_tokens=150, temperature=0.0)
        try:
            s = raw.find("{"); e = raw.rfind("}") + 1
            return json.loads(raw[s:e])
        except Exception:
            return {"enough": True, "missing": ""}

    def _compose(self, question: str, chunks: list) -> str:
        formatted = "\n\n".join(
            f"[{i+1}] {self._text(c)[:600]}"
            for i, c in enumerate(chunks[:8])
            if self._text(c)
        )
        prompt = (
            f"Вопрос: {question}\n\n"
            f"Фрагменты:\n{formatted}\n\n"
            "Ответь на вопрос на РУССКОМ языке, СИНТЕЗИРУЯ информацию "
            "из фрагментов в ОДИН связный текст.\n\n"
            "ЖЁСТКИЕ ПРАВИЛА:\n"
            "1. Не более 2 абзацев.\n"
            "2. НЕ упоминай слова «фрагмент».\n"
            "3. Не пересказывай фрагменты по отдельности.\n"
            "4. Если фрагменты на английском — переведи смысл на русский.\n"
            "5. Используй ТОЛЬКО то, что есть во фрагментах.\n"
            "6. НЕ выдумывай числа, даты, имена, формулы.\n"
            "7. Если фрагменты противоречат друг другу — укажи это.\n"
            "8. Если в фрагментах НЕТ информации про какое-то из понятий вопроса — "
            "НЕ выдумывай связь. Напиши: «В найденных фрагментах нет информации "
            "про [понятие], поэтому связь не установлена».\n"
            "9. Остановись после ответа. Не повторяй вопрос.\n\n"
            "Твой ответ (2 абзаца):"
        )
        raw = qwen_generate(prompt, max_tokens=900, temperature=0.0).strip()
        for marker in ("\n\nФрагменты", "\n\n[1]", "\n\nВопрос:"):
            idx = raw.find(marker)
            if idx > 150:
                raw = raw[:idx]
                break
        return raw.strip()

    def answer(self, question: str, max_iterations: int = 2) -> dict:
        plan = self._plan(question)
        collection = f"knowledge_{plan['category']}"

        # 1. Составной вопрос? Разделить и искать по частям
        subqueries = self._split_query(question)
        if subqueries:
            chunks = []
            seen = set()
            per_query = max(3, 8 // len(subqueries))
            for q in subqueries:
                for c in self._search(q, collection, per_query):
                    key = self._text(c)[:100]
                    if key and key not in seen:
                        chunks.append(c)
                        seen.add(key)
        else:
            chunks = self._search(plan["query"], collection, 8)

        # 2. Цикл уточнения
        iteration = 0
        while iteration < max_iterations:
            assess = self._assess(question, chunks)
            if assess.get("enough", True):
                answer = self._compose(question, chunks)
                return {
                    "answer": answer,
                    "chunks": chunks,
                    "iterations": iteration,
                    "category": plan["category"],
                    "confidence": "confident",
                }
            query = assess.get("missing") or question
            more = self._search(query, collection, 4)
            seen = {self._text(c)[:100] for c in chunks}
            for m in more:
                key = self._text(m)[:100]
                if key and key not in seen:
                    chunks.append(m)
                    seen.add(key)
            iteration += 1

        preview = "\n\n".join(
            self._text(c)[:300] for c in chunks[:3] if self._text(c)
        )
        return {
            "answer": (
                "Не удалось собрать достаточно информации из книг. "
                "Вот что найдено (может быть неполным):\n\n" + preview
            ),
            "chunks": chunks,
            "iterations": iteration,
            "category": plan["category"],
            "confidence": "uncertain",
        }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python active_rag.py <вопрос>")
        sys.exit(1)
    rag = ActiveRAG()
    result = rag.answer(" ".join(sys.argv[1:]))
    print(
        f"\n=== Category: {result['category']} | "
        f"Iterations: {result['iterations']} | "
        f"Confidence: {result['confidence']} ===\n"
    )
    print(result["answer"])
    print(f"\n=== Sources ({len(result['chunks'])}) ===")
    for i, c in enumerate(result["chunks"][:8], 1):
        print(f"  [{i}] {rag._source(c)}")