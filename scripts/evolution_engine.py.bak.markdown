# G:\Romul\scripts\evolution_engine.py
"""
Romul v4.20 — Evolution Engine.
Эволюционирующее дерево гипотез: mutate / crossover / select / fitness.

Принципы (с учётом журнала Romul):
- coding: fitness = pytest через TestGenerator.generate + subprocess (V4.4)
          + бонус CodeReviewer.review (V4.5, 0.1 веса)
          Critic НЕ используется (pytest — объективный критерий).
- finance: fitness = WorldModel.predict(statement, category) (0.6)
          + MetaCritic.assess(chunk_a, chunk_b) (0.4)
           + штраф 0.5 за action=reject (промт v4.20, Шаг 3)
- failed-гипотезы НЕ удаляются (fossil record), retry при новых verified.
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
import time
import traceback
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Optional

# --- Romul path bootstrap ---
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    from scripts.vector_store import VectorStore
except Exception:
    VectorStore = None  # type: ignore

try:
    from scripts.generator_verifier import GeneratorVerifier
except Exception:
    GeneratorVerifier = None

try:
    from scripts.test_generator import TestGenerator
except Exception:
    TestGenerator = None

try:
    from scripts.code_generator import CodeGenerator
except Exception:
    CodeGenerator = None

try:
    from scripts.code_reviewer import CodeReviewer
except Exception:
    CodeReviewer = None

try:
    from scripts.meta_critic import MetaCritic
except Exception:
    MetaCritic = None

try:
    from scripts.world_model import WorldModel
except Exception:
    WorldModel = None

try:
    from scripts.replay_buffer import ReplayBuffer
except Exception:
    ReplayBuffer = None


@dataclass
class Hypothesis:
    id: str
    category: str
    text: str
    generation: int = 0
    parent: Optional[str] = None
    lineage: list[str] = field(default_factory=list)
    fitness: float = 0.0
    status: str = "pending"
    fossil_reason: str = ""
    meta_score: float = 0.0
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Hypothesis":
        valid = set(cls.__dataclass_fields__.keys())
        return cls(**{k: v for k, v in d.items() if k in valid})


class EvolutionEngine:
    def __init__(
        self,
        tree_dir: str = "data/knowledge_tree",
        ollama_model: str = "qwen2.5-coder:32b",
        ollama_url: str = "http://localhost:11434/api/generate",
        max_tokens: int = 512,
    ):
        self.tree_dir = tree_dir
        self.ollama_model = ollama_model
        self.ollama_url = ollama_url
        self.max_tokens = max_tokens
        os.makedirs(self.tree_dir, exist_ok=True)

        self._vs = None  # ленивая инициализация
        self.gen = GeneratorVerifier() if GeneratorVerifier else None
        self.tg = TestGenerator() if TestGenerator else None
        self.cg = CodeGenerator() if CodeGenerator else None
        self.cr = CodeReviewer() if CodeReviewer else None
        self.meta = MetaCritic() if MetaCritic else None
        self.wm = WorldModel() if WorldModel else None
        self.replay = ReplayBuffer() if ReplayBuffer else None

    @property
    def vs(self):
        if self._vs is None:
            try:
                self._vs = VectorStore() if VectorStore else False
            except Exception as e:
                print(f"[EvolutionEngine] VectorStore init error: {e}")
                self._vs = False
        return self._vs if self._vs is not False else None

    def _llm(self, prompt: str, temperature: float = 0.7) -> str:
        """Прямой Ollama (mutate/crossover — свободный текст, не code task)."""
        try:
            import requests
            r = requests.post(
                self.ollama_url,
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": temperature, "num_predict": self.max_tokens},
                },
                timeout=300,
            )
            r.raise_for_status()
            return r.json().get("response", "").strip()
        except Exception as e:
            print(f"[EvolutionEngine] LLM error: {e}")
            return ""

    def mutate(self, hypothesis: Hypothesis, feedback: str) -> Hypothesis:
        prompt = (
            f"Ты — Romul, самообучающаяся система. Улучши гипотезу.\n"
            f"Категория: {hypothesis.category}\n"
            f"Текущая гипотеза:\n{hypothesis.text}\n\n"
            f"Обратная связь (ошибки/противоречия):\n{feedback[:2000]}\n\n"
            f"Перепиши гипотезу так, чтобы устранить проблемы. "
            f"Ответ — только новая формулировка гипотезы, без пояснений."
        )
        new_text = self._llm(prompt, temperature=0.6) or hypothesis.text
        return Hypothesis(
            id=self._new_id("mut"),
            category=hypothesis.category,
            text=new_text,
            generation=hypothesis.generation + 1,
            parent=hypothesis.id,
            lineage=list(hypothesis.lineage),
        )

    def crossover(self, h1: Hypothesis, h2: Hypothesis) -> Hypothesis:
        prompt = (
            f"Ты — Romul. Объедини две гипотезы в одну новую.\n"
            f"Категория: {h1.category}\n"
            f"Гипотеза A:\n{h1.text}\n\n"
            f"Гипотеза B:\n{h2.text}\n\n"
            f"Сформулируй единую гипотезу, вобравшую сильные стороны A и B. "
            f"Ответ — только новая гипотеза."
        )
        text = self._llm(prompt, temperature=0.7) or (h1.text + "\n" + h2.text)
        return Hypothesis(
            id=self._new_id("cx"),
            category=h1.category,
            text=text,
            generation=max(h1.generation, h2.generation) + 1,
            parent=f"{h1.id}+{h2.id}",
            lineage=list(set(h1.lineage + h2.lineage)),
        )

    def _run_pytest(self, code: str, test_code: str, timeout: int = 60) -> tuple[bool, str]:
        try:
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "test_code.py")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(code + "\n\n" + test_code)
                r = subprocess.run(
                    [sys.executable, "-m", "pytest", path, "--tb=short", "-q"],
                    capture_output=True, text=True, timeout=timeout,
                    encoding="utf-8", errors="replace",
                )
                out = (r.stdout or "") + "\n" + (r.stderr or "")
                return r.returncode == 0, out
        except subprocess.TimeoutExpired:
            return False, f"pytest timeout ({timeout}s)"
        except Exception as e:
            return False, f"pytest error: {e}\n{traceback.format_exc()[:500]}"

    def _extract_code(self, h: Hypothesis) -> str:
        """В режиме эволюции всегда вызываем Qwen, минуя шаблоны CodeGenerator."""
        text = h.text
        if "def " in text or "class " in text:
            return text
        # FIX: всегда вызываем Qwen, не используем шаблоны CodeGenerator
        return self._llm(
            f"Преврати гипотезу в Python-код с функциями/классами:\n{text}\n"
            f"Ответ — только код.", temperature=0.3,
        ) or text

    def fitness_coding(self, h: Hypothesis) -> tuple[float, str]:
        if not self.tg:
            return 0.0, "TestGenerator недоступен"
        try:
            code = self._extract_code(h)
            test_code = ""
            oracle_kind = "none"
            try:
                if getattr(self, "_stg", None) is None:
                    from scripts.strong_test_generator import StrongTestGenerator
                    self._stg = StrongTestGenerator()
                test_code = self._stg.generate(code, description=h.text)
                if test_code:
                    oracle_kind = "strong"
            except Exception:
                test_code = ""
            if not test_code and self.tg:
                test_code = self.tg.generate(code, description=h.text)
                if test_code:
                    oracle_kind = "weak"
            if not test_code:
                return 0.5, "тесты не сгенерированы"
            ok, out = self._run_pytest(code, test_code)
            pytest_score = 1.0 if ok else 0.0
            review_score = 0.0
            if self.cr:
                try:
                    r = self.cr.review(code)
                    review_score = float(r.get("score", 0)) / 100.0
                except Exception:
                    pass
            fitness = 0.9 * pytest_score + 0.1 * review_score
            reason = f"[{oracle_kind}] pytest={'OK' if ok else 'FAIL'}, review={review_score:.2f}"
            if not ok:
                reason += f"\n{out[-800:]}"
            return round(fitness, 4), reason
        except Exception as e:
            return 0.0, f"fitness_coding error: {e}\n{traceback.format_exc()[:500]}"

    def fitness_finance(self, h: Hypothesis) -> tuple[float, str]:
        consistency = 0.5
        # V4.21.4: WorldModelML (XGBoost) приоритетнее rule-based
        try:
            from scripts.world_model_ml import WorldModelML
            if not hasattr(self, "_wm_ml"):
                self._wm_ml = WorldModelML()
                if not self._wm_ml.load():
                    print("[EvolutionEngine] WorldModelML not loaded — fallback на rule-based")
                    self._wm_ml = None
            if self._wm_ml is not None:
                pred = self._wm_ml.predict(h.text, category="finance")
                consistency = float(pred.get("confidence", 0.5))
                method = pred.get("method", "?")
                if method != "xgboost_regressor":
                    print(f"[EvolutionEngine] WorldModelML fallback: {method}")
        except Exception as e:
            print(f"[EvolutionEngine] WorldModelML error: {e}")
        # Fallback: rule-based WorldModel
        if consistency == 0.5 and self.wm:
            try:
                pred = self.wm.predict(h.text, category="finance")
                if isinstance(pred, dict):
                    consistency = float(
                        pred.get("confidence",
                                 pred.get("score",
                                          pred.get("consistency", 0.5))))
                elif isinstance(pred, (int, float)):
                    consistency = float(pred)
            except Exception as e:
                print(f"[EvolutionEngine] wm.predict error: {e}")
        novelty = 0.5
        meta_action = ""
        if self.meta and len(h.lineage) >= 2:
            try:
                m = self.meta.assess(h.lineage[0], h.lineage[1])
                novelty = float(m.get("score", 0.5))
                meta_action = m.get("action", "")
            except Exception as e:
                print(f"[EvolutionEngine] meta.assess error: {e}")
        # V4.21.1b: reject → nov=0.5 (нейтрально), не штраф
        if meta_action == "reject":
            novelty = 0.5
        fitness = 0.6 * consistency + 0.4 * novelty
        return round(fitness, 4), f"cons={consistency:.2f} nov={novelty:.2f} {meta_action}"

    def select(
        self,
        population: list[Hypothesis],
        fitness_fn: Callable[[Hypothesis], tuple[float, str]],
        top_n: int = 5,
    ) -> list[Hypothesis]:
        scored = []
        for h in population:
            f, fb = fitness_fn(h)
            h.fitness = f
            h.fossil_reason = fb if f < 0.5 else ""
            scored.append(h)
        scored.sort(key=lambda x: x.fitness, reverse=True)
        for h in scored:
            _thr = 0.7 if h.category == "coding" else 0.5
            h.status = "verified" if h.fitness >= _thr else "failed"
        # FIX: top_n affects only selection for mutation, not status
        return scored[:top_n]

    def _new_id(self, prefix: str) -> str:
        return f"{prefix}_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"

    def _load_tree(self, category: str) -> dict:
        path = os.path.join(self.tree_dir, f"{category}.json")
        if not os.path.exists(path):
            return {"nodes": {}, "verified": [], "failed": []}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_tree(self, category: str, tree: dict) -> None:
        path = os.path.join(self.tree_dir, f"{category}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(tree, f, ensure_ascii=False, indent=2)

    def _add_to_tree(self, category: str, nodes: list[Hypothesis]) -> None:
        tree = self._load_tree(category)
        for h in nodes:
            tree["nodes"][h.id] = h.to_dict()
            bucket = "verified" if h.status == "verified" else "failed"
            if h.id not in tree[bucket]:
                tree[bucket].append(h.id)
        self._save_tree(category, tree)

    def _persist_verified_to_replay(self, h: Hypothesis) -> None:
        if not self.replay:
            return
        try:
            self.replay.add({
                "prompt": f"[{h.category}] эволюция: {h.text[:120]}",
                "answer": h.text,
                "category": h.category,
                "meta": {
                    "fitness": h.fitness,
                    "lineage": h.lineage,
                    "generation": h.generation,
                },
            })
        except Exception as e:
            print(f"[EvolutionEngine] replay add error: {e}")

    def _seed_population(self, category: str, size: int) -> list[Hypothesis]:
        population: list[Hypothesis] = []
        if not self.vs:
            for i in range(size):
                text = self._llm(f"Сгенерируй учебную задачу категории {category}.", 0.8)
                population.append(Hypothesis(self._new_id("seed"), category,
                                             text or f"task {i}"))
            return population

        queries = {
            "coding": ["функция сложения", "проверка чётности", "сортировка",
                       "CSV", "email"],
            "finance": ["процентная ставка", "инфляция", "риск портфеля",
                        "дивиденды", "кредит"],
        }.get(category, [category])

        import random as _rnd
        _qs = _rnd.sample(queries, min(size, len(queries)))
        for q in _qs:
            try:
                _coll_map = {"coding": "knowledge_coding",
                             "finance": "knowledge_finance",
                             "general": "knowledge_general",
                             "medicine": "knowledge_medicine"}
                _collection = _coll_map.get(category, "knowledge_general")
                hits = self.vs.search(q, n_results=2, collection=_collection)
            except Exception:
                hits = []
            lineage = [str(h.get("id", "")) for h in hits]
            ctx = "\n".join(str(h.get("text", ""))[:300] for h in hits)
            if category == "coding":
                prompt = (
                    f"Сформулируй ОДНУ конкретную задачу по программированию на Python "
                    f"(1 предложение, коротко). Примеры: 'напиши функцию сложения двух чисел', "
                    f"'напиши функцию проверки чётности числа', 'напиши функцию бинарного поиска', "
                    f"'напиши функцию сортировки пузырьком', 'напиши функцию проверки палиндрома'.\n"
                    f"Контекст (для вдохновения):\n{ctx}\n\n"
                    f"Ответ — ТОЛЬКО формулировка задачи, без пояснений и без слова 'Гипотеза:'."
                )
            else:
                prompt = (
                    f"На основе контекста сформулируй одну проверяемую гипотезу "
                    f"категории {category}.\nКонтекст:\n{ctx}\n\nОтвет — только гипотеза."
                )
            text = self._llm(prompt, 0.7) or f"Гипотеза по {q}"
            text = text.replace("Гипотеза:", "").strip()
            population.append(
                Hypothesis(self._new_id("seed"), category, text,
                           generation=0, lineage=lineage)
            )
        return population

    def evolve_branch(
        self,
        category: str,
        generations: int = 2,
        population_size: int = 5,
        top_n: int = 2,
    ) -> dict:
        fitness_fn = self.fitness_coding if category == "coding" else self.fitness_finance
        all_nodes: dict[str, Hypothesis] = {}
        def _add(hs):
            for h in hs:
                if h.id in all_nodes:
                    all_nodes[h.id].status = h.status
                    all_nodes[h.id].fitness = h.fitness
                    all_nodes[h.id].fossil_reason = h.fossil_reason
                else:
                    all_nodes[h.id] = h
        population = self._seed_population(category, population_size)
        _add(population)

        for gen in range(generations):
            print(f"[evolve_branch:{category}] generation {gen + 1}/{generations}, "
                  f"pop={len(population)}")
            survivors = self.select(population, fitness_fn, top_n=top_n)
            _add(survivors)

            if gen == generations - 1:
                break

            next_pop: list[Hypothesis] = list(survivors)
            for s in survivors:
                next_pop.append(self.mutate(s, s.fossil_reason or "улучшить качество"))
            if len(survivors) >= 2:
                next_pop.append(self.crossover(survivors[0], survivors[1]))
            while len(next_pop) < population_size:
                s = random.choice(survivors)
                next_pop.append(self.mutate(s, "исследовать соседнюю область"))
            population = next_pop[:population_size]
            _add(population)

        final = self.select(population, fitness_fn, top_n=top_n)
        _add(final)
        all_nodes_list = list(all_nodes.values())
        self._add_to_tree(category, all_nodes_list)
        for h in all_nodes_list:
            if h.status == "verified":
                self._persist_verified_to_replay(h)

        verified = [h for h in all_nodes_list if h.status == "verified"]
        failed = [h for h in all_nodes_list if h.status == "failed"]
        # V4.21.5: если failed > 0 — запрос на данные
        if len(failed) > 0:
            try:
                from scripts.request_queue import RequestQueue
                rq = RequestQueue()
                for h in failed[:3]:  # не более 3 запросов за раз
                    rq.add(
                        f"Почему не работает: {h.text[:100]}? (fossil: {h.fossil_reason[:80]})",
                        category=category, priority=3, source="evolve_failed",
                    )
                print(f"[EvolutionEngine] RequestQueue: {min(len(failed), 3)} запросов добавлено")
            except Exception as _e:
                print(f"[EvolutionEngine] RequestQueue error: {_e}")

        # V4.21.3: episodic — личная история
        try:
            from scripts.episodic_memory import EpisodicMemory
            EpisodicMemory().add(
                "evolve_completed", category=category,
                context={
                    "generations": generations,
                    "population_size": population_size,
                    "verified": len(verified),
                    "failed": len(failed),
                    "top_fitness": [h.fitness for h in verified[:top_n]],
                },
                outcome=f"verified={len(verified)}, failed={len(failed)}",
            )
        except Exception as _e:
            print(f"[EvolutionEngine] episodic.add error: {_e}")
        return {
            "category": category,
            "generations": generations,
            "population_size": population_size,
            "verified": len(verified),
            "failed": len(failed),
            "top_fitness": [h.fitness for h in verified[:top_n]],
            "tree_path": os.path.join(self.tree_dir, f"{category}.json"),
        }

    def retry_failed(self, category: str) -> dict:
        tree = self._load_tree(category)
        failed_ids = list(tree.get("failed", []))
        if not failed_ids:
            return {"category": category, "retried": 0, "verified": 0}
        fitness_fn = self.fitness_coding if category == "coding" else self.fitness_finance
        threshold = 0.7 if category == "coding" else 0.5
        retried = 0
        promoted = 0
        for fid in failed_ids:
            node = tree["nodes"].get(fid)
            if not node:
                continue
            h = Hypothesis.from_dict(node)
            f, fb = fitness_fn(h)
            h.fitness = f
            h.fossil_reason = fb if f < 0.5 else ""
            retried += 1
            if f >= threshold:
                h.status = "verified"
                tree["nodes"][fid] = h.to_dict()
                if fid not in tree["verified"]:
                    tree["verified"].append(fid)
                if fid in tree["failed"]:
                    tree["failed"].remove(fid)
                promoted += 1
                self._persist_verified_to_replay(h)
        self._save_tree(category, tree)
        return {"category": category, "retried": retried, "verified": promoted}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Romul Evolution Engine CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    ev = sub.add_parser("evolve")
    ev.add_argument("category")
    ev.add_argument("--generations", type=int, default=2)
    ev.add_argument("--population", type=int, default=5)

    rf = sub.add_parser("retry-failed")
    rf.add_argument("category")

    args = p.parse_args()
    engine = EvolutionEngine()
    if args.cmd == "evolve":
        print(json.dumps(engine.evolve_branch(args.category, args.generations,
                                              args.population),
                         ensure_ascii=False, indent=2))
    elif args.cmd == "retry-failed":
        print(json.dumps(engine.retry_failed(args.category),
                         ensure_ascii=False, indent=2))
