"""V4.14d: удалить мусор из knowledge_general (без source, без topic)."""
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from vector_store import VectorStore

ROOT = Path(".").resolve()
vs = VectorStore(ROOT)

col = vs.get_collection("knowledge_general")
total = col.count()
print(f"knowledge_general: {total} chunks")

# Удалить записи без source (v1.x мусор)
data = col.get(include=["metadatas"])
ids_to_delete = []
for i, md in enumerate(data.get("metadatas", [])):
    if not md or "source" not in md:
        ids_to_delete.append(data["ids"][i])

print(f"Записей без source: {len(ids_to_delete)}")
if ids_to_delete:
    # Удалять батчами по 500
    BATCH = 500
    for start in range(0, len(ids_to_delete), BATCH):
        batch = ids_to_delete[start:start + BATCH]
        col.delete(ids=batch)
        print(f"  удалено {len(batch)} (батч {start}:{start+len(batch)})")
    print(f"OK: удалено {len(ids_to_delete)} мусорных записей")

print(f"После: {col.count()} chunks")