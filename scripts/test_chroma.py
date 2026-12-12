"""
test_chroma.py
B1.5 — Проверка ChromaDB и sentence-transformers.
"""
import chromadb
from sentence_transformers import SentenceTransformer

print("=" * 60)
print("ТЕСТ ChromaDB + sentence-transformers")
print("=" * 60)
print()

# 1. Клиент ChromaDB
client = chromadb.PersistentClient(path="data/vector_db")
print(f"ChromaDB клиент создан")
print(f"Путь: data/vector_db")
print()

# 2. Коллекция
collection = client.get_or_create_collection(name="test_collection")
print(f"Коллекция: test_collection")
print()

# 3. Загрузка embedder
print("Загрузка модели embedder (первый раз ~2-5 минут)...")
model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
print(f"Модель загружена. Размерность: {model.get_sentence_embedding_dimension()}")
print()

# 4. Добавляем документы
docs = [
    "привет мир",
    "нейросеть учится понимать контекст",
    "доллар растёт относительно рубля",
    "курс EUR/RUB изменился на 2%",
    "Python — это язык программирования",
    "def hello(): print('Hello, world!')",
]

embeddings = model.encode(docs).tolist()
collection.add(
    documents=docs,
    embeddings=embeddings,
    ids=[f"doc_{i}" for i in range(len(docs))],
)
print(f"Добавлено документов: {len(docs)}")
print()

# 5. Поиск по смыслу
queries = [
    "курс валюты",
    "программирование на Python",
    "мозг и обучение",
]

for q in queries:
    q_emb = model.encode([q]).tolist()
    results = collection.query(query_embeddings=q_emb, n_results=2)
    print(f"Запрос: {q!r}")
    for doc, dist in zip(results["documents"][0], results["distances"][0]):
        print(f"  [{dist:.3f}] {doc}")
    print()

print("=" * 60)
print("ChromaDB + sentence-transformers работают.")
print("=" * 60)