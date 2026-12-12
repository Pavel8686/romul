"""
V3.31.3: загрузка цен/макроданных для VAR-модели.

Сохраняет data/prices/macro.csv с колонками:
    date, rate, inflation, gdp, usd_rub
"""
from __future__ import annotations

import io
import logging
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

log = logging.getLogger(__name__)

DATA_DIR = Path("data/prices")
DATA_DIR.mkdir(parents=True, exist_ok=True)
PRICES_CSV = DATA_DIR / "macro.csv"

KEY_RATE_HISTORY = [
    ("2021-01-01", 4.25), ("2021-03-22", 4.50), ("2021-04-26", 5.00),
    ("2021-06-15", 5.50), ("2021-07-26", 6.50), ("2021-09-13", 6.75),
    ("2021-10-25", 7.50), ("2021-12-20", 8.50), ("2022-02-14", 9.50),
    ("2022-02-28", 20.00), ("2022-04-11", 17.00), ("2022-05-04", 14.00),
    ("2022-05-27", 11.00), ("2022-06-14", 9.50), ("2022-07-25", 8.00),
    ("2022-09-19", 7.50), ("2023-07-24", 8.50), ("2023-08-15", 12.00),
    ("2023-09-18", 13.00), ("2023-10-30", 15.00), ("2023-12-18", 16.00),
    ("2024-06-10", 16.00), ("2024-07-29", 18.00), ("2024-09-16", 19.00),
    ("2024-10-28", 21.00), ("2024-12-23", 21.00),
]

INFLATION_HISTORY = {
    "2021-01": 5.2, "2021-06": 6.5, "2021-12": 8.4,
    "2022-03": 16.7, "2022-06": 15.9, "2022-12": 11.9,
    "2023-03": 3.5, "2023-06": 3.3, "2023-12": 7.4,
    "2024-03": 7.7, "2024-06": 8.6, "2024-09": 8.6, "2024-12": 9.5,
    "2025-03": 10.3, "2025-06": 9.4, "2025-09": 8.0,
}

GDP_HISTORY = {
    "2021-Q1": 4.6, "2021-Q2": 10.5, "2021-Q3": 4.3, "2021-Q4": 5.0,
    "2022-Q1": 3.0, "2022-Q2": -4.1, "2022-Q3": -3.7, "2022-Q4": -2.7,
    "2023-Q1": -1.8, "2023-Q2": 4.9, "2023-Q3": 5.5, "2023-Q4": 4.9,
    "2024-Q1": 5.4, "2024-Q2": 4.1, "2024-Q3": 3.1, "2024-Q4": 3.2,
    "2025-Q1": 1.4, "2025-Q2": 1.1, "2025-Q3": 0.6,
}


def fetch_usd_rub(start: date, end: date) -> pd.DataFrame:
    """Курс USD/RUB с ЦБ РФ."""
    url = "https://www.cbr.ru/scripts/XML_dynamic.asp"
    params = {
        "date_req1": start.strftime("%d/%m/%Y"),
        "date_req2": end.strftime("%d/%m/%Y"),
        "VAL_NM_RQ": "R01235",
    }
    log.info("Fetch USD/RUB %s..%s", start, end)
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    df = pd.read_xml(io.StringIO(r.text), xpath=".//Record")
    if df is None or df.empty:
        return pd.DataFrame(columns=["date", "usd_rub"])
    df["date"] = pd.to_datetime(df["Date"], format="%d.%m.%Y")
    df["usd_rub"] = df["Value"].astype(str).str.replace(",", ".", regex=False).astype(float)
    return df[["date", "usd_rub"]]


def build_rate_series(start: date, end: date) -> pd.DataFrame:
    hist = [(pd.to_datetime(d), float(v)) for d, v in KEY_RATE_HISTORY]
    days = pd.date_range(start=start, end=end, freq="D")
    out = []
    for day in days:
        value = None
        for d, v in hist:
            if d <= day:
                value = v
            else:
                break
        if value is not None:
            out.append((day, value))
    return pd.DataFrame(out, columns=["date", "rate"])


def build_inflation_series(start: date, end: date) -> pd.DataFrame:
    rows = [(pd.to_datetime(k + "-01"), v) for k, v in INFLATION_HISTORY.items()]
    df = pd.DataFrame(rows, columns=["date", "inflation"]).set_index("date")
    full = df.reindex(pd.date_range(start=start, end=end, freq="D")).ffill().bfill()
    full.index.name = "date"
    return full.reset_index()


def build_gdp_series(start: date, end: date) -> pd.DataFrame:
    rows = []
    for k, v in GDP_HISTORY.items():
        year, q = k.split("-Q")
        month = (int(q) - 1) * 3 + 1
        rows.append((pd.Timestamp(year=int(year), month=month, day=1), v))
    df = pd.DataFrame(rows, columns=["date", "gdp"]).set_index("date")
    full = df.reindex(pd.date_range(start=start, end=end, freq="D")).ffill().bfill()
    full.index.name = "date"
    return full.reset_index()


def build_macro_dataset(years: int = 4) -> pd.DataFrame:
    end = date.today()
    start = end - timedelta(days=365 * years)

    rate = build_rate_series(start, end)
    inflation = build_inflation_series(start, end)
    gdp = build_gdp_series(start, end)

    try:
        usd = fetch_usd_rub(start, end)
    except Exception as e:
        log.warning("USD/RUB недоступен (%s), ставлю NaN", e)
        usd = pd.DataFrame(columns=["date", "usd_rub"])

    df = rate.merge(inflation, on="date", how="left").merge(gdp, on="date", how="left")
    if not usd.empty:
        df = df.merge(usd, on="date", how="left")
        df["usd_rub"] = df["usd_rub"].ffill().bfill()
    else:
        df["usd_rub"] = float("nan")

    df = df.sort_values("date").reset_index(drop=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df.dropna(subset=["rate", "inflation", "gdp"]).reset_index(drop=True)
    return df


def save_dataset(df: pd.DataFrame, path: Path = PRICES_CSV) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    log.info("Saved %d rows to %s", len(df), path)
    return path


def load_dataset(path: Path = PRICES_CSV) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"{path} не найден. Запусти build_and_save().")
    return pd.read_csv(path, parse_dates=["date"])


def build_and_save(years: int = 4) -> Path:
    return save_dataset(build_macro_dataset(years=years))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = build_and_save(years=4)
    df = load_dataset(p)
    print(f"OK: {len(df)} rows -> {p}")
    print(df.head())
    print("...")
    print(df.tail())