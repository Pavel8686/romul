"""
embedder.py
B4 — Embedder. Контейнер vector_store. Версия Romul v1.4.

Улучшения:
- Кэш в памяти + на диске (SQLite)
- Батчи (быстрее в 5-10 раз)
- Выбор модели через config.yaml
"""

import json
import sqlite3
import hashlib
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sentence_transformers import SentenceTransformer


# Модели на выбор
MODELS = {
    "small": "paraphrase-multilingual-MiniLM-L12-v2",       # 384d, ~470MB
    "medium": "intfloat/multilingual-e5-small",              # 384d, ~470MB
    "large": "G:/Romul/models/e5-base",                # 768d, ~560MB
}

DEFAULT_MODEL = "small"


class Embedder:
    """Обёртка над SentenceTransformer с кэшем и батчами."""

    def __init__(self, root=None, model_key="small", cache_db=None,
                 batch_size=32):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.batch_size = batch_size

        self.model_name = MODELS.get(model_key, MODELS[DEFAULT_MODEL])
        self._is_e5 = "e5" in self.model_name.lower()
        self.model_key = model_key
        self._model = None

        # Кэш в памяти: {hash: vector}
        self._memory_cache = {}

        # Кэш на диске (SQLite)
        if cache_db is None:
            cache_db = self.root / "data" / "embeddings_cache.db"
        self.cache_path = Path(cache_db)
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

        # Метрики
        self.stats_data = {
            "requests": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "time_total": 0.0,
        }

    # =========================================================
    # Модель (ленивая загрузка)
    # =========================================================

    @property
    def model(self):
        if self._model is None:
            print(f"  Загрузка модели: {self.model_name}")
            self._model = SentenceTransformer(self.model_name, local_files_only=True)
            print(f"  Размерность: {self._model.get_embedding_dimension()}")
        return self._model

    def dimension(self):
        return self.model.get_embedding_dimension()

    # =========================================================
    # SQLite кэш
    # =========================================================

    def _init_db(self):
        self._conn = sqlite3.connect(
            str(self.cache_path),
            check_same_thread=False,
        )
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                hash TEXT PRIMARY KEY,
                model TEXT NOT NULL,
                vector BLOB NOT NULL,
                created TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self._conn.commit()

    def _hash(self, text):
        """Хэш текста + модель (чтобы не смешивать векторы разных моделей)."""
        combined = f"{self.model_name}::{text}"
        return hashlib.sha256(combined.encode("utf-8")).hexdigest()

    def _get_from_cache(self, text):
        """Ищет в кэше (память → диск)."""
        h = self._hash(text)

        # Память
        if h in self._memory_cache:
            return self._memory_cache[h]

        # Диск
        row = self._conn.execute(
            "SELECT vector FROM embeddings WHERE hash = ?", (h,)
        ).fetchone()
        if row:
            import numpy as np
            vec = np.frombuffer(row[0], dtype="float32").tolist()
            self._memory_cache[h] = vec
            return vec

        return None

    def _put_in_cache(self, text, vector):
        """Сохраняет в кэш (память + диск)."""
        import numpy as np
        h = self._hash(text)
        self._memory_cache[h] = vector
        arr = np.array(vector, dtype="float32")
        self._conn.execute(
            "INSERT OR REPLACE INTO embeddings (hash, model, vector) VALUES (?, ?, ?)",
            (h, self.model_name, arr.tobytes()),
        )
        self._conn.commit()

    def cache_stats(self):
        """Статистика кэша."""
        total = self._conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]
        return {
            "disk_entries": total,
            "memory_entries": len(self._memory_cache),
            "requests": self.stats_data["requests"],
            "hits": self.stats_data["cache_hits"],
            "misses": self.stats_data["cache_misses"],
            "hit_rate": round(
                self.stats_data["cache_hits"] / max(1, self.stats_data["requests"]), 3
            ),
            "time_total": round(self.stats_data["time_total"], 3),
        }

    def clear_cache(self, disk=False):
        """Сбрасывает кэш (память, опционально диск)."""
        self._memory_cache.clear()
        if disk:
            self._conn.execute("DELETE FROM embeddings")
            self._conn.commit()

    # =========================================================
    # Embedding
    # =========================================================

    def embed(self, text):
        """Один текст -> вектор (с кэшем)."""
        self.stats_data["requests"] += 1
        start = time.time()

        cached = self._get_from_cache(text)
        if cached is not None:
            self.stats_data["cache_hits"] += 1
            self.stats_data["time_total"] += time.time() - start
            return cached

        self.stats_data["cache_misses"] += 1
        encode_text = ("query: " + text) if self._is_e5 else text
        vec = self.model.encode([encode_text])[0].tolist()
        self._put_in_cache(text, vec)
        self.stats_data["time_total"] += time.time() - start
        return vec

    def embed_batch(self, texts, show_progress=False):
        """Список текстов -> список векторов (с кэшем и батчами)."""
        if isinstance(texts, str):
            texts = [texts]

        results = [None] * len(texts)
        to_compute = []      # [(index, text)]
        to_compute_hashes = []

        # 1. Ищем в кэше
        for i, text in enumerate(texts):
            self.stats_data["requests"] += 1
            cached = self._get_from_cache(text)
            if cached is not None:
                self.stats_data["cache_hits"] += 1
                results[i] = cached
            else:
                self.stats_data["cache_misses"] += 1
                to_compute.append((i, text))
                to_compute_hashes.append(self._hash(text))

        if not to_compute:
            return results

        # 2. Считаем недостающие батчами
        start = time.time()
        texts_to_compute = [t for _, t in to_compute]
        total = len(texts_to_compute)
        computed = []

        for batch_start in range(0, total, self.batch_size):
            batch_end = min(batch_start + self.batch_size, total)
            batch = texts_to_compute[batch_start:batch_end]
            if show_progress:
                print(f"  Батч {batch_start // self.batch_size + 1}: "
                      f"{batch_start}-{batch_end} из {total}")
            encode_batch = (
                ["passage: " + t for t in batch] if self._is_e5 else batch
            )
            vecs = self.model.encode(encode_batch, show_progress_bar=False).tolist()
            computed.extend(vecs)

        # 3. Сохраняем в кэш и заполняем результаты
        import numpy as np
        for (i, text), vec in zip(to_compute, computed):
            self._put_in_cache(text, vec)
            results[i] = vec

        self.stats_data["time_total"] += time.time() - start
        return results

    # =========================================================
    # Утилиты
    # =========================================================

    def __del__(self):
        try:
            if hasattr(self, "_conn"):
                self._conn.close()
        except Exception:
            pass


# ============================================================
# Тест
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест Embedder (кэш + батчи)")
    print("=" * 60)
    print()

    emb = Embedder(model_key="small", batch_size=32)
    print(f"Модель: {emb.model_name}")
    print(f"Размерность: {emb.dimension()}")
    print()

    # Тестовые тексты
    texts = [
        "RSI — индекс относительной силы",
        "MACD — схождение и расхождение скользящих средних",
        "Ключевая ставка ЦБ РФ влияет на курс рубля",
        "Python — язык программирования",
        "def hello(): print('Hello, world!')",
    ]

    print("--- 1. Первый вызов (cache miss) ---")
    t0 = time.time()
    vecs1 = emb.embed_batch(texts)
    t1 = time.time() - t0
    print(f"  Время: {t1:.3f} сек ({len(texts)} текстов)")
    print(f"  Кэш: {emb.cache_stats()}")
    print()

    print("--- 2. Повторный вызов (cache hit) ---")
    t0 = time.time()
    vecs2 = emb.embed_batch(texts)
    t1 = time.time() - t0
    print(f"  Время: {t1:.3f} сек")
    print(f"  Кэш: {emb.cache_stats()}")
    print()

    # Проверка идентичности
    same = all(a == b for a, b in zip(vecs1, vecs2))
    print(f"  Векторы идентичны: {same}")
    print()

    print("--- 3. Одиночный embed с кэшем ---")
    t0 = time.time()
    v = emb.embed("RSI — индекс относительной силы")
    t1 = time.time() - t0
    print(f"  Время: {t1:.4f} сек")
    print(f"  Размерность: {len(v)}")
    print()

    print("--- 4. Финальная статистика ---")
    stats = emb.cache_stats()
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print()

    print("=" * 60)
    print("Embedder работает.")
    print("=" * 60)