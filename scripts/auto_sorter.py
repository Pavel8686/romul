"""
auto_sorter.py
v3.2 — AutoSorter. Контейнер memory. Версия Romul v3.2.

Автоматическая сортировка знаний по адаптерам.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore
from embedder import Embedder


# Категории и ключевые слова
CATEGORIES = {
    "finance": ["акция", "облигация", "ставка", "инфляция", "валют", "рубл",
                "доллар", "евро", "биржа", "трейд", "инвест", "вклад", "депозит",
                "прибыль", "убыток", "риск", "фондов", "котиров", "тренд", "rsi", "macd"],
    "coding": ["def ", "class ", "import ", "python", "функци", "переменн",
               "список", "словарь", "цикл", "массив", "библиотек", "модул",
               "код", "программ", "компил", "интерпрет", "синтаксис", "ооп"],
    "medicine": ["болезн", "лечен", "симптом", "диагноз", "пациент", "врач",
                 "терапи", "лекарств", "операци", "клиник", "здоров"],
    "law": ["закон", "право", "суд", "статья", "кодекс", "юрид", "адвокат",
            "иск", "ответственн", "наказан", "преступлен"],
    "history": ["год", "век", "война", "революци", "импери", "правител",
                "династи", "древн", "средневеков", "истори"],
    "science": ["физик", "хими", "биолог", "эксперимент", "теори", "гипотез",
                "исследован", "научн", "формул", "закон", "атом", "молекул"],
    "psychology": ["психолог", "сознан", "подсознан", "эмоци", "поведен",
                   "личност", "мотиваци", "стресс", "депресс", "терап"],
    "philosophy": ["философ", "бытие", "сознан", "этик", "морал", "смысл",
                   "существован", "познан", "диалектик", "онтолог"],
    "art": ["искусств", "живопис", "музык", "литератур", "поэзи", "театр",
            "кино", "скульптур", "архитектур", "художник"],
    "general": [],
}


class AutoSorter:
    """Автоматическая сортировка знаний."""

    def __init__(self, root=None, use_embedding=True):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.use_embedding = use_embedding
        self._embedder = None
        self._prototypes = None

    @property
    def embedder(self):
        if self._embedder is None:
            self._embedder = Embedder(self.root)
        return self._embedder

    # =========================================================
    # Классификация
    # =========================================================

    def classify(self, text):
        """Определяет категорию текста."""
        # 1. Быстрая эвристика
        heuristic = self._classify_keywords(text)
        if heuristic["confidence"] >= 0.5:
            return heuristic

        # 2. Embedding KNN
        if self.use_embedding:
            embedding = self._classify_embedding(text)
            if embedding["confidence"] > heuristic["confidence"]:
                # Защита от ложных срабатываний
                if embedding["confidence"] < 0.5:
                    return {"category": "general", "confidence": embedding["confidence"],
                            "method": "embedding_fallback"}
                return embedding

        return heuristic

    def _classify_keywords(self, text):
        """Эвристика по ключевым словам."""
        text_lower = text.lower()
        scores = {}
        for cat, keywords in CATEGORIES.items():
            if cat == "general":
                continue
            scores[cat] = sum(1 for kw in keywords if kw in text_lower)

        if not scores or max(scores.values()) == 0:
            return {"category": "general", "confidence": 0.0, "method": "keyword"}

        best = max(scores, key=scores.get)
        confidence = min(1.0, scores[best] / 5)
        return {"category": best, "confidence": round(confidence, 3), "method": "keyword"}

    def _classify_embedding(self, text):
        """Embedding KNN по прототипам."""
        import math

        # Прототипы для каждой категории
        if self._prototypes is None:
            self._prototypes = {
                "finance": ["Ключевая ставка ЦБ РФ", "RSI показывает перекупленность", "Курс доллара растёт"],
                "coding": ["Функция на Python", "Класс в питоне", "Цикл for"],
                "medicine": ["Симптомы болезни", "Лечение пациента", "Диагноз врача"],
                "law": ["Статья закона", "Судебное решение", "Права человека"],
                "history": ["Вторая мировая война", "Революция 1917", "Древний Рим"],
                "science": ["Физический эксперимент", "Химическая реакция", "Теория относительности"],
                "psychology": ["Психология личности", "Эмоциональное состояние", "Стресс и депрессия"],
                "philosophy": ["Смысл бытия", "Этика и мораль", "Философия сознания"],
                "art": ["История искусства", "Живопись Ренессанса", "Поэзия Пушкина"],
            }
            # Кэшируем эмбеддинги прототипов
            self._prototype_vectors = {}
            for cat, phrases in self._prototypes.items():
                self._prototype_vectors[cat] = self.embedder.embed_batch(phrases)

        query_vec = self.embedder.embed(text)
        best_cat = "general"
        best_distance = float("inf")

        for cat, vectors in self._prototype_vectors.items():
            for v in vectors:
                dot = sum(a * b for a, b in zip(query_vec, v))
                norm_a = math.sqrt(sum(a * a for a in query_vec))
                norm_b = math.sqrt(sum(b * b for b in v))
                if norm_a == 0 or norm_b == 0:
                    continue
                cos_sim = dot / (norm_a * norm_b)
                distance = 1.0 - cos_sim
                if distance < best_distance:
                    best_distance = distance
                    best_cat = cat

        confidence = round(max(0.0, 1.0 - best_distance), 3)
        return {"category": best_cat, "confidence": confidence, "method": "embedding"}

    # =========================================================
    # Создание адаптера
    # =========================================================

    def ensure_adapter(self, category):
        """Создаёт контейнер и адаптер, если их нет."""
        container_path = self.root / "containers" / category
        if container_path.exists():
            return False  # уже есть

        # 1. Создаём контейнер
        container_path.mkdir(parents=True, exist_ok=True)
        (container_path / "blocks").mkdir(exist_ok=True)

        container_meta = {
            "name": category,
            "description": f"Автосозданный контейнер для {category}",
            "created": datetime.now().strftime("%Y-%m-%d"),
            "registered_in_core": False,  # ядро обновится отдельно
            "blocks": [],
            "auto_created": True,
        }
        with open(container_path / "container.json", "w", encoding="utf-8") as f:
            json.dump(container_meta, f, ensure_ascii=False, indent=2)

        # 2. Создаём LoRA-адаптер (пустой)
        adapter_path = self.root / "adapters" / category
        adapter_path.mkdir(parents=True, exist_ok=True)
        adapter_meta = {
            "name": f"lora_{category}",
            "created": datetime.now().strftime("%Y-%m-%d"),
            "trained": False,
            "samples": 0,
        }
        with open(adapter_path / "meta.json", "w", encoding="utf-8") as f:
            json.dump(adapter_meta, f, ensure_ascii=False, indent=2)

        print(f"  ✅ Создан новый адаптер: {category}")
        return True

    # =========================================================
    # Сортировка
    # =========================================================

    def sort_and_store(self, text, source="manual", published=None):
        """Классифицирует, создаёт адаптер, загружает в VectorStore."""
        # 1. Классификация
        result = self.classify(text)
        category = result["category"]

        print(f"\nТекст: {text[:80]}...")
        print(f"  Категория: {category} (conf={result['confidence']}, {result['method']})")

        # 2. Создание адаптера (если нет)
        created = self.ensure_adapter(category)

        # 3. Загрузка в VectorStore
        collection = f"knowledge_{category}"
        import time
        doc_id = f"sorted_{int(time.time() * 1000)}"
        metadata = {
            "source": source,
            "category": category,
            "sorted_at": datetime.now().isoformat(),
        }
        if published:
            metadata["published"] = published

        self.vstore.add_documents(
            documents=[text],
            metadatas=[metadata],
            ids=[doc_id],
            collection=collection,
        )

        print(f"  Загружено в {collection}")

        return {
            "id": doc_id,
            "category": category,
            "confidence": result["confidence"],
            "method": result["method"],
            "created_adapter": created,
            "collection": collection,
        }

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика сортировки."""
        result = {}
        for cat in CATEGORIES.keys():
            container_path = self.root / "containers" / cat
            collection = f"knowledge_{cat}"
            try:
                count = self.vstore.count(collection)
            except:
                count = 0
            result[cat] = {
                "container_exists": container_path.exists(),
                "chunks": count,
            }
        return result


if __name__ == "__main__":
    print("=" * 60)
    print("Тест AutoSorter")
    print("=" * 60)

    sorter = AutoSorter()

    # Тестовые тексты
    tests = [
        ("RSI — индекс относительной силы, показывает перекупленность", "finance"),
        ("def hello(): print('Hello') — пример функции", "coding"),
        ("Симптомы гриппа: температура, кашель, насморк", "medicine"),
        ("Статья 105 УК РФ — убийство", "law"),
        ("Вторая мировая война началась в 1939 году", "history"),
        ("Теория относительности Эйнштейна описывает пространство-время", "science"),
        ("Психология личности изучает индивидуальные различия", "psychology"),
        ("Смысл бытия — центральный вопрос философии", "philosophy"),
        ("Живопись Ренессанса: Леонардо, Рафаэль, Микеланджело", "art"),
        ("Просто привет, как дела?", "general"),
    ]

    print("\n--- Классификация ---")
    for text, expected in tests:
        result = sorter.classify(text)
        mark = "✅" if result["category"] == expected else "⚠️"
        print(f"  {mark} '{text[:50]}...' → {result['category']} "
              f"(ожидали {expected}, conf={result['confidence']})")

    print("\n--- Сортировка и загрузка ---")
    for text, _ in tests[:3]:
        result = sorter.sort_and_store(text, source="test")
        print(f"  → {result['category']}, adapter_created={result['created_adapter']}")

    print("\n--- Статистика ---")
    stats = sorter.stats()
    for cat, info in stats.items():
        if info["chunks"] > 0 or info["container_exists"]:
            print(f"  {cat}: {info['chunks']} chunks, container={info['container_exists']}")

    print()
    print("=" * 60)
    print("AutoSorter работает.")
    print("=" * 60)