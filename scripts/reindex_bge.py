"""Переиндексация ChromaDB с bge-m3 (1024 dim).

Читает старую ChromaDB (384 dim), пересчитывает эмбеддинги,
пишет в новую папку (1024 dim).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import time
import chromadb
from sentence_transformers import SentenceTransformer

SRC_PATH = Path("G:/Romul/data/vector_db")
DST_PATH = Path("G:/Romul/data/vector_db_bge")
BATCH = 500

print("Loading bge-m3...")
model = SentenceTransformer("BAAI/bge-m3")
print("Dim:", model.get_sentence_embedding_dimension())

src = chromadb.PersistentClient(path=str(SRC_PATH))
dst = chromadb.PersistentClient(path=str(DST_PATH))

collections = src.list_collections()
print(f"Collections: {[c.name for c in collections]}")

for col_src in collections:
    name = col_src.name
    count = col_src.count()
    if count == 0:
        print(f"SKIP {name}: empty")
        continue
    print(f"\n=== {name}: {count} chunks ===")
    try:
        dst.delete_collection(name)
    except Exception:
        pass
    col_dst = dst.create_collection(name, metadata={"hnsw:space": "cosine"})

    t0 = time.time()
    processed = 0
    offset = 0
    while offset < count:
        batch = col_src.get(
            limit=BATCH, offset=offset,
            include=["documents", "metadatas"],
        )
        ids = batch["ids"]
        docs = batch["documents"]
        metas = batch["metadatas"]
        if not ids:
            break
        embs = model.encode(docs, normalize_embeddings=True, batch_size=32)
        col_dst.add(ids=ids, documents=docs, metadatas=metas, embeddings=embs.tolist())
        processed += len(ids)
        offset += BATCH
        elapsed = time.time() - t0
        rate = processed / max(1, elapsed)
        eta = (count - processed) / max(1, rate)
        print(f"  {processed}/{count} ({rate:.1f}/s, ETA {eta/60:.1f} min)")
    print(f"DONE {name}: {processed} chunks in {time.time()-t0:.1f}s")