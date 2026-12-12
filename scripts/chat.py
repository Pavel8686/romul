"""
chat.py
Блок 13 + B3.5 + B5 + V3.20 — CLI-чат Romul.
Контейнер interface. Версия Romul v3.20.

Команды + свободный ввод → маршрутизация.
Непонятное идёт в unknown.
RAG-ответы через /ask.
V3.20: история диалога (deque maxlen=6) + автосохранение сессии.
"""

import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from collections import deque
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).parent.parent))  # G:\Romul снова впереди — для from scripts.X

from core import Core
from memory import Memory
from links_manager import LinksManager
from salience import Salience
from consolidator import Consolidator
from retrospection import Retrospection
from unknown_memory import UnknownMemory
from forced_learning import ForcedLearning
from feedback import FeedbackLoop
from rag import RAG
from self_learning import SelfLearningLoop
from scientific_discovery import ScientificDiscovery
from knowledge_graph import KnowledgeGraph
from self_reflection import SelfReflection
from self_improvement_loop import SelfImprovementLoop
from temporal_knowledge import TemporalKnowledge
from events_db import EventsDB
from inbox_watcher import InboxWatcher
from knowledge_metrics import KnowledgeMetrics
from confidence_scale import format_scale
from adapter_trainer import AdapterTrainer
from goals import GoalManager

from generate_bpe import generate as generate_bpe
from llm_generate import generate as generate_llm
from router import Router

import time  # V4.0.1: для time.time() в /generate-instruct
try:
    from scripts.consolidator_v2 import ConsolidatorV2
    _HAS_CONSOLIDATOR = True
except Exception as _e:
    _HAS_CONSOLIDATOR = False
    print(f"[WARN] ConsolidatorV2: {_e}")

# V4.0-PATCHED: instruct-LLM (Saiga-7B GGUF). Ленивая загрузка.
try:
    from llm_instruct import (
        generate as llm_generate,
        generate_rag,
        is_available as llm_available,
    )
    _HAS_LLM = True
except Exception as _e:
    _HAS_LLM = False
    llm_generate = generate_rag = llm_available = None

# V4.2: CodeGenerator (для /code) — отдельный try, не ломает v4.0
try:
    from code_generator import CodeGenerator as _CodeGenerator
    _HAS_CODEGEN = True
except Exception:
    _HAS_CODEGEN = False
    _CodeGenerator = None



def _is_garbage_unknown(rec):
    """v3.30: эвристика мусора для /unknown discard.

    True, если запись — очевидный мусор:
    - пустая
    - source == 'smalltalk'
    - первая строка короче 6 символов
    - в content нет 'Task:' (значит это не задача кодинга)
    - начинается с приветствия/smalltalk-служебного
    """
    content = (rec.get("content") or "").strip()
    if not content:
        return True
    if rec.get("source") == "smalltalk":
        return True
    first = content.split("\n")[0].strip()
    first_low = first.lower()
    if len(first) < 6:
        return True
    if "Task:" not in content:
        # v3.30-A1c: не мусор, если это задача кодинга (даже без 'Task:')
        low = content.lower()
        coding_markers = (
            "password_issues", "paginate_feed",
            "реализуй", "напиши функци", "напиши генератор",
            "def ", "функци", "генератор",
        )
        if any(m in low for m in coding_markers):
            return False
        return True
    junk = (
        "task: привет", "task: hi", "task: hello", "task: как дела",
        "task: smalltalk", "task: version", "task: help",
    )
    if first_low.startswith(junk):
        return True
    return False
# V4.11: singleton VectorStore — один PersistentClient на процесс.
# ChromaDB 1.x на Windows падает с access violation при >1 клиенте на одну БД.
# chat.py создаёт 15+ классов (RAG, InboxWatcher, KnowledgeMetrics,
# AdapterTrainer, SelfLearningLoop, ...), каждый — свой VectorStore.
# Патчим VectorStore.__init__ — все экземпляры делят ОДИН объект.
import vector_store as _vs_module
_VSTORE_SINGLETON = None
_ORIG_VSTORE_INIT = _vs_module.VectorStore.__init__

def _vstore_singleton_init(self, root, *args, **kwargs):
    global _VSTORE_SINGLETON
    if _VSTORE_SINGLETON is not None:
        # Возвращаем тот же объект: копируем __dict__ в текущий self.
        self.__dict__ = _VSTORE_SINGLETON.__dict__
        return
    _ORIG_VSTORE_INIT(self, root, *args, **kwargs)
    _VSTORE_SINGLETON = self

_vs_module.VectorStore.__init__ = _vstore_singleton_init
# V4.11-END


class RomulChat:
    """CLI-чат с Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

        self.core = Core(self.root)
        self.core.load()

        self.memory = Memory(self.root)
        self.links = LinksManager(self.root)
        self.links.load()

        self.salience = Salience(halflife_seconds=300)
        self.consolidator = Consolidator(self.root)

        self.retrospection = Retrospection(self.root)
        self.unknown = UnknownMemory(self.root)
        self.forced = ForcedLearning(self.root)
        self.feedback = FeedbackLoop(self.root)

        # V3.20: история диалога (3 пары user+assistant = 6 реплик)
        self.history = deque(maxlen=6)
        self._last_collections = None  # V3.20: последняя успешная коллекция

        self.rag = RAG(self.root, use_llm=False)
        self.self_learning = SelfLearningLoop(self.root)
        self.discovery = ScientificDiscovery(self.root)
        self.graph = KnowledgeGraph(self.root)
        self.reflection = SelfReflection(self.root)
        self.improvement = SelfImprovementLoop(self.root)
        self.temporal = TemporalKnowledge(self.root)
        self.events = EventsDB(self.root)  # V3.21
        self.inbox = InboxWatcher(self.root)
        self.metrics = KnowledgeMetrics(self.root)
        self.adapter_trainer = AdapterTrainer(self.root)
        self.goals = GoalManager(self.root)  # V3.26.2
        self._improvement_running = False
        self._learning_running = False
        self.router = Router(self.root)

        self.running = True

    # =========================================================
    # Приветствие
    # =========================================================

    def welcome(self):
        s = self.core.stats()
        print("=" * 60)
        print(f"  Romul v{s['version']} ({s['stage']})")
        print(f"  Контейнеров: {s['containers']} | "
              f"Блоков: {s['blocks']} | "
              f"Связей: {s['links']}")
        u = self.unknown.stats()
        print(f"  Unknown: {u['pending']} pending, {u['resolved']} resolved")
        print("=" * 60)
        print("  /help — список команд")
        print("  /quit — выход")
        print("=" * 60)
        print()

    # =========================================================
    # Основной цикл
    # =========================================================

    def run(self):
        self.welcome()
        try:
            while self.running:
                try:
                    user_input = input("> ").strip().lstrip(">").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\nВыход.")
                    break

                if not user_input:
                    continue

                # v3.31.6: нормализуем "\quit" -> "/quit", "> /ask" -> "/ask"
                _norm = user_input.replace("\\", "/").lstrip(">").strip()
                if _norm.startswith("/"):
                    self.handle_command(_norm)
                else:
                    self.handle_free_text(user_input)
        finally:
            # V3.20: автосохранение истории при любом выходе
            self._save_history()

    # =========================================================
    # Команды
    # =========================================================

    def handle_command(self, line):
        parts = line.split()
        cmd = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []

        if cmd in ("/quit", "/exit"):
            print("Romul засыпает. До встречи.")
            self.running = False

        elif cmd == "/tree":
            from scripts.knowledge_tree import KnowledgeTree
            kt = KnowledgeTree()
            parts = " ".join(args).split() if isinstance(args, list) else str(args).split()
            if not parts:
                print("usage: /tree evolve <cat> [gen] | status <cat> | retry-failed <cat>")
            elif parts[0] == "evolve" and len(parts) >= 2:
                cat = parts[1]
                gen = int(parts[2]) if len(parts) > 2 else 2
                print(kt.evolve(cat, gen))
            elif parts[0] == "status" and len(parts) >= 2:
                print(kt.status(parts[1]))
            elif parts[0] == "retry-failed" and len(parts) >= 2:
                print(kt.retry_failed(parts[1]))
            else:
                print("usage: /tree evolve <cat> [gen] | status <cat> | retry-failed <cat>")
        elif cmd == "/request-data":
            try:
                from scripts.request_queue import RequestQueue
                rq = RequestQueue()
                sub = " ".join(args) if isinstance(args, list) else str(args).strip()
                if not sub:
                    print("usage: /request-data <query> [--cat <cat>] [--priority N]")
                else:
                    # V4.21.5p: парсить --priority ДО --cat (из исходного sub)
                    cat, priority, query = "general", 3, sub
                    # 1) --priority N
                    if "--priority" in sub:
                        parts = sub.split("--priority", 1)
                        query = parts[0].strip()
                        rest_parts = parts[1].strip().split(maxsplit=1)
                        if rest_parts:
                            try:
                                priority = int(rest_parts[0])
                            except ValueError:
                                pass
                            # остаток после priority — снова query
                            if len(rest_parts) > 1:
                                query = (query + " " + rest_parts[1]).strip()
                    # 2) --cat <cat> (из query после priority)
                    if "--cat" in query:
                        parts = query.split("--cat", 1)
                        query = parts[0].strip()
                        rest_parts = parts[1].strip().split(maxsplit=1)
                        cat = rest_parts[0] if rest_parts else "general"
                        if len(rest_parts) > 1:
                            query = (query + " " + rest_parts[1]).strip()
                    # 3) убрать хвостовые --
                    query = query.replace("--", "").strip()
                    item = rq.add(query, category=cat, priority=priority, source="chat")
                    print(f"✅ Request добавлен: {item['id']}")
                    print(f"   query: {item['query']}")
                    print(f"   category: {item['category']}, priority: {item['priority']}, status: {item['status']}")
            except Exception as e:
                print(f"[request-data] error: {e}")
        elif cmd == "/requests":
            try:
                from scripts.request_queue import RequestQueue
                rq = RequestQueue()
                sub = " ".join(args) if isinstance(args, list) else str(args).strip()
                if sub == "--stats":
                    import json
                    print(json.dumps(rq.stats(), ensure_ascii=False, indent=2))
                elif sub.startswith("--resolve"):
                    parts = sub.split(maxsplit=1)
                    if len(parts) < 2:
                        print("usage: /requests --resolve <id> [note]")
                    else:
                        rest = parts[1].strip().split(maxsplit=1)
                        req_id = rest[0]
                        note = rest[1] if len(rest) > 1 else ""
                        if rq.resolve(req_id, note=note):
                            print(f"✅ {req_id} → resolved")
                        else:
                            print(f"⚠️ {req_id} не найден")
                elif sub == "--export markdown":
                    print(rq.export(fmt="markdown"))
                else:
                    items = rq.list_pending(limit=20)
                    print(f"=== Pending: {len(items)} ===")
                    for x in items:
                        print(f"[{x['id']}] p={x['priority']} [{x['category']:10s}] {x['query'][:60]}")
                    print(f"\nStats: {rq.stats()}")
            except Exception as e:
                print(f"[requests] error: {e}")
        elif cmd == "/core":
            try:
                from scripts.core_v2 import Core
                core = Core()
                sub = " ".join(args) if isinstance(args, list) else str(args).strip()
                if not sub or sub == "status":
                    import json
                    print(json.dumps(core.status(), ensure_ascii=False, indent=2))
                elif sub.startswith("think"):
                    q = sub[5:].strip() if len(sub) > 5 else ""
                    cat = None
                    if "--cat" in q:
                        parts = q.split("--cat", 1)
                        q = parts[0].strip()
                        cat_parts = parts[1].strip().split(maxsplit=1)
                        if cat_parts:
                            cat = cat_parts[0]
                    if not q:
                        print("usage: /core think <question> [--cat <cat>]")
                    else:
                        print(f"🤔 Qwen 32B + RAG + replay... ({q[:60]})")
                        r = core.think(q, category=cat, max_tokens=400)
                        print(f"[chunks={r['chunks']}, replay={r['replay']}, category={r['category']}]")
                        print(r["answer"])
                elif sub.startswith("use"):
                    cat = sub[3:].strip()
                    if not cat:
                        print("usage: /core use <category>")
                    elif core.use_adapter(cat):
                        print(f"✅ active adapter: {cat}")
                    else:
                        print(f"⚠️ adapter not found: {cat}")
                elif sub.startswith("drop"):
                    cat = sub[4:].strip() or None
                    if core.drop_adapter(cat):
                        print(f"✅ adapter dropped")
                    else:
                        print(f"⚠️ adapter not found")
                elif sub.startswith("consolidate"):
                    cat = sub[11:].strip()
                    if not cat:
                        print("usage: /core consolidate <category>")
                    else:
                        print(f"🔄 consolidate {cat}: LoRA + EWC → в ядро...")
                        r = core.consolidate(cat)
                        import json
                        print(json.dumps(r, ensure_ascii=False, indent=2))
                else:
                    print("usage: /core [status|think <q>|use <cat>|drop <cat>|consolidate <cat>]")
            except Exception as e:
                print(f"[core] error: {e}")
                import traceback
                traceback.print_exc()
        elif cmd == "/episodic":
            try:
                from scripts.episodic_memory import EpisodicMemory
                ep = EpisodicMemory()
                sub = " ".join(args) if isinstance(args, list) else str(args).strip()
                if sub == "--clear":
                    n = ep.clear()
                    print(f"Очищено: {n} событий")
                elif sub == "--stats":
                    import json
                    print(json.dumps(ep.stats(), ensure_ascii=False, indent=2))
                elif sub.startswith("--export"):
                    fmt = "markdown" if "markdown" in sub else "json"
                    print(ep.export(fmt=fmt))
                elif sub.startswith("--cat"):
                    parts = sub.split(maxsplit=1)
                    cat = parts[1].strip() if len(parts) > 1 else "general"
                    items = ep.by_category(cat, n=20)
                    print(f"=== {cat} ({len(items)} событий) ===")
                    for e in items:
                        print(f"[{e['ts_iso']}] {e['event']:20s} {e['outcome']}")
                else:
                    n = int(sub) if sub.isdigit() else 10
                    items = ep.recent(n=n)
                    print(f"=== последние {len(items)} событий ===")
                    for e in items:
                        print(f"[{e['ts_iso']}] {e['event']:20s} ({e['category']:10s}) {e['outcome']}")
                    print(f"\nВсего: {ep.stats()['total']} событий")
            except Exception as e:
                print(f"[episodic] error: {e}")
                import traceback
                traceback.print_exc()
        elif cmd == "/sleep":
            if not _HAS_CONSOLIDATOR:
                print("[FAIL] ConsolidatorV2 не загружен")
            else:
                print("[SLEEP] Запуск консолидации...")
                try:
                    c = ConsolidatorV2(root="G:/Romul")
                    report = c.sleep_cycle()
                    print(f"[SLEEP] temp обработано: {report['temps_consolidated']}")
                    print(f"[SLEEP] записей в replay: +{report['items_added']}")
                    print(f"[SLEEP] replay_stats: {report['replay_stats']}")
                    if report.get("errors"):
                        print(f"[SLEEP] ошибки: {report['errors']}")
                except Exception as e:
                    print(f"[SLEEP] ошибка: {e}")

        elif cmd == "/help":
            self.cmd_help()

        elif cmd == "/version":
            s = self.core.stats()
            print(f"Romul v{s['version']} ({s['stage']})")

        elif cmd == "/stats":
            self.cmd_stats()

        elif cmd == "/containers":
            for c in self.core.list_containers():
                n = len(self.core.list_blocks(c))
                print(f"  {c}: {n} блоков")

        elif cmd == "/blocks":
            if not args:
                print("Использование: /blocks <container>")
                return
            container = args[0]
            blocks = self.core.list_blocks(container)
            if not blocks:
                print(f"Контейнер '{container}' не найден или пуст.")
            else:
                for b in blocks:
                    print(f"  - {b}")

        elif cmd == "/memory":
            if args and args[0] == "add":
                if len(args) < 2:
                    print("Использование: /memory add <текст>")
                    return
                text = " ".join(args[1:])
                self.memory.add(text, mem_type="working", source="chat")
            elif args and args[0] == "search":
                if len(args) < 2:
                    print("Использование: /memory search <текст>")
                    return
                query = " ".join(args[1:])
                results = self.memory.search(query)
                if not results:
                    print("Ничего не найдено.")
                else:
                    for r in results:
                        print(f"  [{r['type']}] {r['content']}")
            else:
                self.cmd_memory_stats()

        elif cmd == "/consolidate":
            print("Запуск полного цикла консолидации...")
            self.consolidator.full_cycle()

        elif cmd == "/salience":
            top = self.salience.top(10)
            if not top:
                print("Salience пуст. Используй boost.")
            else:
                for bid, val in top:
                    print(f"  {bid}: {val}")

        elif cmd == "/route":
            if not args:
                print("Использование: /route <тип>")
                return
            sig = args[0]
            target = self.core.route(sig)
            print(f"  '{sig}' → {target}")

        elif cmd == "/generate":
            if not args:
                print("Использование: /generate <стартовый текст>")
                return
            self.cmd_generate(" ".join(args))

        elif cmd == "/retrospect":
            print("Запуск Retrospection...")
            result = self.retrospection.analyze_all()
            print(f"Разрешено: {result['resolved']} из {result['total']}")

        elif cmd == "/generate-bpe":
            if not args:
                print("Использование: /generate-bpe <старт>")
                return
            prompt = " ".join(args)
            print(f"  [BPE-модель, генерация...]")
            text = generate_bpe(prompt, length=50, temperature=0.8)
            print(f"  {text}")

        elif cmd == "/generate-llm":
            if not args:
                print("Использование: /generate-llm <старт>")
                return
            prompt = " ".join(args)
            print(f"  [LLM rugpt3small, генерация...]")
            text = generate_llm(prompt, max_length=200, temperature=0.8)
            print(f"  {text}")


        elif cmd == "/generate-instruct":
            if not args:
                print("Использование: /generate-instruct <промт>")
                return
            if not _HAS_LLM:
                print("  [GGUF не найден: models/v4.0/saiga-7b.Q4_K_M.gguf]")
                print("  [Скачай через scripts/download_saiga.py или задай ROMUL_GGUF]")
                return
            prompt = " ".join(args)
            print(f"  [Qwen2.5-7B, ~8 tok/s, 256 токенов ≈ 30 сек...]")
            t0 = time.time()
            try:
                text = llm_generate(prompt, max_tokens=256, temperature=0.7, top_p=0.9)
            except Exception as e:
                print(f"  [ошибка генерации: {e}]")
                return
            print(f"  [{time.time()-t0:.1f}s]")
            print(text)

        elif cmd == "/unknown":
            # v3.30-A1b: discard обрабатываем ВНУТРИ этой ветки
            if args and args[0] == "discard":
                self._cmd_unknown_discard(args[1:])
            else:
                records = self.unknown.list_all()
                if not records:
                    print("Unknown пуст.")
                else:
                    for r in records:
                        print(f"  [{r['status']}] {r['id']}: retries={r['retries']}, "
                              f"force={r['force_attempts']}, '{r['content'][:50]}'")

        elif cmd == "/force-learn":
            print("Forced Learning (dry run)...")
            self.forced.analyze_all(dry_run=True)

        elif cmd == "/feedback":
            if not args:
                print("Использование: /feedback good | /feedback bad <комм> | "
                      "/feedback fix <текст>")
                return
            sub = args[0].lower()
            if sub == "good":
                note = " ".join(args[1:]) if len(args) > 1 else ""
                self.feedback.good(note=note)
            elif sub == "bad":
                note = " ".join(args[1:]) if len(args) > 1 else ""
                self.feedback.bad(note=note)
            elif sub == "fix":
                if len(args) < 2:
                    print("Использование: /feedback fix <текст>")
                    return
                correction = " ".join(args[1:])
                self.feedback.fix(correction)
            else:
                print(f"Неизвестный тип: {sub}")

        elif cmd == "/code":
            # V4.2.1: /code [--test] [--review] <задача>
            use_test = False
            use_review = False
            while args and args[0] in ("--test", "--review"):
                if args[0] == "--test":
                    use_test = True
                else:
                    use_review = True
                args = args[1:]
            if not args:
                print("Использование: /code [--test] <задача>")
                return
            if not _HAS_CODEGEN:
                print("  [CodeGenerator не найден — проверь scripts/code_generator.py]")
                return
            task = " ".join(args)
            print(f"  [CodeGenerator + Qwen fallback, ast.parse...]")
            try:
                cg = _CodeGenerator(self.root)
                result = cg.generate(task, use_llm=True)
            except Exception as e:
                print(f"  [ошибка: {type(e).__name__}: {e}]")
                return
            code = result.get("code") if isinstance(result, dict) else None
            method = result.get("method") if isinstance(result, dict) else None
            valid = result.get("valid") if isinstance(result, dict) else None
            if code:
                print(f"\n{code}")
                print(f"  [method={method}, valid={valid}]")
                if use_review:
                    # V4.5: CodeReviewer
                    try:
                        from code_reviewer import CodeReviewer as _CR
                        cr = _CR(self.root)
                        print(cr.format_review(cr.review(code)))
                    except Exception as e:
                        print(f"  [review: ERROR — {type(e).__name__}: {e}]")
                if use_test:
                    # V4.4: pytest через TestGenerator
                    try:
                        import subprocess, sys, tempfile
                        from pathlib import Path as _P
                        from test_generator import TestGenerator as _TG
                        tg = _TG(self.root)
                        tests = tg.generate(code, task)
                        if not tests:
                            print(f"  [pytest: SKIP — TestGenerator пуст]")
                        else:
                            with tempfile.TemporaryDirectory() as td:
                                td_p = _P(td)
                                (td_p / "test_code.py").write_text(
                                    code + "\n\n" + tests, encoding="utf-8"
                                )
                                proc = subprocess.run(
                                    [sys.executable, "-m", "pytest", str(td_p), "-v", "--tb=short"],
                                    capture_output=True, text=True, timeout=30,
                                )
                                out = proc.stdout or proc.stderr or ""
                                import re as _re
                                m = _re.search(r"(\d+ (?:passed|failed|error))", out)
                                summary = m.group(1) if m else "(no summary)"
                                ok = proc.returncode == 0
                                print(f"  [pytest: {'OK' if ok else 'FAIL'} — {summary}]")
                                if not ok:
                                    # V4.4.3: показать последние 30 строк при FAIL
                                    tail = "\n".join(out.splitlines()[-30:])
                                    if tail.strip():
                                        print(f"  [pytest tail]\n{tail}")
                    except Exception as e:
                        print(f"  [pytest: ERROR — {type(e).__name__}: {e}]")
            else:
                err = result.get("error") if isinstance(result, dict) else "unknown"
                print(f"  [не удалось: {err}]")

        elif cmd == "/ask":
            # V4.0: флаг --llm → RAG + Saiga-7B пересказ
            use_llm = False
            ask_args = list(args)
            if ask_args and ask_args[0] == "--llm":
                use_llm = True
                ask_args = ask_args[1:]
            if not ask_args:
                print("Использование: /ask [--llm] <вопрос>")
                return
            query = " ".join(ask_args)
            # Router определяет коллекции
            route = self.router.classify(query)
            print(f"  [Router: {route['category']} "
                  f"(conf={route['confidence']}, {route['method']})]")
            collections = route["collections"] or None
            # V3.20: передаём историю в RAG
            result = self.rag.answer(query, collections=collections, history=list(self.history))

            if use_llm:
                # V4.0: RAG-контекст + Saiga-7B пересказ
                if not _HAS_LLM:
                    print("  [GGUF не найден — показываю extract-режим]")
                    self.rag.format_answer(result)
                else:
                    # V4.0.2: RAG возвращает фрагменты под ключом "citations".
                    # full_text — полный chunk (V4.0.2 в rag.py), text — обрезан до 300.
                    chunks = result.get("citations") or []
                    texts = [
                        (c.get("full_text") or c.get("text") or "")
                        for c in chunks
                    ]
                    texts = [t for t in texts if t]
                    
                    # === ?????????? ???????? ???????? ?????? (????????? ??? RAG) ===
                    if 'market_ctx' in locals() and market_ctx:
                        # ????????? ???????? ?????? ?????? ?????????? ? ????????? ???????????
                        authority_text = "[?????????? ???????? ?????? - ?????? MOEX]:\n" + market_ctx + "\n??????????: ??? ?????? ?? ??????? ? ?????, ??????? ??? ?????????? ????????? ?????? ?????? ?? ????? ?????. ????????? ?????????????? ?? ????????? ?? ???? ??????."
                        texts.insert(0, authority_text)
                        print("  [? Market Data injected as TOP PRIORITY chunk]")
                    # ===============================================================
                    if not texts:
                        print("  [нет chunks для пересказа — extract-режим]")
                        self.rag.format_answer(result)
                    else:
                        print(f"  [Qwen2.5-7B пересказ {len(texts)} chunks, "
                              f"~8 tok/s, 300 токенов ≈ 40 сек...]")
                        t0 = time.time()
                        gen_text = ""
                        try:
                            gen_text = generate_rag(query, texts, max_tokens=300, temperature=0.3)
                        except Exception as e:
                            print(f"  [ошибка генерации: {e}] — extract-режим]")
                            self.rag.format_answer(result)
                        if gen_text:
                            print(f"  [{time.time()-t0:.1f}s]")
                            print(gen_text)
                            print(f"  [conf: base={result.get('base_confidence', 0):.3f}]")
            else:
                self.rag.format_answer(result)

            # V3.20: записываем в историю (только этот запрос — команда /ask)
            self.history.append({"role": "user", "text": query})
            # V3.20: запомнили успешную коллекцию для fallback
            if route["collections"]:
                self._last_collections = route["collections"]
            answer_text = result.get("answer") or result.get("text") or ""
            if answer_text:
                self.history.append({"role": "assistant", "text": answer_text})

        elif cmd == "/route-test":
            if not args:
                print("Использование: /route-test <текст>")
                return
            text = " ".join(args)
            self.router.explain(text)

        # === V3.20: история диалога ===
        elif cmd == "/history":
            self.cmd_history()

        elif cmd == "/history-clear":
            self.cmd_history_clear()
        elif cmd == "/bm25-rebuild":
            coll = args[0] if args else None
            print(f"  {self.rag._bm25_rebuild(coll)}")


        # === v3.9: Chat Integration ===

        elif cmd == "/improve":
            if not args:
                print("Использование: /improve start [cycles] | /improve stop")
                return
            sub = args[0].lower()
            if sub == "start":
                cycles = int(args[1]) if len(args) > 1 else 1
                print(f"Запуск Self-Improvement Loop ({cycles} циклов)...")
                self.improvement.start(cycles=cycles, tasks_per_cycle=3)
            elif sub == "stop":
                self.improvement.stop()
                print("Self-Improvement Loop остановлен.")
            else:
                print(f"Неизвестная подкоманда: {sub}")

        elif cmd == "/learn":
            if not args:
                print("Использование: /learn start [difficulty] [n] | /learn stop")
                return
            sub = args[0].lower()
            if sub == "start":
                difficulty = args[1] if len(args) > 1 else "easy"
                n = int(args[2]) if len(args) > 2 else 5
                print(f"Запуск Self-Learning ({n} задач, {difficulty})...")
                self.self_learning.start(difficulty=difficulty, max_iterations=n)
            elif sub == "stop":
                self.self_learning.stop()
                print("Self-Learning остановлен.")
            elif sub == "retry-unknown":
                limit = int(args[1]) if len(args) > 1 else 50
                print(f"Запуск retry_unknown (limit={limit})...")
                r = self.self_learning.retry_unknown(limit=limit)
                print(f"  Результат: {r}")
            else:
                print(f"Неизвестная подкоманда: {sub}")

        elif cmd == "/discover":
            if not args:
                print("Использование: /discover <тема>")
                return
            topic = " ".join(args)
            print(f"Scientific Discovery: {topic}")
            self.discovery.discover(topic)

        elif cmd == "/graph":
            if not args:
                print(f"Граф: {self.graph.stats()}")
                return
            sub = args[0].lower()
            if sub == "path":
                rest = " ".join(args[1:])
                if " " in rest:
                    known = ["ЦБ РФ", "Ключевая ставка", "Инфляция", "Рубль",
                             "Нефть", "Доллар", "Евро", "ВВП", "RSI", "MACD",
                             "Акции", "Облигации", "Вклады", "Инвестиции"]
                    found = [k for k in known if k.lower() in rest.lower()]
                    if len(found) >= 2:
                        source, target = found[0], found[1]
                        path = self.graph.find_path(source, target)
                        if path:
                            print(f"  Путь: {' → '.join(path)}")
                        else:
                            print(f"  Путь не найден: {source} → {target}")
                    else:
                        print(f"  Не найдены сущности в: {rest}")
                else:
                    print("Использование: /graph path <A> <B>")
            elif sub == "neighbors" and len(args) >= 2:
                neighbors = self.graph.get_neighbors(args[1])
                print(f"  Входящие: {neighbors['incoming']}")
                print(f"  Исходящие: {neighbors['outgoing']}")
            else:
                print(f"Граф: {self.graph.stats()}")

        elif cmd == "/reflect":
            if not args:
                print("Использование: /reflect <вопрос>")
                return
            question = " ".join(args)
            # V3.20: история в RAG
            result = self.rag.answer(question, history=list(self.history))
            # V3.25.3: передаём sources для relevance/accuracy
            sources = [c["source"] for c in result.get("citations", [])]
            reflection = self.reflection.reflect(
                question=question,
                answer=result["answer"],
                confidence=result["confidence"],
                sources=sources,
            )
            # V3.25.3: 4 критерия
            print(f"  Quality: {reflection['quality_score']}")
            print(f"  Релевантность: {reflection['relevance']['overall']}")
            print(f"  Полнота: {reflection['completeness']['overall']}")
            print(f"  Точность: {reflection['accuracy']['overall']}")
            print(f"  Стиль: {reflection['style']['overall']}")
            print(f"  Уверенность: {reflection['confidence_score']}")
            print(f"  Рекомендации: {reflection['improvements']}")

        elif cmd == "/goals":
            if not args or args[0] == "list":
                goals = self.goals.list()
                if not goals:
                    print("  Целей нет.")
                else:
                    print(f"  Цели ({len(goals)}):")
                    for g in goals:
                        print(f"    [{g['status']}] {g['id']}: {g['text'][:60]} (progress={g['progress']}, deadline={g.get('deadline')})")
            elif args[0] == "add":
                if len(args) < 2:
                    print("Использование: /goals add <текст> [--deadline YYYY-MM-DD]")
                    return
                text = " ".join(args[1:])
                deadline = None
                if "--deadline" in args:
                    idx = args.index("--deadline")
                    deadline = args[idx + 1] if idx + 1 < len(args) else None
                    text = " ".join(args[1:idx])
                gid = self.goals.add(text, deadline=deadline)
                print(f"  Цель добавлена: {gid}")
            elif args[0] == "progress":
                if len(args) < 3:
                    print("Использование: /goals progress <id> <0..1>")
                    return
                g = self.goals.progress(args[1], float(args[2]))
                if g:
                    print(f"  Прогресс: {g['progress']}, статус: {g['status']}")
                else:
                    print(f"  Цель {args[1]} не найдена")
            elif args[0] == "stats":
                print(f"  Статистика целей: {self.goals.stats()}")
            elif args[0] == "check":
                r = self.goals.check_daily()
                print(f"  Проверка целей: overdue={r.get('overdue', 0)}, total={r.get('total', 0)}")
            else:
                print("Использование: /goals [list | add | progress | stats]")

        elif cmd == "/reflection":
            if not args or args[0] == "stats":
                print(f"  Статистика рефлексий: {self.reflection.stats()}")
            else:
                print("Использование: /reflection stats")

        elif cmd == "/temporal":
            if not args:
                print("Использование: /temporal timeline <тема> | /temporal compare <тема> <d1> <d2>")
                return
            sub = args[0].lower()
            if sub == "timeline" and len(args) >= 2:
                topic = " ".join(args[1:])
                timeline = self.temporal.timeline(topic)
                print(f"  Таймлайн '{topic}':")
                for t in timeline:
                    marker = " [устарело]" if t.get("superseded") else ""
                    print(f"    {t['date']}: {t['content'][:60]}{marker}")
            elif sub == "compare" and len(args) >= 4:
                topic, d1, d2 = args[1], args[2], args[3]
                comp = self.temporal.compare(topic, d1, d2)
                print(f"  Было: {comp['was']}")
                print(f"  Стало: {comp['became']}")
            elif sub == "events" and len(args) >= 3:
                start, end = args[1], args[2]
                events = self.temporal.events_timeline(start, end)
                print(f"  События с {start} по {end}: {len(events)}")
                for e in events:
                    print(f"    {e['date']} [{e.get('event_type')}] {e.get('description', '')[:60]} (impact={e.get('impact', 0)})")
            elif sub == "causal" and len(args) >= 2:
                topic = " ".join(args[1:])
                r = self.temporal.causal_timeline(topic)
                print(f"  Causal timeline '{r['topic']}':")
                print(f"  Creative гипотез: {len(r['creative_hypotheses'])}")
                for h in r["creative_hypotheses"]:
                    print(f"    - {h.get('pattern', h.get('text', ''))} (conf={h.get('confidence', 0.5)})")
                print(f"  Связанных событий: {len(r['related_events'])}")
                for e in r["related_events"]:
                    print(f"    {e['date']} [{e.get('event_type')}] {e.get('description', '')[:60]}")
            elif sub == "graph":
                g = self.temporal.temporal_graph()
                print(f"  Граф событий: {g.number_of_nodes()} узлов, {g.number_of_edges()} рёбер")

            else:
                print(f"  Статистика: {self.temporal.stats()}")
        # === V3.21: хронология событий ===
        elif cmd == "/events":
            if not args:
                print("Использование:")
                print("  /events list [N]           — последние N событий")
                print("  /events explain <id>       — объяснить событие")
                print("  /events stats              — статистика")
                print("  /events summary <from> <to>— impact за период")
                print("  /events add <date> <type> \"<desc>\" <impact> — добавить (V3.23.2)")
                return
            sub = args[0].lower()

            # V3.23.2: /events add
            if sub == "add":
                if len(args) < 5:
                    print("Использование: /events add <YYYY-MM-DD> <type> \"<описание>\" <impact>")
                    print("Пример: /events add 2026-06-01 sanctions \"Новые санкции США\" -0.5")
                    print(f"Типы: {list(self.events.EVENT_TYPES.keys())}")
                    return
                date = args[1]
                event_type = args[2]
                rest = args[3:]
                try:
                    impact = float(rest[-1])
                    description = " ".join(rest[:-1]).strip('"').strip("'")
                except ValueError:
                    print("Ошибка: impact должен быть числом (-1.0 .. +1.0)")
                    return
                if event_type not in self.events.EVENT_TYPES:
                    print(f"Неизвестный event_type: {event_type}")
                    print(f"Допустимые: {list(self.events.EVENT_TYPES.keys())}")
                    return
                try:
                    event_id = self.events.add(
                        date=date,
                        event_type=event_type,
                        description=description,
                        impact=impact,
                        source="chat",
                    )
                    print(f"  [OK] Событие добавлено: #{event_id}")
                    print(f"     {date} [{event_type}] {description} (impact {impact:+.2f})")
                except Exception as e:
                    print(f"  [FAIL] Ошибка: {e}")

            elif sub == "list":
                n = int(args[1]) if len(args) > 1 else 10
                events = self.events.get_events(limit=n)
                if not events:
                    print("  Событий нет. Используй /events add.")
                    return
                for e in events:
                    sign = "🟢" if e["impact"] > 0 else ("🔴" if e["impact"] < 0 else "⚪")
                    print(f"  #{e['id']} {e['date']} [{e['event_type']:16s}] "
                          f"{e['description'][:50]:50s} {sign}{e['impact']:+.2f}")
            elif sub == "explain":
                if len(args) < 2:
                    print("Использование: /events explain <id>")
                    return
                print(f"  {self.events.explain(int(args[1]))}")
            elif sub == "stats":
                s = self.events.stats()
                print(f"  events: {s['count']} | "
                      f"min: {s['min_date']} | max: {s['max_date']} | "
                      f"avg_impact: {s['avg_impact']:+.2f}")
                if s["types"]:
                    types_str = ", ".join(f"{t}={n}" for t, n in s["types"].items())
                    print(f"  types: {types_str}")
                print(f"  db: {s['db_path']}")
            elif sub == "summary":
                if len(args) < 3:
                    print("Использование: /events summary <YYYY-MM-DD> <YYYY-MM-DD>")
                    return
                sm = self.events.impact_summary(args[1], args[2])
                sign = "🟢" if sm["sum"] > 0 else ("🔴" if sm["sum"] < 0 else "⚪")
                print(f"  {sm['date_from']} .. {sm['date_to']}: "
                      f"impact {sign}{sm['sum']:+.2f} ({sm['count']} событий)")
                for e in sm["events"]:
                    print(f"    {e['date']} [{e['event_type']:16s}] {e['impact']:+.2f} — "
                          f"{e['description'][:50]}")
            else:
                print(f"Неизвестная подкоманда: {sub}")

        # V3.23.2: /macro explain
        elif cmd == "/macro":
            if not args:
                print("Использование: /macro explain <field> <from> <to>")
                print("  field: usd_rub, rate, inflation, gdp, oil")
                return
            sub = args[0].lower()

            if sub == "explain" and len(args) >= 4:
                field, date_from, date_to = args[1], args[2], args[3]
                try:
                    from macro_model import MacroModel
                    mm = MacroModel(self.root)
                    print(mm.explain_change(field, date_from, date_to))
                except Exception as e:
                    print(f"  [FAIL] Ошибка: {e}")

            elif sub in ("forecast", "var", "scenario", "status"):
                try:
                    from macro_forecast import MacroForecaster
                    mf = MacroForecaster(self.root)
                except Exception as e:
                    print(f"  [FAIL] macro_forecast недоступен: {e}")
                    return
                if sub == "status":
                    print(mf.status_report())
                elif sub == "var":
                    print(mf.var_report())
                elif sub == "forecast":
                    var = args[1] if len(args) > 1 else "rate"
                    hor = int(args[2]) if len(args) > 2 and args[2].isdigit() else 6
                    print(mf.forecast_report(var, hor))
                elif sub == "scenario":
                    if len(args) < 3:
                        print("Использование: /macro scenario <var> <shock> [horizon]")
                        print("  пример: /macro scenario rate +2 6")
                        return
                    try:
                        var = args[1]
                        shock = float(args[2])
                        hor = int(args[3]) if len(args) > 3 and args[3].isdigit() else 6
                        print(mf.scenario_report(var, shock, hor))
                    except ValueError as e:
                        print(f"  [FAIL] Неверный аргумент: {e}")
            else:
                print("Использование:")
                print("  /macro explain <field> <YYYY-MM-DD> <YYYY-MM-DD>")
                print("  /macro forecast [var] [horizon]")
                print("  /macro var")
                print("  /macro scenario <var> <shock> [horizon]")
                print("  /macro status")
        # V3.32.4: /advise ? /rl
        elif cmd == "/advise":
            try:
                from financial_advisor_rl import FinancialAdvisorRL
                ticker = args[0] if args else "USD/RUB"
                adv = FinancialAdvisorRL(ticker=ticker)
                res = adv.advise(" ".join(args[1:]) if len(args) > 1 else "")
                print(adv.format_advice(res))
            except Exception as e:
                print(f"  ERROR: {e}")

        elif cmd == "/rl":
            sub = args[0].lower() if args else "status"
            if sub == "train":
                try:
                    from trading_env import load_prices, TradingEnv
                    from rl_agent import DQNAgent
                    df = load_prices("USD/RUB", "moex", 1000)
                    env = TradingEnv(df)
                    agent = DQNAgent()
                    n = int(args[1]) if len(args) > 1 else 300
                    print(f"  Training DQN: {n} episodes...")
                    agent.train(env, episodes=n)
                    agent.save("models/v3.32/dqn_usd_rub.pt")
                    print("  OK: DQN trained -> models/v3.32/dqn_usd_rub.pt")
                except Exception as e:
                    print(f"  ERROR: {e}")
            elif sub == "backtest":
                try:
                    from rl_backtest import run_backtest
                    n = int(args[1]) if len(args) > 1 else 100
                    res = run_backtest("USD/RUB", n)
                    print(res)
                except Exception as e:
                    print(f"  ERROR: {e}")
            elif sub == "status":
                from pathlib import Path as _P
                p = _P("models/v3.32/dqn_usd_rub.pt")
                if p.exists():
                    print(f"  DQN model: {p} ({p.stat().st_size} bytes)")
                else:
                    print("  DQN model: not found (run /rl train)")
            else:
                print("  Usage: /rl train [N] | /rl backtest [N] | /rl status")

        elif cmd == "/daemon":
            if not hasattr(self, "scheduler") or self.scheduler is None:
                print("  Daemon не запущен. Запусти: python scripts\\chat.py --daemon")
                return
            jobs = self.scheduler.list_jobs()
            print(f"  Scheduler: {len(jobs)} задач")
            for name, interval in jobs:
                print(f"    - {name} (каждые {interval} сек)")
        elif cmd == "/djvu":
            # V4.10j: /djvu scan [--limit N] [--skip name]
            if not args or args[0] != "scan":
                print("Использование: /djvu scan [--limit N] [--skip name]")
                return
            rest = args[1:]
            limit = None
            skip = []
            i = 0
            while i < len(rest):
                if rest[i] == "--limit" and i + 1 < len(rest):
                    limit = int(rest[i + 1]); i += 2
                elif rest[i] == "--skip" and i + 1 < len(rest):
                    skip.append(rest[i + 1]); i += 2
                else:
                    i += 1
            try:
                from djvu_processor import process_all
                process_all(limit=limit, skip=skip)
            except Exception as e:
                print(f"  [djvu ERROR: {type(e).__name__}: {e}]")

        elif cmd == "/inbox":
            if not args:
                print("Использование:")
                print("  /inbox scan             — сканировать inbox")
                print("  /inbox scan --retrain   — сканировать + форс LoRA (V3.22)")
                print("  /inbox stats            — статистика")
                return
            sub = args[0].lower()
            if sub == "scan":
                # V3.22: --retrain — форс-переобучение LoRA после scan
                auto_retrain = "--retrain" in args
                if auto_retrain:
                    print("  [V3.22] scan + форс-переобучение LoRA (check_all force=True)")
                # V4.10l: --limit N
                limit = None
                if "--limit" in args:
                    i = args.index("--limit")
                    if i + 1 < len(args):
                        try:
                            limit = int(args[i + 1])
                        except ValueError:
                            print(f"  [limit: {args[i+1]} не число]")
                self.inbox.scan(auto_learn=True, limit=limit)
                if auto_retrain:
                    print()
                    print("--- V3.22: форс check_all ---")
                    try:
                        self.adapter_trainer.check_all(force=True)
                    except Exception as e:
                        print(f"  [WARN] Ошибка check_all: {e}")
            elif sub == "stats":
                print(f"  Inbox: {self.inbox.stats()}")
            else:
                print(f"Неизвестная подкоманда: {sub}")

        elif cmd == "/knowledge":
            if not args or args[0] == "stats":
                print(self.metrics.format_stats())
            elif args[0] == "details" and len(args) > 1:
                details = self.metrics.category_details(args[1])
                print(json.dumps(details, ensure_ascii=False, indent=2))
            else:
                print("Использование: /knowledge stats | /knowledge details <категория>")

        elif cmd == "/adapters":
            if not args:
                print(f"  Adapters: {self.adapter_trainer.stats()}")
                return
            sub = args[0].lower()
            if sub == "train":
                category = args[1] if len(args) > 1 and not args[1].startswith("--") else None
                if category:
                    self.adapter_trainer.train(category, force=True)
                else:
                    self.adapter_trainer.check_all(force=True)
            elif sub == "check":
                # V3.22: --dry-run — только проверка порогов, без обучения
                dry_run = "--dry-run" in args
                if dry_run:
                    print("  [dry-run] проверка порогов без обучения:")
                    for cat in ["finance", "coding"]:
                        try:
                            current = self.adapter_trainer.vstore.count(f"knowledge_{cat}")
                        except Exception:
                            current = 0
                        last = self.adapter_trainer.state.get("trained", {}).get(cat, {}).get("count", 0)
                        delta = current - last
                        status = "🔄 переобучить" if delta >= 100 else "✓ пропустить"
                        print(f"    LoRA {cat}: {last} → {current} (+{delta}), {status}")
                else:
                    self.adapter_trainer.check_all(force=False)
            elif sub == "stats":
                print(f"  Adapters: {self.adapter_trainer.stats()}")
            else:
                print("Использование:")
                print("  /adapters train [cat]     — обучить (force=True)")
                print("  /adapters check           — проверить и обучить при пороге")
                print("  /adapters check --dry-run — только проверить, без обучения")
                print("  /adapters stats           — статистика")
        elif cmd == "/rag":
            if not args:
                print(f"  use_hybrid={self.rag.use_hybrid}, alpha={self.rag.hybrid_alpha}")
                print(f"  BM25 кэш: {list(self.rag._bm25_cache.keys())}")
            elif args[0] == "hybrid":
                if len(args) < 2:
                    print(f"  use_hybrid={self.rag.use_hybrid}")
                elif args[1] == "on":
                    self.rag.use_hybrid = True
                    print("  hybrid ON")
                elif args[1] == "off":
                    self.rag.use_hybrid = False
                    print("  hybrid OFF (cosine-only)")
                else:
                    print("  usage: /rag hybrid on|off")
            elif args[0] == "alpha":
                if len(args) < 2:
                    print(f"  alpha={self.rag.hybrid_alpha}")
                else:
                    try:
                        self.rag.hybrid_alpha = float(args[1])
                        print(f"  alpha={self.rag.hybrid_alpha}")
                    except ValueError:
                        print("  alpha должен быть числом 0.0-1.0")
            else:
                print("  usage: /rag [hybrid on|off | alpha 0.0-1.0]")


    # =========================================================
    # Свободный текст
    # =========================================================

    def handle_free_text(self, text):
        """Обрабатывает свободный текст (естественное общение)."""
        # 1. Похоже на команду без "/"?
        known_commands = ["version", "help", "stats", "containers", "blocks",
                          "memory", "consolidate", "salience", "route",
                          "generate", "retrospect", "unknown", "force-learn",
                          "feedback", "ask", "quit", "exit"]
        first_word = text.split()[0].lower() if text.split() else ""

        if first_word in known_commands:
            self.unknown.add(text, source="chat",
                             notes=[f"возможно, опечатка от /{first_word}"])
            print(f"  [непонятно → unknown]")
            print(f"  [возможно, ты имел в виду /{first_word}?]")
            return

        # 2. Маршрутизация
        route = self.router.classify(text)
        
        print(f"  [Router: {route['category']} (conf={route['confidence']})]")

        # 3. RAG-ответ с историей
        # 3. RAG-ответ с историей
        if route["confidence"] > 0.3 or route["category"] != "unknown":
            collections = route["collections"] or None
            # V3.20: если Router не очень уверен и есть история — расширяем коллекцию прошлым ходом
            if self.history and route["confidence"] < 0.8 and self._last_collections:
                prev = set(self._last_collections)
                cur = set(collections or [])
                merged = prev | cur
                collections = sorted(merged) if merged else None
                print(f"  [V3.20: коллекция расширена историей → {collections}]")  # отладка

            # V3.20: передаём историю
            # === MARKET DATA BYPASS v2 (analytics first) ===
            market_ctx = ""
            try:
                import re as _re_b
                _isins = []
                for _m in _re_b.finditer(r"\bRU[A-Z0-9]{10}\b", text, _re_b.I):
                    _v = _m.group(0).upper()
                    if _v not in _isins:
                        _isins.append(_v)
                if _isins:
                    from scripts.bond_analytics import analyze as _ba_an, format_report as _ba_fr
                    _parts = []
                    for _i in _isins[:4]:
                        try:
                            _parts.append(_ba_fr(_ba_an(_i)))
                        except Exception as _e:
                            _parts.append("[ISIN " + _i + "] расчёт недоступен: " + str(_e)[:80])
                    market_ctx = chr(10).join(_parts)
                    print("  [MARKET-BYPASS] bond analytics: " + str(len(_isins)) + " ISIN, RAG skipped")
                else:
                    from scripts.external_sources import get_live_market_context
                    market_ctx = get_live_market_context(text)
                    if market_ctx:
                        _cut = market_ctx.find("ПРАВИЛА ОТВЕТА:")
                        if _cut > 0:
                            market_ctx = market_ctx[:_cut].rstrip().rstrip("=").rstrip()
                        print("  [MARKET-BYPASS] live MOEX data, RAG skipped")
                if market_ctx:
                    result = {
                        "answer": market_ctx,
                        "confidence": 1.0,
                        "citations": [{"text": "MOEX ISS", "source": "iss.moex.com"}]
                    }
                else:
                    result = self.rag.answer(text, collections=collections, history=list(self.history))
            except Exception as e:
                print("  [MARKET-BYPASS] error: " + str(e)[:80] + " -> RAG")
                result = self.rag.answer(text, collections=collections, history=list(self.history))
            # ========================================================

            # 4. Уверенность высокая — отвечаем и пишем в историю
            if result["confidence"] > 0.3:
                print()
                print("=" * 60)

                print(f"Romul: {result['answer']}")
                print(f"  {format_scale(result['confidence'])}")
                if result["citations"]:
                    print(f"  [источники: {len(result['citations'])}]")
                print("=" * 60)

                # V3.20: запись в историю — только если ответ принят
                self.history.append({"role": "user", "text": text})
                answer_text = result.get("answer") or ""
                if answer_text:
                    self.history.append({"role": "assistant", "text": answer_text})
                # V3.20: запомнили успешную коллекцию
                if route["collections"]:
                    self._last_collections = route["collections"]
            else:
                # 5. Низкая уверенность — уточняем
                print(f"  Romul: Я не уверен. Уточни вопрос?")
                print(f"  [уверенность: {result['confidence']}]")
                self.unknown.add(text, source="chat_low_confidence")
        else:
            # 6. Совсем непонятно
            print(f"  Romul: Я не понял. Попробуй переформулировать.")
            self.unknown.add(text, source="chat_unknown")

        # 7. Сохраняем в память
        self.memory.add(text, mem_type="working", source="chat")

    # =========================================================
    # V3.20: история диалога
    # =========================================================

    def cmd_history(self):
        """Показать историю текущей сессии."""
        if not self.history:
            print("  История пуста.")
            return
        print(f"  История ({len(self.history)} реплик):")
        for i, h in enumerate(self.history, 1):
            role = "👤" if h["role"] == "user" else "🤖"
            text = h["text"][:80].replace("\n", " ")
            print(f"    {i}. {role} {text}")

    def cmd_history_clear(self):
        """Очистить историю."""
        self.history.clear()
        print("  История очищена.")

    def _save_history(self):
        """Сохранить историю в data/chat_history/session_<ts>.json (всегда)."""
        path = self.root / "data" / "chat_history"
        try:
            path.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            print(f"  [WARN] Не удалось создать {path}: {e}")
            return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        file = path / f"session_{ts}.json"
        payload = {
            "session": ts,
            "saved_at": datetime.now().isoformat(),
            "history": list(self.history),  # может быть пустым — это ок
            "repliki": len(self.history),
        }
        try:
            with open(file, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            print(f"  [SAVE] История сохранена: {file}")
        except Exception as e:
            print(f"  [WARN] Ошибка сохранения истории: {e}")

    # =========================================================
    # Реализация команд
    # =========================================================

    def cmd_help(self):
        print("""
  /help                        — этот список
  /version                     — версия Romul
  /stats                       — сводка
  /containers                  — список контейнеров
  /blocks <container>          — блоки контейнера
  /memory                      — статистика памяти
  /memory add <текст>          — добавить в working
  /memory search <текст>       — поиск
  /consolidate                 — цикл консолидации
  /salience                    — топ salience
  /route <тип>                 — куда маршрутизируется сигнал
  /generate <старт>            — сгенерировать текст (посимвольный, v0.7)
  /generate-bpe <старт>        — сгенерировать текст (BPE, v1.8)
  /retrospect                  — переосмыслить unknown
  /unknown                     — показать unknown-записи
  /unknown discard [--all|--id mem_XXXX] [--dry-run]  — очистка мусора (v3.30)
  /force-learn                 — Forced Learning (тест)
  /feedback good|bad|fix <т>   — обратная связь
  /ask <вопрос>                — ответ с опорой на знания
  /ask --llm <вопрос>          — RAG + Qwen2.5-7B пересказ (v4.0.3, ~30 сек)
  /improve start|stop [n]      — Self-Improvement Loop
  /learn start|stop [diff] [n] — Self-Learning
  /discover <тема>             — Scientific Discovery
  /graph [path|neighbors] ...  — Knowledge Graph
  /reflect <вопрос>            — оценка ответа
  /reflection stats            — статистика рефлексий
  /temporal timeline|compare   — временная ось
  /events list|explain|stats|summary — хронология событий (V3.21)
  /inbox scan|stats            — обработка inbox (+ scan --retrain) (V3.22)
  /knowledge stats|details     — метрики знаний
  /route-test <текст>          — проверить Router
  /generate-llm <старт>        — сгенерировать текст (rugpt3small)
  /generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, ~8 сек)
  /code [--test] <задача>      — CodeGenerator: код + ast.parse + sandbox (v4.2.1)
  /advise [ticker]             — RL-советник: rule-based + DQN (V3.32)
  /rl train|backtest|status    — DQN: обучение/бэктест/статус (V3.32)
  /adapters train|check|stats  — LoRA-адаптеры (+ check --dry-run) (V3.22)
  /history                     — история текущей сессии (V3.20)
  /history-clear               — очистить историю (V3.20)
  /quit                        — выход
""")

    def cmd_stats(self):
        s = self.core.stats()
        print(f"  Имя:          {s['name']}")
        print(f"  Версия:       {s['version']}")
        print(f"  Стадия:       {s['stage']}")
        print(f"  Контейнеров:  {s['containers']}")
        print(f"  Блоков:       {s['blocks']}")
        print(f"  Связей:       {s['links']}")
        print(f"  Capabilities: {s['capabilities']}")
        print(f"  История:      {len(self.history)} реплик (V3.20)")

    def cmd_memory_stats(self):
        stats = self.memory.stats()
        for t in ("working", "episodic", "semantic", "procedural"):
            c = stats.get(t, {}).get("count", 0)
            avg = stats.get(t, {}).get("avg_importance", 0.0)
            print(f"  {t:12s}: {c} записей, avg importance = {avg}")
        print(f"  archive:     {stats.get('archive', {}).get('count', 0)} записей")
        print(f"  ВСЕГО:       {stats.get('total', 0)}")

        u = self.unknown.stats()
        print(f"  unknown:     {u['pending']} pending, {u['resolved']} resolved, "
              f"{u['discard']} discard")

    def cmd_generate(self, start_text):
        """Генерация через LSTM (если есть чекпоинт)."""
        try:
            import torch
            import torch.nn as nn

            with open(self.root / "models" / "v0.7" / "vocab.json", "r", encoding="utf-8") as f:
                vocab_data = json.load(f)
            stoi = vocab_data["stoi"]
            itos = {int(k): v for k, v in vocab_data["itos"].items()}
            vocab_size = vocab_data["vocab_size"]

            class RomulLM(nn.Module):
                def __init__(self, vocab_size, embed_dim=32, hidden_size=64):
                    super().__init__()
                    self.embed = nn.Embedding(vocab_size, embed_dim)
                    self.lstm = nn.LSTM(embed_dim, hidden_size, batch_first=True)
                    self.fc = nn.Linear(hidden_size, vocab_size)

                def forward(self, x):
                    e = self.embed(x)
                    out, _ = self.lstm(e)
                    return self.fc(out[:, -1, :])

            device = torch.device("cpu")
            model = RomulLM(vocab_size).to(device)
            model.load_state_dict(torch.load(
                self.root / "models" / "v0.7" / "lm_best.pt",
                map_location=device
            ))
            model.eval()

            CONTEXT = 8
            ids = [stoi.get(c, 0) for c in start_text][-CONTEXT:]
            if len(ids) < CONTEXT:
                ids = [stoi.get(" ", 0)] * (CONTEXT - len(ids)) + ids

            result = list(ids)
            with torch.no_grad():
                for _ in range(40):
                    x = torch.tensor([result[-CONTEXT:]], dtype=torch.long).to(device)
                    logits = model(x)[0] / 0.8
                    probs = torch.softmax(logits, dim=-1)
                    next_id = torch.multinomial(probs, 1).item()
                    result.append(next_id)

            text = "".join(itos[i] for i in result)
            print(f"  {text.replace(chr(10), ' ⏎ ')}")
        except Exception as e:
            print(f"  Ошибка генерации: {e}")


# ============================================================
# Точка входа (V3.23.1: --daemon, --lora-auto)
# ============================================================
    def _cmd_unknown_discard(self, args):
        """v3.30: /unknown discard [--all | --id mem_XXXX] [--dry-run]

        Без флагов — помечает discard только очевидный мусор.
        Статус в UnknownMemory называется 'discard' (не 'discarded').
        """
        um = self.self_learning.unknown
        pending = um.list_all(status="pending")
        if not pending:
            print("  Pending пуст.")
            return

        dry_run = "--dry-run" in args

        if "--all" in args:
            targets = pending
            mode = "all"
        elif "--id" in args:
            i = args.index("--id")
            want = args[i + 1] if i + 1 < len(args) else None
            if not want:
                print("  Использование: /unknown discard --id mem_XXXX")
                return
            targets = [r for r in pending if r.get("id") == want]
            mode = "id=" + want
        else:
            targets = [r for r in pending if _is_garbage_unknown(r)]
            mode = "garbage (auto)"

        if not targets:
            print("  Нечего помечать (режим: " + mode + ").")
            return

        print("\n  Режим: " + mode + ("  [DRY-RUN]" if dry_run else ""))
        print("  Кандидатов на discard: " + str(len(targets)))
        for r in targets:
            first = (r.get("content") or "").split("\n")[0][:70]
            print("    - " + str(r.get("id")) + " [" + str(r.get("source")) + "]: " + repr(first))

        if dry_run:
            print("\n  DRY-RUN: изменений нет.")
            return

        ans = input("\n  Подтвердить discard? [y/N]: ").strip().lower()
        if ans != "y":
            print("  Отменено.")
            return

        ok = 0
        for r in targets:
            try:
                if um.mark_discard(r["id"], reason="v3.30 /unknown discard (" + mode + ")"):
                    ok += 1
                else:
                    print("  [WARN] " + str(r["id"]) + ": mark_discard вернул False")
            except Exception as e:
                print("  [FAIL] " + str(r["id"]) + ": " + str(e))

        remaining = um.list_all(status="pending")
        print("\n  [OK] Помечено discard: " + str(ok))
        print("  Pending осталось: " + str(len(remaining)))
if __name__ == "__main__":
    import sys as _sys
    from datetime import datetime as _dt
    import contextlib

    daemon_mode = "--daemon" in _sys.argv
    lora_auto = "--lora-auto" in _sys.argv

    chat = RomulChat()

    if daemon_mode:
        from scheduler import Scheduler
        chat.scheduler = Scheduler()

        # Логи
        log_dir = chat.root / "logs" / "inbox"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / f"scan_{_dt.now().strftime('%Y%m%d')}.log"

        def _scan_with_log():
            with open(log_file, "a", encoding="utf-8") as f:
                with contextlib.redirect_stdout(f):
                    try:
                        f.write(f"\n[{_dt.now().isoformat()}] scan start\n")
                        chat.inbox.scan(auto_learn=True, limit=3)
                        if lora_auto:
                            f.write(f"[{_dt.now().isoformat()}] --lora-auto: check_all\n")
                            chat.adapter_trainer.check_all(force=False)
                        f.write(f"[{_dt.now().isoformat()}] scan done\n")
                    except Exception as e:
                        f.write(f"[{_dt.now().isoformat()}] ERROR: {e}\n")

        chat.scheduler.add_job("inbox_scan", 300, _scan_with_log)
        chat.scheduler.add_job("check_goals", 86400, chat.goals.check_daily)  # V3.26.2
        chat.scheduler.start()

        print("🟢 Daemon mode: inbox scan каждые 5 минут")
        print(f"   Логи: {log_file}")
        if lora_auto:
            print("🟡 --lora-auto: LoRA переобучается после scan (может быть долго на CPU)")
        print("   /daemon status — статус")
        print("   /quit — остановка")
        print()

    # V3.26.3: проверка просроченных целей при старте
    try:
        _goals_check = chat.goals.check_daily()
        if _goals_check.get("overdue", 0) > 0:
            print(f"  [WARN] Просроченных целей: {_goals_check['overdue']}")
    except Exception as e:
        print(f"  Goals: ошибка check_daily: {e}")

    try:
        chat.run()
    finally:
        if daemon_mode:
            chat.scheduler.stop()
            print("Daemon остановлен.")
