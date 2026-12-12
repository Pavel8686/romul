"""
check_sources.py
Показывает источники всех chunks в VectorStore.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore

vs = VectorStore()

for collection in ["knowledge_general", "knowledge_finance", "knowledge_coding"]:
    n = vs.count(collection)
    print(f"\n=== {collection} ({n} chunks) ===")
    if n == 0:
        continue
    col = vs.get_collection(collection)
    data = col.get(include=["metadatas", "documents"])
    for i, (meta, doc) in enumerate(zip(data["metadatas"], data["documents"])):
        src = meta.get("source", "?")
        idx = meta.get("chunk_index", "?")
        preview = doc[:60].replace("\n", " ")
        print(f"  [{src}#{idx}] {preview}...")