"""Допереиндексация bge-m3: пропускает уже готовые chunks.

Читает старую ChromaDB (vector_db), проверяет, что уже есть в новой
(vector_db_bge), и добавляет только недостающие.
"""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import chromadb
from sentence_transformers import SentenceTransformer

SRC_PATH = Path("G:/Romul/data/vector_db")
DST_PATH = Path("G:/Romul/data/vector_db_bge")
BATCH = 500

print("Loading bge-m3...")
model = SentenceTransformer("BAAI/bge-m3")
print("Dim:", model.get_embedding_dimension())

src = chromadb.PersistentClient(path=str(SRC_PATH))
dst = chromadb.PersistentClient(path=str(DST_PATH))

for col_src in src.list_collections():
    name = col_src.name
    total = col_src.count()
    if total == 0:
        print(f"SKIP {name}: empty")
        continue

    # Проверить, сколько уже в DST
    try:
        col_dst = dst.get_collection(name)
        already = col_dst.count()
    except Exception:
        col_dst = dst.create_collection(name, metadata={"hnsw:space": "cosine"})
        already = 0

    if already >= total:
        print(f"SKIP {name}: {already}/{total} — уже готово")
        continue

    print(f"\n=== {name}: {already}/{total} — нужно {total - already} ===")

    # Получить все ID, которые уже есть в DST
    existing_ids = set()
    if already > 0:
        off = 0
        while off < already:
            b = col_dst.get(limit=1000, offset=off, include=[])
            existing_ids.update(b["ids"])
            off += 1000
        print(f"  existing_ids: {len(existing_ids)}")

    t0 = time.time()
    processed = 0
    skipped = 0
    offset = 0
    while offset < total:
        batch = col_src.get(
            limit=BATCH, offset=offset,
            include=["documents", "metadatas"],
        )
        ids = batch["ids"]
        docs = batch["documents"]
        metas = batch["metadatas"]
        if not ids:
            break

        new_ids, new_docs, new_metas = [], [], []
        for i, doc_id in enumerate(ids):
            if doc_id in existing_ids:
                skipped += 1
                continue
            new_ids.append(doc_id)
            new_docs.append(docs[i])
            new_metas.append(metas[i])

        if new_ids:
            embs = model.encode(new_docs, normalize_embeddings=True, batch_size=32)
            col_dst.add(
                ids=new_ids, documents=new_docs,
                metadatas=new_metas, embeddings=embs.tolist()
            )
            processed += len(new_ids)

        offset += BATCH
        elapsed = time.time() - t0
        rate = processed / max(1, elapsed) if processed else 0
        eta = (total - already - processed) / max(1, rate) if rate else 0
        print(f"  offset={offset}/{total} new={processed} skip={skipped} "
              f"({rate:.1f}/s, ETA {eta/3600:.1f}h)")

    print(f"DONE {name}: +{processed}, skip {skipped}, {time.time()-t0:.1f}s")

print("\n[ALL DONE]")