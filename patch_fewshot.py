import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
BK = ROOT / "_backup_patch" / datetime.now().strftime("%Y%m%d_%H%M%S")
BK.mkdir(parents=True, exist_ok=True)

RB  = ROOT / "scripts" / "replay_buffer.py"
GV  = ROOT / "scripts" / "generator_verifier.py"
BUF = ROOT / "data" / "replay_buffer.jsonl"

for p in (RB, GV, BUF):
    if p.exists():
        shutil.copy2(p, BK / p.name)
print("BACKUP ->", BK)

METHOD = r'''    def sample_similar(self, query, n=3, category=None):
        """Select examples by lexical similarity to query. Fallback: random."""
        import re, math
        from collections import Counter
        pool = self.items
        if category:
            pool = [x for x in pool if x.get("category") == category]
        if not pool:
            return []
        if not query:
            return random.sample(pool, min(n, len(pool)))

        def toks(s):
            return re.findall(r"[^\W\d_]\w{2,}", (s or "").lower())

        qc = Counter(toks(query))
        if not qc:
            return random.sample(pool, min(n, len(pool)))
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
            scored.append((num / (qn * dn), x))
        if not scored:
            return random.sample(pool, min(n, len(pool)))
        scored.sort(key=lambda p: p[0], reverse=True)
        return [x for _, x in scored[:n]]

'''

CALL_OLD = "            samples = self.replay.sample(n=3, category=category)"
CALL_NEW = ("            _fn = getattr(self.replay, 'sample_similar', None)\n"
            "            samples = _fn(question, n=3, category=category) if _fn "
            "else self.replay.sample(n=3, category=category)")

def patch(path, pairs):
    src = path.read_text(encoding="utf-8-sig")
    for old, new in pairs:
        c = src.count(old)
        if c != 1:
            print("FAIL", path.name, "count=", c, "needle=", old[:70])
            sys.exit(1)
        src = src.replace(old, new)
    path.write_text(src, encoding="utf-8")
    py_compile.compile(str(path), doraise=True)
    print("PATCHED", path.name)

patch(RB, [("    def stats(self):", METHOD + "    def stats(self):")])
patch(GV, [
    ('s.get("code", "")[:300]', 's.get("code", "")[:1200]'),
    ("fs['code'][:200]",        "fs['code'][:1000]"),
    (CALL_OLD, CALL_NEW),
])

sys.path.insert(0, str(ROOT))
from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
print("BUFFER", rb.stats())
if rb.items:
    last = rb.items[-1]
    q = last.get("task", "")
    got = rb.sample_similar(q, n=3, category=last.get("category"))
    print("RETURNED:", len(got))
    print("SELF-MATCH:", bool(got) and got[0].get("task") == q)
print("DONE")
