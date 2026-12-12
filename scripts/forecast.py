"""
forecast.py
B18 — Forecast. Контейнер finance. Версия Romul v2.3.

Прогноз направления цены (UP/DOWN/FLAT) через XGBoost.
Признаки: цена, индикаторы, новости.
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

from market_data import MarketDataLoader
from technical_analysis import TechnicalAnalyzer
from news_analysis import NewsAnalyzer


class Forecast:
    """Прогноз направления цены."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.loader = MarketDataLoader(self.root)
        self.ta = TechnicalAnalyzer(self.root)
        self.news = NewsAnalyzer(self.root)
        self.model = None

    # =========================================================
    # Признаки
    # =========================================================

    def build_features(self, ticker, limit=200):
        """Строит признаки и метки для обучения."""
        df = self.ta.load_prices(ticker, limit=limit)
        if df is None or len(df) < 30:
            return None, None

        prices = df["price"].values

        # Признаки
        features = pd.DataFrame()
        features["return_1"] = pd.Series(prices).pct_change(1)
        features["return_5"] = pd.Series(prices).pct_change(5)
        features["return_10"] = pd.Series(prices).pct_change(10)
        features["volatility"] = pd.Series(prices).pct_change().rolling(10).std()
        features["sma20"] = pd.Series(prices).rolling(20).mean() / pd.Series(prices) - 1
        features["sma50"] = pd.Series(prices).rolling(50).mean() / pd.Series(prices) - 1
        features["rsi"] = self.ta.rsi(prices, 14)
        macd_line, signal_line, _ = self.ta.macd(prices)
        features["macd"] = macd_line
        features["macd_signal"] = signal_line
        features["price"] = pd.Series(prices)

        # Метка: направление следующего дня
        future_return = pd.Series(prices).pct_change().shift(-1)
        labels = pd.Series(index=features.index, dtype=object)
        labels[future_return > 0.003] = "UP"
        labels[future_return < -0.003] = "DOWN"
        labels[(future_return >= -0.003) & (future_return <= 0.003)] = "FLAT"

        # Убираем NaN
        mask = features.notna().all(axis=1) & labels.notna()
        features = features[mask]
        labels = labels[mask]

        return features, labels

    # =========================================================
    # Обучение
    # =========================================================

    def train(self, ticker):
        """Обучает XGBoost на данных тикера."""
        print(f"\nОбучение прогноза для {ticker}...")

        features, labels = self.build_features(ticker, limit=200)

        if features is None or len(features) < 30:
            print(f"  Недостаточно данных: {len(features) if features is not None else 0}")
            return None

        print(f"  Примеров: {len(features)}")
        print(f"  Признаков: {len(features.columns)}")

        # Балансировка классов
        label_counts = labels.value_counts()
        print(f"  Метки: {dict(label_counts)}")

        # Кодируем метки
        label_map = {"DOWN": 0, "FLAT": 1, "UP": 2}
        y = labels.map(label_map).values

        X = features.values

        if len(set(y)) < 2:
            print(f"  ОШИБКА: только один класс в метках ({set(y)}). Нужно больше данных.")
            return None

        # Train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y if len(set(y)) > 1 else None
        )

        # Веса классов (балансировка)
        from sklearn.utils.class_weight import compute_sample_weight
        sample_weights = compute_sample_weight("balanced", y_train)

        self.model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            objective="multi:softmax",
            num_class=3,
            random_state=42,
            eval_metric="mlogloss",
        )
        self.model.fit(X_train, y_train, sample_weight=sample_weights)

        # Оценка
        y_pred = self.model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)

        print(f"  Accuracy: {accuracy:.4f}")
        print()

        return {
            "ticker": ticker,
            "accuracy": round(float(accuracy), 4),
            "train_size": len(X_train),
            "test_size": len(X_test),
            "features": list(features.columns),
            "label_counts": {k: int(v) for k, v in label_counts.items()},
        }

    # =========================================================
    # Прогноз
    # =========================================================

    def predict(self, ticker):
        """Прогноз на следующий день."""
        if self.model is None:
            print("  Модель не обучена. Сначала train().")
            return None

        features, _ = self.build_features(ticker, limit=100)
        if features is None or len(features) == 0:
            return None

        # Последняя строка
        last_features = features.iloc[[-1]].values

        pred = self.model.predict(last_features)[0]
        proba = self.model.predict_proba(last_features)[0]

        label_map_rev = {0: "DOWN", 1: "FLAT", 2: "UP"}

        return {
            "ticker": ticker,
            "prediction": label_map_rev[pred],
            "probabilities": {
                label_map_rev[i]: round(float(p), 4)
                for i, p in enumerate(proba)
            },
            "timestamp": datetime.now().isoformat(),
        }

    # =========================================================
    # Синтетика (для теста)
    # =========================================================

    def generate_synthetic(self, ticker, n=300):
        """Генерирует синтетические данные с трендом и шумом."""
        import random
        base = 80.0
        trend = 0.0
        for i in range(n):
            # Меняем тренд каждые 20 шагов
            if i % 10 == 0:
                trend = random.uniform(-2.0, 2.0)
            # Цена = тренд + шум
            change = trend + random.uniform(-1.0, 1.0)
            base += change
            base = max(50.0, base)  # не ниже 50
            self.loader.save_price(ticker, base, "synthetic_forecast")
        print(f"  Сгенерировано {n} записей для {ticker}")

if __name__ == "__main__":
    print("=" * 60)
    print("Тест Forecast (XGBoost)")
    print("=" * 60)

    fc = Forecast()

    print("\n--- 1. Генерация синтетических данных ---")
    fc.generate_synthetic("USD/RUB", n=300)

    print("\n--- 2. Обучение ---")
    result = fc.train("USD/RUB")

    if result:
        print("\n--- 3. Прогноз на следующий день ---")
        pred = fc.predict("USD/RUB")
        if pred:
            print(f"  Тикер:      {pred['ticker']}")
            print(f"  Прогноз:    {pred['prediction']}")
            print(f"  Вероятности:")
            for label, p in pred["probabilities"].items():
                print(f"    {label}: {p}")

    print()
    print("=" * 60)
    print("Forecast работает.")
    print("=" * 60)