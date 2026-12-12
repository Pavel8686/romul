"""
_migrate_finance_db.py
V3.23.4 — Миграция data/finance/finance.db → data/finance.db

Старая БД (303 KB): prices (409), news (86), macro_data (51)
Новая БД (20 KB):   events (3)

Цель: объединить всё в data/finance.db, старую — заархивировать.
"""

import sqlite3
import shutil
from pathlib import Path
from datetime import datetime

ROOT = Path("D:/Romul")
OLD = ROOT / "data" / "finance" / "finance.db"
NEW = ROOT / "data" / "finance.db"
BACKUP_DIR = ROOT / "data" / "backups"

TABLES = ["prices", "news", "macro_data"]


def get_schema(conn, table):
    """Получить CREATE TABLE для таблицы."""
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row[0] if row else None


def migrate():
    print("=" * 60)
    print("V3.23.4: Миграция finance.db")
    print("=" * 60)

    if not OLD.exists():
        print(f"❌ Старая БД не найдена: {OLD}")
        return
    if not NEW.exists():
        print(f"❌ Новая БД не найдена: {NEW}")
        return

    # 1. Бэкапы
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy(NEW, BACKUP_DIR / f"finance.db.bak_{ts}")
    shutil.copy(OLD, BACKUP_DIR / f"finance_old.db.bak_{ts}")
    print(f"✅ Бэкапы: {BACKUP_DIR}")

    old_conn = sqlite3.connect(OLD)
    new_conn = sqlite3.connect(NEW)

    for table in TABLES:
        # Проверяем, есть ли таблица в старой
        schema = get_schema(old_conn, table)
        if not schema:
            print(f"  ⚠️ {table}: нет в старой БД, пропуск")
            continue

        # Проверяем, есть ли уже в новой
        if get_schema(new_conn, table):
            print(f"  ⚠️ {table}: уже есть в новой БД, пропуск")
            continue

        # Создаём таблицу в новой
        new_conn.execute(schema)
        print(f"  ✅ {table}: CREATE TABLE")

        # Копируем данные
        rows = old_conn.execute(f"SELECT * FROM {table}").fetchall()
        if not rows:
            print(f"  ⚠️ {table}: 0 записей")
            continue

        placeholders = ",".join(["?"] * len(rows[0]))
        new_conn.executemany(
            f"INSERT INTO {table} VALUES ({placeholders})",
            rows,
        )
        new_conn.commit()
        print(f"  ✅ {table}: {len(rows)} записей перенесено")

    old_conn.close()
    new_conn.close()

    # 2. Проверка
    print()
    print("=" * 60)
    print("Проверка новой БД:")
    print("=" * 60)
    conn = sqlite3.connect(NEW)
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )]
    for t in tables:
        if t == "sqlite_sequence":
            continue
        n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t}: {n} записей")
    conn.close()

    print()
    print(f"✅ Миграция завершена.")
    print(f"   Старая БД: {OLD} (НЕ УДАЛЕНА, можно проверить вручную)")
    print(f"   Новая БД: {NEW}")
    print()
    print(f"   Удалить старую можно вручную после проверки:")
    print(f"     Remove-Item -Recurse -Force {OLD.parent}")


if __name__ == "__main__":
    migrate()