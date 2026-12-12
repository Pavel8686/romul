# _merge_v3282.py — V3.28.2: HealthMonitor 2.0
import ast
from pathlib import Path

HP = Path("scripts/health.py")
src = HP.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"health.py lines: {len(lines)}")

# Guards
assert 120 <= len(lines) <= 160, f"unexpected length: {len(lines)}"
assert "class HealthMonitor" in src, "no class"
assert "def compute(self):" in src, "no compute"
assert "def report(self, save=True):" in src, "no report"

# Найти конец compute (перед def report)
compute_start = None
for i, l in enumerate(lines):
    if l.startswith("    def compute(self):"):
        compute_start = i
        break
assert compute_start is not None, "compute not found"
report_start = None
for i in range(compute_start + 1, len(lines)):
    if lines[i].startswith("    def report(self, save=True):"):
        report_start = i
        break
assert report_start is not None, "report not found"
print(f"compute: {compute_start+1}..{report_start}, report: {report_start+1}..")

# Найти строку weak_links в report (для вставки новых метрик)
weak_links_idx = None
for i in range(report_start, len(lines)):
    if "weak_links" in lines[i] and "print" in lines[i]:
        weak_links_idx = i
        break
assert weak_links_idx is not None, "weak_links line not found"
print(f"weak_links print: {weak_links_idx+1}")

# 4 новых метода (вставить перед report)
new_methods = '''    def check_rag_speed(self):
        """V3.28.2: скорость RAG (cosine / hybrid first / hybrid cached)."""
        import time
        from rag import RAG
        rag = RAG(self.root)
        rag.use_hybrid = False
        t = time.time()
        rag.answer("Что такое RSI?", top_k=3)
        cosine_sec = round(time.time() - t, 2)
        rag.use_hybrid = True
        t = time.time()
        rag.answer("Что такое RSI?", top_k=3)
        hybrid_first_sec = round(time.time() - t, 2)
        t = time.time()
        rag.answer("Что такое RSI?", top_k=3)
        hybrid_cached_sec = round(time.time() - t, 2)
        return {
            "cosine_sec": cosine_sec,
            "hybrid_first_sec": hybrid_first_sec,
            "hybrid_cached_sec": hybrid_cached_sec,
            "bm25_cache_keys": list(rag._bm25_cache.keys()),
        }

    def check_cache_hit_rate(self):
        """V3.28.2: BM25-кэш (коллекции, use_hybrid, alpha)."""
        from rag import RAG
        rag = RAG(self.root)
        return {
            "bm25_cache_keys": list(rag._bm25_cache.keys()),
            "bm25_cache_size": len(rag._bm25_cache),
            "use_hybrid": rag.use_hybrid,
            "hybrid_alpha": rag.hybrid_alpha,
        }

    def check_vstore_size(self):
        """V3.28.2: размер коллекций VectorStore."""
        from vector_store import VectorStore
        vstore = VectorStore(self.root)
        collections = {}
        for name in vstore.list_collections():
            try:
                collections[name] = vstore.count(name)
            except Exception:
                collections[name] = 0
        return {
            "collections": collections,
            "total_chunks": sum(collections.values()),
            "collection_count": len(collections),
        }

    def check_all(self):
        """V3.28.2: полная проверка (core + rag + cache + vstore)."""
        return {
            "base": self.compute(),
            "rag_speed": self.check_rag_speed(),
            "cache": self.check_cache_hit_rate(),
            "vstore": self.check_vstore_size(),
        }

'''

# Новый блок в report после weak_links
report_insert = '''        # V3.28.2: RAG / cache / vstore
        try:
            rs = self.check_rag_speed()
            print(f"  RAG (cosine):          {rs['cosine_sec']} сек")
            print(f"  RAG (hybrid first):    {rs['hybrid_first_sec']} сек")
            print(f"  RAG (hybrid cached):   {rs['hybrid_cached_sec']} сек")
            cs = self.check_cache_hit_rate()
            print(f"  BM25 cache:            {cs['bm25_cache_size']} коллекций {cs['bm25_cache_keys']}")
            vs = self.check_vstore_size()
            print(f"  VectorStore:           {vs['total_chunks']} чанков в {vs['collection_count']} коллекциях")
        except Exception as e:
            print(f"  V3.28.2 metrics: ошибка: {e}")
'''

# Собрать
new = []
new += lines[:report_start]
new += new_methods.split("\n")
new += lines[report_start:weak_links_idx + 1]
new += report_insert.split("\n")
new += lines[weak_links_idx + 1:]

print(f"new lines: {len(new)}")
assert 170 <= len(new) <= 250, f"unexpected new length: {len(new)}"

# Backup
HP.with_suffix(".py.bak_before_v3282").write_text(src, encoding="utf-8")

# Write
new_src = "\n".join(new) + "\n"
HP.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
