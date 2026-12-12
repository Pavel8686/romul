"""scripts/_diag_coding.py — source в knowledge_coding."""
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from vector_store import VectorStore

v = VectorStore(ROOT)
col = v.get_collection("knowledge_coding")
total = col.count()
print(f"knowledge_coding: {total} чанков")

sources = Counter()
BATCH = 500
offset = 0
while offset < total:
    data = col.get(include=["metadatas"], limit=BATCH, offset=offset)
    ids = data.get("ids", [])
    metas = data.get("metadatas", [])
    if not ids:
        break
    for md in metas:
        src = (md or {}).get("source", "?")
        sources[src] += 1
    offset += BATCH

print("=" * 60)
print("SOURCE в knowledge_coding")
print("=" * 60)
for src, n in sources.most_common(30):
    print(f"  {n:6d}  {src}")