"""
scripts/_diag_book_ta.py
v3.30 шаг C: диагностика book_ta_v1.
- сколько чанков в knowledge_finance
- находится ли MACD (dist + source)
- есть ли чанки с source='book_ta_v1'
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from vector_store import VectorStore

v = VectorStore(ROOT)

# 1. Сколько чанков
print("=" * 60)
print("КОЛЛЕКЦИИ")
print("=" * 60)
for coll in ["knowledge_finance", "knowledge_general", "knowledge_science"]:
    try:
        n = v.count(coll)
        print(f"  {coll}: {n} чанков")
    except Exception as e:
        print(f"  {coll}: ERROR {e}")

# 2. Поиск MACD
print()
print("=" * 60)
print("MACD в knowledge_finance")
print("=" * 60)
try:
    res = v.search("MACD", collection="knowledge_finance", n_results=10)
    print(f"Найдено: {len(res)}")
    for x in res:
        md = x.get("metadata", {})
        src = md.get("source", "?")
        text = (x.get("text") or "")[:100]
        print(f"  {x.get('id')} dist={round(x.get('distance', 0), 3)} source={src}")
        print(f"    {text!r}")
except Exception as e:
    print(f"ERROR: {e}")

# 3. Чанки с source='book_ta_v1'
print()
print("=" * 60)
print("Чанки с source='book_ta_v1'")
print("=" * 60)
try:
    col = v.get_collection("knowledge_finance")
    data = col.get(where={"source": "book_ta_v1"}, limit=10)
    ids = data.get("ids", [])
    print(f"Найдено чанков: {len(ids)}")
    for id_ in ids[:5]:
        print(f"  {id_}")
except Exception as e:
    print(f"ERROR: {e}")

# 4. Проверить, как vstore хранит metadata (посмотреть первый чанк)
print()
print("=" * 60)
print("Пример чанка из knowledge_finance")
print("=" * 60)
try:
    col = v.get_collection("knowledge_finance")
    data = col.get(limit=1)
    if data.get("ids"):
        print(f"  id={data['ids'][0]}")
        print(f"  metadata keys: {list(data.get('metadatas', [{}])[0].keys())}")
        print(f"  metadata: {data['metadatas'][0]}")
except Exception as e:
    print(f"ERROR: {e}")