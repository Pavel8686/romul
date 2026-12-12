"""V4.3.1: проверка _search / _tokenize для 'одиночка', 'singleton', 'стек', 'stack'."""
import sys
sys.path.insert(0, "scripts")
from rag import RAG

r = RAG(".")
print("=== _tokenize ===")
for q in ["одиночка", "singleton", "стек", "stack", "паттерн Singleton"]:
    print(f"  {q!r} -> {r._tokenize(q)}")

print("\n=== _search (top_k=5) ===")
for q in ["одиночка", "singleton", "стек", "stack"]:
    try:
        res = r._search(q, ["knowledge_coding"], top_k=5)
        print(f"\n  {q!r}: {len(res)} chunks")
        for i, doc in enumerate(res[:3], 1):
            text = doc.get("document", "")[:100].replace("\n", " ")
            dist = doc.get("distance", "?")
            print(f"    {i}. dist={dist} {text}")
    except Exception as e:
        print(f"\n  {q!r}: ERROR {type(e).__name__}: {e}")