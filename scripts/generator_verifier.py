"""Generator-Verifier Loop — ядро интеллекта Romul."""
import sys
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import json
import subprocess
import tempfile

from scripts.active_rag import ActiveRAG
from scripts.llm_instruct import generate as qwen_generate
from scripts.critic import Critic
from scripts.replay_buffer import ReplayBuffer
from scripts.world_model import WorldModel
from scripts.temp_adapter import TempAdapter
from scripts.meta_critic import MetaCritic

try:
    from scripts.test_generator import TestGenerator
    _HAS_CODE_TOOLS = True
except Exception:
    _HAS_CODE_TOOLS = False
try:
    from scripts.strong_test_generator import StrongTestGenerator
    _HAS_STRONG = True
except Exception:
    StrongTestGenerator = None
    _HAS_STRONG = False

SUBSTITUTION_RULES = {
    "тейлор ": ["безработиц ", "кривая филлипса ", "филлипс "],
    "филлипс ": ["процентная ставка ", "ключевая ставка ", "ставка цб "],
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
        self.critic = Critic()
        self.replay = ReplayBuffer()
        self.world_model = WorldModel()
        self.meta_critic = None  # lazy
        self.temp = None  # создаётся в answer

    @staticmethod
    def _chunks_text(chunks, limit=8):
        return "\n\n".join(
            f"[{i+1}] {ActiveRAG._text(c)[:600]}"
            for i, c in enumerate(chunks[:limit])
            if ActiveRAG._text(c)
        )

    @staticmethod
    def _chunks_full_text(chunks):
        return " ".join(ActiveRAG._text(c) for c in chunks)

    def _generate(self, question, chunks, feedback=""):
        q_lower = question.lower()
        is_code_task = any(k in q_lower for k in (
            "напиши", "написать", "реализуй", "создай", "сделай",
            "функци", "класс", "код", "скрипт", "программ",
            "write", "implement", "function", "class", "code",
        ))

        # Few-shot из replay_buffer (похожие старые задачи)
        category = "coding" if is_code_task else "finance"
        few_shots = []
        try:
            _n = int(__import__("os").environ.get("ROMUL_FS_N", "4"))
            _fn = getattr(self.replay, "sample_smart", None)
            samples = _fn(question, n=_n, category=category) if _fn else self.replay.sample(n=_n, category=category)
            for s in samples:
                few_shots.append({
                    "task": s.get("task", ""),
                    "code": s.get("code", "")[:int(__import__("os").environ.get("ROMUL_FS_CHARS","900"))],
                })
        except Exception:
            pass

        parts = [
            f"Вопрос: {question}",
            "",
            "Фрагменты из книг:",
            self._chunks_text(chunks),
        ]
        if few_shots:
            parts.append("")
            parts.append("Примеры похожих задач (для стиля, не копировать):")
            for i, fs in enumerate(few_shots, 1):
                parts.append(f"[{i}] Задача: {fs['task']}")
                parts.append(f"    Ответ: {fs['code'][:int(__import__("os").environ.get("ROMUL_FS_CHARS","900"))]}")
            parts.append("")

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

        raw = qwen_generate("\n".join(parts), max_tokens=900, temperature=0.0).strip()
        for marker in ECHO_MARKERS:
            idx = raw.find(marker)
            if idx > 150:
                raw = raw[:idx]
                break
        return raw.strip()

    def _check_echo(self, draft, chunks):
        for marker in ECHO_MARKERS:
            if marker.lower() in draft.lower():
                return {"pass": False, "reason": f"эхо промта: «{marker}»"}
        return {"pass": True, "reason": ""}

    def _check_numbers(self, draft, chunks):
        years = set(re.findall(r"\b(19\d{2}|20\d{2})\b", draft))
        decimals = set(re.findall(r"\b\d+[.,]\d+\b", draft))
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
        sentences = re.split(r"[.!?]\s+", draft)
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
        # Убираем блоки кода (```...```) — их не считаем абзацами
        text_no_code = re.sub(r"```[\s\S]*?```", "", draft)
        # Также убираем строки, начинающиеся с def/class/import/from (это код без обёртки)
        lines = []
        for line in text_no_code.split("\n"):
            s = line.strip()
            if not s:
                lines.append("")
                continue
            if s.startswith(("def ", "class ", "import ", "from ", "return ",
                             "if ", "elif ", "else:", "while ", "for ",
                             "try:", "except ", "finally:", "with ", "#")):
                continue
            lines.append(line)
        text_no_code = "\n".join(lines)

        paras = [p.strip() for p in text_no_code.split("\n\n") if len(p.strip()) > 80]
        if len(paras) < 2:
            return {"pass": True, "reason": ""}

        def words(p):
            return set(re.findall(r"\w+", p.lower()))

        for i in range(len(paras)):
            for j in range(i + 1, len(paras)):
                a, b = words(paras[i]), words(paras[j])
                if not a or not b:
                    continue
                overlap = len(a & b) / max(len(a), len(b))
                if overlap > 0.85:
                    return {
                        "pass": False,
                        "reason": f"абзацы {i+1} и {j+1} дублируются",
                    }
        return {"pass": True, "reason": ""}

    def _verify_qwen(self, draft, chunks):
        prompt = (
            f"Черновик:\n{draft}\n\n"
            f"Фрагменты:\n{self._chunks_text(chunks)}\n\n"
            "Задача: только одно — найди утверждения в черновике, "
            "которые ПРОТИВОРЕЧАТ фрагментам. "
            'Ответь JSON: {"pass": true/false, "reason": "..."}\n'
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
        """FIXED: настоящий pytest через subprocess, fail-closed во всех ветках."""
        q_lower = (question or "").lower()
        is_code_task = any(k in q_lower for k in (
            "напиши", "написать", "реализуй", "создай", "сделай",
            "функци", "класс", "код", "скрипт", "программ",
            "write", "implement", "function", "class", "code",
        ))

        if not _HAS_CODE_TOOLS:
            return {"pass": False, "reason": "code tools недоступны"}

        code = draft
        m = re.search(r"```(?:python)?\s*(.*?)```", draft, re.DOTALL)
        if m:
            code = m.group(1).strip()
        else:
            m2 = re.search(r"((?:def |class |import |from )[\s\S]+)", draft)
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
            test_code = ""
            oracle_kind = "none"
            if _HAS_STRONG:
                try:
                    tg_strong = StrongTestGenerator()
                    test_code = tg_strong.generate(code, question or "")
                    if test_code:
                        oracle_kind = "strong"
                except Exception:
                    test_code = ""
            if not test_code:
                tg_weak = TestGenerator()
                test_code = tg_weak.generate(code, question or "")
                if test_code:
                    oracle_kind = "weak"
            n_tests = test_code.count("def test_") if test_code else 0
            print(f"[pytest] oracle={oracle_kind} тестов={n_tests}")
        except Exception as e:
            print(f"[pytest] TestGenerator error: {e}")
            return {"pass": False, "reason": f"тест-генератор: {e}"}

        if not test_code or "def test_" not in test_code:
            return {"pass": False, "reason": "тесты не сгенерированы"}

        # НАСТОЯЩИЙ pytest через subprocess
        try:
            with tempfile.TemporaryDirectory() as td:
                test_file = Path(td) / "test_code.py"
                test_file.write_text(code + "\n\n" + test_code, encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", str(test_file),
                     "--tb=short", "-q", "-p", "no:cacheprovider"],
                    capture_output=True, text=True, timeout=60,
                    encoding="utf-8", errors="replace",
                )
                out = (result.stdout or "") + "\n" + (result.stderr or "")
                if result.returncode == 0:
                    return {"pass": True, "reason": "pytest passed"}
                return {"pass": False, "reason": f"pytest failed:\n{out[-600:]}"}
        except subprocess.TimeoutExpired:
            return {"pass": False, "reason": "pytest timeout (60s)"}
        except Exception as e:
            return {"pass": False, "reason": f"pytest error: {e}"}

    def _save_temp(self, question, code, category):
        try:
            if self.temp is not None:
                self.temp.add(question, code)
                return True
            return False
        except Exception:
            return False

    def _save_replay(self, question, code, category):
        try:
            import time as _t
            self.replay.add({
                "task": question, "code": code,
                "category": category, "timestamp": _t.time(),
            })
            return True
        except Exception:
            return False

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
        category_now = rag_result.get("category", "general")
        self.temp = TempAdapter(category_now)
        category_now = rag_result.get("category", "general")

        critic_verdict = self.critic.judge(question, category_now)
        if critic_verdict["action"] == "learn":
            return {
                "answer": f"Не знаю (novelty={critic_verdict['novelty']:.2f}). "
                          f"Записал в unknown для обучения.",
                "chunks": chunks,
                "attempts": 0,
                "category": category_now,
                "confidence": "unknown",
                "verdict": {"pass": False, "reason": "novelty"},
                "history": [],
                "critic": critic_verdict,
            }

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
                    "temp_saved": self._save_temp(question, draft, category_now),
                    "replay_saved": self._save_replay(question, draft, category_now),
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
        f"\n=== Category: {result['category']} | "
        f"Attempts: {result['attempts']} | "
        f"Confidence: {result['confidence']} === "
    )
    v = result.get("verdict", {})
    print(f"Verdict: pass={v.get('pass')} reason={v.get('reason', '')[:200]}\n")
    print(result["answer"])
    print(f"\n=== Sources ({len(result['chunks'])}) === ")
    for i, c in enumerate(result["chunks"][:5], 1):
        print(f"  [{i}] {ActiveRAG._source(c)} ")
    if result.get("history"):
        print(f"\n=== History === ")
        for h in result["history"]:
            print(f"  attempt {h['attempt']}: pass={h['verdict']['pass']}  "
                  f"| {h['verdict']['reason'][:150]} ")
