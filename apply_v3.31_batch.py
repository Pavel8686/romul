from pathlib import Path
P = Path("scripts/vector_store.py")
src = P.read_text(encoding="utf-8")

OLD = '''        # Embeddings
        embeddings = self.embed(documents)

        col = self.get_collection(collection)
        col.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )
        return ids
'''

NEW = '''        # v3.31.6: режем на порции, чтобы не превысить max batch size эмбеддера (5461)
        BATCH = 5000
        col = self.get_collection(collection)
        for start in range(0, n, BATCH):
            end = min(start + BATCH, n)
            chunk_docs = documents[start:end]
            chunk_meta = metadatas[start:end]
            chunk_ids = ids[start:end]
            chunk_emb = self.embed(chunk_docs)
            col.add(
                documents=chunk_docs,
                embeddings=chunk_emb,
                metadatas=chunk_meta,
                ids=chunk_ids,
            )
        return ids
'''

if OLD not in src:
    print("NOT FOUND original add_documents block")
    raise SystemExit(1)
src = src.replace(OLD, NEW, 1)
P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
