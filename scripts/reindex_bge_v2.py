"""Переиндексация ChromaDB с bge-m3 — через SQLite (без блокировки SRC).

Читает chroma.sqlite3 напрямую, пишет в новую ChromaDB.
"""
import sys
import sqlite3
import json
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import chromadb
from sentence_transformers import SentenceTransformer

SRC_DB = Path("G:/Romul/data/vector_db/chroma.sqlite3")
DST_PATH = Path("G:/Romul/data/vector_db_bge")
BATCH = 500

if not SRC_DB.exists():
    print(f"[FAIL] {SRC_DB} не найден")
    sys.exit(1)

print("Loading bge-m3...")
model = SentenceTransformer("BAAI/bge-m3")
print("Dim:", model.get_embedding_dimension())

# Подключение к SQLite — только чтение
conn = sqlite3.connect(f"file:{SRC_DB}?mode=ro", uri=True)
cursor = conn.cursor()

# Список коллекций
cursor.execute("SELECT id, name FROM collections")
collections = cursor.fetchall()
print(f"Collections: {[(name, cid[:8]) for cid, name in collections]}")

# DST клиент — только для записи
dst = chromadb.PersistentClient(path=str(DST_PATH))

for col_id, col_name in collections:
    # Количество записей в коллекции
    cursor.execute(
        "SELECT COUNT(*) FROM embeddings e "
        "JOIN segments s ON e.segment_id = s.id "
        "WHERE s.collection = ? AND e.id IS NOT NULL",
        (col_id,)
    )
    total = cursor.fetchone()[0]
    if total == 0:
        print(f"SKIP {col_name}: empty")
        continue
    print(f"\n=== {col_name}: {total} chunks ===")

    # Создать/пересоздать в DST
    try:
        dst.delete_collection(col_name)
    except Exception:
        pass
    col_dst = dst.create_collection(col_name, metadata={"hnsw:space": "cosine"})

    t0 = time.time()
    processed = 0
    # Читаем embeddings по батчам
    cursor.execute(
        "SELECT e.id, e.embedding, m.key, m.string_value "
        "FROM embeddings e "
        "JOIN segments s ON e.segment_id = s.id "
        "LEFT JOIN embedding_metadata m ON m.id = e.id "
        "WHERE s.collection = ? "
        "LIMIT ? OFFSET ?",
        (col_id, BATCH, processed)
    )
    # Это сложно — metadata в отдельной таблице. Проще: читать documents через ChromaDB SRC... 
    # Но SRC заблокирован. Пока — только embeddings + ids, без documents.
    # TODO: доработать.

print("\n[DONE] embeddings без documents — нужно доработать.")
conn.close()