# _create_regression.py — V3.28.1: создание tests/regression_v3.28.py
from pathlib import Path

TESTS_DIR = Path("tests")
TESTS_DIR.mkdir(parents=True, exist_ok=True)

regression_src = '''"""
regression_v3.28.py — V3.28.1: регрессионный тест Romul v3.x.
36 проверок: импорты, RAG, confidence 2.0, SelfReflection, KG, Goals, Temporal, Scientific, MarketData, Chat.
"""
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


print("=" * 60)
print("Regression v3.28 - Romul v3.x")
print("=" * 60)

# ===== 1. Импорты (8) =====
print("\\n[1] Импорты")
def _import_rag():
    from rag import RAG
    assert RAG is not None
def _import_goals():
    from goals import GoalManager
    assert GoalManager is not None
def _import_temporal():
    from temporal_knowledge import TemporalKnowledge
    assert TemporalKnowledge is not None
def _import_scientific():
    from scientific_discovery import ScientificDiscovery
    assert ScientificDiscovery is not None
def _import_kg():
    from knowledge_graph import KnowledgeGraph
    assert KnowledgeGraph is not None
def _import_reflection():
    from self_reflection import SelfReflection
    assert SelfReflection is not None
def _import_scheduler():
    from scheduler import Scheduler
    assert Scheduler is not None
def _import_chat():
    from chat import RomulChat
    assert RomulChat is not None

check("import rag", _import_rag)
check("import goals", _import_goals)
check("import temporal_knowledge", _import_temporal)
check("import scientific_discovery", _import_scientific)
check("import knowledge_graph", _import_kg)
check("import self_reflection", _import_reflection)
check("import scheduler", _import_scheduler)
check("import chat", _import_chat)

# ===== 2. RAG + Confidence 2.0 (8) =====
print("\\n[2] RAG + Confidence 2.0")
from rag import RAG
rag = RAG()

def _rsi_answer():
    r = rag.answer("Что такое RSI?", top_k=3)
    assert r["confidence"] > 0.5, f"conf={r['confidence']}"
    assert len(r["citations"]) > 0, "no citations"
def _xyz_no_answer():
    r = rag.answer("несуществующий термин xyz123", top_k=3)
    assert r["confidence"] == 0.0, f"conf={r['confidence']}"
    assert r.get("reason"), "no reason"
def _base_confidence_present():
    r = rag.answer("Что такое RSI?", top_k=3)
    assert "base_confidence" in r, "no base_confidence"
def _hybrid_works():
    rag.use_hybrid = True
    r = rag.answer("Что такое RSI?", top_k=3)
    assert r["confidence"] > 0.0
def _cosine_works():
    rag.use_hybrid = False
    r = rag.answer("Что такое RSI?", top_k=3)
    assert r["confidence"] > 0.0
    rag.use_hybrid = True
def _bm25_rebuild():
    rag._bm25_rebuild()
    rag._bm25_rebuild("knowledge_finance")
    assert True
def _min_chunks():
    assert hasattr(rag, "min_chunks") and rag.min_chunks == 3, "min_chunks"
def _relevance_threshold():
    # V3.25.1b: жёстко 0.4 в relevant — проверяем что answer использует relevant
    r = rag.answer("xyz123 несуществующий", top_k=3)
    assert r["confidence"] == 0.0, "no _no_answer"

check("answer RSI confidence > 0.5", _rsi_answer)
check("answer xyz123 -> _no_answer", _xyz_no_answer)
check("base_confidence in result", _base_confidence_present)
check("use_hybrid=True works", _hybrid_works)
check("use_hybrid=False (cosine) works", _cosine_works)
check("_bm25_rebuild() works", _bm25_rebuild)
check("min_chunks == 3", _min_chunks)
check("relevant filter (xyz123)", _relevance_threshold)

# ===== 3. SelfReflection 2.0 (4) =====
print("\\n[3] SelfReflection 2.0")
from self_reflection import SelfReflection
sr = SelfReflection()

def _4_criteria():
    r = sr.reflect("Что такое RSI?", "RSI — индекс относительной силы. Рассчитывается за 14 дней. Показывает перекупленность.", confidence=0.75, sources=["book_ta_v1"])
    assert "relevance" in r and "completeness" in r and "accuracy" in r and "style" in r, "missing criteria"
def _quality_good():
    r = sr.reflect("Что такое RSI?", "RSI — индекс относительной силы. Рассчитывается за 14 дней. Показывает перекупленность.", confidence=0.75, sources=["book_ta_v1"])
    assert r["quality_score"] > 0.5, f"quality={r['quality_score']}"
def _quality_bad():
    r = sr.reflect("Что такое RSI?", "Не знаю.", confidence=0.0, sources=[])
    assert r["quality_score"] < 0.3, f"quality={r['quality_score']}"
def _improvements():
    r = sr.reflect("Что такое RSI?", "Не знаю.", confidence=0.0, sources=[])
    assert isinstance(r["improvements"], list), "improvements not list"

check("reflect -> 4 criteria", _4_criteria)
check("quality > 0.5 (good)", _quality_good)
check("quality < 0.3 (bad)", _quality_bad)
check("improvements is list", _improvements)

# ===== 4. KG 2.0 (3) =====
print("\\n[4] KnowledgeGraph 2.0")
from knowledge_graph import KnowledgeGraph
kg = KnowledgeGraph()

def _kg_nodes():
    assert kg.graph.number_of_nodes() >= 1000, f"nodes={kg.graph.number_of_nodes()}"
def _kg_edges():
    assert kg.graph.number_of_edges() >= 10000, f"edges={kg.graph.number_of_edges()}"
def _kg_extract():
    ents = kg.extract_entities("ЦБ РФ повысил ключевую ставку")
    assert any("ЦБ" in e for e in ents), f"entities={ents}"

check("KG nodes >= 1000", _kg_nodes)
check("KG edges >= 10000", _kg_edges)
check("KG extract_entities", _kg_extract)

# ===== 5. Goals (4) =====
print("\\n[5] Goals")
from goals import GoalManager
gm = GoalManager()

def _goal_add():
    gid = gm.add("Regtest: test goal", deadline="2026-12-31")
    assert gid.startswith("g_"), f"id={gid}"
    # cleanup
    for g in gm.goals["goals"]:
        if g["id"] == gid:
            gm.goals["goals"].remove(g)
            gm._save()
            break
def _goal_list():
    goals = gm.list()
    assert isinstance(goals, list), "not list"
def _goal_progress():
    gid = gm.add("Regtest: progress", deadline="2026-12-31")
    r = gm.progress(gid, 0.5)
    assert r is not None and r["progress"] == 0.5, f"progress={r}"
    # cleanup
    for g in gm.goals["goals"]:
        if g["id"] == gid:
            gm.goals["goals"].remove(g)
            gm._save()
            break
def _goal_check():
    r = gm.check_daily()
    assert "overdue" in r and "total" in r, f"r={r}"

check("goals.add -> id", _goal_add)
check("goals.list -> list", _goal_list)
check("goals.progress -> 0.5", _goal_progress)
check("goals.check_daily -> dict", _goal_check)

# ===== 6. Temporal (3) =====
print("\\n[6] Temporal Knowledge 2.0")
from temporal_knowledge import TemporalKnowledge
tk = TemporalKnowledge()

def _events_timeline():
    events = tk.events_timeline()
    assert len(events) >= 1, f"events={len(events)}"
def _temporal_graph():
    g = tk.temporal_graph()
    assert g.number_of_nodes() >= 4, f"nodes={g.number_of_nodes()}"
def _causal_timeline():
    r = tk.causal_timeline("ставка")
    assert len(r["creative_hypotheses"]) > 0, "no creative"

check("events_timeline >= 1", _events_timeline)
check("temporal_graph >= 4 nodes", _temporal_graph)
check("causal_timeline creative > 0", _causal_timeline)

# ===== 7. Scientific (2) =====
print("\\n[7] Scientific Discovery")
from scientific_discovery import ScientificDiscovery
sd = ScientificDiscovery()

def _creative_hypotheses():
    h = sd.generate_creative_hypotheses("ставка", n=5)
    assert len(h) > 0, f"h={len(h)}"
def _discover():
    r = sd.discover("ставка", collection="knowledge_finance")
    assert "hypotheses" in r and len(r["hypotheses"]) > 0, "no hypotheses"

check("generate_creative_hypotheses > 0", _creative_hypotheses)
check("discover -> hypotheses", _discover)

# ===== 8. MarketData + EventsDB (2) =====
print("\\n[8] MarketData + EventsDB")
import sqlite3
def _prices_moex():
    conn = sqlite3.connect(str(ROOT / "data" / "finance.db"))
    n = conn.execute("SELECT COUNT(*) FROM prices WHERE source='moex'").fetchone()[0]
    conn.close()
    assert n >= 500, f"moex={n}"
def _events_count():
    from events_db import EventsDB
    ev = EventsDB(ROOT)
    events = ev.get_events()
    assert len(events) >= 4, f"events={len(events)}"

check("prices moex >= 500", _prices_moex)
check("EventsDB events >= 4", _events_count)

# ===== 9. Chat CLI (2) =====
print("\\n[9] Chat CLI")
from chat import RomulChat
chat = RomulChat()

def _chat_help():
    chat.handle_command("/help")
def _chat_version():
    chat.handle_command("/version")

check("chat /help works", _chat_help)
check("chat /version works", _chat_version)

# ===== Итог =====
print()
print("=" * 60)
print(f"PASSED: {PASSED}")
print(f"FAILED: {FAILED}")
print("=" * 60)
if FAILURES:
    print("\\nFailures:")
    for name, err in FAILURES:
        print(f"  - {name}: {err}")
sys.exit(0 if FAILED == 0 else 1)
'''

out = TESTS_DIR / "regression_v3.28.py"
out.write_text(regression_src, encoding="utf-8")
print(f"created: {out} ({len(regression_src)} bytes)")
import ast
ast.parse(regression_src)
print("SYNTAX OK")
