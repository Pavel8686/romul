# G:\Romul\scripts\_create_regression_v4.py
"""Создаёт tests/regression_v4.py — 20 проверок v4.x."""
from pathlib import Path

TESTS_DIR = Path(r"G:\Romul\tests")
TESTS_DIR.mkdir(parents=True, exist_ok=True)

CONTENT = r'''"""regression_v4.py — регрессионный тест Romul v4.x (20 проверок)."""
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

PASSED = 0
FAILED = 0
FAILURES = []


def check(name, fn):
    global PASSED, FAILED, FAILURES
    try:
        fn()
        print(f"  OK  {name}")
        PASSED += 1
    except AssertionError as e:
        print(f"  FAIL {name}: {e}")
        FAILED += 1
        FAILURES.append((name, str(e)))
    except Exception as e:
        print(f"  ERR  {name}: {type(e).__name__}: {e}")
        FAILED += 1
        FAILURES.append((name, f"{type(e).__name__}: {e}"))


def main():
    print("=" * 60)
    print("REGRESSION v4.x — Romul v4.22.6")
    print("=" * 60)

    def check_evolution():
        from scripts.evolution_engine import EvolutionEngine, Hypothesis
        e = EvolutionEngine()
        h = Hypothesis("h1", "coding", "def add(a, b): return a + b")
        f, _ = e.fitness_coding(h)
        assert f >= 0.5, f"fitness_coding={f}"
    check("evolution_engine — import + fitness_coding", check_evolution)

    def check_tree():
        from scripts.knowledge_tree import KnowledgeTree
        kt = KnowledgeTree()
        s = kt.status("coding")
        assert "verified" in s
    check("knowledge_tree — status", check_tree)

    def check_core():
        from scripts.core_v2 import Core
        c = Core()
        assert c._has_ollama_model("romul-finance") is True
        assert c._has_ollama_model("core_coding") is True
    check("core_v2 — _has_ollama_model (romul-finance, core_coding)", check_core)

    def check_episodic():
        from scripts.episodic_memory import EpisodicMemory
        ep = EpisodicMemory()
        assert "total" in ep.stats()
    check("episodic_memory — stats", check_episodic)

    def check_request():
        from scripts.request_queue import RequestQueue
        rq = RequestQueue()
        assert "total" in rq.stats()
    check("request_queue — stats", check_request)

    def check_wm():
        from scripts.world_model_ml import WorldModelML
        wm = WorldModelML()
        assert wm.load(), "WorldModelML load failed"
    check("world_model_ml — load", check_wm)

    def check_meta():
        from scripts.meta_critic import MetaCritic
        mc = MetaCritic()
        r = mc.assess("сложение двух чисел", "функция add(a, b)")
        assert "score" in r
    check("meta_critic — e5 assess", check_meta)

    def check_critic():
        from scripts.critic import Critic
        c = Critic()
        r = c.judge("Напиши функцию сложения", category="coding")
        assert r["action"] == "answer"
        assert r["novelty"] == 0.0
    check("critic — coding → answer (0.0)", check_critic)

    def check_ewc():
        from scripts.ewc import EWC
        assert hasattr(EWC, "compute_fisher")
        assert hasattr(EWC, "loss")
    check("ewc — compute_fisher + loss", check_ewc)

    def check_replay():
        from scripts.replay_buffer import ReplayBuffer
        rb = ReplayBuffer()
        assert "total" in rb.stats()
    check("replay_buffer — stats", check_replay)

    def check_tg():
        from scripts.test_generator import TEMPLATES
        assert len(TEMPLATES) >= 48, f"TEMPLATES={len(TEMPLATES)}"
    check("test_generator — 48 шаблонов", check_tg)

    def check_syn():
        from scripts.test_generator import DESCRIPTION_SYNONYMS
        assert len(DESCRIPTION_SYNONYMS) >= 27
    check("test_generator — DESCRIPTION_SYNONYMS (27)", check_syn)

    def check_cf_gguf():
        p = ROOT / "models" / "v4.21" / "core_finance_llama-bpe.gguf"
        assert p.exists() and p.stat().st_size > 100_000_000
    check("core_finance_llama-bpe.gguf (141 MB)", check_cf_gguf)

    def check_cc_gguf():
        p = ROOT / "models" / "v4.21" / "core_coding_llama-bpe.gguf"
        assert p.exists()
    check("core_coding_llama-bpe.gguf (141 MB)", check_cc_gguf)

    def check_cf():
        p = ROOT / "models" / "v4.21" / "core_finance" / "model.safetensors"
        assert p.exists()
    check("core_finance (consolidated)", check_cf)

    def check_cc():
        p = ROOT / "models" / "v4.21" / "core_coding" / "model.safetensors"
        assert p.exists()
    check("core_coding (consolidated)", check_cc)

    def check_kt_c():
        p = ROOT / "data" / "knowledge_tree" / "coding.json"
        assert p.exists()
    check("knowledge_tree/coding.json", check_kt_c)

    def check_kt_f():
        p = ROOT / "data" / "knowledge_tree" / "finance.json"
        assert p.exists()
    check("knowledge_tree/finance.json", check_kt_f)

    def check_replay_f():
        p = ROOT / "data" / "replay_buffer.jsonl"
        assert p.exists()
    check("replay_buffer.jsonl", check_replay_f)

    def check_rq_f():
        p = ROOT / "data" / "request_queue.jsonl"
        assert p.exists()
    check("request_queue.jsonl", check_rq_f)

    print("=" * 60)
    print(f"PASSED: {PASSED}, FAILED: {FAILED}")
    if FAILED:
        print("\nFAILURES:")
        for name, err in FAILURES:
            print(f"  {name}: {err}")
    print("=" * 60)
    return 0 if FAILED == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
'''

out = TESTS_DIR / "regression_v4.py"
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")