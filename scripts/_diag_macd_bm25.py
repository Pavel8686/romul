"""scripts/_diag_macd_bm25.py — BM25-поиск MACD в knowledge_finance."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from rag import RAG

r = RAG(ROOT)
bm25, ids, docs = r._get_bm25("knowledge_finance")

for q in ["MACD", "RSI", "Bollinger", "ATR"]:
    print(f"\n=== {q} ===")
    tokenized = r._tokenize(q)
    print(f"  tokenized: {tokenized}")
    scores = bm25.get_scores(tokenized)
    top = sorted(range(len(scores)), key=lambda i: -scores[i])[:5]
    for i in top:
        print(f"  {ids[i]:40s} score={round(scores[i], 3):6} doc={docs[i][:50]!r}")