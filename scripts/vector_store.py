"""
vector_store.py
B2 — Класс VectorStore. Контейнер vector_store.

Обёртка над ChromaDB: хранение и поиск знаний по смыслу.
Разные коллекции для разных тем.
"""

import chromadb
from pathlib import Path
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from embedder import Embedder

# Стандартные коллекции
DEFAULT_COLLECTIONS = [
    "knowledge_general",
    "knowledge_finance",
    "knowledge_coding",
    "unknown_memory",
    "conversations",
]


class VectorStore:
    """Векторное хранилище знаний Romul."""

    def __init__(self, root=None, model_key="large"):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.db_path = self.root / "data" / "vector_db"
        self.db_path.mkdir(parents=True, exist_ok=True)

        # ChromaDB клиент (persistent)
        self.client = chromadb.PersistentClient(path=str(self.db_path))

        # Embedder с кэшем и батчами
        self.embedder = Embedder(self.root, model_key=model_key)
        self.model_name = self.embedder.model_name

    # =========================================================
    # Embedding через Embedder
    # =========================================================

    def embed(self, texts):
        """Тексты -> список векторов (с кэшем)."""
        if isinstance(texts, str):
            texts = [texts]
        return self.embedder.embed_batch(texts)

    # =========================================================
    # Коллекции
    # =========================================================

    def get_collection(self, name):
        """Возвращает коллекцию (создаёт, если её нет)."""
        return self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    def list_collections(self):
        """Список всех коллекций."""
        return [c.name for c in self.client.list_collections()]

    def count(self, collection):
        """Число документов в коллекции."""
        return self.get_collection(collection).count()

    def get_all(self, collection, batch_size=500):
        """V3.24.2 + V4.12: все документы коллекции в батчах (для BM25).
        Возвращает {"ids", "documents"}. Батчи 500, чтобы не крэшить Rust на >100k."""
        ids_all = []
        docs_all = []
        try:
            col = self.get_collection(collection)
            total = col.count()
            if total == 0:
                return {"ids": [], "documents": []}
            for offset in range(0, total, batch_size):
                try:
                    data = col.get(
                        include=["documents"],
                        limit=batch_size,
                        offset=offset,
                    )
                    ids_all.extend(data.get("ids", []))
                    docs_all.extend(data.get("documents", []))
                except Exception as e:
                    import traceback
                    print(f"  ⚠️ get_all({collection}) batch {offset}:{offset+batch_size} FAIL: {type(e).__name__}: {e}", flush=True)
                    print(traceback.format_exc(), flush=True)
            return {"ids": ids_all, "documents": docs_all}
        except Exception as e:
            print(f"  get_all({collection}): {e}")
            return {"ids": [], "documents": []}

    # =========================================================
    # Добавление документов
    # =========================================================

    def add_documents(self, documents, metadatas=None, ids=None,
                      collection="knowledge_general", batch_size=500):
        """
        Добавляет документы в коллекцию.

        documents: список строк.
        metadatas: список словарей (или один словарь — применится ко всем).
        ids: список id (или None — сгенерируются автоматически).
        batch_size: V4.12 — размер батча для col.add (было 5000, стало 500,
                    чтобы не крэшить Rust-биндинги ChromaDB на Windows).
        """
        if isinstance(documents, str):
            documents = [documents]

        n = len(documents)

        # Автогенерация id
        if ids is None:
            ts = datetime.now().strftime("%Y%m%d%H%M%S%f")
            ids = [f"doc_{ts}_{i}" for i in range(n)]

        # Автогенерация метаданных
        if metadatas is None:
            now = datetime.now().isoformat()
            metadatas = [{"created": now} for _ in range(n)]
        elif isinstance(metadatas, dict):
            metadatas = [metadatas] * n
        elif len(metadatas) < n:
            # Добиваем недостающие
            now = datetime.now().isoformat()
            for i in range(len(metadatas), n):
                metadatas.append({"created": now, "auto": True})
        elif len(metadatas) > n:
            # Обрезаем
            metadatas = metadatas[:n]

        # V4.12: батчи 500 + try/except (было 5000 без try/except)
        col = self.get_collection(collection)
        total_added = 0
        for start in range(0, n, batch_size):
            end = min(start + batch_size, n)
            chunk_docs = documents[start:end]
            chunk_meta = metadatas[start:end]
            chunk_ids = ids[start:end]
            try:
                chunk_emb = self.embed(chunk_docs)
                # Если embed_batch вернул numpy — конвертируем в list
                if hasattr(chunk_emb, "tolist"):
                    chunk_emb = chunk_emb.tolist()
                col.add(
                    documents=chunk_docs,
                    embeddings=chunk_emb,
                    metadatas=chunk_meta,
                    ids=chunk_ids,
                )
                total_added += end - start
            except Exception as e:
                import traceback
                print(f"  ⚠️ add_documents batch {start}:{end} FAIL: {type(e).__name__}: {e}", flush=True)
                print(traceback.format_exc(), flush=True)
        return ids

    # =========================================================
    # Поиск
    # =========================================================

    def search(self, query, n_results=5, collection="knowledge_general",
               where=None):
        """
        Семантический поиск.

        query: строка запроса.
        n_results: сколько результатов вернуть.
        collection: в какой коллекции искать.
        where: фильтр по метаданным (например, {"topic": "rsi"}).
        """
        col = self.get_collection(collection)
        if col.count() == 0:
            return []

        # e5: search должен использовать query-префикс (одиночный embed)
        if getattr(self.embedder, "_is_e5", False):
            q_emb = [self.embedder.embed(query)]  # embed() → query:
        else:
            q_emb = self.embed(query)

        kwargs = {"query_embeddings": q_emb, "n_results": min(n_results, col.count())}
        if where:
            kwargs["where"] = where

        results = col.query(**kwargs)

        # Собираем в удобный формат
        out = []
        for i in range(len(results["documents"][0])):
            out.append({
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": round(results["distances"][0][i], 3),
            })
        return out

    def search_multi(self, query, n_results=5, collections=None):
        """Ищет по нескольким коллекциям, объединяет результаты по дистанции."""
        if collections is None:
            collections = self.list_collections()

        all_results = []
        for c in collections:
            for r in self.search(query, n_results=n_results, collection=c):
                r["collection"] = c
                all_results.append(r)

        all_results.sort(key=lambda x: x["distance"])
        return all_results[:n_results]

    # =========================================================
    # Удаление / сброс
    # =========================================================

    def delete(self, ids, collection="knowledge_general"):
        """Удаляет документы по id."""
        col = self.get_collection(collection)
        col.delete(ids=ids)
        return len(ids)

    def reset_collection(self, collection):
        """Полностью очищает коллекцию."""
        try:
            self.client.delete_collection(name=collection)
            print(f"Коллекция {collection} очищена.")
        except Exception as e:
            print(f"Ошибка сброса: {e}")

    def reset_all(self):
        """Удаляет все коллекции. ОСТОРОЖНО."""
        for c in self.list_collections():
            self.client.delete_collection(name=c)
        print("Все коллекции удалены.")

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Сводка по всем коллекциям."""
        result = {}
        total = 0
        for c in self.list_collections():
            n = self.count(c)
            result[c] = n
            total += n
        result["_total"] = total
        return result


# ============================================================
# Тест
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест VectorStore")
    print("=" * 60)
    print()

    vs = VectorStore()

    # 1. Очищаем тестовую коллекцию (на всякий случай)
    print("--- 1. Сброс коллекции knowledge_general (для чистоты теста) ---")
    vs.reset_collection("knowledge_general")
    print()

    # 2. Добавляем документы
    print("--- 2. Добавление документов ---")
    docs = [
        # Финансы
        "RSI — индекс относительной силы, показывает перекупленность или перепроданность",
        "MACD — схождение и расхождение скользящих средних",
        "EUR/RUB вырос на 2% за неделю на фоне укрепления евро",
        "Ключевая ставка ЦБ РФ влияет на курс рубля и вклады",
        "Инвестирование в облигации снижает риск, но и доходность ниже",
        # Программирование
        "Python — это язык программирования высокого уровня",
        "def hello(): print('Hello, world!') — пример функции",
        "Классы в Python используются для ООП",
        "Списки в Python — изменяемые последовательности",
        # Общее
        "Нейросеть учится на данных через обратное распространение",
        "Привет мир — первая программа любого разработчика",
    ]

    metadatas = [
        {"topic": "finance", "source": "book_ta.pdf"} for _ in range(5)
    ] + [
        {"topic": "coding", "source": "book_python.pdf"} for _ in range(4)
    ] + [
        {"topic": "general", "source": "manual"} for _ in range(2)
    ]

    ids = vs.add_documents(docs, metadatas, collection="knowledge_general")
    print(f"Добавлено: {len(ids)} документов")
    print()

    # 3. Поиск
    print("--- 3. Семантический поиск ---")
    queries = [
        "что такое RSI",
        "как объявить функцию",
        "стоит ли открывать вклад",
        "что такое класс в питоне",
    ]
    for q in queries:
        print(f"\nЗапрос: {q!r}")
        results = vs.search(q, n_results=3, collection="knowledge_general")
        for r in results:
            print(f"  [{r['distance']:.2f}] {r['document'][:70]}...")
    print()

    # 4. Фильтр по метаданным
    print("--- 4. Поиск только в финансах (фильтр по metadata) ---")
    results = vs.search("ставка", n_results=3, collection="knowledge_general",
                        where={"topic": "finance"})
    for r in results:
        print(f"  [{r['distance']:.2f}] {r['document'][:70]}...")
    print()

    # 5. Статистика
    print("--- 5. Статистика коллекций ---")
    print(vs.stats())
    print()

    print("=" * 60)
    print("VectorStore работает.")
    print("=" * 60)
