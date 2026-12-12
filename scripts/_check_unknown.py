import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from vector_store import VectorStore

v = VectorStore()
data = v.get_all("unknown_memory")
print(f"unknown_memory: {len(data['ids'])} записей")
for i, (id_, doc) in enumerate(zip(data["ids"][:10], data["documents"][:10])):
    print(f"  [{i}] {id_}: {doc[:100]}")
