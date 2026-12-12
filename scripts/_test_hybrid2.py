import sys, time
sys.path.insert(0, '.')
from scripts.rag import RAG

r = RAG()

queries = ["ключевая ставка ЦБ РФ", "Что такое MACD?", "инфляция в России"]

for q in queries:
    print(f"\n{'='*60}\nЗапрос: {q!r}\n{'='*60}")
    # cosine
    r.use_hybrid = False
    t = time.time()
    res_c = r.answer(q, top_k=3)
    print(f"[cosine]  {time.time()-t:.2f}s conf={res_c['confidence']}")
    for c in res_c['citations'][:3]:
        print(f"   dist={c['distance']:.3f} {c['source']}: {c['text'][:60]}...")
    # hybrid
    r.use_hybrid = True
    t = time.time()
    res_h = r.answer(q, top_k=3)
    print(f"[hybrid]  {time.time()-t:.2f}s conf={res_h['confidence']}")
    for c in res_h['citations'][:3]:
        print(f"   dist={c['distance']:.3f} {c['source']}: {c['text'][:60]}...")
    # сравнение top-1
    same = (res_c['citations'][0]['source'] == res_h['citations'][0]['source']
            and res_c['citations'][0]['chunk_index'] == res_h['citations'][0]['chunk_index'])
    print(f"  -> top-1 same: {same}")
