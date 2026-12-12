"""
real_macro_loader.py
V3.10.2 — RealMacroLoader. Контейнер finance. Версия Romul v3.10.

Загрузка реальных макро-данных из ЦБ РФ и MOEX.
"""

import sys
import json
import sqlite3
import requests
import xmltodict
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent))


class RealMacroLoader:
    """Загрузчик реальных макро-данных."""

    MOEX_USD_URL = (
        "https://iss.moex.com/iss/engines/currency/markets/selt/"
        "securities/USD000UTSTOM.json"
    )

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
            CREATE TABLE IF NOT EXISTS macro_data (
                date TEXT PRIMARY KEY,
                rate REAL,
                inflation REAL,
                usd_rub REAL,
                oil REAL,
                source TEXT,
                updated TEXT
            )
        """)
        self.conn.commit()

    # =========================================================
    # ЦБ РФ — ключевая ставка (HTML-парсинг)
    # =========================================================

    def load_cbr_rate(self, d1="01/01/2020", d2=None):
        """Загружает ключевую ставку ЦБ РФ (HTML-парсинг)."""
        print(f"  ЦБ РФ ставка (HTML)...")

        try:
            import pandas as pd
            from io import StringIO

            url = "https://www.cbr.ru/hd_base/KeyRate/"
            response = requests.get(url, timeout=30,
                                    headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()

            tables = pd.read_html(StringIO(response.text))
            if not tables:
                print("  Таблица не найдена")
                return 0

            df = tables[0]
            loaded = 0
            for _, row in df.iterrows():
                try:
                    date_str = str(row.iloc[0])
                    value_str = str(row.iloc[1]).replace(",", ".").replace("%", "").strip()

                    dt = datetime.strptime(date_str, "%d.%m.%Y")
                    iso_date = dt.strftime("%Y-%m-%d")
                    rate = float(value_str)

                    # Защита от 1400 вместо 14.0
                    if rate > 100:
                        rate = rate / 100

                    self._upsert(iso_date, rate=rate, source="cbr_rate")
                    loaded += 1
                except (ValueError, TypeError, IndexError):
                    continue

            print(f"  Загружено ставок: {loaded}")
            return loaded

        except Exception as e:
            print(f"  Ошибка ЦБ РФ ставка: {e}")
            return 0

    # =========================================================
    # ЦБ РФ — инфляция (SOAP)
    # =========================================================

    def load_cbr_inflation(self, d1="01/01/2020", d2=None):
        """Загружает инфляцию ЦБ РФ через SOAP (InflationXML)."""
        print(f"  ЦБ РФ инфляция (SOAP InflationXML)...")

        if d2 is None:
            d2 = datetime.now().strftime("%d/%m/%Y")

        from datetime import datetime as dt
        d1_iso = dt.strptime(d1, "%d/%m/%Y").strftime("%Y-%m-%d")
        d2_iso = dt.strptime(d2, "%d/%m/%Y").strftime("%Y-%m-%d")

        soap_body = f'''<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" 
               xmlns:xsd="http://www.w3.org/2001/XMLSchema" 
               xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <InflationXML xmlns="http://web.cbr.ru/">
      <DateFrom>{d1_iso}</DateFrom>
      <DateTo>{d2_iso}</DateTo>
    </InflationXML>
  </soap:Body>
</soap:Envelope>'''

        try:
            response = requests.post(
                "https://www.cbr.ru/secinfo/secinfo.asmx",
                data=soap_body.encode("utf-8"),
                headers={
                    "Content-Type": "text/xml; charset=utf-8",
                    "SOAPAction": "http://web.cbr.ru/InflationXML",
                },
                timeout=30,
            )
            response.raise_for_status()

            data = xmltodict.parse(response.text)

            # Извлекаем XML-строку из InflationXMLResult
            result = (data.get("soap:Envelope", {})
                          .get("soap:Body", {})
                          .get("InflationXMLResponse", {})
                          .get("InflationXMLResult", {}))

            # InflationXMLResult содержит XML-строку внутри
            if isinstance(result, dict) and "#text" in result:
                xml_string = result["#text"]
            elif isinstance(result, str):
                xml_string = result
            else:
                # Может быть уже распарсенный dict (как в нашем случае)
                xml_string = None

            if xml_string:
                inner_data = xmltodict.parse(xml_string)
            else:
                # Уже dict — используем напрямую
                inner_data = result

            # Ищем Infl -> RI
            infl = inner_data.get("Infl", {})
            records = infl.get("RI", [])

            if isinstance(records, dict):
                records = [records]

            if not records:
                print(f"  Записи не найдены. Ключи: {list(inner_data.keys())}")
                return 0

            loaded = 0
            for rec in records:
                try:
                    # Дата: "01.2023" -> "2023-01-01"
                    dts = rec.get("DTS", "")
                    if not dts:
                        continue
                    month, year = dts.split(".")
                    date_str = f"{year}-{month}-01"

                    # Инфляция: infVal
                    inf_str = rec.get("infVal", "0").replace(",", ".")
                    inflation = float(inf_str)

                    # Ставка: KeyRate
                    rate_str = rec.get("KeyRate", "").replace(",", ".")
                    rate = float(rate_str) if rate_str else None

                    self._upsert(date_str, inflation=inflation, rate=rate, source="cbr_inflation")
                    loaded += 1
                except (ValueError, TypeError, AttributeError, IndexError):
                    continue

            print(f"  Загружено инфляций: {loaded}")
            return loaded

        except Exception as e:
            print(f"  Ошибка ЦБ РФ инфляция (InflationXML): {e}")
            import traceback
            traceback.print_exc()
            return 0

    # =========================================================
    # MOEX — USD/RUB
    # =========================================================

    def load_moex_usd(self):
        """Загружает текущий USD/RUB с MOEX."""
        print(f"  MOEX USD/RUB...")

        try:
            response = requests.get(self.MOEX_USD_URL, timeout=10)
            response.raise_for_status()
            data = response.json()

            marketdata = data.get("marketdata", {})
            columns = marketdata.get("columns", [])
            rows = marketdata.get("data", [])

            if not rows:
                return 0

            if "LAST" in columns:
                last_idx = columns.index("LAST")
            elif "LCURRENTPRICE" in columns:
                last_idx = columns.index("LCURRENTPRICE")
            else:
                return 0

            price = rows[0][last_idx]
            if price is None:
                return 0

            today = datetime.now().strftime("%Y-%m-%d")
            self._upsert(today, usd_rub=float(price), source="moex")
            print(f"  USD/RUB: {price}")
            return 1

        except Exception as e:
            print(f"  Ошибка MOEX: {e}")
            return 0

    # =========================================================
    # Upsert
    # =========================================================

    def _upsert(self, date, rate=None, inflation=None, usd_rub=None,
                oil=None, source="mixed"):
        """Вставляет или обновляет запись."""
        existing = self.conn.execute(
            "SELECT * FROM macro_data WHERE date = ?", (date,)
        ).fetchone()

        now = datetime.now().isoformat()

        if existing:
            updates = []
            params = []
            if rate is not None:
                updates.append("rate = ?")
                params.append(rate)
            if inflation is not None:
                updates.append("inflation = ?")
                params.append(inflation)
            if usd_rub is not None:
                updates.append("usd_rub = ?")
                params.append(usd_rub)
            if oil is not None:
                updates.append("oil = ?")
                params.append(oil)
            updates.append("updated = ?")
            params.append(now)
            params.append(date)

            if updates:
                sql = f"UPDATE macro_data SET {', '.join(updates)} WHERE date = ?"
                self.conn.execute(sql, params)
        else:
            self.conn.execute(
                "INSERT INTO macro_data (date, rate, inflation, usd_rub, oil, source, updated) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (date, rate, inflation, usd_rub, oil, source, now),
            )

        self.conn.commit()

    # =========================================================
    # Загрузка всех
    # =========================================================

    def load_all(self, d1="01/01/2020", d2=None):
        """Загружает все доступные данные."""
        print("=" * 60)
        print("Загрузка реальных макро-данных")
        print("=" * 60)

        results = {
            "rate": self.load_cbr_rate(d1, d2),
            "inflation": self.load_cbr_inflation(d1, d2),
            "usd_rub": self.load_moex_usd(),
        }

        print()
        print(f"Итого: {results}")
        return results

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика базы."""
        total = self.conn.execute("SELECT COUNT(*) FROM macro_data").fetchone()[0]
        with_rate = self.conn.execute(
            "SELECT COUNT(*) FROM macro_data WHERE rate IS NOT NULL"
        ).fetchone()[0]
        with_inflation = self.conn.execute(
            "SELECT COUNT(*) FROM macro_data WHERE inflation IS NOT NULL"
        ).fetchone()[0]
        with_usd = self.conn.execute(
            "SELECT COUNT(*) FROM macro_data WHERE usd_rub IS NOT NULL"
        ).fetchone()[0]

        date_range = self.conn.execute(
            "SELECT MIN(date), MAX(date) FROM macro_data"
        ).fetchone()

        return {
            "total": total,
            "with_rate": with_rate,
            "with_inflation": with_inflation,
            "with_usd_rub": with_usd,
            "date_range": date_range,
        }

    def get_data(self, limit=None):
        """Возвращает данные для модели."""
        sql = "SELECT date, rate, inflation, usd_rub, oil FROM macro_data ORDER BY date"
        if limit:
            sql += f" LIMIT {limit}"
        rows = self.conn.execute(sql).fetchall()
        return rows


if __name__ == "__main__":
    print("=" * 60)
    print("Тест RealMacroLoader")
    print("=" * 60)

    loader = RealMacroLoader()

    print("\n--- 1. Загрузка реальных данных ---")
    results = loader.load_all(d1="01/01/2023", d2=None)

    print("\n--- 2. Статистика ---")
    stats = loader.stats()
    for k, v in stats.items():
        print(f"  {k}: {v}")

    print("\n--- 3. Последние 5 записей ---")
    data = loader.get_data()[-5:]
    for row in data:
        print(f"  {row}")

    print()
    print("=" * 60)
    print("RealMacroLoader работает.")
    print("=" * 60)