"""
events_db.py
V3.21 — Хронология событий в макро-модели.
Таблица events в data/finance.db (SQLite).

Romul учится объяснять причины макро-изменений:
«курс упал 2 апреля — после новых санкций ЕС».
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime, timedelta


class EventsDB:
    """Хранилище событий (ставка, санкции, нефть, кризис...)."""

    # Допустимые типы событий
    EVENT_TYPES = {
        "rate_hike":        "Повышение ключевой ставки",
        "rate_cut":         "Понижение ключевой ставки",
        "sanctions":        "Санкции",
        "oil_shock":        "Нефтяной шок",
        "inflation_spike":  "Скачок инфляции",
        "inflation_drop":   "Падение инфляции",
        "crisis":           "Кризис",
        "policy":           "Регуляторика",
        "other":            "Прочее",
    }

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.db_path = self.root / "data" / "finance.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    # =========================================================
    # Схема
    # =========================================================

    def _init_schema(self):
        """Создать таблицу events, если её нет."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    before_state TEXT,
                    after_state TEXT,
                    impact REAL DEFAULT 0.0,
                    source TEXT DEFAULT 'manual',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_date ON events(date)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type)")
            conn.commit()

    # =========================================================
    # Запись
    # =========================================================

    def add(self, date, event_type, description,
            before_state=None, after_state=None, impact=0.0, source="manual"):
        """Добавить событие. Возвращает event_id.

        date: 'YYYY-MM-DD'
        event_type: один из EVENT_TYPES
        impact: -1.0 .. +1.0 (отрицательный — плохо для рубля, положительный — хорошо)
        """
        if event_type not in self.EVENT_TYPES:
            raise ValueError(
                f"Неизвестный event_type '{event_type}'. "
                f"Допустимые: {list(self.EVENT_TYPES.keys())}"
            )
        if not (-1.0 <= float(impact) <= 1.0):
            raise ValueError(f"impact должен быть в [-1.0, 1.0], получено {impact}")

        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("""
                INSERT INTO events
                (date, event_type, description, before_state, after_state, impact, source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                date,
                event_type,
                description,
                json.dumps(before_state, ensure_ascii=False) if before_state else None,
                json.dumps(after_state, ensure_ascii=False) if after_state else None,
                float(impact),
                source,
            ))
            conn.commit()
            return cur.lastrowid

    # =========================================================
    # Чтение
    # =========================================================

    def get_events(self, date_from=None, date_to=None, event_type=None, limit=100):
        """Список событий с фильтрами, ORDER BY date."""
        query = "SELECT * FROM events WHERE 1=1"
        params = []
        if date_from:
            query += " AND date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND date <= ?"
            params.append(date_to)
        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)
        query += " ORDER BY date ASC, id ASC LIMIT ?"
        params.append(int(limit))

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def get_by_date(self, date):
        """Все события за конкретный день."""
        return self.get_events(date_from=date, date_to=date)

    def nearby_events(self, date, window_days=7):
        """События ± window_days от date."""
        d = datetime.strptime(date, "%Y-%m-%d")
        d_from = (d - timedelta(days=window_days)).strftime("%Y-%m-%d")
        d_to = (d + timedelta(days=window_days)).strftime("%Y-%m-%d")
        return self.get_events(date_from=d_from, date_to=d_to)

    def get_event(self, event_id):
        """Одно событие по id или None."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM events WHERE id = ?", (int(event_id),)).fetchone()
            return self._row_to_dict(row) if row else None

    # =========================================================
    # Объяснение
    # =========================================================

    def explain(self, event_id):
        """Текстовое объяснение одного события."""
        e = self.get_event(event_id)
        if not e:
            return f"Событие #{event_id} не найдено."

        parts = [f"{e['date']} [{e['event_type']}] {e['description']}"]

        if e.get("before_state") and e.get("after_state"):
            before = e["before_state"]
            after = e["after_state"]
            changes = []
            for k in after:
                if k in before and before[k] != after[k]:
                    changes.append(f"{k}: {before[k]} → {after[k]}")
            if changes:
                parts.append(", ".join(changes))

        impact = e.get("impact", 0.0)
        sign = "🟢+" if impact > 0 else ("🔴" if impact < 0 else "⚪")
        parts.append(f"impact {sign}{impact:+.2f}")

        return " | ".join(parts)

    def impact_summary(self, date_from, date_to):
        """Суммарный impact и список событий за период."""
        events = self.get_events(date_from=date_from, date_to=date_to)
        total = sum(e["impact"] for e in events)
        return {
            "date_from": date_from,
            "date_to": date_to,
            "count": len(events),
            "sum": round(total, 3),
            "events": events,
        }

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Сводка: количество, min/max даты, типы."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT
                    COUNT(*) AS count,
                    MIN(date) AS min_date,
                    MAX(date) AS max_date,
                    AVG(impact) AS avg_impact
                FROM events
            """).fetchone()
            types = conn.execute("""
                SELECT event_type, COUNT(*) AS n
                FROM events
                GROUP BY event_type
                ORDER BY n DESC
            """).fetchall()

            return {
                "count": row["count"],
                "min_date": row["min_date"],
                "max_date": row["max_date"],
                "avg_impact": round(row["avg_impact"], 3) if row["avg_impact"] is not None else 0.0,
                "types": {t["event_type"]: t["n"] for t in types},
                "db_path": str(self.db_path),
            }

    # =========================================================
    # Сериализация
    # =========================================================

    def _row_to_dict(self, row):
        if row is None:
            return None
        d = dict(row)
        for k in ("before_state", "after_state"):
            if d.get(k):
                try:
                    d[k] = json.loads(d[k])
                except json.JSONDecodeError:
                    pass
        return d


# ============================================================
# Тест
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест EventsDB (V3.21)")
    print("=" * 60)

    db = EventsDB()
    print(f"DB: {db.db_path}")
    print()

    # 1. Добавить 3 тестовых события (если их ещё нет)
    existing = db.get_events()
    if not existing:
        print("Добавляю 3 тестовых события...")
        id1 = db.add(
            date="2026-03-15",
            event_type="rate_hike",
            description="ЦБ повысил ключевую ставку до 18%",
            before_state={"rate": 16.0, "usd_rub": 92.0},
            after_state={"rate": 18.0, "usd_rub": 89.0},
            impact=0.6,
            source="test",
        )
        id2 = db.add(
            date="2026-04-02",
            event_type="sanctions",
            description="Новые санкции ЕС против финансового сектора",
            before_state={"usd_rub": 89.0, "eur_rub": 96.0},
            after_state={"usd_rub": 94.0, "eur_rub": 101.0},
            impact=-0.4,
            source="test",
        )
        id3 = db.add(
            date="2026-05-10",
            event_type="oil_shock",
            description="Нефть Brent выросла до $95",
            before_state={"usd_rub": 94.0, "oil_brent": 78.0},
            after_state={"usd_rub": 90.0, "oil_brent": 95.0},
            impact=0.5,
            source="test",
        )
        print(f"  added: {id1}, {id2}, {id3}")
        print()

    # 2. Список
    events = db.get_events()
    print(f"get_events: {len(events)}")
    for e in events:
        print(f"  #{e['id']} {e['date']} [{e['event_type']}] {e['description'][:50]}")
    print()

    # 3. explain
    if events:
        print(f"explain({events[0]['id']}):")
        print(f"  {db.explain(events[0]['id'])}")
    print()

    # 4. impact_summary
    summary = db.impact_summary("2026-01-01", "2026-12-31")
    print(f"impact_summary 2026: sum={summary['sum']:+.2f}, count={summary['count']}")
    print()

    # 5. nearby_events
    near = db.nearby_events("2026-04-02", window_days=7)
    print(f"nearby_events('2026-04-02', ±7): {len(near)}")
    print()

    # 6. stats
    print("stats:")
    import json as _json
    print(_json.dumps(db.stats(), ensure_ascii=False, indent=2))
    print()

    print("=" * 60)
    print("EventsDB работает.")
    print("=" * 60)