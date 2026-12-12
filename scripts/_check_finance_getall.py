import sys, time
sys.path.insert(0, '.')
from scripts.vector_store import VectorStore
v = VectorStore()
t = time.time()
d = v.get_all('knowledge_finance')
print(f'finance: {len(d["ids"])} док, {time.time()-t:.1f} сек')
print(f'sample id: {d["ids"][:2]}')
print(f'sample doc: {d["documents"][:1]}')
