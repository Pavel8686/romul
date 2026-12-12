import sys
from pathlib import Path
sys.path.insert(0, r"G:\Romul")
from chromadb import PersistentClient
from collections import Counter

client = PersistentClient(path=r"G:\Romul\data\vector_db")
coll = client.get_collection("knowledge_finance")

# Берём выборку из 1000 случайных чанков
total = coll.count()
sample_size = min(1000, total)
sample = coll.get(limit=sample_size, include=["metadatas", "documents"])

# Анализ источников
sources = Counter()
doc_types = Counter()
empty_docs = 0
short_docs = 0  # < 50 символов
long_docs = 0   # > 5000 символов

for doc, meta in zip(sample["documents"], sample["metadatas"]):
    src = meta.get("source", "unknown")
    sources[src] += 1
    
    if not doc or not doc.strip():
        empty_docs += 1
    elif len(doc) < 50:
        short_docs += 1
    elif len(doc) > 5000:
        long_docs += 1
    
    # Определяем тип документа
    if "table" in doc.lower() or "|" in doc:
        doc_types["table"] += 1
    elif any(kw in doc.lower() for kw in ["формула", "formula", "equation"]):
        doc_types["formula"] += 1
    elif any(kw in doc.lower() for kw in ["пример", "example"]):
        doc_types["example"] += 1
    else:
        doc_types["text"] += 1

print("=" * 70)
print("АУДИТ КАЧЕСТВА knowledge_finance (выборка 1000 чанков)")
print("=" * 70)
print(f"Всего чанков в коллекции: {total:,}")
print(f"\nПустых документов: {empty_docs}")
print(f"Коротких (< 50 символов): {short_docs}")
print(f"Длинных (> 5000 символов): {long_docs}")
print(f"\nТипы документов:")
for dtype, count in doc_types.most_common():
    print(f"  {dtype}: {count}")
print(f"\nТоп-10 источников:")
for src, count in sources.most_common(10):
    print(f"  {src}: {count}")
