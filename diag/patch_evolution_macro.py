"""3b: макро-оракул в evolution_engine (fitness_finance, seed, mutate, crossover)."""
from pathlib import Path
import re
import sys
import inspect

src = Path(r"G:\Romul\scripts\evolution_engine.py")
text = src.read_bytes().decode("utf-8-sig")
lines = text.splitlines()


def replace_method(lines, name, new_src):
    pat = re.compile(r"^(\s*)def " + re.escape(name) + r"\s*\(")
    start = None
    indent = ""
    for i, ln in enumerate(lines):
        m = pat.match(ln)
        if m:
            start = i
            indent = m.group(1)
            break
    if start is None:
        return False, "not found"
    end = len(lines)
    base = len(indent)
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if not ln.strip():
            continue
        cur = len(ln) - len(ln.lstrip())
        if cur <= base and ln.lstrip().startswith(("def ", "class ", "@")):
            end = j
            break
        if cur < base:
            end = j
            break
    out = []
    for ln in new_src.split("\n"):
        if not ln.strip():
            out.append("")
        else:
            body = ln[4:] if ln.startswith("    ") else ln.lstrip()
            out.append(indent + body)
    lines[start:end] = out
    return True, "lines %d..%d" % (start + 1, end)


NEW_FIT = '''    def fitness_finance(self, h: Hypothesis) -> tuple[float, str]:
        """V5: макро-оракул. Числовая задача с известным ответом.
        Нет числового задания -> 0.0 (fail-closed).
        WorldModelML (r2<0) и MetaCritic больше НЕ арбитры истины.
        """
        try:
            from scripts.macro_oracle import MacroOracle
        except Exception as e:
            return 0.0, f"macro_oracle недоступен: {e}"
        mo = MacroOracle()
        task = mo.parse_task(h.text)
        if task is None:
            return 0.0, "нет числового макро-задания (fail-closed)"
        question = h.text.split(mo.MARKER)[0].strip()
        prompt = (
            "Ты — макроэкономист. Реши задачу и верни ТОЛЬКО число. "
            + question + " "
            + "Формат ответа строго: ОТВЕТ: <число>. "
            + "Без пояснений, без единиц измерения, без пробелов внутри числа."
        )
        raw = self._llm(prompt, temperature=0.0)
        v = mo.verify(task, raw)
        score = 1.0 if v.get("pass") else 0.0
        reason = (
            f"[macro:{task.get('kind', '?')}] {v.get('reason', '')} "
            f"expected={v.get('expected')} got={v.get('got')}"
        )
        return score, reason
'''

NEW_SEED = '''    def _seed_population(self, category: str, size: int) -> list[Hypothesis]:
        nl = chr(10)
        if category == "finance":
            try:
                from scripts.macro_oracle import MacroOracle
                mo = MacroOracle()
                kinds = mo.kinds()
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
        population: list[Hypothesis] = []
        queries = {
            "coding": ["функция сложения", "проверка чётности", "сортировка",
                       "CSV", "email", "бинарный поиск", "палиндром",
                       "факториал", "список простых чисел", "стек",
                       "анаграмма", "количество слов"],
            "general": ["знания", "обучение"],
        }.get(category, [category])
        _qs = random.sample(queries, min(size, len(queries)))
        _coll_map = {"coding": "knowledge_coding",
                     "finance": "knowledge_finance",
                     "general": "knowledge_general",
                     "medicine": "knowledge_medicine"}
        _collection = _coll_map.get(category, "knowledge_general")
        for q in _qs:
            hits = []
            if self.vs:
                try:
                    hits = self.vs.search(q, n_results=2,
                                          collection=_collection) or []
                except Exception:
                    hits = []
            lineage = [str(x.get("id", "")) for x in hits]
            ctx = nl.join(
                str(x.get("document") or x.get("text") or "")[:300]
                for x in hits
            )
            prompt = (
                "Сформулируй ОДНУ конкретную задачу по программированию на Python "
                "(1 предложение, коротко). Примеры: 'напиши функцию сложения двух чисел', "
                "'напиши функцию проверки чётности числа', 'напиши функцию бинарного поиска', "
                "'напиши функцию сортировки пузырьком', 'напиши функцию проверки палиндрома'. "
                + "Тема: " + q + ". Контекст (для вдохновения): " + ctx + " "
                + "Ответ — ТОЛЬКО формулировка задачи, без пояснений и без слова 'Гипотеза:'."
            )
            text = self._llm(prompt, 0.7) or f"Гипотеза по {q}"
            text = text.replace("Гипотеза:", "").strip()
            population.append(
                Hypothesis(self._new_id("seed"), category, text,
                           generation=0, lineage=lineage)
            )
        return population
'''

NEW_MUT = '''    def mutate(self, hypothesis: Hypothesis, feedback: str) -> Hypothesis:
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
'''

NEW_CX = '''    def crossover(self, h1: Hypothesis, h2: Hypothesis) -> Hypothesis:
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
'''

for name, body in [("fitness_finance", NEW_FIT),
                   ("_seed_population", NEW_SEED),
                   ("mutate", NEW_MUT),
                   ("crossover", NEW_CX)]:
    ok, info = replace_method(lines, name, body)
    print("%-18s %s  (%s)" % (name, "OK" if ok else "SKIP", info))
    if not ok:
        raise SystemExit(2)

text = "\n".join(lines) + "\n"
try:
    compile(text, str(src), "exec")
    print("compile: OK")
except SyntaxError as e:
    print("SYNTAX ERROR line %s: %s" % (e.lineno, e.msg))
    raise SystemExit(2)

src.write_text(text, encoding="utf-8")
print("written: %s (%d bytes)" % (src, src.stat().st_size))
print("BOM now:", src.read_bytes().startswith(b"\xef\xbb\xbf"))

sys.path.insert(0, r"G:\Romul")
from scripts.evolution_engine import EvolutionEngine as E
for name in ["fitness_finance", "_seed_population", "mutate", "crossover"]:
    s = inspect.getsource(getattr(E, name))
    print("%-18s MacroOracle=%s" % (name, "MacroOracle" in s))
s = inspect.getsource(E.fitness_finance)
print("no WorldModelML in fitness:", "WorldModelML" not in s)
print("anti-leak split present:", "split(mo.MARKER)" in s)
print("PATCH 3b DONE")
