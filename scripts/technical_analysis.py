"""
technical_analysis.py
B16 — TechnicalAnalyzer. Контейнер finance. Версия Romul v2.1.

Индикаторы: SMA, EMA, RSI, MACD, Bollinger Bands, ATR.
Определение тренда.
"""

import sys
import random
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from market_data import MarketDataLoader


class TechnicalAnalyzer:
    """Технический анализ цен."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.loader = MarketDataLoader(self.root)

    def load_prices(self, ticker, limit=100):
        """Загружает историю цен из SQLite."""
        history = self.loader.get_history(ticker, limit=limit)
        if not history:
            return None
        history = list(reversed(history))
        df = pd.DataFrame(history)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp")
        return df

    def sma(self, prices, window=20):
        return pd.Series(prices).rolling(window=window).mean()

    def ema(self, prices, window=20):
        return pd.Series(prices).ewm(span=window, adjust=False).mean()

    def rsi(self, prices, window=14):
        prices = pd.Series(prices)
        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(window=window).mean()
        loss = -delta.where(delta < 0, 0).rolling(window=window).mean()
        rs = gain / loss.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    def macd(self, prices, fast=12, slow=26, signal=9):
        prices = pd.Series(prices)
        ema_fast = prices.ewm(span=fast, adjust=False).mean()
        ema_slow = prices.ewm(span=slow, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        return macd_line, signal_line, histogram

    def bollinger(self, prices, window=20, num_std=2):
        prices = pd.Series(prices)
        sma = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()
        upper = sma + num_std * std
        lower = sma - num_std * std
        return upper, sma, lower

    def atr(self, df, window=14):
        prices = df["price"]
        return prices.rolling(window=window).apply(
            lambda x: np.max(x) - np.min(x)
        )

    def analyze(self, ticker):
        df = self.load_prices(ticker)
        if df is None or len(df) < 5:
            return {
                "ticker": ticker,
                "error": "Недостаточно данных для анализа",
                "count": len(df) if df is not None else 0,
            }

        prices = df["price"].values

        sma20 = self.sma(prices, 20)
        ema20 = self.ema(prices, 20)
        rsi14 = self.rsi(prices, 14)
        macd_line, signal_line, histogram = self.macd(prices)
        upper, mid, lower = self.bollinger(prices)
        atr = self.atr(df)

        last_price = float(prices[-1])
        last_sma20 = float(sma20.iloc[-1]) if not pd.isna(sma20.iloc[-1]) else None
        last_ema20 = float(ema20.iloc[-1]) if not pd.isna(ema20.iloc[-1]) else None
        last_rsi = float(rsi14.iloc[-1]) if not pd.isna(rsi14.iloc[-1]) else None
        last_macd = float(macd_line.iloc[-1]) if not pd.isna(macd_line.iloc[-1]) else None
        last_signal = float(signal_line.iloc[-1]) if not pd.isna(signal_line.iloc[-1]) else None
        last_upper = float(upper.iloc[-1]) if not pd.isna(upper.iloc[-1]) else None
        last_lower = float(lower.iloc[-1]) if not pd.isna(lower.iloc[-1]) else None
        last_atr = float(atr.iloc[-1]) if not pd.isna(atr.iloc[-1]) else None

        trend = self._determine_trend(last_price, last_sma20, last_ema20)

        signals = self._generate_signals(
            last_price, last_rsi, last_macd, last_signal,
            last_upper, last_lower
        )

        return {
            "ticker": ticker,
            "last_price": round(last_price, 4),
            "count": len(prices),
            "indicators": {
                "sma20": round(last_sma20, 4) if last_sma20 else None,
                "ema20": round(last_ema20, 4) if last_ema20 else None,
                "rsi14": round(last_rsi, 2) if last_rsi else None,
                "macd": round(last_macd, 4) if last_macd else None,
                "macd_signal": round(last_signal, 4) if last_signal else None,
                "bb_upper": round(last_upper, 4) if last_upper else None,
                "bb_lower": round(last_lower, 4) if last_lower else None,
                "atr": round(last_atr, 4) if last_atr else None,
            },
            "trend": trend,
            "signals": signals,
            "timestamp": datetime.now().isoformat(),
        }

    def _determine_trend(self, price, sma20, ema20):
        if sma20 is None or ema20 is None:
            return "unknown"
        if price > sma20 and ema20 > sma20:
            return "up"
        elif price < sma20 and ema20 < sma20:
            return "down"
        else:
            return "sideways"

    def _generate_signals(self, price, rsi, macd, signal, upper, lower):
        signals = []
        if rsi is not None:
            if rsi > 70:
                signals.append({"type": "rsi", "signal": "overbought", "value": round(rsi, 2)})
            elif rsi < 30:
                signals.append({"type": "rsi", "signal": "oversold", "value": round(rsi, 2)})
        if macd is not None and signal is not None:
            if macd > signal:
                signals.append({"type": "macd", "signal": "bullish", "value": round(macd, 4)})
            else:
                signals.append({"type": "macd", "signal": "bearish", "value": round(macd, 4)})
        if upper is not None and price > upper:
            signals.append({"type": "bollinger", "signal": "above_upper", "value": round(price, 4)})
        elif lower is not None and price < lower:
            signals.append({"type": "bollinger", "signal": "below_lower", "value": round(price, 4)})
        return signals

    def format_analysis(self, result):
        print()
        print("=" * 60)
        print(f"Технический анализ: {result['ticker']}")
        print("=" * 60)

        if "error" in result:
            print(f"  Ошибка: {result['error']}")
            print("=" * 60)
            return

        print(f"  Цена:        {result['last_price']}")
        print(f"  Записей:     {result['count']}")
        print(f"  Тренд:       {result['trend']}")
        print()
        print("  Индикаторы:")
        for k, v in result["indicators"].items():
            print(f"    {k}: {v}")
        print()
        if result["signals"]:
            print("  Сигналы:")
            for s in result["signals"]:
                print(f"    [{s['type']}] {s['signal']} ({s['value']})")
        else:
            print("  Сигналов нет.")
        print("=" * 60)


def generate_synthetic_data(loader, ticker, n=100):
    """Генерирует синтетические данные для теста."""
    base_price = 80.0
    for i in range(n):
        change = random.uniform(-0.5, 0.5)
        base_price += change
        loader.save_price(ticker, base_price, "synthetic")
    print(f"  Сгенерировано {n} записей для {ticker}")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест TechnicalAnalyzer")
    print("=" * 60)

    analyzer = TechnicalAnalyzer()

    print("\n--- Обновление котировок ---")
    analyzer.loader.update_all()

    print("\n--- Генерация синтетических данных для теста ---")
    generate_synthetic_data(analyzer.loader, "USD/RUB", n=100)
    generate_synthetic_data(analyzer.loader, "EUR/RUB", n=100)

    print("\n--- Анализ ---")
    for ticker in ["USD/RUB", "EUR/RUB"]:
        result = analyzer.analyze(ticker)
        analyzer.format_analysis(result)

    print()
    print("=" * 60)
    print("TechnicalAnalyzer работает.")
    print("=" * 60)