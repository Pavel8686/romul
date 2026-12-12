"""v3.33.2: дозагрузка USD/RUB с ЦБ РФ (XML_dynamic.asp) — замена 428 битых
дней MOEX (price=0, 2024-06-13..2025-XX).
Пишет в prices с source='cbr'. Идемпотентно (INSERT OR REPLACE).
"""
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import requests
from lxml import etree

DB = "data/finance.db"
CBR_DYNAMIC = "https://www.cbr.ru/scripts/XML_dynamic.asp"
CBR_VAL = "R01235"  # USD/RUB по классификатору ЦБ

def fetch_cbr(start, end):
    """Возвращает список (date, price) USD/RUB с ЦБ за [start, end]."""
    params = {
        "date_req1": start.strftime("%d/%m/%Y"),
        "date_req2": end.strftime("%d/%m/%Y"),
        "VAL_NM_RQ": CBR_VAL,
    }
    r = requests.get(CBR_DYNAMIC, params=params, timeout=60)
    r.raise_for_status()
    # lxml не любит encoding в XML, парсим bytes
    root = etree.fromstring(r.content)
    rows = []
    for rec in root.findall("Record"):
        date_attr = rec.get("Date")  # DD.MM.YYYY
        if not date_attr:
            continue
        val_el = rec.find("Value")
        if val_el is None or val_el.text is None:
            continue
        try:
            price = float(val_el.text.replace(",", "."))
        except ValueError:
            continue
        if price <= 0:
            continue
        dt = datetime.strptime(date_attr, "%d.%m.%Y")
        rows.append((dt.strftime("%Y-%m-%dT00:00:00"), price))
    return rows

def main(start_str="2024-06-01", end_str="2025-12-31"):
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")
    print(f"ЦБ РФ: {start.date()} → {end.date()} (USD/RUB)")

    rows = fetch_cbr(start, end)
    print(f"Получено с ЦБ: {len(rows)} записей")
    if not rows:
        print("FAIL: пустой ответ ЦБ (проверь URL/сеть)")
        return 1
    print(f"  первая: {rows[0]}")
    print(f"  последняя: {rows[-1]}")

    con = sqlite3.connect(DB)
    cur = con.cursor()
    # UNIQUE-индекс на (ticker, timestamp) — для INSERT OR REPLACE
    cur.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS ux_prices_ticker_ts
        ON prices(ticker, timestamp)
    """)
    inserted = 0
    for ts, price in rows:
        cur.execute(
            "INSERT OR REPLACE INTO prices(ticker, price, source, timestamp) "
            "VALUES (?, ?, ?, ?)",
            ("USD/RUB", float(price), "cbr", ts),
        )
        inserted += 1
    con.commit()

    # проверка
    total = cur.execute(
        "SELECT COUNT(*), MIN(timestamp), MAX(timestamp) FROM prices WHERE ticker=? AND source=?",
        ("USD/RUB", "cbr"),
    ).fetchone()
    print(f"\nprices (cbr): count={total[0]}, min={total[1]}, max={total[2]}")

    # сколько битых осталось (moex price<=0)
    bad = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND source=? AND (price IS NULL OR price <= 0)",
        ("USD/RUB", "moex"),
    ).fetchone()[0]
    print(f"prices (moex price<=0) осталось: {bad}")

    # итог по USD/RUB (все источники)
    good = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND price > 0",
        ("USD/RUB",),
    ).fetchone()[0]
    print(f"prices USD/RUB price>0 (все источники): {good}")

    con.close()
    print(f"\nOK: дозагружено {inserted} записей ЦБ")
    return 0

if __name__ == "__main__":
    start = sys.argv[1] if len(sys.argv) > 1 else "2024-06-01"
    end = sys.argv[2] if len(sys.argv) > 2 else "2025-12-31"
    raise SystemExit(main(start, end))