import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from vector_store import VectorStore

v = VectorStore()
cols = v.list_collections()
print(f"collections: {cols}")
for c in cols:
    try:
        n = v.count(c)
        print(f"  {c}: {n}")
    except Exception as e:
        print(f"  {c}: ERROR {e}")
