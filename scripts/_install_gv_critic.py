from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")
text = TARGET.read_text(encoding="utf-8")

# 1. Импорты
if "from scripts.critic import Critic" not in text:
    anchor = "from scripts.llm_instruct import generate as qwen_generate"
    insert = (anchor + "\n"
              "from scripts.critic import Critic\n"
              "from scripts.replay_buffer import ReplayBuffer\n"
              "from scripts.world_model import WorldModel\n")
    text = text.replace(anchor, insert, 1)
    print("OK: импорты добавлены")

# 2. В __init__ — создать критику, replay, wm
if "self.critic = Critic" not in text:
    anchor = "self.active_rag = active_rag or ActiveRAG()"
    insert = (anchor + "\n"
              "        self.critic = Critic()\n"
              "        self.replay = ReplayBuffer()\n"
              "        self.world_model = WorldModel()\n")
    text = text.replace(anchor, insert, 1)
    print("OK: __init__ расширен")

# 3. В answer() — critic в начале, replay в конце
# Найти начало answer
start = text.find("    def answer(self, question, max_attempts=2):")
if start == -1:
    print("[FAIL] answer не найден")
    raise SystemExit(1)

# Вставить critic после rag_result = ...chunks = ...
anchor_rag = 'chunks = rag_result.get("chunks", [])'
if anchor_rag in text and "critic_verdict" not in text:
    insert = anchor_rag + '''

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
'''
    text = text.replace(anchor_rag, insert, 1)
    print("OK: critic в answer")

# 4. В успешный return — добавить replay.add
anchor_ok = '"confidence": "verified",'
if anchor_ok in text and "self.replay.add" not in text:
    insert = '''"confidence": "verified",
                    "replay_saved": self._save_replay(question, draft, category_now),'''
    text = text.replace(anchor_ok, insert, 1)
    print("OK: replay в verified")

# 5. Добавить метод _save_replay
if "def _save_replay" not in text:
    anchor = "    def _verify(self, question, draft, chunks):"
    method = '''    def _save_replay(self, question, code, category):
        try:
            import time as _t
            self.replay.add({
                "task": question, "code": code,
                "category": category, "timestamp": _t.time(),
            })
            return True
        except Exception:
            return False

'''
    text = text.replace(anchor, method + anchor, 1)
    print("OK: _save_replay добавлен")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")