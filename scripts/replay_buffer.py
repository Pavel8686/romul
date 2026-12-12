"""Replay Buffer — хранение старых примеров для смешивания при обучении.



При обучении на новых данных добавляет 20% старых примеров.

Это защита от forgetting без доступа к весам.

"""

import json

import random

from pathlib import Path





class ReplayBuffer:

    def __init__(self, path=None, max_size=50000):

        self.path = Path(path) if path else (
            Path(__file__).resolve().parent.parent
            / "data" / "replay_buffer.jsonl")

        self.path.parent.mkdir(parents=True, exist_ok=True)

        self.max_size = max_size

        self.items = self._load()



    def _load(self):

        if not self.path.exists():

            return []

        items = []

        with self.path.open("r", encoding="utf-8") as f:

            for line in f:

                line = line.strip()

                if line:

                    try:

                        items.append(json.loads(line))

                    except json.JSONDecodeError:

                        continue

        return items[-self.max_size:]



    def add(self, item):

        """item: {task, code, category, timestamp}"""

        self.items.append(item)

        if len(self.items) > self.max_size:

            self.items = self.items[-self.max_size:]

        self._save()



    def _save(self):

        with self.path.open("w", encoding="utf-8") as f:

            for item in self.items:

                f.write(json.dumps(item, ensure_ascii=False) + "\n")



    def sample(self, n=100, category=None):

        """Случайная выборка старых примеров."""

        pool = self.items

        if category:

            pool = [x for x in pool if x.get("category") == category]

        if not pool:

            return []

        return random.sample(pool, min(n, len(pool)))



    def sample_smart(self, query, n=3, category=None, min_sim=0.05, max_per_template=1):
        """Similarity + template dedup. Returns [] when nothing relevant."""
        import re, math
        from collections import Counter
        pool = self.items
        if category:
            pool = [x for x in pool if x.get("category") == category]
        if not pool or n <= 0:
            return []

        def toks(s):
            return re.findall(r"[^\W\d_]\w{2,}", (s or "").lower())

        def tmpl(s):
            return re.sub(r"[\d.,]+", "#", (s or "").lower())

        qc = Counter(toks(query))
        if not qc:
            return []
        docs = [set(toks(str(x.get("task", "")))) for x in pool]
        df = Counter()
        for d in docs:
            for w in d:
                df[w] += 1
        N = len(pool)
        idf = {w: math.log((N + 1) / (c + 1)) + 1.0 for w, c in df.items()}
        qv = {w: c * idf.get(w, 1.0) for w, c in qc.items()}
        qn = math.sqrt(sum(v * v for v in qv.values())) or 1.0
        scored = []
        for x, d in zip(pool, docs):
            if not d:
                continue
            num = sum(qv[w] * idf[w] for w in d if w in qv)
            if num <= 0:
                continue
            dn = math.sqrt(sum(idf[w] ** 2 for w in d)) or 1.0
            sim = num / (qn * dn)
            if sim >= min_sim:
                scored.append((sim, x))
        scored.sort(key=lambda p: -p[0])
        out, seen = [], Counter()
        for sim, x in scored:
            t = tmpl(str(x.get("task", "")))
            if seen[t] >= max_per_template:
                continue
            seen[t] += 1
            out.append(x)
            if len(out) >= n:
                break
        return out

    def stats(self):

        cats = {}

        for x in self.items:

            c = x.get("category", "?")

            cats[c] = cats.get(c, 0) + 1

        return {"total": len(self.items), "by_category": cats}





if __name__ == "__main__":

    rb = ReplayBuffer()

    print("Initial stats:", rb.stats())

    rb.add({

        "task": "test",

        "code": "def f(): pass",

        "category": "coding",

        "timestamp": 0,

    })

    print("After add:", rb.stats())

    print("Sample:", rb.sample(n=1))
