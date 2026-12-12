"""
router.py
B6 — Router. Контейнер router. Версия Romul v1.6.

Определяет тему запроса и активирует нужные коллекции.
Гибрид: эвристика + embedding KNN.
"""

import sys
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from embedder import Embedder


# Эвристики (быстрый путь)
FINANCE_KEYWORDS = {
    # v3.30-router: все корни (матчинг по подстроке)
    "акци", "облигаци", "rsi", "macd", "ставк", "инфляц",
    "валют", "рубл", "доллар", "евро", "бирж", "трейд",
    "инвест", "вклад", "депозит", "прибыл", "убыт", "риск",
    "ключев", "цб", "ввп", "безработ", "курс", "процент",
    "капитал", "портфел", "фьючерс", "опцион", "дивиденд",
    "кредит", "банк", "денеж", "монетарн", "финанс",
    "фондов", "котиров", "тренд", "курс", "цб", "банк",
    # v3.31.1: forex/indicators
    "capm", "apt", "beta", "alpha", "sharpe", "treynor", "jensen",
    "portfolio", "diversification", "диверсификац",
    "форекс",
    "forex",
    "bollinger",
    "atr",
    "ema",
    "sma",
    "adx",
    "cci",
    "obv",
    "трейдинг",
    "волатильн",
}

CODING_KEYWORDS = {
    "def", "class", "import", "python", "функци", "переменн",
    "список", "словарь", "цикл", "массив", "библиотек", "модул",
    "код", "программ", "компил", "интерпрет", "синтаксис",
    "ооп", "метод", "класс", "модуль", "pandas", "numpy",
    # V4.1: алгоритмы и coding-маркеры
    "сложени", "вычитани", "умножени", "делени", "чётност", "четност",
    "бинарн", "палиндром", "сортировк", "пузырьк", "мемоизац", "кеш",
    "стек", "stack", "дерев", "обход", "in-order", "inorder",
    "максимум", "минимум", "гласн", "согласн", "поиск", "найти",
    "напиши функцию", "напиши код", "напиши класс", "функция python",
    # V4.3.1: паттерны
    "паттерн", "singleton", "factory", "observer", "decorator", "strategy", "adapter", "builder", "prototype",
}

# Прототипы тем (для embedding KNN)
PROTOTYPES = {
    "finance": [
        "Что такое RSI?",
        "Расскажи про индекс относительной силы",
        "Как работает MACD?",
        "Объясни схождение скользящих средних",
        "Что влияет на курс рубля?",
        "Почему доллар растёт?",
        "Стоит ли покупать доллары?",
        "Как открыть вклад в банке?",
        "Какие бывают облигации?",
        "Как инвестировать в акции?",
        "Что такое ключевая ставка ЦБ?",
        "Какая сейчас ставка по вкладам?",
        "Что такое инфляция?",
        "Как диверсифицировать портфель?",
    ],
    "coding": [
        "Как объявить функцию в Python?",
        "Покажи пример def",
        "Что такое класс в питоне?",
        "Объясни ООП в Python",
        "Как использовать список?",
        "Как создать словарь?",
        "Как написать цикл for?",
        "Как импортировать модуль?",
        "Что такое pandas?",
        "Как работает numpy?",
        "Покажи пример кода на Python",
        "Как обработать исключение?",
        "Что такое декоратор?",
        "Как установить библиотеку через pip?",
    ],
    "general": [
        "Привет",
        "Здравствуй",
        "Как дела?",
        "Что ты умеешь?",
        "Расскажи о себе",
        "Кто ты?",
        "Что такое нейросеть?",
        "Что такое искусственный интеллект?",
        "Спасибо",
        "Пока",
    ],
}

class Router:
    """Определяет тему запроса и маршрутизирует."""

    def __init__(self, root=None, confidence_threshold=0.4):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.threshold = confidence_threshold
        self.embedder = None  # ленивая загрузка
        self._prototype_embeddings = None  # кэш

    # =========================================================
    # Основной метод
    # =========================================================

    def classify(self, text):
        """
        Классифицирует запрос.

        Возвращает: dict {
            "category": "finance" | "coding" | "general" | "command" | "unknown",
            "confidence": float,
            "method": "keyword" | "embedding" | "fallback",
            "collections": [список коллекций для поиска],
        }
        """
        text_lower = text.lower().strip()

        # 1. Быстрая эвристика
        heuristic = self._classify_keywords(text_lower)
        if heuristic["confidence"] >= 0.5:
            return heuristic

        # 2. Embedding KNN
        embedding = self._classify_embedding(text)
        if embedding["confidence"] >= self.threshold:
            return embedding

        # 3. Fallback
        if heuristic["confidence"] > embedding["confidence"]:
            return heuristic
        return {
            "category": "unknown",
            "confidence": max(heuristic["confidence"], embedding["confidence"]),
            "method": "fallback",
            "collections": [],
        }

    # =========================================================
    # Эвристика по ключевым словам
    # =========================================================

    def _classify_keywords(self, text):
        """v3.30-router: подсчёт ключевых слов по КОРНЮ (подстрока).

        "ставк" in "ставку" -> True, "ставк" in "ставки" -> True.
        """
        tokens = re.findall(r"\w+", text.lower())

        SHORT_ABBR = {"rsi", "macd", "ema", "sma", "atr", "adx", "cci", "obv", "capm", "apt"}

        def _match(kw):
            if kw in SHORT_ABBR:
                return kw in tokens
            return any(kw in t for t in tokens)

        finance_hits = sum(1 for kw in FINANCE_KEYWORDS if _match(kw))
        coding_hits = sum(1 for kw in CODING_KEYWORDS if _match(kw))

        total_hits = finance_hits + coding_hits
        if total_hits == 0:
            return {"category": "unknown", "confidence": 0.0,
                    "method": "keyword", "collections": []}

        if finance_hits > coding_hits:
            # v3.30-router: 1 хит = 0.5, 2 хита = 1.0 (было /3)
            confidence = min(1.0, finance_hits / 2)
            return {
                "category": "finance",
                "confidence": round(confidence, 3),
                "method": "keyword",
                "collections": ["knowledge_finance", "knowledge_general"],
            }
        elif coding_hits > finance_hits:
            confidence = min(1.0, coding_hits / 2)
            return {
                "category": "coding",
                "confidence": round(confidence, 3),
                "method": "keyword",
                "collections": ["knowledge_coding", "knowledge_general"],
            }
        else:
            return {"category": "unknown", "confidence": 0.3,
                    "method": "keyword", "collections": []}

    # =========================================================
    # Embedding KNN
    # =========================================================

    def _get_embedder(self):
        if self.embedder is None:
            self.embedder = Embedder(self.root)
        return self.embedder

    def _get_prototype_embeddings(self):
        if self._prototype_embeddings is None:
            emb = self._get_embedder()
            self._prototype_embeddings = {}
            for category, phrases in PROTOTYPES.items():
                vecs = emb.embed_batch(phrases)
                self._prototype_embeddings[category] = vecs
        return self._prototype_embeddings

    def _classify_embedding(self, text):
        """Сравнение с прототипами по косинусной близости."""
        import math

        emb = self._get_embedder()
        query_vec = emb.embed(text)
        prototypes = self._get_prototype_embeddings()

        best_category = "unknown"
        best_distance = float("inf")

        for category, vecs in prototypes.items():
            for v in vecs:
                # Косинусное расстояние
                dot = sum(a * b for a, b in zip(query_vec, v))
                norm_a = math.sqrt(sum(a * a for a in query_vec))
                norm_b = math.sqrt(sum(b * b for b in v))
                if norm_a == 0 or norm_b == 0:
                    continue
                cos_sim = dot / (norm_a * norm_b)
                distance = 1.0 - cos_sim

                if distance < best_distance:
                    best_distance = distance
                    best_category = category

        confidence = round(max(0.0, 1.0 - best_distance), 3)

        collections_map = {
            "finance": ["knowledge_finance", "knowledge_general"],
            "coding": ["knowledge_coding", "knowledge_general"],
            "general": ["knowledge_general"],
        }

        return {
            "category": best_category,
            "confidence": confidence,
            "method": "embedding",
            "collections": collections_map.get(best_category, []),
        }

    # =========================================================
    # Утилиты
    # =========================================================

    def explain(self, text):
        """Печатает подробную диагностику."""
        result = self.classify(text)
        print(f"  Текст:      {text[:60]}")
        print(f"  Категория:  {result['category']}")
        print(f"  Уверенность:{result['confidence']}")
        print(f"  Метод:      {result['method']}")
        print(f"  Коллекции:  {result['collections']}")
        return result


# ============================================================
# Тест
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест Router")
    print("=" * 60)
    print()

    r = Router()

    tests = [
        "Что такое RSI?",
        "Как работает MACD?",
        "Что влияет на курс рубля?",
        "Стоит ли покупать доллары?",
        "Как объявить функцию в Python?",
        "Что такое класс в питоне?",
        "Как использовать pandas?",
        "Привет",
        "Как дела?",
        "version",
        "абракадабра xyz",
    ]

    for t in tests:
        r.explain(t)
        print()

    print("=" * 60)
    print("Router работает.")
    print("=" * 60)