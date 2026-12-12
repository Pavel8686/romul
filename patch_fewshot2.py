import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
BK = ROOT / "_backup_patch" / ("fs_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)

METHOD = r'''    def sample_smart(self, query, n=3, category=None, min_sim=0.05, max_per_template=1):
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

'''

CALL_NEW = (
'            _n = int(__import__("os").environ.get("ROMUL_FS_N", "4"))\n'
'            _fn = getattr(self.replay, "sample_smart", None)\n'
'            samples = _fn(question, n=_n, category=category) if _fn '
'else self.replay.sample(n=_n, category=category)'
)

FIN_NEW = (
'                _k = int(__import__("os").environ.get("ROMUL_FIN_SHOTS", "3"))\n'
'                _seen_t = set(); _pick = []\n'
'                for _x in reversed(_same):\n'
'                    _t = __import__("re").sub(r"[\\d.,]+", "#", str(_x.get("task","")).lower())\n'
'                    if _t in _seen_t: continue\n'
'                    _seen_t.add(_t); _pick.append(_x)\n'
'                    if len(_pick) >= _k: break\n'
'                for _x in _pick:'
)

CHARS = 'int(__import__("os").environ.get("ROMUL_FS_CHARS","900"))'

JOBS = [
 ("replay_buffer.py", [("    def stats(self):", METHOD + "    def stats(self):")]),
 ("generator_verifier.py", [
   ('s.get("code", "")[:300]', 's.get("code", "")[:' + CHARS + ']'),
   ("fs['code'][:200]",        "fs['code'][:" + CHARS + "]"),
   ("            samples = self.replay.sample(n=3, category=category)", CALL_NEW),
 ]),
 ("evolution_engine.py", [
   ("                for _x in _same[-2:]:", FIN_NEW),
 ]),
]

for name, pairs in JOBS:
    p = ROOT / "scripts" / name
    if not p.exists():
        print("MISSING", name); continue
    shutil.copy2(p, BK / name)
    src = p.read_text(encoding="utf-8-sig")
    ok = True
    for old, new in pairs:
        c = src.count(old)
        if c != 1:
            print("SKIP", name, "count=", c, "needle=", old[:60]); ok = False; break
        src = src.replace(old, new)
    if not ok:
        continue
    p.write_text(src, encoding="utf-8")
    try:
        py_compile.compile(str(p), doraise=True)
        print("PATCHED", name)
    except Exception as e:
        shutil.copy2(BK / name, p)
        print("ROLLBACK", name, e)

print("BACKUP ->", BK)
sys.path.insert(0, str(ROOT))
from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
q = "calculate total return with dividends and tax"
print("smart:", len(rb.sample_smart(q, n=4, category="finance")))
print("DONE")
