"""
clean_synthetic.py
Очищает синтетические данные из finance.db.
"""
import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parent.parent / "data" / "finance" / "finance.db"
conn = sqlite3.connect(str(db_path))

# Считаем до
before = conn.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
synthetic = conn.execute(
    "SELECT COUNT(*) FROM prices WHERE source LIKE 'synthetic%'"
).fetchone()[0]

# Удаляем
conn.execute("DELETE FROM prices WHERE source LIKE 'synthetic%'")
conn.commit()

# Считаем после
after = conn.execute("SELECT COUNT(*) FROM prices").fetchone()[0]

print(f"До:          {before}")
print(f"Синтетика:   {synthetic}")
print(f"После:       {after}")

# Показываем, что осталось
print("\nОсталось по источникам:")
for row in conn.execute("SELECT source, COUNT(*) FROM prices GROUP BY source"):
    print(f"  {row[0]}: {row[1]}")

conn.close()