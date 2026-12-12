"""
news_analysis.py
B17 — NewsAnalyzer. Контейнер finance. Версия Romul v2.2.

Загрузка новостей (ЦБ РФ, Коммерсантъ, Интерфакс) и sentiment-анализ.
"""

import sys
import re
import sqlite3
import requests
import xmltodict
from pathlib import Path
from datetime import datetime


POSITIVE_WORDS = {
    "рост", "растёт", "растет", "укрепление", "укрепился", "прибыль",
    "повышение", "увеличение", "позитив", "улучшение", "подъём", "подъем",
    "стабильность", "стабильный", "успех", "достижение", "выгода",
    "вырос", "выросла", "выросли", "подорожал", "подорожала",
}

NEGATIVE_WORDS = {
    "падение", "падает", "снижение", "снизился", "убыток", "кризис",
    "санкции", "проблема", "риск", "ухудшение", "обвал", "дефолт",
    "негатив", "потеря", "угроза", "сокращение", "сократился",
    "упал", "упала", "упали", "подешевел", "подешевела",
}


RSS_SOURCES = {
    "cbr": "https://www.cbr.ru/rss/RssNews",
    "kommersant": "https://www.kommersant.ru/RSS/news.xml",
    "interfax": "https://www.interfax.ru/rss.asp",
}


class NewsAnalyzer:
    """Анализатор новостей."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        # V3.23.4: единый путь finance.db
        self.db_path = self.root / "data" / "finance.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS news (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                text TEXT,
                source TEXT,
                sentiment REAL,
                published TEXT,
                created TEXT
            )
        """)
        self.conn.commit()

    def analyze_sentiment(self, text):
        text_lower = text.lower()
        words = re.findall(r"\w+", text_lower)
        pos = sum(1 for w in words if w in POSITIVE_WORDS)
        neg = sum(1 for w in words if w in NEGATIVE_WORDS)
        total = pos + neg
        if total == 0:
            return 0.0
        return round((pos - neg) / total, 3)

    # =========================================================
    # RSS-парсер с защитой от None
    # =========================================================

    def _parse_rss(self, url, source, limit=15):
        """Парсит RSS и сохраняет новости."""
        try:
            response = requests.get(url, timeout=10,
                                    headers={"User-Agent": "Romul/2.2"})
            response.raise_for_status()
            data = xmltodict.parse(response.text)

            # Защита от None и разных структур
            rss = data.get("rss")
            if not isinstance(rss, dict):
                print(f"  [{source}] RSS-структура не dict: {type(rss)}")
                return []

            channel = rss.get("channel")
            if not isinstance(channel, dict):
                print(f"  [{source}] channel не dict")
                return []

            items = channel.get("item", [])
            if isinstance(items, dict):
                items = [items]
            if not isinstance(items, list):
                print(f"  [{source}] items не list")
                return []

            results = []
            for item in items[:limit]:
                if not isinstance(item, dict):
                    continue

                title = item.get("title") or ""
                description = item.get("description") or ""
                pub_date = item.get("pubDate", "") or item.get("published", "")

                # Очищаем HTML-теги из description
                description = re.sub(r"<[^>]+>", "", description)

                text = f"{title} {description}"
                sentiment = self.analyze_sentiment(text)

                self._save_news(title, description, source, sentiment, pub_date)
                results.append({
                    "title": title,
                    "text": description[:200],
                    "sentiment": sentiment,
                    "source": source,
                })

            print(f"  [{source}] Загружено: {len(results)}")
            return results

        except Exception as e:
            print(f"  [{source}] Ошибка: {e}")
            return []

    def load_all_news(self):
        """Загружает новости из всех источников."""
        all_news = []
        for source, url in RSS_SOURCES.items():
            news = self._parse_rss(url, source, limit=10)
            all_news.extend(news)
        return all_news

    def _save_news(self, title, text, source, sentiment, published):
        self.conn.execute(
            "INSERT INTO news (title, text, source, sentiment, published, created) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (title, text, source, sentiment, published, datetime.now().isoformat()),
        )
        self.conn.commit()

    # =========================================================
    # Демо (fallback)
    # =========================================================

    def load_demo_news(self):
        demo = [
            ("Рубль укрепился на фоне роста цен на нефть",
             "Курс рубля вырос благодаря позитивной динамике нефтяных котировок."),
            ("Санкции давят на рубль",
             "Новые санкции привели к падению курса рубля."),
            ("ЦБ сохранил ключевую ставку",
             "Банк России принял решение сохранить ставку на прежнем уровне."),
            ("Прибыль банков выросла на 15%",
             "Российские банки показали рекордный рост прибыли."),
            ("Кризис на рынке: обвал акций",
             "Фондовый рынок показал резкое снижение, возможен дефолт."),
        ]
        print(f"  Демо-новостей: {len(demo)}")
        results = []
        for title, text in demo:
            sentiment = self.analyze_sentiment(f"{title} {text}")
            self._save_news(title, text, "demo", sentiment, datetime.now().isoformat())
            results.append({"title": title, "text": text[:200], "sentiment": sentiment})
        return results

    # =========================================================
    # Анализ
    # =========================================================

    def get_sentiment_summary(self, limit=20):
        rows = self.conn.execute(
            "SELECT sentiment FROM news ORDER BY created DESC LIMIT ?", (limit,)
        ).fetchall()
        if not rows:
            return {"count": 0, "avg": 0.0, "positive": 0, "negative": 0, "neutral": 0}
        sentiments = [r[0] for r in rows if r[0] is not None]
        avg = sum(sentiments) / len(sentiments) if sentiments else 0.0
        positive = sum(1 for s in sentiments if s > 0.1)
        negative = sum(1 for s in sentiments if s < -0.1)
        neutral = len(sentiments) - positive - negative
        return {
            "count": len(sentiments),
            "avg": round(avg, 3),
            "positive": positive,
            "negative": negative,
            "neutral": neutral,
        }

    def get_latest_news(self, limit=10):
        rows = self.conn.execute(
            "SELECT title, text, source, sentiment, published, created "
            "FROM news ORDER BY created DESC LIMIT ?", (limit,)
        ).fetchall()
        return [
            {"title": r[0], "text": r[1], "source": r[2],
             "sentiment": r[3], "published": r[4], "created": r[5]}
            for r in rows
        ]


if __name__ == "__main__":
    print("=" * 60)
    print("Тест NewsAnalyzer (3 RSS)")
    print("=" * 60)

    analyzer = NewsAnalyzer()

    print("\n--- 1. Загрузка новостей ---")
    news = analyzer.load_all_news()

    if not news:
        print("  RSS не сработали. Используем демо.")
        analyzer.load_demo_news()

    print("\n--- 2. Последние новости ---")
    for n in analyzer.get_latest_news(limit=8):
        sent = n["sentiment"]
        sign = "+" if sent > 0 else ("-" if sent < 0 else "0")
        print(f"  [{n['source']:10s}] [{sign}{abs(sent):.2f}] {n['title'][:55]}")

    print("\n--- 3. Сводка тональности ---")
    s = analyzer.get_sentiment_summary(limit=30)
    print(f"  Всего:       {s['count']}")
    print(f"  Средний:     {s['avg']}")
    print(f"  Позитивных:  {s['positive']}")
    print(f"  Негативных:  {s['negative']}")
    print(f"  Нейтральных: {s['neutral']}")

    print()
    print("=" * 60)
    print("NewsAnalyzer работает.")
    print("=" * 60)