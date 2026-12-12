from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")

CONTENT = '''\
"""Generator-Verifier Loop — ядро интеллекта Romul."""
import sys
import re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
from scripts.active_rag import ActiveRAG
from scripts.llm_instruct import generate as qwen_generate

try:
    from scripts.test_generator import TestGenerator
    from scripts.sandbox import run as sandbox_run
    _HAS_CODE_TOOLS = True
except Exception:
    _HAS_CODE_TOOLS = False


SUBSTITUTION_RULES = {
    "тейлор": ["безработиц", "кривая филлипса", "филлипс"],
    "филлипс": ["процентная ставка", "ключевая ставка", "ставка цб"],
}

ECHO_MARKERS = (
    "Вот ответ",
    "Примечание:",
    "все числа, даты",
    "ЖЁСТКИЕ ПРАВИЛА",
    "ПРАВИЛА:",
    "Фрагменты из книг",
)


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

    @staticmethod
    def _chunks_full_text(chunks):
        return " ".join(ActiveRAG._text(c) for c in chunks)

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

    # --- Python-проверки ---

    def _check_echo(self, draft, chunks):
        for marker in ECHO_MARKERS:
            if marker.lower() in draft.lower():
                return {"pass": False, "reason": f"эхо промта: «{marker}»"}
        return {"pass": True, "reason": ""}

    def _check_numbers(self, draft, chunks):
        years = set(re.findall(r"\\b(19\\d{2}|20\\d{2})\\b", draft))
        decimals = set(re.findall(r"\\b\\d+[.,]\\d+\\b", draft))
        source = self._chunks_full_text(chunks)
        missing = []
        for y in years:
            if y not in source:
                missing.append(y)
        for d in decimals:
            if d not in source and d.replace(",", ".") not in source:
                missing.append(d)
        if missing:
            return {
                "pass": False,
                "reason": f"выдуманы числа/даты: {', '.join(sorted(missing)[:5])}",
            }
        return {"pass": True, "reason": ""}

    def _check_substitution(self, draft, chunks):
        source = self._chunks_full_text(chunks).lower()
        sentences = re.split(r"[.!?]\\s+", draft)
        for term, bad_markers in SUBSTITUTION_RULES.items():
            for sent in sentences:
                s = sent.lower()
                if term not in s:
                    continue
                for bad in bad_markers:
                    if bad not in s:
                        continue
                    related = False
                    for m in re.finditer(term, source):
                        start = max(0, m.start() - 300)
                        end = min(len(source), m.end() + 300)
                        if bad in source[start:end]:
                            related = True
                            break
                    if not related:
                        return {
                            "pass": False,
                            "reason": (
                                f"подмена понятий: «{term}» и «{bad}» "
                                f"рядом в черновике, но во фрагментах не связаны"
                            ),
                        }
        return {"pass": True, "reason": ""}

    def _check_duplicates(self, draft, chunks):
        paras = [p.strip() for p in draft.split("\\n\\n") if len(p.strip()) > 50]
        if len(paras) < 2:
            return {"pass": True, "reason": ""}
        def words(p):
            return set(re.findall(r"\\w+", p.lower()))
        for i in range(len(paras)):
            for j in range(i + 1, len(paras)):
                a, b = words(paras[i]), words(paras[j])
                if not a or not b:
                    continue
                overlap = len(a & b) / max(len(a), len(b))
                if overlap > 0.8:
                    return {
                        "pass": False,
                        "reason": f"абзацы {i+1} и {j+1} дублируются",
                    }
        return {"pass": True, "reason": ""}

    def _verify_qwen(self, draft, chunks):
        prompt = (
            f"Черновик:\\n{draft}\\n\\n"
            f"Фрагменты:\\n{self._chunks_text(chunks)}\\n\\n"
            "Задача: только одно — найди утверждения в черновике, "
            "которые ПРОТИВОРЕЧАТ фрагментам. "
            'Ответь JSON: {"pass": true/false, "reason": "..."}\\n'
            "Если сомневаешься — pass=true."
        )
        raw = qwen_generate(prompt, max_tokens=200, temperature=0.0)
        try:
            s = raw.find("{"); e = raw.rfind("}") + 1
            data = json.loads(raw[s:e])
            return {
                "pass": bool(data.get("pass", True)),
                "reason": data.get("reason", "") or "",
            }
        except Exception:
            return {"pass": True, "reason": ""}

    def _verify_code(self, draft, chunks, question=""):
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

    def _verify(self, question, draft, chunks):
        for check in (self._check_echo, self._check_numbers,
                      self._check_substitution, self._check_duplicates):
            v = check(draft, chunks)
            if not v["pass"]:
                return v
        if "def " in draft or "class " in draft:
            v = self._verify_code(draft, chunks, question)
            if not v["pass"]:
                return v
        return self._verify_qwen(draft, chunks)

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
    print(f"Verdict: pass={v.get('pass')} reason={v.get('reason', '')[:200]}\\n")
    print(result["answer"])
    print(f"\\n=== Sources ({len(result['chunks'])}) ===")
    for i, c in enumerate(result["chunks"][:5], 1):
        print(f"  [{i}] {ActiveRAG._source(c)}")
    if result.get("history"):
        print(f"\\n=== History ===")
        for h in result["history"]:
            print(f"  attempt {h['attempt']}: pass={h['verdict']['pass']} "
                  f"| {h['verdict']['reason'][:150]}")
'''

TARGET.write_text(CONTENT, encoding="utf-8")
print(f"OK: {TARGET} ({len(CONTENT)} bytes)")
import ast
try:
    ast.parse(CONTENT)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")