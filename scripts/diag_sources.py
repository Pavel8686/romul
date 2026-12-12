"""V4.14c: диагностика — какие source в general/coding (поиск Romer/Econometric)."""
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from vector_store import VectorStore

ROOT = Path(".").resolve()
vs = VectorStore(ROOT)

for coll in ["knowledge_general", "knowledge_coding"]:
    print(f"\n=== {coll} ===")
    try:
        col = vs.get_collection(coll)
        total = col.count()
        print(f"  total: {total}")
        # Берём 5 записей с метаданными
        data = col.get(limit=5, include=["metadatas"])
        for i, md in enumerate(data.get("metadatas", []), 1):
            print(f"  [{i}] metadata: {md}")
    except Exception as e:
        print(f"  FAIL: {e}")

# Поиск по ключевым словам в метаданных (Romer, Econometric)
print("\n=== Поиск 'Romer' в general ===")
try:
    col = vs.get_collection("knowledge_general")
    data = col.get(where={"source": {"$contains": "Romer"}}, include=["metadatas"])
    print(f"  найдено: {len(data.get('ids', []))}")
except Exception as e:
    print(f"  FAIL $contains: {e}")

print("\n=== Поиск 'Econometric' в coding ===")
try:
    col = vs.get_collection("knowledge_coding")
    data = col.get(where={"source": {"$contains": "Econometric"}}, include=["metadatas"])
    print(f"  найдено: {len(data.get('ids', []))}")
except Exception as e:
    print(f"  FAIL $contains: {e}")