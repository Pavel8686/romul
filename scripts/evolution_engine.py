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

        tree_dir: str = None,

        ollama_model: str = "qwen2.5-coder:32b",

        ollama_url: str = "http://localhost:11434/api/generate",

        max_tokens: int = 512,

    ):

        self.tree_dir = tree_dir or os.path.join(
            _ROOT, "data", "knowledge_tree")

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
        """Ollama с backoff на 5xx/сбой. "" только после всех попыток."""
        import time as _t
        import requests
        self._llm_failed = False
        last = None
        for attempt in range(4):
            try:
                r = requests.post(
                    self.ollama_url,
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {"temperature": temperature,
                                    "num_predict": self.max_tokens},
                    },
                    timeout=300,
                )
                if r.status_code >= 500:
                    last = "HTTP %d" % r.status_code
                    _t.sleep(5 * (attempt + 1))
                    continue
                r.raise_for_status()
                return r.json().get("response", "").strip()
            except Exception as e:
                last = "%s: %s" % (type(e).__name__, e)
                _t.sleep(5 * (attempt + 1))
        self._llm_failed = True
        print(f"[EvolutionEngine] LLM failed after retries: {last}")
        return ""

    def mutate(self, hypothesis: Hypothesis, feedback: str) -> Hypothesis:

        if hypothesis.category == "finance":

            try:

                from scripts.macro_oracle import MacroOracle

                mo = MacroOracle()

                old = mo.parse_task(hypothesis.text) or {}

                t = mo.generate_task(kind=old.get("kind"),

                                     seed=random.randint(1, 10 ** 9))

                return Hypothesis(

                    id=self._new_id("mut"),

                    category=hypothesis.category,

                    text=t["text"],

                    generation=hypothesis.generation + 1,

                    parent=hypothesis.id,

                    lineage=list(hypothesis.lineage),

                )

            except Exception as e:

                print(f"[EvolutionEngine] macro mutate error: {e}")

        prompt = (

            "Ты — Romul, самообучающаяся система. Улучши гипотезу. "

            + "Категория: " + hypothesis.category + ". "

            + "Текущая гипотеза: " + hypothesis.text + " "

            + "Обратная связь (ошибки/противоречия): " + feedback[:2000] + " "

            + "Перепиши гипотезу так, чтобы устранить проблемы. "

            + "Ответ — только новая формулировка гипотезы, без пояснений."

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

        if h1.category == "finance":

            try:

                from scripts.macro_oracle import MacroOracle

                mo = MacroOracle()

                k1 = (mo.parse_task(h1.text) or {}).get("kind")

                t = mo.generate_task(kind=k1, seed=random.randint(1, 10 ** 9))

                return Hypothesis(

                    id=self._new_id("cx"),

                    category=h1.category,

                    text=t["text"],

                    generation=max(h1.generation, h2.generation) + 1,

                    parent=f"{h1.id}+{h2.id}",

                    lineage=list(set(h1.lineage + h2.lineage)),

                )

            except Exception as e:

                print(f"[EvolutionEngine] macro crossover error: {e}")

        prompt = (

            "Ты — Romul. Объедини две гипотезы в одну новую. "

            + "Категория: " + h1.category + ". "

            + "Гипотеза A: " + h1.text + " "

            + "Гипотеза B: " + h2.text + " "

            + "Сформулируй единую гипотезу, вобравшую сильные стороны A и B. "

            + "Ответ — только новая гипотеза."

        )

        text = self._llm(prompt, temperature=0.7) or (h1.text + " " + h2.text)

        return Hypothesis(

            id=self._new_id("cx"),

            category=h1.category,

            text=text,

            generation=max(h1.generation, h2.generation) + 1,

            parent=f"{h1.id}+{h2.id}",

            lineage=list(set(h1.lineage + h2.lineage)),

        )



    def _run_pytest(self, code: str, test_code: str, timeout: int = 60) -> tuple[bool, str]:

        # V5: Docker-sandbox для изоляции

        try:

            from scripts.sandbox_docker import run_in_docker

            result = run_in_docker(code, test_code, timeout=timeout)

            ok = result.get("ok", False)

            out = (result.get("stdout", "") or "") + "\n" + (result.get("stderr", "") or "")

            return ok, out

        except Exception as e:

            # Fallback на локальный pytest, если Docker недоступен

            print(f"[EvolutionEngine] Docker-sandbox error: {e}, fallback на локальный pytest")

            try:

                with tempfile.TemporaryDirectory() as d:

                    path = os.path.join(d, "test_code.py")

                    with open(path, "w", encoding="utf-8") as f:

                        f.write(code + "\n\n" + test_code)

                    r = subprocess.run(

                        [sys.executable, "-m", "pytest", path, "--tb=short", "-q", "--cache-clear"],

                        capture_output=True, text=True, timeout=timeout,

                        encoding="utf-8", errors="replace",

                    )

                    out = (r.stdout or "") + "\n" + (r.stderr or "")

                    return r.returncode == 0, out

            except subprocess.TimeoutExpired:

                return False, f"pytest timeout ({timeout}s)"

            except Exception as e2:

                return False, f"pytest error: {e2}\n{traceback.format_exc()[:500]}"



    def _extract_code(self, h: Hypothesis) -> str:

        """В режиме эволюции всегда вызываем Qwen, минуя шаблоны CodeGenerator."""

        text = h.text

        if "def " in text or "class " in text:

            return text

        # FIX: всегда вызываем Qwen, не используем шаблоны CodeGenerator

        _fr2 = getattr(h, "fossil_reason", "") or ""
        _t = 0.7 if _fr2 else 0.3
        code = self._llm(

            f"Преврати гипотезу в Python-код с функциями/классами:\n{text}\n"

            f"Ответ — только код.", temperature=_t,

        ) or text

        # FIX: strip markdown code blocks

        code = code.replace("```python", "").replace("```", "").strip()

        return code



    def fitness_coding(self, h: Hypothesis) -> tuple[float, str]:

        if not self.tg:

            return 0.0, "TestGenerator недоступен"

        try:

            code = self._extract_code(h)
            h.code = code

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

        """V5: макро-оракул. Числовая задача с известным ответом.

        Нет числового задания -> 0.0 (fail-closed).

        WorldModelML (r2<0) и MetaCritic больше НЕ арбитры истины.

        """

        try:

            from scripts.macro_oracle import MacroOracle

        except Exception as e:

            return 0.0, f"macro_oracle недоступен: {e}"

        mo = MacroOracle()

        # Обработка задач-формул
        if mo.MARKER in h.text:
            try:
                _payload_str = h.text.split(mo.MARKER)[1].strip()
                import json as _j
                _payload = _j.loads(_payload_str.splitlines()[0])
                if _payload.get('type') == 'formula':
                    from scripts.macro_oracle import SPECS
                    _kind = _payload.get('kind')
                    _spec = SPECS.get(_kind, {})
                    _question = _spec.get('question', '')
                    _prompt = (
                        "Ты — экономист-программист. " + _question + " "
                        + "Ответ — ТОЛЬКО код функции на Python, без markdown."
                    )
                    _code = self._llm(_prompt, temperature=0.3)
                    if not _code or 'def ' not in _code:
                        return 0.0, 'FORMULA: нет валидного кода'
                    h.code = _code
                    h.answer = _code
                    from scripts.sandbox_docker import run_in_docker
                    _test_code = _spec.get('test_code', '')
                    _r = run_in_docker(_code, _test_code, timeout=60)
                    if _r['ok']:
                        return 1.0, f'FORMULA: код прошёл тесты'
                    else:
                        _err = (_r.get('stderr') or _r.get('stdout') or '')[:200]
                        return 0.0, f'FORMULA: тесты упали: {_err}'
            except Exception as e:
                return 0.0, f'FORMULA parse error: {e}'
        

        # === MARKET BRANCH ===
        if h.category == "market":
            try:
                from scripts.market_oracle import MarketOracle
                _mo = MarketOracle()
                _task = _mo.parse_task(h.text)
                if _task is None:
                    return 0.0, "MARKET: no oracle payload"
                _kind = _task.get("kind")
                _spec = _mo.SPECS.get(_kind)
                if not _spec:
                    return 0.0, "MARKET: unknown kind=%s" % _kind
                _prompt = (_spec["question"] + "\n"
                           + "Return ONLY the Python function source. No markdown, no explanation.\n")
                _code = self._llm(_prompt, temperature=0.2)
                if not _code:
                    return 0.0, "MARKET: empty LLM response"
                _code = _code.strip()
                if _code.startswith("```"):
                    _code = _code.split("\n", 1)[1] if "\n" in _code else ""
                    if "```" in _code:
                        _code = _code.rsplit("```", 1)[0]
                if "def " not in _code:
                    return 0.0, "MARKET: no function in response"
                h.code = _code
                h.answer = _code
                _test = _mo.make_test_code(_kind, _task)
                from scripts.sandbox_docker import run_in_docker
                _r = run_in_docker(_code, _test, timeout=60)
                if _r.get("ok"):
                    return 1.0, "MARKET: tests passed kind=%s" % _kind
                _err = (_r.get("stderr") or _r.get("stdout") or "")[:300]
                return 0.0, "MARKET: tests failed: %s" % _err
            except Exception as _e:
                return 0.0, "MARKET error: %s: %s" % (type(_e).__name__, _e)

        if h.category == "finance":
            try:
                task = mo.parse_task(h.text)
                if task is None:
                    return 0.0, "MARKET: ??? payload ###ORACLE###"
                kind = task.get("kind")
                if kind not in mo.SPECS:
                    return 0.0, f"MARKET: ??????????? kind={kind}"
                # ?????????? ??? ????? LLM
                prompt = ("?? ? ?????????? ???????????. " + task.get("question", "") + " "
                          + "????? ? ?????? ??? ??????? ?? Python, ??? markdown.")
                code = self._llm(prompt, temperature=0.3)
                if not code or "def " not in code:
                    return 0.0, "MARKET: ??? ????????? ????"
                h.code = code
                h.answer = code
                # ??????????? ????? Docker pytest
                test_code = mo.make_test_code(kind, task)
                from scripts.sandbox_docker import run_in_docker
                r = run_in_docker(code, test_code, timeout=60)
                if r["ok"]:
                    return 1.0, f"MARKET: ??? ?????? ????? ??? {kind}"
                else:
                    err = (r.get("stderr") or r.get("stdout") or "")[:300]
                    return 0.0, f"MARKET: ????? ?????: {err}"
            except Exception as e:
                return 0.0, f"MARKET error: {e}"

    def select(

        self,

        population: list[Hypothesis],

        fitness_fn: Callable[[Hypothesis], tuple[float, str]],

        top_n: int = 5,

    ) -> list[Hypothesis]:

        scored = []

        for h in population:

            ck = (h.id, h.text)
            _c = getattr(self, "_fit_cache", None)
            if _c is None:
                _c = {}
                self._fit_cache = _c
            if ck in _c:
                f, fb = _c[ck]
            else:
                f, fb = fitness_fn(h)
                _c[ck] = (f, fb)

            h.fitness = f

            h.fossil_reason = fb or ""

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



    def _persist_verified_to_replay(self, h: Hypothesis):
        """V5: единая схема трейса task/answer/code/verified/fitness."""
        if not self.replay:
            return
        import time as _t
        mo = None
        try:
            from scripts.macro_oracle import MacroOracle
            mo = MacroOracle()
        except Exception:
            mo = None
        task_text = h.text
        kind = None
        expected = None
        if mo is not None:
            payload = mo.parse_task(h.text)
            if payload:
                task_text = h.text.split(mo.MARKER)[0].strip()
                kind = payload.get("kind")
                expected = payload.get("answer")
        item = {
            "task": task_text[:4000],
            "answer": str(getattr(h, "answer", "") or "")[:2000],
            "code": str(getattr(h, "code", "") or "")[:4000],
            "category": h.category,
            "verified": True,
            "fitness": h.fitness,
            "kind": kind,
            "expected": expected,
            "lineage": list(h.lineage),
            "generation": h.generation,
            "source": "evolution",
            "timestamp": _t.time(),
        }
        try:
            if not item["answer"] and item["code"]:
                item["answer"] = item["code"]
            self.replay.add(item)
        except Exception as e:
            print(f"[EvolutionEngine] replay.add error: {e}")

    def _seed_population(self, category: str, size: int) -> list[Hypothesis]:
        if category == "market":
            try:
                from scripts.market_oracle import MarketOracle
                mo = MarketOracle()
                kinds = list(mo.SPECS.keys())
                import json as _json
                from pathlib import Path as _Path
                _rot = _Path(__file__).resolve().parent.parent / "data" / "market_kind_rotation.json"
                _off, _seq = 0, 0
                try:
                    if _rot.exists():
                        _st = _json.loads(_rot.read_text(encoding="utf-8"))
                        _off = int(_st.get("offset", 0))
                        _seq = int(_st.get("seq", 0))
                except Exception:
                    _off, _seq = 0, 0
                _n = len(kinds)
                out, _used = [], []
                for i in range(size):
                    kind = kinds[(_off + i) % _n]
                    task = mo.generate_task(kind, seed=1000003 + _seq + i)
                    h = Hypothesis("market_%d" % i, "market", task["text"])
                    h.kind = kind
                    out.append(h)
                    _used.append(kind)
                try:
                    _rot.parent.mkdir(parents=True, exist_ok=True)
                    _rot.write_text(_json.dumps(
                        {"offset": (_off + size) % _n, "seq": _seq + size,
                         "last_kinds": _used}, ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass
                print("[EvolutionEngine] market seed kinds: %s (seq=%d)" % (", ".join(_used), _seq))
                return out
            except Exception as e:
                print(f"[EvolutionEngine] market seed error: {e}")
                return []
        elif category == "finance":
            try:
                from scripts.macro_oracle import MacroOracle
                mo = MacroOracle()
                _all = mo.kinds()
                _bad = ('quantity_velocity', 'gdp_deflator',
                        'gdp_expenditure', 'sectoral_nx')
                kinds = [k for k in _all
                         if k.startswith('formula_') or k not in _bad]
                random.shuffle(kinds)
                pop = []
                for i in range(size):
                    kind = kinds[i % len(kinds)]
                    t = mo.generate_task(kind=kind,
                                         seed=random.randint(1, 10 ** 9))
                    pop.append(Hypothesis(self._new_id("macro"), category,
                                          t["text"], generation=0, lineage=[]))
                return pop
            except Exception as e:
                print(f"[EvolutionEngine] MacroOracle seed error: {e}")
                return []
        try:
            from scripts.strong_test_generator import TASKS
            keys = list(TASKS.keys())
            random.shuffle(keys)
            pop = []
            for i in range(size):
                k = keys[i % len(keys)]
                pop.append(Hypothesis(self._new_id("task"), category,
                                      TASKS[k], generation=0, lineage=[]))
            return pop
        except Exception as e:
            print(f"[EvolutionEngine] TASKS seed error: {e}")
            return []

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

            h.fossil_reason = fb or ""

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

