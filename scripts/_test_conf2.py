import sys
sys.path.insert(0, '.')
from scripts.rag import RAG
r = RAG()

for q in ["Что такое RSI?", "инфляция в России", "ключевая ставка ЦБ РФ", "несуществующий термин xyz123"]:
    print(f"\n{'='*60}\n{q}\n{'='*60}")
    res = r.answer(q, top_k=5)
    print(f"confidence: {res.get('confidence')}")
    print(f"base_confidence: {res.get('base_confidence')}")
    print(f"answer: {res['answer'][:120]}...")
    print(f"citations: {len(res['citations'])}")
    if res.get('reason'):
        print(f"reason: {res['reason']}")
