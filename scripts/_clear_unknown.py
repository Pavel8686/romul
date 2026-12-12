import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from vector_store import VectorStore

v = VectorStore()
data = v.get_all("unknown_memory")
ids = data["ids"]
# Удалить все
v.delete(ids, collection="unknown_memory")
print(f"deleted {len(ids)} records")
