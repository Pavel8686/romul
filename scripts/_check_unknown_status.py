import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from vector_store import VectorStore

v = VectorStore()
col = v.get_collection("unknown_memory")
data = col.get()
print(f"total: {len(data['ids'])}")
for i, (id_, doc, m) in enumerate(zip(data["ids"], data["documents"], data["metadatas"])):
    print(f"  [{i}] {id_}: status={m.get('status')!r}, retries={m.get('retries')}, force={m.get('force')}, doc={doc[:60]!r}")
