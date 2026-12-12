"""
scripts/_clean_test_articles.py (v2)
v3.30 C-фикс: удаляет test_article* из knowledge_finance.
v2-fix: chromadb limit > 999 -> "too many SQL variables".
Батчи по 500 через limit/offset.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from vector_store import VectorStore

v = VectorStore(ROOT)
col = v.get_collection("knowledge_finance")

# 1. Собрать все test_article* батчами
to_delete = []
BATCH = 500
offset = 0
total = col.count()
print(f"Всего чанков: {total}")
while offset < total:
    data = col.get(include=["metadatas"], limit=BATCH, offset=offset)
    ids = data.get("ids", [])
    metas = data.get("metadatas", [])
    if not ids:
        break
    for id_, md in zip(ids, metas):
        src = (md or {}).get("source", "")
        if src.startswith("test_article"):
            to_delete.append(id_)
    offset += BATCH
    if offset % 5000 == 0:
        print(f"  просканировано {offset}/{total}, найдено {len(to_delete)}")

print(f"\nНайдено test_article*: {len(to_delete)}")
for x in to_delete[:10]:
    print(f"  {x}")

if not to_delete:
    print("Нечего удалять.")
    sys.exit(0)

# 2. Удалить (тоже батчами, на случай больших объёмов)
DEL_BATCH = 500
removed = 0
for i in range(0, len(to_delete), DEL_BATCH):
    chunk = to_delete[i:i + DEL_BATCH]
    col.delete(ids=chunk)
    removed += len(chunk)
    print(f"  удалено {removed}/{len(to_delete)}")

print(f"\nИтого удалено: {removed}")
print(f"knowledge_finance: {col.count()} чанков")