"""
knowledge_metrics.py
V3.10.3 — KnowledgeMetrics. Контейнер meta. Версия Romul v3.11.

Метрики хранимой информации: книги, статьи, новости, код, макро.
"""

import sys
import json
import sqlite3
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


class KnowledgeMetrics:
    """Метрики знаний Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.db_path = self.root / "data" / "finance" / "finance.db"
        self.inbox_processed = self.root / "data" / "inbox" / "processed"

    # =========================================================
    # Подсчёт файлов
    # =========================================================

    def count_books(self):
        """Считает книги."""
        count = 0
        # В processed
        if self.inbox_processed.exists():
            for f in self.inbox_processed.iterdir():
                if f.suffix.lower() in (".pdf", ".djvu", ".epub"):
                    count += 1
        # В knowledge_base
        books_dir = self.root / "data" / "books"
        if books_dir.exists():
            for f in books_dir.iterdir():
                if f.suffix.lower() in (".pdf", ".djvu", ".epub"):
                    count += 1
        return count

    def count_articles(self):
        """Считает статьи."""
        count = 0
        if self.inbox_processed.exists():
            for f in self.inbox_processed.iterdir():
                if f.suffix.lower() in (".txt", ".md"):
                    count += 1
        return count

    def count_news(self):
        """Считает новости."""
        if not self.db_path.exists():
            return 0
        try:
            conn = sqlite3.connect(str(self.db_path))
            count = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
            conn.close()
            return count
        except Exception:
            return 0

    def count_macro(self):
        """Считает макро-записи."""
        if not self.db_path.exists():
            return 0
        try:
            conn = sqlite3.connect(str(self.db_path))
            count = conn.execute("SELECT COUNT(*) FROM macro_data").fetchone()[0]
            conn.close()
            return count
        except Exception:
            return 0

    # =========================================================
    # Подсчёт chunks по категориям
    # =========================================================

    def count_by_category(self):
        """Считает chunks по категориям."""
        result = {}
        for collection in self.vstore.list_collections():
            if not collection.startswith("knowledge_"):
                continue
            category = collection.replace("knowledge_", "")
            try:
                count = self.vstore.count(collection)
                if count > 0:
                    result[category] = count
            except Exception:
                pass
        return result

    # =========================================================
    # Общая статистика
    # =========================================================

    def stats(self):
        """Полная статистика знаний."""
        by_category = self.count_by_category()
        total_chunks = sum(by_category.values())

        # Дата последнего обновления
        last_updated = None
        if self.inbox_processed.exists():
            files = list(self.inbox_processed.iterdir())
            if files:
                latest = max(files, key=lambda f: f.stat().st_mtime)
                last_updated = datetime.fromtimestamp(latest.stat().st_mtime).isoformat()

        return {
            "books": self.count_books(),
            "articles": self.count_articles(),
            "news": self.count_news(),
            "macro_records": self.count_macro(),
            "total_chunks": total_chunks,
            "by_category": by_category,
            "last_updated": last_updated,
        }

    # =========================================================
    # Красивый вывод
    # =========================================================

    def format_stats(self):
        """Форматирует статистику для чата."""
        s = self.stats()

        lines = ["**📊 Знания Romul:**", ""]
        lines.append(f"- Книг:            {s['books']}")
        lines.append(f"- Статей:          {s['articles']}")
        lines.append(f"- Новостей:        {s['news']}")
        lines.append(f"- Макро-записей:   {s['macro_records']}")
        lines.append(f"- Всего chunks:    {s['total_chunks']}")
        lines.append("")

        if s["by_category"]:
            lines.append("**По категориям:**")
            for cat, count in sorted(s["by_category"].items(), key=lambda x: -x[1]):
                lines.append(f"- {cat}: {count}")
            lines.append("")

        if s["last_updated"]:
            lines.append(f"_Последнее обновление: {s['last_updated'][:19]}_")

        return "\n".join(lines)

    # =========================================================
    # Детальная статистика по категории
    # =========================================================

    def category_details(self, category):
        """Детали по категории. V4.3.1: batch 500 (ChromaDB limit)."""
        collection = f"knowledge_{category}"
        try:
            col = self.vstore.get_collection(collection)
            # V4.3.1: batch по 500 (ChromaDB: too many SQL variables)
            batch_size = 500
            offset = 0
            sources = {}
            total = 0
            while True:
                data = col.get(include=["metadatas"], limit=batch_size, offset=offset)
                if not data or not data.get("ids"):
                    break
                for meta in data["metadatas"]:
                    src = meta.get("source", "unknown")
                    sources[src] = sources.get(src, 0) + 1
                total += len(data["ids"])
                if len(data["ids"]) < batch_size:
                    break
                offset += batch_size

            return {
                "category": category,
                "total_chunks": total,
                "sources": sources,
            }
        except Exception as e:
            return {"error": str(e)}


if __name__ == "__main__":
    print("=" * 60)
    print("Тест KnowledgeMetrics")
    print("=" * 60)

    km = KnowledgeMetrics()

    # 1. Статистика
    print("\n--- 1. Полная статистика ---")
    stats = km.stats()
    print(json.dumps(stats, ensure_ascii=False, indent=2))

    # 2. Красивый вывод
    print("\n--- 2. Форматированный вывод ---")
    print(km.format_stats())

    # 3. Детали по категории
    print("\n--- 3. Детали по 'finance' ---")
    details = km.category_details("finance")
    print(json.dumps(details, ensure_ascii=False, indent=2))

    print()
    print("=" * 60)
    print("KnowledgeMetrics работает.")
    print("=" * 60)