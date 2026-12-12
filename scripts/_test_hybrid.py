import sys, time
sys.path.insert(0, '.')
from scripts.rag import RAG

r = RAG()

print("=== cosine-only ===")
r.use_hybrid = False
t = time.time()
res = r.answer("Что такое RSI?", top_k=3)
print(f"time={time.time()-t:.1f}s conf={res['confidence']}")
print(f"sources: {[c['source'] for c in res['citations'][:3]]}")

print("\n=== hybrid (первый раз, BM25 build) ===")
r.use_hybrid = True
t = time.time()
res = r.answer("Что такое RSI?", top_k=3)
print(f"time={time.time()-t:.1f}s conf={res['confidence']}")
print(f"sources: {[c['source'] for c in res['citations'][:3]]}")

print("\n=== hybrid repeat (кэш) ===")
t = time.time()
res = r.answer("Что такое RSI?", top_k=3)
print(f"time={time.time()-t:.1f}s conf={res['confidence']}")
