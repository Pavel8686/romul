"""Template for new data source integration."""
import json, urllib.request, ssl
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "external_cache"
CACHE.mkdir(parents=True, exist_ok=True)

def fetch(url, ttl=3600):
    # Whitelist проверка
    # Кэширование
    # Возврат данных
    pass

def get_macro_indicators():
    """Получение макроэкономических показателей."""
    # ЦБ РФ: ключевая ставка
    # Росстат: ВВП, инфляция
    pass

def get_global_markets():
    """Получение данных мировых рынков."""
    # Yahoo Finance: S&P 500, NASDAQ
    # Investing.com: forex, commodities
    pass

if __name__ == "__main__":
    data = get_macro_indicators()
    print(json.dumps(data, indent=2, ensure_ascii=False))
