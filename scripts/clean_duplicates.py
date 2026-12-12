"""V4.10b: удаление дублей chunks из ChromaDB (по content).
Идемпотентно. Бэкап: data/vector_db.bak.v410b (тяжёлый, опционально).
"""
import sys
from collections import defaultdict
sys.path.insert(0, "scripts")
from vector_store import VectorStore

vs = VectorStore(".")
colls = ["knowledge_coding", "knowledge_finance", "knowledge_general", "knowledge_medicine"]

total_deleted = 0
for coll in colls:
    try:
        col = vs.get_collection(coll)
        data = col.get(include=["documents", "metadatas"])
        ids = data.get("ids", [])
        docs = data.get("documents", [])
        if not ids:
            print(f"[{coll}] пусто")
            continue

        # группировка по content (первые 300 символов для скорости)
        by_content = defaultdict(list)
        for i, doc in enumerate(docs):
            key = (doc or "")[:300].strip()
            if key:
                by_content[key].append(i)

        to_delete = []
        for key, idx_list in by_content.items():
            if len(idx_list) > 1:
                # оставить первый, удалить остальные
                for i in idx_list[1:]:
                    to_delete.append(ids[i])

        if not to_delete:
            print(f"[{coll}] {len(ids)} chunks, дублей нет")
            continue

        # удалить пачками по 5000
        BATCH = 5000
        for start in range(0, len(to_delete), BATCH):
            end = min(start + BATCH, len(to_delete))
            col.delete(ids=to_delete[start:end])

        total_deleted += len(to_delete)
        print(f"[{coll}] {len(ids)} chunks, удалено {len(to_delete)} дублей")

    except Exception as e:
        print(f"[{coll}] ERROR: {type(e).__name__}: {e}")

print(f"\nИтого удалено: {total_deleted} дублей")
print("Проверка: python .\\scripts\\chat.py → /knowledge stats")