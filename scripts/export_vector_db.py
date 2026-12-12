"""Экспорт ChromaDB в JSONL — для переиндексации другой моделью."""
import chromadb
import json
import time
from pathlib import Path

SRC = Path("G:/Romul/data/vector_db")
OUT = Path("G:/Romul/data/vector_db_export.jsonl")
OUT.parent.mkdir(parents=True, exist_ok=True)

print("Opening ChromaDB...")
src = chromadb.PersistentClient(path=str(SRC))

total_all = 0
with OUT.open("w", encoding="utf-8") as f:
    for col in src.list_collections():
        count = col.count()
        print(f"\n=== {col.name}: {count} ===")
        if count == 0:
            continue
        t0 = time.time()
        offset = 0
        while offset < count:
            batch = col.get(
                limit=1000, offset=offset,
                include=["documents", "metadatas"],
            )
            ids = batch["ids"]
            docs = batch["documents"]
            metas = batch["metadatas"]
            for i, doc_id in enumerate(ids):
                rec = {
                    "collection": col.name,
                    "id": doc_id,
                    "document": docs[i],
                    "metadata": metas[i],
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            offset += 1000
            total_all += len(ids)
            if offset % 10000 == 0:
                elapsed = time.time() - t0
                rate = offset / max(1, elapsed)
                print(f"  {offset}/{count} ({rate:.0f}/s)")
        print(f"  DONE {col.name}: {count} in {time.time()-t0:.1f}s")

print(f"\n[OK] Total: {total_all} chunks -> {OUT}")
print(f"[OK] Size: {OUT.stat().st_size / 1024 / 1024:.1f} MB")