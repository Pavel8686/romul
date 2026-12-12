from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")
text = TARGET.read_text(encoding="utf-8")

# 1. Импорты
if "from scripts.temp_adapter import TempAdapter" not in text:
    anchor = "from scripts.world_model import WorldModel"
    insert = (anchor + "\n"
              "from scripts.temp_adapter import TempAdapter\n"
              "from scripts.meta_critic import MetaCritic\n")
    text = text.replace(anchor, insert, 1)
    print("OK: импорты TempAdapter + MetaCritic")

# 2. В __init__ — meta_critic, temp
if "self.meta_critic" not in text:
    anchor = "self.world_model = WorldModel()"
    insert = (anchor + "\n"
              "        self.meta_critic = None  # lazy\n"
              "        self.temp = None  # создаётся в answer\n")
    text = text.replace(anchor, insert, 1)
    print("OK: __init__ расширен")

# 3. В _generate — добавить few-shot из replay + temp
start = text.find("    def _generate(self, question, chunks, feedback=\"\"):")
if start == -1:
    print("[FAIL] _generate не найден")
    raise SystemExit(1)

# Найти конец _generate
end = text.find("\n    def ", start + 10)
if end == -1:
    print("[FAIL] конец _generate не найден")
    raise SystemExit(1)

NEW_GENERATE = '''    def _generate(self, question, chunks, feedback=""):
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
            samples = self.replay.sample(n=3, category=category)
            for s in samples:
                few_shots.append({
                    "task": s.get("task", ""),
                    "code": s.get("code", "")[:300],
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
                parts.append(f"    Ответ: {fs['code'][:200]}")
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

        raw = qwen_generate("\\n".join(parts), max_tokens=900, temperature=0.0).strip()
        for marker in ECHO_MARKERS:
            idx = raw.find(marker)
            if idx > 150:
                raw = raw[:idx]
                break
        return raw.strip()
'''

text = text[:start] + NEW_GENERATE + text[end:]
print("OK: _generate с few-shot")

# 4. В answer() — создать temp adapter, сохранять в temp
anchor_rag = 'chunks = rag_result.get("chunks", [])'
if anchor_rag in text and "self.temp = TempAdapter" not in text:
    insert = anchor_rag + '''

        category_now = rag_result.get("category", "general")
        self.temp = TempAdapter(category_now)
'''
    text = text.replace(anchor_rag, insert, 1)
    print("OK: temp adapter в answer")

# 5. В successful return — сохранить в temp + replay
anchor_ok = '"confidence": "verified",'
if anchor_ok in text and "self.temp.add" not in text:
    insert = '''"confidence": "verified",
                    "temp_saved": self._save_temp(question, draft, category_now),
                    "replay_saved": self._save_replay(question, draft, category_now),'''
    text = text.replace(anchor_ok, insert, 1)
    print("OK: temp + replay в verified")

# 6. Метод _save_temp
if "def _save_temp" not in text:
    anchor = "    def _save_replay(self, question, code, category):"
    method = '''    def _save_temp(self, question, code, category):
        try:
            if self.temp is not None:
                self.temp.add(question, code)
                return True
            return False
        except Exception:
            return False

'''
    text = text.replace(anchor, method + anchor, 1)
    print("OK: _save_temp добавлен")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")