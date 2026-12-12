import sqlite3
from pathlib import Path

for path in ["data/finance.db", "data/finance/finance.db"]:
    p = Path(path)
    if not p.exists():
        print(f"{path}: НЕ СУЩЕСТВУЕТ")
        continue
    conn = sqlite3.connect(path)
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    print(f"{path}: {p.stat().st_size} байт, таблицы: {tables}")
    for t in tables:
        try:
            n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"  {t}: {n} записей")
        except Exception as e:
            print(f"  {t}: ошибка ({e})")
    conn.close()