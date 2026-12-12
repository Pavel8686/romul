"""V4.10b: удаление дублей chunks (batch 500).
Идемпотентно. Бэкап: опционально.
"""
import sys
from collections import defaultdict
sys.path.insert(0, "scripts")
from vector_store import VectorStore

vs = VectorStore(".")
colls = ["knowledge_coding", "knowledge_finance", "knowledge_general", "knowledge_medicine"]

BATCH = 500
total_deleted = 0

for coll in colls:
    try:
        col = vs.get_collection(coll)
        n = col.count()
        if n == 0:
            print(f"[{coll}] пусто")
            continue

        # 1. собрать все documents по батчам
        by_content = defaultdict(list)  # key -> list of ids
        offset = 0
        while True:
            data = col.get(include=["documents"], limit=BATCH, offset=offset)
            ids = data.get("ids", [])
            docs = data.get("documents", [])
            if not ids:
                break
            for i, doc in enumerate(docs):
                key = (doc or "")[:300].strip()
                if key:
                    by_content[key].append(ids[i])
            if len(ids) < BATCH:
                break
            offset += BATCH

        # 2. найти дубли
        to_delete = []
        for key, id_list in by_content.items():
            if len(id_list) > 1:
                to_delete.extend(id_list[1:])

        if not to_delete:
            print(f"[{coll}] {n} chunks, дублей нет")
            continue

        # 3. удалить пачками по 500
        for start in range(0, len(to_delete), BATCH):
            end = min(start + BATCH, len(to_delete))
            col.delete(ids=to_delete[start:end])

        total_deleted += len(to_delete)
        print(f"[{coll}] {n} chunks, удалено {len(to_delete)} дублей")

    except Exception as e:
        print(f"[{coll}] ERROR: {type(e).__name__}: {e}")

print(f"\nИтого удалено: {total_deleted} дублей")
print("Проверка: python .\\scripts\\chat.py → /knowledge stats")