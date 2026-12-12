import sys
sys.path.insert(0, '.')
from scripts.vector_store import VectorStore
v = VectorStore()
print('collections:', v.list_collections())
for coll in ['knowledge_medicine', 'unknown_memory', 'conversations']:
    try:
        data = v.get_all(coll)
        print(f'{coll}: ids={len(data["ids"])}, docs={len(data["documents"])}')
    except Exception as e:
        print(f'{coll}: ERROR {e}')
