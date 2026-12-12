"""
scientific_discovery.py
v3.5 — ScientificDiscovery. Контейнер meta. Версия Romul v3.5.

Поиск противоречий, пробелов, генерация гипотез.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore
from temporal_knowledge import TemporalKnowledge


class ScientificDiscovery:
    """Научные открытия Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.temporal = TemporalKnowledge(self.root)
        self.discoveries_path = self.root / "containers" / "meta" / "discoveries.json"
        self.discoveries_path.parent.mkdir(parents=True, exist_ok=True)
        self.discoveries = self._load_discoveries()

    def _load_discoveries(self):
        if self.discoveries_path.exists():
            with open(self.discoveries_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"discoveries": []}

    def _save_discoveries(self):
        with open(self.discoveries_path, "w", encoding="utf-8") as f:
            json.dump(self.discoveries, f, ensure_ascii=False, indent=2)

    # =========================================================
    # Поиск противоречий
    # =========================================================

    def find_contradictions(self, topic, collection="knowledge_general"):
        """Находит противоречия по теме."""
        results = self.vstore.search(topic, n_results=10, collection=collection)
        contradictions = []

        for i, r1 in enumerate(results):
            for r2 in results[i+1:]:
                # Проверяем на противоречие
                if self._is_contradiction(r1["document"], r2["document"]):
                    contradictions.append({
                        "type": "contradiction",
                        "topic": topic,
                        "item1": r1["document"][:200],
                        "item2": r2["document"][:200],
                        "distance1": r1["distance"],
                        "distance2": r2["distance"],
                    })

        return contradictions

    def _is_contradiction(self, text1, text2):
        """Проверяет, противоречат ли тексты."""
        # Простая проверка: отрицание
        t1 = text1.lower()
        t2 = text2.lower()

        # "растёт" vs "падает"
        if ("растёт" in t1 and "падает" in t2) or ("падает" in t1 and "растёт" in t2):
            return True
        # "повышается" vs "понижается"
        if ("повышается" in t1 and "понижается" in t2) or ("понижается" in t1 and "повышается" in t2):
            return True
        # "увеличивается" vs "уменьшается"
        if ("увеличивается" in t1 and "уменьшается" in t2) or ("уменьшается" in t1 and "увеличивается" in t2):
            return True

        return False

    # =========================================================
    # Поиск пробелов
    # =========================================================

    def find_gaps(self, topic, collection="knowledge_general"):
        """Находит пробелы в знаниях по теме."""
        results = self.vstore.search(topic, n_results=5, collection=collection)

        if not results:
            return [{
                "type": "gap",
                "topic": topic,
                "description": f"Нет знаний по теме '{topic}'",
                "severity": "high",
            }]

        # Если мало результатов — пробел
        gaps = []
        if len(results) < 3:
            gaps.append({
                "type": "gap",
                "topic": topic,
                "description": f"Мало знаний по теме '{topic}' ({len(results)} фрагментов)",
                "severity": "medium",
            })

        # Если все результаты далеко — пробел
        avg_distance = sum(r["distance"] for r in results) / len(results)
        if avg_distance > 0.7:
            gaps.append({
                "type": "gap",
                "topic": topic,
                "description": f"Знания по теме '{topic}' слабо релевантны (avg dist={avg_distance:.2f})",
                "severity": "medium",
            })

        return gaps

    # =========================================================
    # Генерация гипотез
    # =========================================================

    def generate_hypotheses(self, topic, collection="knowledge_general", n=3):
        """Генерирует гипотезы по теме."""
        results = self.vstore.search(topic, n_results=5, collection=collection)

        hypotheses = []

        # Шаблонные гипотезы
        if "ставк" in topic.lower() or "инфляц" in topic.lower():
            hypotheses.extend([
                {
                    "type": "hypothesis",
                    "topic": topic,
                    "text": "Если инфляция растёт, ЦБ повышает ключевую ставку",
                    "confidence": 0.8,
                    "basis": "Стандартная монетарная политика",
                },
                {
                    "type": "hypothesis",
                    "topic": topic,
                    "text": "Повышение ставки укрепляет рубль в краткосрочной перспективе",
                    "confidence": 0.7,
                    "basis": "Кэрри-трейд",
                },
                {
                    "type": "hypothesis",
                    "topic": topic,
                    "text": "Снижение ставки стимулирует кредитование и рост ВВП",
                    "confidence": 0.65,
                    "basis": "Кейнсианская теория",
                },
            ])

        if "rsi" in topic.lower() or "macd" in topic.lower():
            hypotheses.extend([
                {
                    "type": "hypothesis",
                    "topic": topic,
                    "text": "RSI > 70 предсказывает коррекцию вниз",
                    "confidence": 0.7,
                    "basis": "Технический анализ",
                },
                {
                    "type": "hypothesis",
                    "topic": topic,
                    "text": "Пересечение MACD и сигнальной линии — сигнал разворота",
                    "confidence": 0.75,
                    "basis": "Технический анализ",
                },
            ])

        if "нефт" in topic.lower():
            hypotheses.extend([
                {
                    "type": "hypothesis",
                    "topic": topic,
                    "text": "Рост цен на нефть укрепляет рубль",
                    "confidence": 0.8,
                    "basis": "Экспортная зависимость",
                },
            ])

        # Общие гипотезы
        if not hypotheses:
            hypotheses.append({
                "type": "hypothesis",
                "topic": topic,
                "text": f"Тема '{topic}' требует дополнительного исследования",
                "confidence": 0.5,
                "basis": "Недостаточно данных",
            })

        return hypotheses[:n]

    # =========================================================
    # Полный анализ
    # =========================================================

    def generate_creative_hypotheses(self, topic, n=5):
        """V3.27.1: каузальные гипотезы (если A -> то B)."""
        hypotheses = []
        topic_lower = topic.lower()

        # 1. Из графа знаний
        try:
            from knowledge_graph import KnowledgeGraph
            kg = KnowledgeGraph(self.root)
            node = None
            for n_ in kg.graph.nodes():
                if topic_lower in n_.lower():
                    node = n_
                    break
            if node:
                for _, target, data in kg.graph.out_edges(node, data=True):
                    rel = data.get("relation", "related_to")
                    if rel in ("influences", "causes", "sets", "depends_on"):
                        hypotheses.append({
                            "type": "creative",
                            "pattern": "если " + node + " " + rel + " -> " + target,
                            "source": node,
                            "target": target,
                            "relation": rel,
                            "confidence": 0.5,
                        })
        except Exception as e:
            print("  Creative: KG ошибка: " + str(e))

        # 2. Финансовые шаблоны (каузальные)
        FINANCIAL_PATTERNS = [
            ("Ключевая ставка", "растёт", "Рубль", "укрепляется", 0.7),
            ("Ключевая ставка", "растёт", "Акции", "падают", 0.65),
            ("Ключевая ставка", "падает", "Рубль", "слабеет", 0.7),
            ("Инфляция", "растёт", "Ключевая ставка", "растёт", 0.8),
            ("Нефть", "растёт", "Рубль", "укрепляется", 0.75),
            ("Нефть", "падает", "Рубль", "слабеет", 0.75),
            ("Инфляция", "растёт", "Акции", "падают", 0.6),
            ("ВВП", "растёт", "Акции", "растут", 0.6),
        ]
        for src_, src_action, tgt, tgt_action, conf in FINANCIAL_PATTERNS:
            if topic_lower in src_.lower() or topic_lower in tgt.lower():
                hypotheses.append({
                    "type": "creative",
                    "pattern": "если " + src_ + " " + src_action + " -> " + tgt + " " + tgt_action,
                    "source": src_,
                    "target": tgt,
                    "relation": "causes",
                    "confidence": conf,
                })

        # 3. Дедупликация
        seen = set()
        unique = []
        for h in hypotheses:
            key = h["pattern"]
            if key not in seen:
                seen.add(key)
                unique.append(h)

        return unique[:n]


    def discover(self, topic, collection="knowledge_general"):
        """Полный цикл открытий."""
        print(f"\n{'='*60}")
        print(f"SCIENTIFIC DISCOVERY: {topic}")
        print(f"{'='*60}")

        # 1. Противоречия
        print(f"\n--- Поиск противоречий ---")
        contradictions = self.find_contradictions(topic, collection)
        print(f"  Найдено: {len(contradictions)}")

        # 2. Пробелы
        print(f"\n--- Поиск пробелов ---")
        gaps = self.find_gaps(topic, collection)
        print(f"  Найдено: {len(gaps)}")

        # 3. Гипотезы
        print(f"\n--- Генерация гипотез ---")
        hypotheses = self.generate_hypotheses(topic, collection)
        # V3.27.1: creative discovery
        creative = self.generate_creative_hypotheses(topic)
        print(f"  Creative: {len(creative)}")
        hypotheses.extend(creative)
        print(f"  Сгенерировано: {len(hypotheses)}")

        # 4. Сохраняем
        result = {
            "topic": topic,
            "timestamp": datetime.now().isoformat(),
            "contradictions": contradictions,
            "gaps": gaps,
            "hypotheses": hypotheses,
        }
        self.discoveries["discoveries"].append(result)
        self._save_discoveries()

        # 5. Вывод
        self._print_result(result)

        return result

    def _print_result(self, result):
        """Печатает результат."""
        print(f"\n{'='*60}")
        print(f"РЕЗУЛЬТАТЫ")
        print(f"{'='*60}")

        if result["contradictions"]:
            print(f"\n⚠️ Противоречия ({len(result['contradictions'])}):")
            for c in result["contradictions"]:
                print(f"  - {c['item1'][:60]}...")
                print(f"    vs {c['item2'][:60]}...")

        if result["gaps"]:
            print(f"\n🔍 Пробелы ({len(result['gaps'])}):")
            for g in result["gaps"]:
                print(f"  - {g['description']}")

        if result["hypotheses"]:
            regular = [h for h in result["hypotheses"] if h.get("type") == "hypothesis"]
            creative = [h for h in result["hypotheses"] if h.get("type") == "creative"]
            if regular:
                print(f"\n💡 Гипотезы ({len(regular)}):")
                for h in regular:
                    print(f"  - {h['text']}")
                    print(f"    (conf={h['confidence']}, basis={h['basis']})")
            if creative:
                print(f"\n🎨 Creative гипотезы ({len(creative)}):")
                for h in creative:
                    print(f"  - {h['pattern']} (conf={h.get('confidence', 0.5)})")

        print(f"\n{'='*60}")

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика открытий."""
        discoveries = self.discoveries["discoveries"]
        total_contradictions = sum(len(d["contradictions"]) for d in discoveries)
        total_gaps = sum(len(d["gaps"]) for d in discoveries)
        total_hypotheses = sum(len(d["hypotheses"]) for d in discoveries)

        total_creative = sum(1 for d in discoveries for h in d.get("hypotheses", []) if h.get("type") == "creative")
        return {
            "total_discoveries": len(discoveries),
            "total_contradictions": total_contradictions,
            "total_gaps": total_gaps,
            "total_hypotheses": total_hypotheses,
            "total_creative": total_creative,
            "topics": list({d["topic"] for d in discoveries}),
        }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест ScientificDiscovery")
    print("=" * 60)

    sd = ScientificDiscovery()

    # Тестовые темы
    topics = [
        ("ключевая ставка", "knowledge_general"),
        ("RSI", "knowledge_finance"),
        ("нефть", "knowledge_general"),
    ]

    for topic, collection in topics:
        sd.discover(topic, collection)

    # Статистика
    print("\n--- Статистика ---")
    print(f"  {sd.stats()}")

    print()
    print("=" * 60)
    print("ScientificDiscovery работает.")
    print("=" * 60)
