"""
load_real_prices.py — V3.24.1
Загружает реальную daily-историю USD/RUB и EUR/RUB с MOEX (фиксинг).
Удаляет synthetic_forecast только после успешной загрузки >200 строк на тикер.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.market_data import MarketDataLoader
from datetime import datetime, timedelta


def main():
    loader = MarketDataLoader()
    date_to = datetime.now().strftime("%Y-%m-%d")
    date_from = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
    
    print(f"Загрузка фиксинга MOEX: {date_from} .. {date_to}")
    total_loaded = 0
    for ticker in ["USD/RUB", "EUR/RUB"]:
        rows = loader.load_moex_fixing_history(ticker, date_from, date_to)
        if len(rows) < 200:
            print(f"  ⚠️ {ticker}: только {len(rows)} строк (<200), пропускаем замену")
            continue
        n = loader.replace_history(ticker, rows, source="moex")
        total_loaded += n
    
    if total_loaded >= 400:
        # Предохранитель пройден — удаляем синтетику
        cur = loader.conn.execute(
            "DELETE FROM prices WHERE source = 'synthetic_forecast'"
        )
        loader.conn.commit()
        print(f"  Удалено synthetic_forecast: {cur.rowcount} строк")
    else:
        print(f"  ⚠️ Загружено {total_loaded} < 400, synthetic_forecast НЕ удаляем")
    
    print("\nИтог:")
    print(loader.stats())


if __name__ == "__main__":
    main()