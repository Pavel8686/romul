"""
temporal_knowledge.py
v3.1 — TemporalKnowledge. Контейнер memory. Версия Romul v3.1.

Временная ось знаний: даты, сравнение, superseded.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


class TemporalKnowledge:
    """Временная ось знаний Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.temporal_path = self.root / "containers" / "memory" / "temporal_index.json"
        self.index = self._load_index()

    def _load_index(self):
        if self.temporal_path.exists():
            with open(self.temporal_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"entries": []}

    def _save_index(self):
        with open(self.temporal_path, "w", encoding="utf-8") as f:
            json.dump(self.index, f, ensure_ascii=False, indent=2)

    # =========================================================
    # Добавление с датой
    # =========================================================

    def add(self, content, published_date, source="manual",
            collection="knowledge_general"):
        """Добавляет знание с датой публикации."""
        # 1. Ищем похожие знания
        similar = self.vstore.search(content, n_results=3, collection=collection)

        # 2. Проверяем на superseded
        supersedes = []
        for s in similar:
            if s["distance"] > 0.3:
                continue
            old_date = s["metadata"].get("published")
            if old_date and published_date > old_date:
                # Новое знание заменяет старое
                self._mark_superseded(s["id"], collection)
                supersedes.append(s["id"])

        # 3. Добавляем в VectorStore с метаданными
        import time
        doc_id = f"temporal_{int(time.time() * 1000)}"
        metadata = {
            "source": source,
            "published": published_date,
            "ingested": datetime.now().strftime("%Y-%m-%d"),
            "supersedes": ",".join(supersedes) if supersedes else "",
        }
        self.vstore.add_documents(
            documents=[content],
            metadatas=[metadata],
            ids=[doc_id],
            collection=collection,
        )

        # 4. Запись в индекс
        entry = {
            "id": doc_id,
            "content": content[:200],
            "published": published_date,
            "source": source,
            "collection": collection,
            "supersedes": supersedes,
        }
        self.index["entries"].append(entry)
        # Обновляем superseded в индексе
        for old_id in supersedes:
            for e in self.index["entries"]:
                if e["id"] == old_id:
                    e["superseded"] = True
                    e["superseded_by"] = doc_id
                    break
        self._save_index()

        print(f"  Добавлено: {doc_id} ({published_date})")
        if supersedes:
            print(f"  Заменяет: {supersedes}")

        return entry

    def _mark_superseded(self, old_id, collection):
        """Помечает старое знание как устаревшее."""
        col = self.vstore.get_collection(collection)
        try:
            data = col.get(ids=[old_id])
            if data["metadatas"]:
                meta = data["metadatas"][0]
                meta["superseded"] = True
                meta["superseded_at"] = datetime.now().strftime("%Y-%m-%d")
                col.update(ids=[old_id], metadatas=[meta])
        except Exception as e:
            print(f"  Ошибка пометки: {e}")

    # =========================================================
    # Сравнение
    # =========================================================

    def compare(self, topic, date1, date2, collection="knowledge_general"):
        """Сравнивает знания на две даты."""
        # 1. Ищем знания по теме
        results = self.vstore.search(topic, n_results=10, collection=collection)

        # 2. Фильтруем по датам
        before = []
        after = []

        for r in results:
            published = r["metadata"].get("published")
            if not published:
                continue

            if published <= date1:
                before.append(r)
            elif published <= date2:
                after.append(r)

        return {
            "topic": topic,
            "date1": date1,
            "date2": date2,
            "was": [{"content": r["document"][:200], "published": r["metadata"]["published"]}
                    for r in before[:3]],
            "became": [{"content": r["document"][:200], "published": r["metadata"]["published"]}
                       for r in after[:3]],
            "changed": len(after) > 0 and len(before) > 0,
        }

    # =========================================================
    # Таймлайн
    # =========================================================

    def timeline(self, topic, collection="knowledge_general"):
        """Строит временную линию по теме."""
        results = self.vstore.search(topic, n_results=20, collection=collection)

        timeline = []
        for r in results:
            published = r["metadata"].get("published")
            if not published:
                continue
            timeline.append({
                "date": published,
                "content": r["document"][:150],
                "superseded": r["metadata"].get("superseded", False),
            })

        timeline.sort(key=lambda x: x["date"])
        return timeline

    # =========================================================
    # Статистика
    # =========================================================

    # =========================================================
    # V3.27.2: Temporal Knowledge 2.0
    # =========================================================

    def events_timeline(self, date_from=None, date_to=None):
        """V3.27.2: timeline событий из EventsDB."""
        from events_db import EventsDB
        events = EventsDB(self.root)
        return events.get_events(date_from=date_from, date_to=date_to, limit=200)

    def temporal_graph(self):
        """V3.27.2: граф событий (NetworkX DiGraph)."""
        import networkx as nx
        from events_db import EventsDB
        g = nx.DiGraph()
        events = EventsDB(self.root).get_events(limit=500)
        for e in events:
            eid = "event_" + str(e.get("id", "?"))
            g.add_node(eid, type="event", date=e.get("date"),
                       event_type=e.get("event_type"),
                       description=e.get("description", ""),
                       impact=e.get("impact", 0))
        try:
            from knowledge_graph import KnowledgeGraph
            kg = KnowledgeGraph(self.root)
            kg_nodes = set(kg.graph.nodes())
            for e in events:
                desc = (e.get("description", "") or "").lower()
                eid = "event_" + str(e.get("id", "?"))
                for node in kg_nodes:
                    if node.lower() in desc:
                        g.add_edge(eid, node, relation="mentions")
        except Exception:
            pass
        return g

    def causal_timeline(self, topic):
        """V3.27.2: causal timeline — creative гипотезы + события."""
        from scientific_discovery import ScientificDiscovery
        sd = ScientificDiscovery(self.root)
        creative = sd.generate_creative_hypotheses(topic, n=5)
        events = self.events_timeline()
        related = [e for e in events
                   if topic.lower() in ((e.get("description", "") or "") + (e.get("event_type", "") or "")).lower()]
        return {
            "topic": topic,
            "creative_hypotheses": creative,
            "related_events": related,
        }

    def impact_chain(self, event_id, depth=2):
        """V3.27.2: цепочка влияний события (BFS)."""
        g = self.temporal_graph()
        eid = "event_" + str(event_id)
        if eid not in g:
            return []
        result = [(eid, 0)]
        visited = {eid}
        frontier = [eid]
        for d in range(1, depth + 1):
            next_frontier = []
            for node in frontier:
                for _, target in g.out_edges(node):
                    if target not in visited:
                        visited.add(target)
                        result.append((target, d))
                        next_frontier.append(target)
            frontier = next_frontier
        return result


    def stats(self):
        """Статистика по временной оси."""
        total = len(self.index["entries"])
        superseded = sum(1 for e in self.index["entries"] if e.get("superseded"))
        dates = [e["published"] for e in self.index["entries"] if e.get("published")]
        return {
            "total": total,
            "superseded": superseded,
            "earliest": min(dates) if dates else None,
            "latest": max(dates) if dates else None,
        }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест TemporalKnowledge")
    print("=" * 60)

    tk = TemporalKnowledge()

    # 1. Добавляем старые знания
    print("\n--- 1. Добавление знаний с датами ---")
    tk.add(
        "Ключевая ставка ЦБ РФ в 2020 году = 4.25%",
        published_date="2020-06-01",
        source="cbr_archive",
    )
    tk.add(
        "Ключевая ставка ЦБ РФ в 2022 году = 7.5%",
        published_date="2022-06-01",
        source="cbr_archive",
    )
    tk.add(
        "Ключевая ставка ЦБ РФ в 2026 году = 16%",
        published_date="2026-10-18",
        source="cbr_current",
    )

    # 2. Добавляем RSI-знания
    print("\n--- 2. Добавление RSI-знаний ---")
    tk.add(
        "RSI — индекс относительной силы, показывает перекупленность",
        published_date="2020-01-01",
        source="book_ta_v1",
        collection="knowledge_finance",
    )

    # 3. Сравнение
    print("\n--- 3. Сравнение ставок ---")
    comparison = tk.compare("ключевая ставка", "2021-01-01", "2026-10-18")
    print(f"  Тема: {comparison['topic']}")
    print(f"  Было (до 2021): {comparison['was']}")
    print(f"  Стало (до 2026): {comparison['became']}")

    # 4. Таймлайн
    print("\n--- 4. Таймлайн ставок ---")
    timeline = tk.timeline("ключевая ставка")
    for item in timeline:
        marker = " [устарело]" if item["superseded"] else ""
        print(f"  {item['date']}: {item['content'][:60]}{marker}")

    # 5. Статистика
    print("\n--- 5. Статистика ---")
    print(f"  {tk.stats()}")

    print()
    print("=" * 60)
    print("TemporalKnowledge работает.")
    print("=" * 60)
