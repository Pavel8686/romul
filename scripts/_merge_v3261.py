# _merge_v3261.py — V3.26.1: KG 2.0 (spaCy + регулярки, 1000+ узлов)
import ast
from pathlib import Path

KG = Path("scripts/knowledge_graph.py")
src = KG.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards
assert 250 <= len(lines) <= 350, f"unexpected length: {len(lines)}"

# 1. Найти ENTITIES (начало и конец)
ent_start = None
for i, l in enumerate(lines):
    if l.startswith("ENTITIES = {"):
        ent_start = i
        break
assert ent_start is not None, "ENTITIES not found"
ent_end = None
for j in range(ent_start + 1, len(lines)):
    if lines[j].startswith("}"):
        ent_end = j
        break
assert ent_end is not None, "ENTITIES end not found"

# 2. Найти RELATIONS
rel_start = None
for i, l in enumerate(lines):
    if l.startswith("RELATIONS = {"):
        rel_start = i
        break
assert rel_start is not None, "RELATIONS not found"
rel_end = None
for j in range(rel_start + 1, len(lines)):
    if lines[j].startswith("}"):
        rel_end = j
        break
assert rel_end is not None, "RELATIONS end not found"

# 3. Найти add_from_text
aft_start = None
for i, l in enumerate(lines):
    if l.startswith("    def add_from_text(self, text):"):
        aft_start = i
        break
assert aft_start is not None, "add_from_text not found"
aft_end = None
for j in range(aft_start + 1, len(lines)):
    if lines[j].startswith("    def ") and j > aft_start + 1:
        aft_end = j
        break

# 4. Найти extract_entities
ee_start = None
for i, l in enumerate(lines):
    if l.startswith("    def extract_entities(self, text):"):
        ee_start = i
        break
assert ee_start is not None, "extract_entities not found"
ee_end = None
for j in range(ee_start + 1, len(lines)):
    if lines[j].startswith("    def ") and j > ee_start + 1:
        ee_end = j
        break

print(f"ENTITIES: {ent_start+1}..{ent_end+1}")
print(f"RELATIONS: {rel_start+1}..{rel_end+1}")
print(f"add_from_text: {aft_start+1}..{aft_end}")
print(f"extract_entities: {ee_start+1}..{ee_end}")

# Новый ENTITIES (расширенный)
new_entities = '''ENTITIES = {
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
}'''

# Новый RELATIONS (расширенный)
new_relations = '''RELATIONS = {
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
}'''

# Новый add_from_text (с save параметром)
new_add_from_text = '''    def add_from_text(self, text, save=True):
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
'''

# Новый extract_entities (spaCy + ENTITIES)
new_extract_entities = '''    def extract_entities(self, text):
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
'''

# Собрать: заменить ENTITIES, RELATIONS, add_from_text, extract_entities
new = []
new += lines[:ent_start]
new += [new_entities]
new += lines[ent_end+1:rel_start]
new += [new_relations]
new += lines[rel_end+1:ee_start]
new += new_extract_entities.split("\n")
new += lines[ee_end:aft_start]
new += new_add_from_text.split("\n")
new += lines[aft_end:]

print(f"new lines: {len(new)}")
assert 280 <= len(new) <= 420, f"unexpected new length: {len(new)}"

# Backup
bak = Path("scripts/knowledge_graph.py.bak_before_v3261")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(new) + "\n"
KG.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
