"""V4.12: vector_store.py — батчи 500 (было 5000) + try/except на каждый батч.

ChromaDB 1.x (Rust) на Windows падает с access violation при col.add с
большим batch (5000). Разбиваем на 500 + try/except — если один батч
крэшнется, остальные допишутся, scan не умирает.
"""
from pathlib import Path
import re

PATH = Path("scripts/vector_store.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# Найти add_documents целиком (до следующего def)
m = re.search(r"(    def add_documents\([^\)]*\):.*?)(?=\n    def |\n    # =|\Z)", src_lf, re.DOTALL)
if not m:
    print("FAIL: не нашёл add_documents")
    raise SystemExit(1)

OLD_BODY = m.group(1)

# Проверки
if "BATCH = 500" in OLD_BODY and "try:" in OLD_BODY and "add_documents batch" in OLD_BODY:
    print("SKIP: add_documents уже с батчами 500 + try/except")
    raise SystemExit(0)

# Проверим, что нашли нужный кусок
if "for start in range(0, n, BATCH):" not in OLD_BODY:
    print("FAIL: add_documents не содержит 'for start in range(0, n, BATCH):'")
    print("=== OLD_BODY (первые 500 символов) ===")
    print(OLD_BODY[:500])
    raise SystemExit(1)

NEW_BODY = '''    def add_documents(self, documents, metadatas=None, ids=None,
                      collection="knowledge_general", batch_size=500):
        """
        Добавляет документы в коллекцию.

        documents: список строк.
        metadatas: список словарей (или один словарь — применится ко всем).
        ids: список id (или None — сгенерируются автоматически).
        batch_size: V4.12 — размер батча для col.add (было 5000, стало 500,
                    чтобы не крэшить Rust-биндинги ChromaDB на Windows).
        """
        if isinstance(documents, str):
            documents = [documents]

        n = len(documents)

        # Автогенерация id
        if ids is None:
            ts = datetime.now().strftime("%Y%m%d%H%M%S%f")
            ids = [f"doc_{ts}_{i}" for i in range(n)]

        # Автогенерация метаданных
        if metadatas is None:
            now = datetime.now().isoformat()
            metadatas = [{"created": now} for _ in range(n)]
        elif isinstance(metadatas, dict):
            metadatas = [metadatas] * n
        elif len(metadatas) < n:
            # Добиваем недостающие
            now = datetime.now().isoformat()
            for i in range(len(metadatas), n):
                metadatas.append({"created": now, "auto": True})
        elif len(metadatas) > n:
            # Обрезаем
            metadatas = metadatas[:n]

        # V4.12: батчи 500 + try/except (было 5000 без try/except)
        col = self.get_collection(collection)
        total_added = 0
        for start in range(0, n, batch_size):
            end = min(start + batch_size, n)
            chunk_docs = documents[start:end]
            chunk_meta = metadatas[start:end]
            chunk_ids = ids[start:end]
            try:
                chunk_emb = self.embed(chunk_docs)
                # Если embed_batch вернул numpy — конвертируем в list
                if hasattr(chunk_emb, "tolist"):
                    chunk_emb = chunk_emb.tolist()
                col.add(
                    documents=chunk_docs,
                    embeddings=chunk_emb,
                    metadatas=chunk_meta,
                    ids=chunk_ids,
                )
                total_added += end - start
            except Exception as e:
                import traceback
                print(f"  ⚠️ add_documents batch {start}:{end} FAIL: {type(e).__name__}: {e}", flush=True)
                print(traceback.format_exc(), flush=True)
        return ids
'''

src_lf = src_lf.replace(OLD_BODY, NEW_BODY, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — add_documents переписан (батчи 500 + try/except)")