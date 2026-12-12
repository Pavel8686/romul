from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")

CONTENT = '''\
"""Generator-Verifier Loop — ядро интеллекта Romul.

Логика:
  1. Генератор создаёт черновик ответа по чанкам.
  2. Верификатор проверяет двумя вызовами: числа/даты + противоречия/подмены.
  3. Оркестратор: pass → отдать, fail → доработка (до 2 итераций), иначе — rejected.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
from scripts.active_rag import ActiveRAG
from scripts.llm_instruct import generate as qwen_generate


class GeneratorVerifier:
    def __init__(self, active_rag=None):
        self.active_rag = active_rag or ActiveRAG()

    @staticmethod
    def _chunks_text(chunks, limit=8):
        return "\\n\\n".join(
            f"[{i+1}] {ActiveRAG._text(c)[:600]}"
            for i, c in enumerate(chunks[:limit])
            if ActiveRAG._text(c)
        )

    def _generate(self, question, chunks, feedback=""):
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
                f"Замечание верификатора: {feedback}",
                "Исправь ошибку и напиши новый ответ.",
                "",
            ]
        parts += [
            "Напиши ответ на РУССКОМ языке, СИНТЕЗИРУЯ информацию из фрагментов.",
            "ПРАВИЛА:",
            "1. Не более 2 абзацев.",
            "2. Используй ТОЛЬКО то, что есть во фрагментах.",
            "3. Не выдумывай числа, даты, имена, формулы, которых нет в тексте.",
            "4. Не повторяй вопрос. Не выводи фрагменты.",
            "5. Если в фрагментах НЕТ информации про какое-то из понятий вопроса — "
            "честно скажи об этом, не выдумывай связь.",
        ]
        raw = qwen_generate("\\n".join(parts), max_tokens=900, temperature=0.0).strip()
        for marker in ("\\n\\nФрагменты из книг", "\\n\\n[1]", "\\n\\nВопрос:"):
            idx = raw.find(marker)
            if idx > 150:
                raw = raw[:idx]
                break
        return raw.strip()

    @staticmethod
    def _parse_verdict(raw):
        try:
            s = raw.find("{"); e = raw.rfind("}") + 1
            data = json.loads(raw[s:e])
            return {
                "pass": bool(data.get("pass", False)),
                "reason": data.get("reason", "") or "",
            }
        except Exception:
            return {"pass": False, "reason": f"не JSON: {raw[:80]}"}

    def _verify_numbers(self, draft, chunks):
        prompt = (
            f"Черновик ответа:\\n{draft}\\n\\n"
            f"Фрагменты:\\n{self._chunks_text(chunks)}\\n\\n"
            "Задача: найди в черновике числа, даты, имена и формулы, "
            "которых НЕТ ни в одном фрагменте.\\n\\n"
            'Пример плохого: черновик содержит «1967 год», а во фрагментах нет такой даты.\\n'
            'Ответ для этого случая: {"pass": false, "reason": "выдумана дата 1967"}\\n\\n'
            'Пример хорошего: все числа в черновике есть во фрагментах.\\n'
            'Ответ: {"pass": true, "reason": ""}\\n\\n'
            "Ответь ТОЛЬКО JSON, без пояснений."
        )
        raw = qwen_generate(prompt, max_tokens=200, temperature=0.0)
        return self._parse_verdict(raw)

    def _verify_contradictions(self, draft, chunks):
        prompt = (
            f"Черновик ответа:\\n{draft}\\n\\n"
            f"Фрагменты:\\n{self._chunks_text(chunks)}\\n\\n"
            "Задача: найди в черновике утверждения, которые:\\n"
            "(а) прямо ПРОТИВОРЕЧАТ фрагментам, или\\n"
            "(б) ПОДМЕНЯЮТ ПОНЯТИЯ — описывают одно понятие через свойства другого.\\n\\n"
            "Пример подмены: «правило Тейлора описывает зависимость между инфляцией "
            "и безработицей», хотя во фрагментах сказано, что правило Тейлора "
            "описывает зависимость ставки от инфляции и разрыва выпуска.\\n"
            'Ответ для этого случая: {"pass": false, "reason": "правило Тейлора '
            'описывает ставку, а не безработицу"}\\n\\n'
            'Пример хорошего: все утверждения соответствуют фрагментам.\\n'
            'Ответ: {"pass": true, "reason": ""}\\n\\n'
            "Ответь ТОЛЬКО JSON, без пояснений."
        )
        raw = qwen_generate(prompt, max_tokens=200, temperature=0.0)
        return self._parse_verdict(raw)

    def _verify(self, question, draft, chunks):
        v1 = self._verify_numbers(draft, chunks)
        if not v1["pass"]:
            return v1
        v2 = self._verify_contradictions(draft, chunks)
        return v2

    def answer(self, question, max_attempts=2):
        rag_result = self.active_rag.answer(question)
        chunks = rag_result.get("chunks", [])
        if not chunks or rag_result.get("confidence") == "uncertain":
            return {
                "answer": rag_result.get("answer", ""),
                "chunks": chunks,
                "attempts": 0,
                "category": rag_result.get("category", "general"),
                "confidence": "uncertain",
                "verdict": {"pass": False, "reason": "no_chunks"},
                "history": [],
            }

        feedback = ""
        history = []
        for attempt in range(1, max_attempts + 1):
            draft = self._generate(question, chunks, feedback)
            verdict = self._verify(question, draft, chunks)
            history.append({
                "attempt": attempt,
                "draft_preview": draft[:300],
                "verdict": verdict,
            })
            if verdict["pass"]:
                return {
                    "answer": draft,
                    "chunks": chunks,
                    "attempts": attempt,
                    "category": rag_result.get("category", "general"),
                    "confidence": "verified",
                    "verdict": verdict,
                    "history": history,
                }
            feedback = verdict.get("reason", "")

        return {
            "answer": (
                "Не удалось получить верифицированный ответ. "
                f"Верификатор отклонил {max_attempts} попытки. "
                f"Последняя причина: {feedback}"
            ),
            "chunks": chunks,
            "attempts": max_attempts,
            "category": rag_result.get("category", "general"),
            "confidence": "rejected",
            "verdict": history[-1]["verdict"],
            "history": history,
        }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python generator_verifier.py <вопрос>")
        sys.exit(1)
    question = " ".join(sys.argv[1:])
    gv = GeneratorVerifier()
    result = gv.answer(question)
    print(
        f"\\n=== Category: {result['category']} | "
        f"Attempts: {result['attempts']} | "
        f"Confidence: {result['confidence']} ==="
    )
    v = result.get("verdict", {})
    print(f"Verdict: pass={v.get('pass')} reason={v.get('reason', '')[:150]}\\n")
    print(result["answer"])
    print(f"\\n=== Sources ({len(result['chunks'])}) ===")
    for i, c in enumerate(result["chunks"][:5], 1):
        print(f"  [{i}] {ActiveRAG._source(c)}")
    if result.get("history"):
        print(f"\\n=== History ===")
        for h in result["history"]:
            print(f"  attempt {h['attempt']}: pass={h['verdict']['pass']} "
                  f"| {h['verdict']['reason'][:120]}")
'''

TARGET.write_text(CONTENT, encoding="utf-8")
print(f"OK: {TARGET} ({len(CONTENT)} bytes)")
import ast
try:
    ast.parse(CONTENT)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")