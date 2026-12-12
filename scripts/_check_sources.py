import sys
sys.path.insert(0, '.')
from scripts.vector_store import VectorStore
v = VectorStore()
res = v.search("RSI", n_results=10, collection="knowledge_finance")
from collections import Counter
sources = Counter((r.get("metadata") or {}).get("source", "?") for r in res)
print("sources in finance (top-10):", sources.most_common(10))
print()
# есть ли published/created
metas = [(r.get("metadata") or {}) for r in res[:3]]
for i, m in enumerate(metas, 1):
    print(f"  [{i}] keys={list(m.keys())}, source={m.get('source')}, published={m.get('published')}, created={m.get('created')}")
