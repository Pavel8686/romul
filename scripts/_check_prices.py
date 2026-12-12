import sqlite3
conn = sqlite3.connect('data/finance.db')
print('by source:', conn.execute('SELECT source, COUNT(*) FROM prices GROUP BY source').fetchall())
print('USD/RUB moex:', conn.execute("SELECT COUNT(*), MIN(substr(timestamp,1,10)), MAX(substr(timestamp,1,10)) FROM prices WHERE ticker='USD/RUB' AND source='moex'").fetchone())
print('EUR/RUB moex:', conn.execute("SELECT COUNT(*), MIN(substr(timestamp,1,10)), MAX(substr(timestamp,1,10)) FROM prices WHERE ticker='EUR/RUB' AND source='moex'").fetchone())
print('sample USD:', conn.execute("SELECT * FROM prices WHERE ticker='USD/RUB' AND source='moex' ORDER BY timestamp LIMIT 3").fetchall())
print('sample EUR:', conn.execute("SELECT * FROM prices WHERE ticker='EUR/RUB' AND source='moex' ORDER BY timestamp DESC LIMIT 3").fetchall())
