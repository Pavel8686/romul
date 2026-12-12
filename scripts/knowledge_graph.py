"""
knowledge_graph.py
v3.7 — KnowledgeGraph. Контейнер meta. Версия Romul v3.7.

Граф связей между сущностями.
"""

import sys
import json
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

import networkx as nx
from vector_store import VectorStore


# Сущности (словарь)
ENTITIES = {
    # Банки и регуляторы
    "цб": "ЦБ РФ", "центральный банк": "ЦБ РФ", "банк россии": "ЦБ РФ",
    "сбербанк": "Сбербанк", "сбер": "Сбербанк", "втб": "ВТБ",
    "газпром": "Газпром", "роснефть": "Роснефть", "лукойл": "Лукойл",
    "альфа-банк": "Альфа-Банк", "тинькофф": "Тинькофф", "т-банк": "Т-Банк",
    # Валюты
    "рубль": "Рубль", "доллар": "Доллар", "евро": "Евро",
    "юань": "Юань", "фунт": "Фунт", "иена": "Иена",
    "usd": "Доллар", "eur": "Евро", "cny": "Юань",
    # Ставки и инфляция
    "ключевая ставка": "Ключевая ставка", "ставка": "Ключевая ставка",
    "ставка цб": "Ключевая ставка", "инфляция": "Инфляция",
    "дефляция": "Дефляция", "инфляционные ожидания": "Инфляционные ожидания",
    # Макро
    "ввп": "ВВП", "безработица": "Безработица", "внешний долг": "Внешний долг",
    "платежный баланс": "Платёжный баланс", "бюджет": "Бюджет",
    "экспорт": "Экспорт", "импорт": "Импорт", "сальдо": "Сальдо",
    # Сырьё
    "нефть": "Нефть", "газ": "Газ", "золото": "Золото",
    "brent": "Brent", "wti": "WTI", "urals": "Urals",
    # Индикаторы
    "rsi": "RSI", "macd": "MACD", "sma": "SMA", "ema": "EMA",
    "bollinger": "Bollinger", "atr": "ATR", "стохастик": "Стохастик",
    "adx": "ADX", "obv": "OBV", "уровень поддержки": "Уровень поддержки",
    "уровень сопротивления": "Уровень сопротивления", "тренд": "Тренд",
    "боковик": "Боковик", "пробой": "Пробой", "откат": "Откат",
    # Рынки и инструменты
    "фондовый рынок": "Фондовый рынок", "акция": "Акции", "акции": "Акции",
    "облигация": "Облигации", "облигации": "Облигации",
    "вклад": "Вклады", "депозит": "Депозиты", "инвестиция": "Инвестиции",
    "фьючерс": "Фьючерсы", "опцион": "Опционы", "дивиденд": "Дивиденды",
    "мосбиржа": "Мосбиржа", "moex": "MOEX", "ртс": "РТС",
    "s&p 500": "S&P 500", "nasdaq": "NASDAQ", "dow jones": "Dow Jones",
    # События и термины
    "санкции": "Санкции", "кризис": "Кризис", "дефолт": "Дефолт",
    "повышение ставки": "Повышение ставки", "понижение ставки": "Понижение ставки",
    "капитализация": "Капитализация", "ликвидность": "Ликвидность",
    "волатильность": "Волатильность", "корреляция": "Корреляция",
    "портфель": "Портфель", "диверсификация": "Диверсификация",
    "риск": "Риск", "доходность": "Доходность", "прибыль": "Прибыль",
    "убыток": "Убыток", "маржа": "Маржа", "комиссия": "Комиссия",
}

# Типы связей
RELATIONS = {
    "влияет на": "influences", "влияет": "influences",
    "устанавливает": "sets", "определяет": "sets",
    "зависит от": "depends_on", "связан с": "related_to",
    "растёт": "grows", "падает": "falls",
    "повышается": "increases", "понижается": "decreases",
    "принадлежит": "belongs_to", "входит в": "part_of",
    "является": "is_a", "составляет": "equals",
    "выше": "greater_than", "ниже": "less_than",
    "больше": "greater_than", "меньше": "less_than",
    "равен": "equals", "купить": "buy", "продать": "sell",
    "держать": "hold", "прогноз": "forecast", "ожидание": "expectation",
    "причина": "cause", "следствие": "effect", "из-за": "because_of",
}


class KnowledgeGraph:
    """Граф знаний Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.graph = nx.DiGraph()
        self.graph_path = self.root / "containers" / "meta" / "knowledge_graph.json"
        self.graph_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_graph()

    def _load_graph(self):
        """Загружает граф из файла."""
        if self.graph_path.exists():
            with open(self.graph_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for node in data.get("nodes", []):
                self.graph.add_node(node)
            for edge in data.get("edges", []):
                self.graph.add_edge(
                    edge["source"], edge["target"],
                    relation=edge["relation"],
                    weight=edge.get("weight", 1.0),
                )

    def _save_graph(self):
        """Сохраняет граф в файл."""
        data = {
            "nodes": list(self.graph.nodes()),
            "edges": [
                {
                    "source": u,
                    "target": v,
                    "relation": d.get("relation", "related_to"),
                    "weight": d.get("weight", 1.0),
                }
                for u, v, d in self.graph.edges(data=True)
            ],
            "meta": {
                "total_nodes": self.graph.number_of_nodes(),
                "total_edges": self.graph.number_of_edges(),
                "last_updated": datetime.now().isoformat(),
            },
        }
        with open(self.graph_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # =========================================================
    # Извлечение сущностей
    # =========================================================

    def extract_entities(self, text):
        """V3.26.1: spaCy + ENTITIES (словарь)."""
        found = set()
        # 1. Словарь ENTITIES
        text_lower = text.lower()
        for keyword, entity in ENTITIES.items():
            root = keyword[:4] if len(keyword) >= 4 else keyword
            if root in text_lower:
                found.add(entity)
        # 2. spaCy
        spacy_ents = self._extract_spacy(text)
        for e in spacy_ents:
            if len(e) > 2 and e[0].isupper():
                found.add(e)
        return list(found)

    def _extract_spacy(self, text):
        """V3.26.1: spaCy NER + POS -> сущности."""
        try:
            import spacy
            if not hasattr(self, "_nlp"):
                self._nlp = spacy.load("ru_core_news_sm")
            doc = self._nlp(text[:1000])
            entities = set()
            for ent in doc.ents:
                if ent.label_ in ("ORG", "MONEY", "PERCENT", "GPE", "LOC", "PRODUCT"):
                    entities.add(ent.text.strip())
            for token in doc:
                if token.pos_ in ("PROPN", "NOUN") and len(token.text) > 3:
                    if token.text.lower() not in ("который", "которая", "этого", "также", "может", "если"):
                        entities.add(token.text.strip())
            return list(entities)
        except Exception as e:
            print(f"  spaCy: {e}")
            return []

    def add_from_corpus(self, collection="knowledge_finance", limit=2000, batch_size=100):
        """V3.26.1: обход чанков коллекции -> узлы/рёбра."""
        try:
            data = self.vstore.get_all(collection)
        except Exception as e:
            print(f"  KG: ошибка get_all {collection}: {e}")
            return {"error": str(e)}
        docs = data.get("documents", [])
        if not docs:
            return {"error": "empty"}
        docs = docs[:limit]
        total_nodes = 0
        total_edges = 0
        for i in range(0, len(docs), batch_size):
            batch = docs[i:i + batch_size]
            for doc in batch:
                r = self.add_from_text(doc[:1000], save=False)
                total_nodes += r["added_nodes"]
                total_edges += r["added_edges"]
            print(f"  KG batch {i//batch_size + 1}: +{total_nodes} узлов, +{total_edges} рёбер")
        self._save_graph()
        return {
            "collection": collection,
            "processed": len(docs),
            "added_nodes": total_nodes,
            "added_edges": total_edges,
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
        }

    def extract_relations(self, text):
        """Извлекает связи из текста (упрощённо)."""
        text_lower = text.lower()
        entities = self.extract_entities(text)
        relations = []

        # Простые паттерны
        for rel_keyword, rel_type in RELATIONS.items():
            if rel_keyword not in text_lower:
                continue
            # Находим позиции сущностей
            positions = []
            for e in entities:
                # Ищем корень сущности в тексте
                for keyword, entity in ENTITIES.items():
                    if entity == e:
                        root = keyword[:4] if len(keyword) >= 4 else keyword
                        pos = text_lower.find(root)
                        if pos >= 0:
                            positions.append((pos, e))
                            break

            # Сортируем по позиции
            positions.sort()

            # Если есть 2+ сущности — связываем
            if len(positions) >= 2:
                for i in range(len(positions) - 1):
                    relations.append({
                        "source": positions[i][1],
                        "target": positions[i+1][1],
                        "relation": rel_type,
                        "original": f"{positions[i][1]} {rel_keyword} {positions[i+1][1]}",
                    })

        # Fallback: co-occurrence
        if len(entities) >= 2 and not relations:
            for i, e1 in enumerate(entities):
                for e2 in entities[i+1:]:
                    relations.append({
                        "source": e1,
                        "target": e2,
                        "relation": "related_to",
                        "original": "co-occurrence",
                    })

        return relations

    def _match_entity(self, text):
        """Ищет сущность по тексту."""
        text_lower = text.lower()
        for keyword, entity in ENTITIES.items():
            if keyword in text_lower:
                return entity
        return None

    # =========================================================
    # Построение графа
    # =========================================================

    def add_from_text(self, text, save=True):
        """V3.26.1: добавляет знания из текста в граф. save=False — без сохранения (для батча)."""
        entities = self.extract_entities(text)
        relations = self.extract_relations(text)

        added_nodes = 0
        added_edges = 0

        for e in entities:
            if not self.graph.has_node(e):
                self.graph.add_node(e)
                added_nodes += 1

        for r in relations:
            if not self.graph.has_edge(r["source"], r["target"]):
                self.graph.add_edge(
                    r["source"], r["target"],
                    relation=r["relation"],
                    weight=1.0,
                )
                added_edges += 1

        if save:
            self._save_graph()
        return {
            "entities": entities,
            "relations": relations,
            "added_nodes": added_nodes,
            "added_edges": added_edges,
        }

    def find_path(self, source, target):
        """Ищет путь между сущностями."""
        if source not in self.graph or target not in self.graph:
            return None
        try:
            path = nx.shortest_path(self.graph, source, target)
            return path
        except nx.NetworkXNoPath:
            return None

    def get_neighbors(self, node):
        """Соседи узла."""
        if node not in self.graph:
            return {"incoming": [], "outgoing": []}
        return {
            "incoming": list(self.graph.predecessors(node)),
            "outgoing": list(self.graph.successors(node)),
        }

    def infer(self, entity):
        """Выводы по сущности."""
        if entity not in self.graph:
            return {"error": f"Сущность '{entity}' не найдена"}

        neighbors = self.get_neighbors(entity)

        return {
            "entity": entity,
            "incoming": neighbors["incoming"],
            "outgoing": neighbors["outgoing"],
            "influence_count": len(neighbors["outgoing"]),
            "depends_on_count": len(neighbors["incoming"]),
        }

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика графа."""
        return {
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "density": round(nx.density(self.graph), 4) if self.graph.number_of_nodes() > 1 else 0,
            "top_nodes": sorted(
                self.graph.degree, key=lambda x: x[1], reverse=True
            )[:5] if self.graph.number_of_nodes() > 0 else [],
        }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест KnowledgeGraph")
    print("=" * 60)

    kg = KnowledgeGraph()

    # Тестовые тексты
    texts = [
        "ЦБ РФ устанавливает ключевую ставку",
        "Ключевая ставка влияет на курс рубля",
        "Курс рубля влияет на инфляцию",
        "Инфляция влияет на ключевую ставку",
        "Рост цен на нефть укрепляет рубль",
        "RSI показывает перекупленность акций",
        "MACD влияет на решение о покупке облигаций",
    ]

    print("\n--- 1. Добавление знаний ---")
    for text in texts:
        result = kg.add_from_text(text)
        print(f"  '{text[:50]}...'")
        print(f"    Сущности: {result['entities']}")
        print(f"    Связи: {len(result['relations'])}, "
              f"узлов +{result['added_nodes']}, рёбер +{result['added_edges']}")

    # 2. Путь
    print("\n--- 2. Поиск пути ---")
    path = kg.find_path("ЦБ РФ", "Инфляция")
    if path:
        print(f"  ЦБ РФ → Инфляция: {' → '.join(path)}")
    else:
        print("  Путь не найден")

    # 3. Соседи
    print("\n--- 3. Соседи 'Рубль' ---")
    neighbors = kg.get_neighbors("Рубль")
    print(f"  Входящие: {neighbors['incoming']}")
    print(f"  Исходящие: {neighbors['outgoing']}")

    # 4. Вывод
    print("\n--- 4. Вывод по 'Ключевая ставка' ---")
    inference = kg.infer("Ключевая ставка")
    print(f"  {json.dumps(inference, ensure_ascii=False, indent=2)}")

    # 5. Статистика
    print("\n--- 5. Статистика ---")
    print(f"  {kg.stats()}")

    print()
    print("=" * 60)
    print("KnowledgeGraph работает.")
    print("=" * 60)
