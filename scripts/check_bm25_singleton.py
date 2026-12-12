"""V4.3.1: проверка BM25 для 'одиночка' и 'singleton' в knowledge_coding."""
import sys
sys.path.insert(0, "scripts")
from rag import RAG

r = RAG(".")
for query in ["одиночка", "singleton", "стек", "stack"]:
    try:
        res = r._bm25_search(query, ["knowledge_coding"], top_k=3)
        print(f"\n=== {query!r}: {len(res)} chunks ===")
        for i, doc in enumerate(res[:3], 1):
            text = doc.get("document", "")[:120].replace("\n", " ")
            print(f"  {i}. {text}")
    except Exception as e:
        print(f"\n=== {query!r}: ERROR {type(e).__name__}: {e} ===")