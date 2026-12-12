"""Очистка дубликатов temporal_index и ChromaDB."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent

# 1. Очищаем temporal_index
index_path = root / "containers" / "memory" / "temporal_index.json"
with open(index_path, "r", encoding="utf-8") as f:
    index = json.load(f)

# Оставляем только уникальные по content+published
seen = set()
unique = []
for e in index["entries"]:
    key = (e["content"][:50], e["published"])
    if key not in seen:
        seen.add(key)
        unique.append(e)

index["entries"] = unique
with open(index_path, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=2)

print(f"Очищено: {len(unique)} уникальных записей")

# 2. Очищаем ChromaDB collection
import sys
sys.path.insert(0, str(root / "scripts"))
from vector_store import VectorStore

vs = VectorStore(root)
col = vs.get_collection("knowledge_general")

# Получаем все temporal_ документы
data = col.get(where={"source": {"$in": ["cbr_archive", "cbr_current", "book_ta_v1"]}})
if data["ids"]:
    # Удаляем все
    col.delete(ids=data["ids"])
    print(f"Удалено из ChromaDB: {len(data['ids'])}")